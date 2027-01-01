mod layout;
use arrow_array::{builder::StringBuilder, ArrayRef, RecordBatch};
use arrow_schema::{DataType, Field, Schema};
use parquet::{
    arrow::ArrowWriter,
    basic::{Compression, ZstdLevel},
    file::properties::WriterProperties,
};
use std::{
    fs::File,
    path::PathBuf,
    process::{Command, Stdio},
    sync::Arc,
};

fn key(category: &str, row: &csv::ByteRecord) -> Option<u64> {
    if !matches!(
        category,
        "empresas" | "socios" | "simples" | "estabelecimentos"
    ) {
        return Some(0);
    }
    let number = |i: usize, width: usize| {
        let bytes = &row[i];
        (bytes.len() == width && bytes.iter().all(u8::is_ascii_digit))
            .then(|| bytes.iter().fold(0u64, |n, b| n * 10 + u64::from(b - b'0')))
    };
    let root = number(0, 8)?;
    if category == "estabelecimentos" {
        let branch = number(1, 4)?;
        let dv = number(2, 2).expect("DV inválido");
        Some((root * 10000 + branch) * 100 + dv)
    } else {
        Some(root)
    }
}

fn main() {
    let start = std::time::Instant::now();
    let input = PathBuf::from(std::env::args_os().nth(1).expect("informe o ZIP"));
    let name = input
        .file_stem()
        .unwrap()
        .to_str()
        .unwrap()
        .to_ascii_lowercase();
    let category = name.trim_end_matches(|c: char| c.is_ascii_digit());
    let fields: Vec<_> = layout::columns(category)
        .split_whitespace()
        .map(|name| Field::new(name, DataType::Utf8, false))
        .collect();
    let schema = Arc::new(Schema::new(fields));
    let width = schema.fields().len();
    let output = input.with_extension("parquet");
    assert!(!output.exists(), "saída já existe");
    let mut child = Command::new("unzip")
        .arg("-p")
        .arg(input.canonicalize().unwrap())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut csv = csv::ReaderBuilder::new()
        .has_headers(false)
        .delimiter(b';')
        .from_reader(child.stdout.take().unwrap());
    let mut record = csv::ByteRecord::new();
    // Staging de uma partição. Ordenar apenas chaves e posições, mantendo empates na ordem original.
    let mut data = Vec::new();
    let mut index = Vec::new();
    let mut skipped = 0;
    while csv.read_byte_record(&mut record).unwrap() {
        assert_eq!(record.len(), width);
        let Some(k) = key(category, &record) else {
            skipped += 1;
            continue;
        };
        index.push((k, data.len()));
        for field in &record {
            data.extend_from_slice(&u16::try_from(field.len()).unwrap().to_le_bytes());
            data.extend_from_slice(field);
        }
    }
    assert!(child.wait().unwrap().success() && !index.is_empty());
    let staged = std::time::Instant::now();
    eprintln!(
        "Descompactação, CSV e staging: {:.3}s | {} linhas | {} ignoradas",
        start.elapsed().as_secs_f64(),
        index.len(),
        skipped
    );
    index.sort_unstable();
    eprintln!("Ordenação: {:.3}s", staged.elapsed().as_secs_f64());
    let sorted = std::time::Instant::now();
    let props = WriterProperties::builder()
        .set_compression(Compression::ZSTD(ZstdLevel::try_new(5).unwrap()))
        .set_max_row_group_size(131072)
        .build();
    let tmp = input.with_extension("partial");
    let mut writer =
        ArrowWriter::try_new(File::create_new(&tmp).unwrap(), schema.clone(), Some(props)).unwrap();
    let mut buf = String::new();
    for chunk in index.chunks(32768) {
        let mut texts: Vec<_> = (0..width).map(|_| StringBuilder::new()).collect();
        for &(_, mut off) in chunk {
            for col in &mut texts {
                let len = u16::from_le_bytes([data[off], data[off + 1]]);
                off += 2;
                let raw = &data[off..off + usize::from(len)];
                if raw.is_ascii() {
                    col.append_value(std::str::from_utf8(raw).unwrap());
                } else {
                    buf.clear();
                    buf.extend(raw.iter().copied().map(char::from));
                    col.append_value(&buf);
                }
                off += usize::from(len);
            }
        }
        let arrays: Vec<ArrayRef> = texts
            .iter_mut()
            .map(|col| Arc::new(col.finish()) as ArrayRef)
            .collect();
        writer
            .write(&RecordBatch::try_new(schema.clone(), arrays).unwrap())
            .unwrap();
    }
    let meta = writer.close().unwrap();
    assert_eq!(meta.file_metadata().num_rows(), index.len() as i64);
    std::fs::rename(tmp, output).unwrap();
    eprintln!(
        "Codificação e escrita Parquet: {:.3}s",
        sorted.elapsed().as_secs_f64()
    );
    eprintln!("Conversão total: {:.3}s", start.elapsed().as_secs_f64());
    println!("{}", index.len());
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn numericos() {
        let k =
            |a: &str, b: &str| key("estabelecimentos", &csv::ByteRecord::from(vec![a, b, "12"]));
        assert_eq!(k("00000000", "E08G"), None);
        assert_eq!(k("0000000X", "0001"), None);
        assert_eq!(k("00000000", "0001"), Some(112));
    }
}
