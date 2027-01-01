"""Mede dependências exatas do CEP nas duas partes de estabelecimentos."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

CAMPOS = ("uf", "municipio", "bairro", "logradouro")
VERSAO = 1


def projetar(cadastro, anexo, saida):
    a, b = map(pq.ParquetFile, (cadastro, anexo))
    if a.metadata.num_rows != b.metadata.num_rows:
        raise ValueError("cadastro e anexo têm contagens diferentes")
    esquema = pa.schema([(n, pa.string()) for n in ("cep", *CAMPOS)])
    with pq.ParquetWriter(saida, esquema, compression="zstd") as escritor:
        for x, y in zip(a.iter_batches(columns=["cep", "uf"]),
                        b.iter_batches(columns=list(CAMPOS[1:])), strict=True):
            if len(x) != len(y):
                raise ValueError("lotes de cadastro e anexo desalinhados")
            valores = [x.column("cep"), x.column("uf"), *(y.column(n) for n in CAMPOS[1:])]
            escritor.write_batch(pa.RecordBatch.from_arrays(valores, schema=esquema))


def medir(conexao, caminho):
    cabecalho = conexao.execute("""
        SELECT count(*) AS linhas,
               count(*) FILTER (WHERE cep IS NULL OR cep = '') AS cep_vazio,
               count(*) FILTER (WHERE regexp_full_match(cep, '[0-9]{8}')) AS cep_oito_digitos,
               count(*) FILTER (WHERE cep <> '' AND NOT regexp_full_match(cep, '[0-9]{8}')) AS cep_outro_formato,
               count(*) FILTER (WHERE cep = '00000000') AS cep_zero
        FROM read_parquet(?)
    """, [str(caminho)])
    resultado = dict(zip([d[0] for d in cabecalho.description], cabecalho.fetchone()))
    agregacoes = []
    for nome in CAMPOS:
        agregacoes.extend([
            f"min({nome}) AS {nome}_min",
            f"max({nome}) AS {nome}_max",
            f"min(nullif({nome}, '')) AS {nome}_min_preenchido",
            f"max(nullif({nome}, '')) AS {nome}_max_preenchido",
            f"count(*) FILTER (WHERE {nome} IS NULL) AS {nome}_nulos",
        ])
    conexao.execute(f"""
        CREATE TEMP TABLE por_cep AS
        SELECT cep, count(*) AS linhas, {', '.join(agregacoes)}
        FROM read_parquet(?)
        WHERE cep IS NOT NULL AND cep <> ''
        GROUP BY cep
    """, [str(caminho)])

    def resumir(predicado):
        consulta = [f"count(*) AS ceps", "coalesce(sum(linhas), 0) AS linhas"]
        for nome in CAMPOS:
            conflito = (f"({nome}_min IS DISTINCT FROM {nome}_max OR "
                        f"({nome}_nulos > 0 AND {nome}_nulos < linhas))")
            consulta += [
                f"count(*) FILTER (WHERE {conflito}) AS {nome}_ceps_conflitantes",
                f"coalesce(sum(linhas) FILTER (WHERE {conflito}), 0) AS {nome}_linhas_em_ceps_conflitantes",
                f"count(*) FILTER (WHERE {nome}_min_preenchido IS DISTINCT FROM {nome}_max_preenchido) AS {nome}_ceps_conflitantes_preenchidos",
                f"count(*) FILTER (WHERE {nome}_min_preenchido IS NULL) AS {nome}_ceps_sem_valor",
            ]
        qualquer = " OR ".join(f"({n}_min IS DISTINCT FROM {n}_max OR ({n}_nulos > 0 AND {n}_nulos < linhas))" for n in CAMPOS)
        consulta += [
            f"count(*) FILTER (WHERE {qualquer}) AS ceps_com_algum_conflito",
            f"coalesce(sum(linhas) FILTER (WHERE {qualquer}), 0) AS linhas_em_ceps_com_algum_conflito",
        ]
        cursor = conexao.execute(f"SELECT {', '.join(consulta)} FROM por_cep WHERE {predicado}")
        return dict(zip([d[0] for d in cursor.description], cursor.fetchone()))

    resultado["preenchidos"] = resumir("true")
    resultado["oito_digitos_sem_zero"] = resumir("regexp_full_match(cep, '[0-9]{8}') AND cep <> '00000000'")
    exemplos = {}
    for nome in CAMPOS:
        exemplos[nome] = conexao.execute(f"""
            SELECT cep, {nome}_min_preenchido, {nome}_max_preenchido, linhas
            FROM por_cep
            WHERE regexp_full_match(cep, '[0-9]{{8}}') AND cep <> '00000000'
              AND {nome}_min_preenchido IS DISTINCT FROM {nome}_max_preenchido
            ORDER BY linhas DESC, cep LIMIT 5
        """).fetchall()
    resultado["extremos_exemplo"] = exemplos
    return resultado


def medir_hierarquia(conexao, caminho):
    saida = {}
    for chave, alvos in (
        (("uf",), ("municipio",)),
        (("cep", "uf"), ("municipio",)),
        (("cep", "uf", "municipio"), ("bairro", "logradouro")),
    ):
        chave_sql = ", ".join(chave)
        valores = ", ".join(f"min({n}) AS min_{n}, max({n}) AS max_{n}" for n in alvos)
        filtro = " AND ".join(f"{n} IS NOT NULL AND {n} <> ''" for n in chave)
        if "cep" in chave:
            filtro += " AND regexp_full_match(cep, '[0-9]{8}') AND cep <> '00000000'"
        conflitos = [
            f"count(*) FILTER (WHERE min_{n} IS DISTINCT FROM max_{n}) AS {n}_grupos_conflitantes, "
            f"coalesce(sum(linhas) FILTER (WHERE min_{n} IS DISTINCT FROM max_{n}), 0) AS {n}_linhas_em_grupos_conflitantes"
            for n in alvos
        ]
        cursor = conexao.execute(f"""
            SELECT count(*) AS grupos, coalesce(sum(linhas), 0) AS linhas, {", ".join(conflitos)}
            FROM (
                SELECT {chave_sql}, count(*) AS linhas, {valores}
                FROM read_parquet(?) WHERE {filtro}
                GROUP BY {chave_sql}
            )
        """, [str(caminho)])
        saida["+".join(chave)] = dict(zip([d[0] for d in cursor.description], cursor.fetchone()))
    return saida


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diretorio", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--temporarios", type=Path)
    args = parser.parse_args()
    if args.saida.exists():
        parser.error(f"a saída já existe: {args.saida}")
    with TemporaryDirectory(dir=args.temporarios) as pasta:
        temp = Path(pasta)
        projecao = temp / "cep.parquet"
        projetar(args.diretorio / "estabelecimentos.parquet",
                 args.diretorio / "estabelecimentos-anexo.parquet", projecao)
        print("Projeção integral criada.", flush=True)
        with duckdb.connect(config={"threads": 2, "memory_limit": "2GB",
                                     "temp_directory": str(temp / "spill")}) as conexao:
            resultado = medir(conexao, projecao)
            resultado["hierarquia"] = medir_hierarquia(conexao, projecao)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps({"versao": VERSAO, **resultado}, ensure_ascii=False, indent=2) + "\n")
    print(args.saida)


if __name__ == "__main__":
    main()
