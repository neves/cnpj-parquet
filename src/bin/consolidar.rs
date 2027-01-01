use arrow_array::{RecordBatch, StringArray};
use arrow_schema::{Field, Schema};
use arrow_select::interleave::interleave_record_batch;
use parquet::{
    arrow::{arrow_reader::ParquetRecordBatchReaderBuilder, ArrowWriter},
    basic::{Compression, ZstdLevel},
    file::properties::WriterProperties,
};
use std::{cmp::Reverse, collections::BinaryHeap, fs::File, path::Path, sync::Arc, time::Instant};

fn texto(nome: &str) -> bool {
    matches!(
        nome,
        "cnae_fiscal_secundaria"
            | "tipo_logradouro"
            | "logradouro"
            | "bairro"
            | "municipio"
            | "ddd_fax"
            | "fax"
            | "correio_eletronico"
    )
}

fn projetar(schema: &Schema, anexo: bool) -> (Vec<usize>, Arc<Schema>) {
    let mut idx = Vec::new();
    let mut fields = Vec::new();
    for (i, field) in schema.fields().iter().enumerate() {
        if texto(field.name()) == anexo {
            idx.push(i);
            fields.push(field.clone());
        }
    }
    (idx, Arc::new(Schema::new(fields)))
}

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

fn abrir(path: &Path, schema: Arc<Schema>) -> ArrowWriter<File> {
    let props = WriterProperties::builder()
        .set_compression(Compression::ZSTD(ZstdLevel::try_new(5).unwrap()))
        .set_max_row_group_size(131072)
        .build();
    ArrowWriter::try_new(File::create_new(path).unwrap(), schema, Some(props)).unwrap()
}

fn merge(name: &str, dest: &Path) {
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
    let (principal, schema_principal) = projetar(&schema, false);
    let anexo = est.then(|| {
        let (idx, anexo_schema) = projetar(&schema, true);
        assert_eq!(idx.len(), 8, "colunas de texto ausentes em {name}");
        (
            idx,
            abrir(&dest.join("estabelecimentos-anexo.parquet"), anexo_schema),
        )
    });
    let mut heap = BinaryHeap::new();
    for (i, b) in batches.iter().enumerate() {
        assert_eq!(schema, b.schema());
        heap.push(Reverse((key(b, 0, est), i, 0)));
    }
    let mut writer = abrir(
        &dest.join(format!("{}.parquet", name.to_lowercase())),
        schema_principal,
    );
    let mut rows = 0i64;
    let mut prev = None;
    let mut indices = Vec::with_capacity(32768);
    let mut anexo = anexo;
    // Consumir até o fim de qualquer lote. Só trocar o lote após gravar seus índices.
    while !heap.is_empty() {
        let mut exhausted = None;
        while let Some(&Reverse((k, i, r))) = heap.peek() {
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
            let lote = interleave_record_batch(&refs, &indices).unwrap();
            if let Some((idx, writer_texto)) = anexo.as_mut() {
                writer_texto.write(&lote.project(idx).unwrap()).unwrap();
            }
            writer.write(&lote.project(&principal).unwrap()).unwrap();
            indices.clear();
        }
        if let Some(i) = exhausted {
            if let Some(batch) = readers[i].next() {
                batches[i] = batch.unwrap();
                heap.push(Reverse((key(&batches[i], 0, est), i, 0)));
            }
        }
    }
    let written = writer.close().unwrap().file_metadata().num_rows();
    if let Some((_, writer_texto)) = anexo {
        let texto_rows = writer_texto.close().unwrap().file_metadata().num_rows();
        assert_eq!(written, texto_rows);
    }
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
    merge(&name, Path::new("final"));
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

    #[test]
    fn separa_texto() {
        let schema = Schema::new(
            ["cnpj_basico", "nome_fantasia", "logradouro", "uf", "bairro"]
                .into_iter()
                .map(|nome| Field::new(nome, arrow_schema::DataType::Utf8, false))
                .collect::<Vec<_>>(),
        );
        let (principal, _) = projetar(&schema, false);
        let (anexo, _) = projetar(&schema, true);
        assert_eq!(principal, vec![0, 1, 3]);
        assert_eq!(anexo, vec![2, 4]);
    }
}
