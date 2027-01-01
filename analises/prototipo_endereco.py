"""Materializa o protótipo de logradouro e mede tamanho, busca e divisão de e-mail."""
import argparse
from bisect import bisect_left, bisect_right
from contextlib import ExitStack
import json
from itertools import accumulate
from math import ceil
from pathlib import Path
import random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import duckdb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

GRUPO = 131072
OPCOES = {"compression": "zstd", "compression_level": 5}


def gerar_catalogo(conexao, origem, catalogo, ids):
    conexao.execute("""
        COPY (
            SELECT (row_number() OVER (ORDER BY logradouro))::INTEGER AS logradouro_id,
                   logradouro
            FROM (SELECT DISTINCT logradouro FROM read_parquet(?))
            ORDER BY logradouro_id
        ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD, COMPRESSION_LEVEL 5, ROW_GROUP_SIZE 131072)
    """, [str(origem), str(catalogo)])
    conexao.execute("""
        COPY (
            SELECT logradouro_id FROM read_parquet(?, file_row_number = true) AS a
            JOIN read_parquet(?) AS d USING (logradouro)
            ORDER BY a.file_row_number
        ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 131072)
    """, [str(origem), str(catalogo), str(ids)])


def separar_email(email):
    partes = pc.extract_regex(email, r"^(?P<local>[^@]+)@(?P<dominio>[^@]+)$")
    dominio = pc.struct_field(partes, "dominio")
    local = pc.if_else(pc.is_valid(partes), pc.struct_field(partes, "local"), email)
    volta = pc.if_else(pc.is_valid(dominio), pc.binary_join_element_wise(local, dominio, "@"), local)
    if not volta.equals(email):
        raise ValueError("falha na reconstrução de e-mail")
    return local, dominio


def escrever_estabelecimentos(cadastro, origem, ids, destino, temporarios):
    principal = pq.ParquetFile(cadastro)
    original = pq.ParquetFile(origem)
    fluxo = pq.ParquetFile(ids)
    if not principal.metadata.num_rows == original.metadata.num_rows == fluxo.metadata.num_rows:
        raise ValueError("join de logradouros alterou a cardinalidade")
    schema = original.schema_arrow
    indice = schema.get_field_index("logradouro")
    email = schema.get_field_index("correio_eletronico")
    anexo_id = schema.set(indice, pa.field("logradouro_id", pa.int32(), nullable=False))
    novo = pa.schema([*principal.schema_arrow, *anexo_id])
    if len(set(novo.names)) != len(novo.names):
        raise ValueError("cadastro e anexo contêm colunas com o mesmo nome")
    raw_email = temporarios / "email-original.parquet"
    split_email = temporarios / "email-dividido.parquet"
    controle = temporarios / "logradouro-original.parquet"
    id_controle = temporarios / "logradouro-id.parquet"
    total_com_dominio = 0
    with ExitStack() as pilha:
        anexo = pilha.enter_context(pq.ParquetWriter(destino, novo, **OPCOES))
        raw = pilha.enter_context(pq.ParquetWriter(raw_email, pa.schema([schema.field(email)]), **OPCOES))
        split = pilha.enter_context(pq.ParquetWriter(split_email, pa.schema([
            pa.field("email_local", pa.string(), nullable=False),
            pa.field("email_dominio", pa.string()),
        ]), **OPCOES))
        via = pilha.enter_context(pq.ParquetWriter(controle, pa.schema([schema.field(indice)]), **OPCOES))
        via_id = pilha.enter_context(pq.ParquetWriter(id_controle, pa.schema([anexo_id.field(indice)]), **OPCOES))
        for principal_lote, a, b in zip(principal.iter_batches(batch_size=GRUPO),
                                        original.iter_batches(batch_size=GRUPO),
                                        fluxo.iter_batches(batch_size=GRUPO), strict=True):
            if not len(principal_lote) == len(a) == len(b):
                raise ValueError("fluxo de logradouro_id desalinhado")
            colunas = list(a.columns)
            colunas[indice] = b.column(0)
            anexo.write_batch(pa.RecordBatch.from_arrays([*principal_lote.columns, *colunas], schema=novo))
            via.write_batch(pa.RecordBatch.from_arrays([a.column(indice)], schema=via.schema))
            via_id.write_batch(pa.RecordBatch.from_arrays([b.column(0)], schema=via_id.schema))
            e = a.column(email)
            local, dominio = separar_email(e)
            total_com_dominio += len(dominio) - dominio.null_count
            raw.write_batch(pa.RecordBatch.from_arrays([e], schema=raw.schema))
            split.write_batch(pa.RecordBatch.from_arrays([local, dominio], schema=split.schema))
    with duckdb.connect() as conexao:
        dominios = conexao.execute(
            "SELECT count(DISTINCT email_dominio) FROM read_parquet(?)", [str(split_email)]
        ).fetchone()[0]
    return {
        "linhas_com_dominio": total_com_dominio, "dominios_distintos": dominios,
        "email_original": raw_email.stat().st_size, "email_dividido": split_email.stat().st_size,
        "logradouro_original": controle.stat().st_size, "logradouro_id": id_controle.stat().st_size,
    }


def validar_logradouros(original, novo, catalogo):
    valores = pq.read_table(catalogo, columns=["logradouro"])[0].combine_chunks()
    originais = pq.ParquetFile(original).iter_batches(batch_size=GRUPO, columns=["logradouro"])
    ids = pq.ParquetFile(novo).iter_batches(batch_size=GRUPO, columns=["logradouro_id"])
    linhas = 0
    for a, b in zip(originais, ids, strict=True):
        id_base_zero = pc.subtract(b.column(0), 1)
        if pc.any(pc.less(id_base_zero, 0)).as_py() or not pc.take(valores, id_base_zero).equals(a.column(0)):
            raise ValueError(f"divergência na reconstrução de logradouro a partir da linha {linhas}")
        linhas += len(a)
    return linhas


def limites(parquet, nome):
    indice = parquet.schema_arrow.get_field_index(nome)
    minimos, maximos = [], []
    for grupo in range(parquet.num_row_groups):
        estatisticas = parquet.metadata.row_group(grupo).column(indice).statistics
        if estatisticas is not None and estatisticas.has_min_max:
            minimo, maximo = estatisticas.min, estatisticas.max
        else:
            coluna = parquet.read_row_group(grupo, columns=[nome])[0]
            extremos = pc.min_max(coluna).as_py()
            minimo, maximo = extremos["min"], extremos["max"]
        minimos.append(minimo)
        maximos.append(maximo)
    if minimos != sorted(minimos) or maximos != sorted(maximos):
        raise ValueError(f"grupos fora de ordem para {nome}")
    return minimos, maximos

def offsets(parquet):
    return [0, *accumulate(parquet.metadata.row_group(i).num_rows
                           for i in range(parquet.num_row_groups))]


def benchmark(caminhos, buscas):
    cadastro, anexo, novo, catalogo = [pq.ParquetFile(p) for p in caminhos]
    off_cadastro, off_anexo, off_novo = map(offsets, (cadastro, anexo, novo))
    if not off_cadastro[-1] == off_anexo[-1] == off_novo[-1]:
        raise ValueError("cadastro e anexos têm contagens diferentes")
    inicio_indice = perf_counter_ns()
    min_raiz, max_raiz = limites(cadastro, "cnpj_basico")
    indice_original_ms = (perf_counter_ns() - inicio_indice) / 1e6
    inicio_indice = perf_counter_ns()
    min_novo, max_novo = limites(novo, "cnpj_basico")
    min_id, max_id = limites(catalogo, "logradouro_id")
    indice_novo_ms = (perf_counter_ns() - inicio_indice) / 1e6
    rng = random.Random(202612)
    grupos = rng.sample(range(cadastro.num_row_groups), min(buscas, cadastro.num_row_groups))
    chaves = []
    for grupo in grupos:
        bloco = cadastro.read_row_group(grupo, columns=["cnpj_basico", "cnpj_ordem"])
        posicao = rng.randrange(len(bloco))
        chaves.append((bloco[0][posicao].as_py(), bloco[1][posicao].as_py()))

    def localizar(parquet, minimo, maximo, posicoes, raiz, ordem):
        for g in range(bisect_left(maximo, raiz), bisect_right(minimo, raiz)):
            bloco = parquet.read_row_group(g, columns=["cnpj_basico", "cnpj_ordem"])
            bate = pc.and_(pc.equal(bloco[0], raiz), pc.equal(bloco[1], ordem))
            pos = pc.index(bate, True).as_py()
            if pos >= 0:
                return posicoes[g] + pos
        raise ValueError(f"estabelecimento não encontrado: {raiz}/{ordem}")

    def buscar(chave, modo):
        if modo == "original":
            pos = localizar(cadastro, min_raiz, max_raiz, off_cadastro, *chave)
            g = bisect_right(off_anexo, pos) - 1
            return anexo.read_row_group(g, columns=["logradouro"])[0][pos - off_anexo[g]].as_py()
        pos = localizar(novo, min_novo, max_novo, off_novo, *chave)
        g = bisect_right(off_novo, pos) - 1
        codigo = novo.read_row_group(g, columns=["logradouro_id"])[0][pos - off_novo[g]].as_py()
        if modo == "id":
            return codigo
        grupo = bisect_left(max_id, codigo)
        return catalogo.read_row_group(grupo, columns=["logradouro"])[0][codigo - min_id[grupo]].as_py()

    modos = ("original", "id", "id_e_catalogo")
    tempos = {m: [] for m in modos}
    for chave in chaves:
        ordem = list(modos)
        rng.shuffle(ordem)
        resultados = {}
        for modo in ordem:
            inicio = perf_counter_ns()
            resultados[modo] = buscar(chave, modo)
            tempos[modo].append((perf_counter_ns() - inicio) / 1e6)
        if resultados["original"] != resultados["id_e_catalogo"]:
            raise ValueError("logradouro reconstruído diverge do original")
    return {m: {"mediana_ms": median(v), "p95_ms": sorted(v)[ceil(0.95 * len(v)) - 1]}
            for m, v in tempos.items()} | {
                "buscas": len(chaves), "indice_original_ms": indice_original_ms,
                "indice_prototipo_ms": indice_novo_ms,
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diretorio", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--buscas", type=int, default=100)
    args = parser.parse_args()
    if args.buscas < 1:
        parser.error("--buscas deve ser positivo")
    args.saida.mkdir(parents=True, exist_ok=True)
    cadastro = args.diretorio / "estabelecimentos.parquet"
    anexo = args.diretorio / "estabelecimentos-anexo.parquet"
    catalogo = args.saida / "logradouros.parquet"
    novo = args.saida / "estabelecimentos.parquet"
    if catalogo.exists() or novo.exists():
        parser.error("use uma pasta de saída sem os Parquets do protótipo")
    with TemporaryDirectory(dir=args.saida) as temp:
        p = Path(temp)
        fluxo = p / "ids.parquet"
        dic = p / catalogo.name
        teste = p / novo.name
        with duckdb.connect(config={"threads": 2, "memory_limit": "2GB",
                                     "temp_directory": str(p / "spill")}) as conexao:
            gerar_catalogo(conexao, anexo, dic, fluxo)
        print("Catálogo e mapeamento de IDs materializados.", flush=True)
        email = escrever_estabelecimentos(cadastro, anexo, fluxo, teste, p)
        print("Estabelecimentos e variantes de e-mail gravados.", flush=True)
        linhas_validadas = validar_logradouros(anexo, teste, dic)
        relatorio = {
            "cadastro_original_bytes": cadastro.stat().st_size, "anexo_original_bytes": anexo.stat().st_size,
            "estabelecimentos_id_bytes": teste.stat().st_size, "catalogo_bytes": dic.stat().st_size,
            "catalogo_linhas": pq.read_metadata(dic).num_rows, "logradouros_validados": linhas_validadas,
            "controle_colunas_bytes": email,
        }
        dic.rename(catalogo)
        teste.rename(novo)
    medicao = args.saida / "medicao.json"
    medicao.write_text(json.dumps(relatorio, indent=2) + "\n")
    relatorio["busca"] = benchmark((cadastro, anexo, novo, catalogo), args.buscas)
    medicao.write_text(json.dumps(relatorio, indent=2) + "\n")
    print(json.dumps(relatorio, indent=2))


if __name__ == "__main__":
    main()
