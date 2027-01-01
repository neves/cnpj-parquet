use arrow_array::{RecordBatch, StringArray};
use arrow_select::interleave::interleave_record_batch;
use parquet::{
    arrow::{arrow_reader::ParquetRecordBatchReaderBuilder, ArrowWriter},
    basic::{Compression, ZstdLevel},
    file::properties::WriterProperties,
};
use std::{cmp::Reverse, collections::BinaryHeap, fs::File, path::Path, time::Instant};

fn key(batch: &RecordBatch, row: usize, est: bool) -> u64 {
    let mut k = 0;
    for (i, n) in [8, 4, 2]
        .into_iter()
        .take(if est { 3 } else { 1 })
        .enumerate()
    {
        let v = batch
            .column(i)
            .as_any()
            .downcast_ref::<StringArray>()
            .unwrap()
            .value(row);
        assert!(v.len() == n && v.bytes().all(|b| b.is_ascii_digit()));
        for b in v.bytes() {
            k = k * 10 + u64::from(b - b'0');
        }
    }
    k
}

fn merge(name: &str, dest: &Path, threshold: usize) {
    let start = Instant::now();
    let est = name == "Estabelecimentos";
    let mut total = 0;
    let mut readers: Vec<_> = (0..10)
        .map(|i| {
            let b = ParquetRecordBatchReaderBuilder::try_new(
                File::open(format!("{name}{i}.parquet")).unwrap(),
            )
            .unwrap();
            total += b.metadata().file_metadata().num_rows();
            b.with_batch_size(16384).build().unwrap()
        })
        .collect();
    let mut batches: Vec<_> = readers
        .iter_mut()
        .map(|r| r.next().unwrap().unwrap())
        .collect();
    let schema = batches[0].schema();
    let mut heap = BinaryHeap::new();
    for (i, b) in batches.iter().enumerate() {
        assert_eq!(schema, b.schema());
        heap.push(Reverse((key(b, 0, est), i, 0)));
    }
    let open = |part: usize| {
        let suffix = if est {
            format!("-{part:02}")
        } else {
            String::new()
        };
        let path = dest.join(format!("{}{suffix}.parquet", name.to_lowercase()));
        let props = WriterProperties::builder()
            .set_compression(Compression::ZSTD(ZstdLevel::try_new(5).unwrap()))
            .set_max_row_group_size(131072)
            .build();
        ArrowWriter::try_new(File::create_new(path).unwrap(), schema.clone(), Some(props)).unwrap()
    };
    let mut part = 0;
    let mut writer = open(part);
    let mut rows = 0i64;
    let mut written = 0;
    let mut prev = None;
    let mut indices = Vec::with_capacity(32768);
    // Consumir até o fim de qualquer lote. Só trocar o lote após gravar seus índices.
    while !heap.is_empty() {
        let mut exhausted = None;
        while let Some(&Reverse((k, i, r))) = heap.peek() {
            if est
                && writer.bytes_written() >= (if part == 0 { threshold } else { 2_070_000_000 })
                && prev.map(|p: u64| p / 1000000) != Some(k / 1000000)
            {
                break;
            }
            heap.pop();
            if let Some(p) = prev {
                assert!(k >= p, "ordem inválida em {name}");
            }
            prev = Some(k);
            indices.push((i, r));
            rows += 1;
            if r + 1 == batches[i].num_rows() {
                exhausted = Some(i);
                break;
            }
            heap.push(Reverse((key(&batches[i], r + 1, est), i, r + 1)));
            if indices.len() == 32768 {
                break;
            }
        }
        if !indices.is_empty() {
            let refs: Vec<_> = batches.iter().collect();
            writer
                .write(&interleave_record_batch(&refs, &indices).unwrap())
                .unwrap();
            indices.clear();
        }
        if let Some(i) = exhausted {
            if let Some(batch) = readers[i].next() {
                batches[i] = batch.unwrap();
                heap.push(Reverse((key(&batches[i], 0, est), i, 0)));
            }
        }
        if est
            && writer.bytes_written() >= (if part == 0 { threshold } else { 2_070_000_000 })
            && heap
                .peek()
                .is_some_and(|Reverse((k, _, _))| *k / 1000000 != prev.unwrap() / 1000000)
        {
            written += writer.close().unwrap().file_metadata().num_rows();
            println!("{name} parte {part}: acumulado {written}, última chave {prev:?}");
            part += 1;
            writer = open(part);
        }
    }
    written += writer.close().unwrap().file_metadata().num_rows();
    assert_eq!(rows, total);
    assert_eq!(written, total);
    println!("{name}: {total} registros em {:?}", start.elapsed());
}
fn main() {
    let name = std::env::args().nth(1).unwrap();
    assert!(matches!(
        name.as_str(),
        "Estabelecimentos" | "Socios" | "Empresas"
    ));
    std::fs::create_dir_all("final").unwrap();
    merge(&name, Path::new("final"), 1_950_000_000);
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ordered() {
        let b = RecordBatch::try_from_iter(vec![
            (
                "raiz",
                std::sync::Arc::new(StringArray::from(vec!["00000001", "00000002"]))
                    as arrow_array::ArrayRef,
            ),
            (
                "ordem",
                std::sync::Arc::new(StringArray::from(vec!["9999", "0001"]))
                    as arrow_array::ArrayRef,
            ),
            (
                "dv",
                std::sync::Arc::new(StringArray::from(vec!["99", "01"])) as arrow_array::ArrayRef,
            ),
        ])
        .unwrap();
        assert_eq!(key(&b, 0, true), 1999999);
        assert_eq!(key(&b, 1, true), 2000101);
        assert_eq!(key(&b, 1, false), 2);
    }
}
