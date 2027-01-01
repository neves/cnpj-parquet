"""Materializa um catálogo CEP → UF/município e um fluxo de exceções."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from tabela import colunas

OPCOES = {"compression": "zstd", "compression_level": 5}
COPY = "FORMAT PARQUET, COMPRESSION ZSTD, COMPRESSION_LEVEL 5, ROW_GROUP_SIZE 131072"


def projetar(cadastro, anexo, caminho):
    original, complemento = map(pq.ParquetFile, (cadastro, anexo))
    schema = pa.schema([pa.field(n, pa.string(), nullable=False) for n in ("cep", "uf", "municipio")])
    with pq.ParquetWriter(caminho, schema, **OPCOES) as escritor:
        for a, b in zip(original.iter_batches(batch_size=131072, columns=["cep", "uf"]),
                        complemento.iter_batches(batch_size=131072, columns=["municipio"]), strict=True):
            if len(a) != len(b):
                raise ValueError("cadastro e anexo têm lotes desalinhados")
            escritor.write_batch(pa.RecordBatch.from_arrays([*a.columns, *b.columns], schema=schema))
    if not original.metadata.num_rows == complemento.metadata.num_rows == pq.read_metadata(caminho).num_rows:
        raise ValueError("cadastro e anexo têm contagens diferentes")


def materializar(conexao, origem, catalogo, excecoes):
    conexao.execute(f"""
        COPY (
            SELECT cep, uf, municipio
            FROM (
                SELECT cep, uf, municipio, count(*) AS frequencia
                FROM read_parquet(?)
                WHERE regexp_full_match(cep, '[0-9]{{8}}') AND cep <> '00000000'
                GROUP BY cep, uf, municipio
            )
            QUALIFY row_number() OVER (PARTITION BY cep ORDER BY frequencia DESC, uf, municipio) = 1
            ORDER BY cep
        ) TO ? ({COPY})
    """, [str(origem), str(catalogo)])
    conexao.execute(f"""
        COPY (
            SELECT o.file_row_number::INTEGER AS linha, o.uf, o.municipio
            FROM read_parquet(?, file_row_number = true) AS o
            LEFT JOIN read_parquet(?) AS c USING (cep)
            WHERE c.cep IS NULL OR o.uf IS DISTINCT FROM c.uf OR o.municipio IS DISTINCT FROM c.municipio
            ORDER BY linha
        ) TO ? ({COPY})
    """, [str(origem), str(catalogo), str(excecoes)])


def validar(conexao, origem, catalogo, excecoes):
    return conexao.execute("""
        SELECT count(*) AS linhas,
               count(*) FILTER (WHERE e.linha IS NOT NULL) AS excecoes,
               count(*) FILTER (WHERE c.cep IS NULL) AS sem_catalogo,
               count(*) FILTER (WHERE c.cep IS NOT NULL AND e.linha IS NOT NULL) AS divergencias_do_par_padrao,
               count(*) FILTER (WHERE
                   (CASE WHEN e.linha IS NOT NULL THEN e.uf ELSE c.uf END) IS DISTINCT FROM o.uf
                   OR (CASE WHEN e.linha IS NOT NULL THEN e.municipio ELSE c.municipio END)
                       IS DISTINCT FROM o.municipio
               ) AS erros
        FROM read_parquet(?, file_row_number = true) AS o
        LEFT JOIN read_parquet(?) AS c USING (cep)
        LEFT JOIN read_parquet(?) AS e ON e.linha = o.file_row_number
    """, [str(origem), str(catalogo), str(excecoes)]).fetchone()


def medir_fragmento(origem, nomes, saida):
    p = pq.ParquetFile(origem)
    esquema = pa.schema([p.schema_arrow.field(n) for n in nomes])
    with pq.ParquetWriter(saida, esquema, **OPCOES) as escritor:
        for lote in p.iter_batches(batch_size=131072, columns=nomes):
            escritor.write_batch(lote)
    return saida.stat().st_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diretorio", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    args.saida.mkdir(parents=True, exist_ok=True)
    if any(args.saida.iterdir()):
        parser.error("a pasta de saída precisa estar vazia")
    cadastro = args.diretorio / "estabelecimentos.parquet"
    anexo = args.diretorio / "estabelecimentos-anexo.parquet"
    with TemporaryDirectory(dir=args.saida) as pasta:
        temporarios = Path(pasta)
        origem = temporarios / "origem.parquet"
        catalogo = temporarios / "catalogo-cep.parquet"
        excecoes = temporarios / "excecoes-cep.parquet"
        projetar(cadastro, anexo, origem)
        print("Projeção de CEP, UF e município criada.", flush=True)
        with duckdb.connect(config={"threads": 2, "memory_limit": "2GB",
                                    "temp_directory": str(temporarios / "spill"),
                                    "preserve_insertion_order": False}) as conexao:
            materializar(conexao, origem, catalogo, excecoes)
            print("Catálogo e exceções materializados.", flush=True)
            linhas, total, sem_catalogo, divergentes, erros = validar(conexao, origem, catalogo, excecoes)
        if erros or linhas != pq.read_metadata(origem).num_rows or total != pq.read_metadata(excecoes).num_rows:
            raise ValueError(f"reconstrução inválida: {erros} divergências em {linhas} linhas")
        cat_bytes, exc_bytes = catalogo.stat().st_size, excecoes.stat().st_size
        antigo = dict(colunas(cadastro)[0])["uf"] + dict(colunas(anexo)[0])["municipio"]
        controle = medir_fragmento(origem, ["uf", "municipio"], temporarios / "controle.parquet")
        resultado = {
            "linhas_validadas": linhas, "linhas_com_excecao": total, "sem_catalogo": sem_catalogo,
            "com_cep_catalogado_e_par_diferente": divergentes, "erros_reconstrucao": erros,
            "ceps_catalogados": pq.read_metadata(catalogo).num_rows,
            "catalogo_bytes": cat_bytes, "excecoes_bytes": exc_bytes,
            "uf_e_municipio_publicados_bytes": antigo,
            "uf_e_municipio_controle_bytes": controle,
            "ganho_frente_publicado_bytes": antigo - cat_bytes - exc_bytes,
            "ganho_frente_controle_bytes": controle - cat_bytes - exc_bytes,
            "total_partes_publicadas_bytes": cadastro.stat().st_size + anexo.stat().st_size,
        }
        catalogo.rename(args.saida / catalogo.name)
        excecoes.rename(args.saida / excecoes.name)
    (args.saida / "medicao.json").write_text(json.dumps(resultado, indent=2) + "\n")
    print(json.dumps(resultado, indent=2))


if __name__ == "__main__":
    main()
