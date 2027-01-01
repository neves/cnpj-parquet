"""Mede IDs globais comprimidos em blocos com as linhas na ordem original."""
import argparse
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import duckdb
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from analises.medir_compactacao import medir_dicionario, salvar, carregar
from stats import hash_arquivo
from tabela import RAIZ, colunas, mb

CAMPOS = {
    "estabelecimentos": ("cep", "nome_fantasia", "telefone_1"),
    "estabelecimentos-anexo": ("logradouro", "bairro", "cnae_fiscal_secundaria", "correio_eletronico"),
}
BLOCO = 131072
VERSAO = 1


def codificar(ids, codec):
    largura = int(ids.max(initial=0)).bit_length()
    deslocamentos = np.arange(largura, dtype=np.uint32)
    planos = np.packbits((ids[None, :] >> deslocamentos[:, None]) & 1, axis=1, bitorder="little")
    return len(codec.compress(planos.tobytes()))


def medir_fluxo(arquivo, distintos, linhas):
    codec = pa.Codec("zstd", compression_level=6)
    alternativas = ("planos", "inteiros", "deltas")
    bytes_codificados = dict.fromkeys(alternativas, 0)
    bits = distintos.bit_length()
    tipo = np.min_scalar_type(distintos)
    blocos = contados = vazios = 0
    for lote in pq.ParquetFile(arquivo).iter_batches(batch_size=BLOCO):
        ids = lote.column(0).to_numpy().astype(np.uint32, copy=False)
        if ids.size and int(ids.max()) > distintos:
            raise ValueError("ID fora do dicionário")
        contados += len(ids)
        vazios += int(np.count_nonzero(ids == 0))
        blocos += 1
        bytes_codificados["planos"] += codificar(ids, codec)
        bytes_codificados["inteiros"] += len(codec.compress(ids.astype(tipo.newbyteorder("<"), copy=False).tobytes()))
        base = np.int64(ids[0]) if len(ids) else 0
        diferencas = np.diff(ids.astype(np.int64), prepend=base)
        zigzag = ((diferencas << 1) ^ (diferencas >> 63)).astype(np.uint32)
        bytes_codificados["deltas"] += 4 + codificar(zigzag, codec)
    if contados != linhas:
        raise ValueError(f"fluxo com {contados} linhas, esperado {linhas}")
    melhor = min(bytes_codificados, key=bytes_codificados.get)
    # Offset uint64, linhas uint32 e um byte para largura por bloco.
    indice = 13 * blocos + 8
    return {
        "linhas": linhas, "blocos": blocos, "bits_globais_com_zero": bits, "ids_zero": vazios,
        "fluxos_bytes": bytes_codificados, "indice_bytes": indice,
        "melhor": melhor, "ids_bytes": bytes_codificados[melhor] + indice,
    }


def juntar_particionado(conexao, origem, campo, dicionario, pasta, fluxo):
    # Chaves desiguais podem compartilhar partição, mas a igualdade do texto decide o join.
    for particao in range(8):
        conexao.execute(f"""
            COPY (
                SELECT p.file_row_number, coalesce(d.id, 0)::UINTEGER AS id
                FROM read_parquet(?, file_row_number = true) AS p
                LEFT JOIN (
                    SELECT valor, (file_row_number + 1)::UINTEGER AS id
                    FROM read_parquet(?, file_row_number = true)
                    WHERE hash(valor) % 8 = ?
                ) AS d ON p.{campo} = d.valor
                WHERE p.{campo} IS NOT NULL AND p.{campo} <> '' AND hash(p.{campo}) % 8 = ?
            ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)
        """, [str(origem), str(dicionario), particao, particao, str(pasta / f"parte-{particao}.parquet")])
    conexao.execute(f"""
        COPY (
            SELECT id FROM (
                SELECT file_row_number, id FROM read_parquet(?)
                UNION ALL
                SELECT file_row_number, 0::UINTEGER
                FROM read_parquet(?, file_row_number = true)
                WHERE {campo} IS NULL OR {campo} = ''
            ) ORDER BY file_row_number
        ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 131072)
    """, [str(pasta / "parte-*.parquet"), str(origem), str(fluxo)])


def medir_coluna(conexao, origem, coluna, pasta, linhas, distintos_esperados):
    dicionario = pasta / "dicionario.parquet"
    fluxo = pasta / "ids.parquet"
    tamanho, distintos = medir_dicionario(conexao, origem, coluna, dicionario)
    if distintos != distintos_esperados:
        raise ValueError(f"dicionário com cardinalidade inválida para {coluna}")
    campo = '"' + coluna.replace('"', '""') + '"'
    try:
        conexao.execute(f"""
            COPY (
                SELECT id FROM (
                    SELECT p.file_row_number, coalesce(d.id, 0)::UINTEGER AS id
                    FROM read_parquet(?, file_row_number = true) AS p
                    LEFT JOIN (
                        SELECT valor, (file_row_number + 1)::UINTEGER AS id
                        FROM read_parquet(?, file_row_number = true)
                    ) AS d ON p.{campo} = d.valor
                    WHERE p.{campo} IS NOT NULL AND p.{campo} <> ''
                    UNION ALL
                    SELECT file_row_number, 0::UINTEGER
                    FROM read_parquet(?, file_row_number = true)
                    WHERE {campo} IS NULL OR {campo} = ''
                )
                ORDER BY file_row_number
            ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 131072)
        """, [str(origem), str(dicionario), str(origem), str(fluxo)])
    except duckdb.OutOfMemoryException:
        fluxo.unlink(missing_ok=True)
        juntar_particionado(conexao, origem, campo, dicionario, pasta, fluxo)
    resultado = medir_fluxo(fluxo, distintos, linhas)
    resultado["dicionario_bytes"] = tamanho
    resultado["total_bytes"] = tamanho + resultado["ids_bytes"]
    dicionario.unlink()
    fluxo.unlink()
    return resultado


def medir_locais(arquivo, nome):
    codec = pa.Codec("zstd", compression_level=6)
    total_dict = total_ids = blocos = 0
    for lote in pq.ParquetFile(arquivo).iter_batches(batch_size=BLOCO, columns=[nome]):
        coluna = lote.column(0)
        codificada = pc.dictionary_encode(coluna)
        valores = codificada.dictionary
        offsets = np.frombuffer(valores.buffers()[1], dtype="<i4" if pa.types.is_string(valores.type) else "<i8")
        offsets = offsets[valores.offset:valores.offset + len(valores) + 1]
        comprimentos = np.diff(offsets)
        corpo = valores.buffers()[2]
        estilo = np.min_scalar_type(int(comprimentos.max(initial=0))).newbyteorder("<")
        dicionario = comprimentos.astype(estilo).tobytes()
        if corpo is not None:
            dicionario += bytes(corpo[offsets[0]:offsets[-1]])
        total_dict += len(codec.compress(dicionario))
        ids = pc.fill_null(pc.add(codificada.indices, 1), 0).to_numpy().astype(np.uint32, copy=False)
        total_ids += codificar(ids, codec)
        blocos += 1
    # Offset, número de linhas e entradas, tamanho do frame e campos de formato.
    indice = 24 * blocos + 8
    return {
        "blocos": blocos, "dicionario_bytes": total_dict, "ids_bytes": total_ids,
        "indice_bytes": indice, "total_bytes": total_dict + total_ids + indice,
    }


def escrever_relatorio(diretorio, cache):
    texto = [
        "# IDs comprimidos por bloco", "",
        "Medição integral com blocos de até 131.072 linhas e Zstd nível 6. O dicionário global "
        "é um Parquet ordenado com valores distintos e ID zero para ausência. O modo local "
        "reinicia o dicionário a cada bloco e comprime comprimentos e texto UTF-8. Os custos "
        "incluem um índice de blocos estimado. O experimento mede os fluxos, sem gravar o contêiner final.",
        "",
        "| Tabela | Coluna | Original MB | Dicionário global MB | IDs globais MB | Modo global | Local total MB | Economia MB |",
        "|---|---|---:|---:|---:|---|---:|---:|",
    ]
    economia = 0
    melhor_hibrido = 0
    originais = 0
    dv = 0
    originais_testados = dicionarios_globais = 0
    for tabela, nomes in CAMPOS.items():
        arquivo = diretorio / f"{tabela}.parquet"
        originais += arquivo.stat().st_size
        dv += dict(colunas(arquivo)[0]).get("cnpj_dv", 0)
        dados = json.loads((cache / "ids-blocos" / f"{tabela}.json").read_text())["resultado"]
        cache_anterior = cache / "compactacao" / f"{tabela}.json"
        anteriores = json.loads(cache_anterior.read_text())["resultado"] if cache_anterior.exists() else {}
        estatisticas = json.loads((cache / f"{tabela}.json").read_text())["colunas"]
        for nome in nomes:
            d = dados[nome]
            local = d["local"]["total_bytes"]
            originais_testados += d["parquet_bytes"]
            dicionarios_globais += d["dicionario_bytes"]
            ganho = max(0, d["parquet_bytes"] - min(d["total_bytes"], local))
            economia += ganho
            anterior = anteriores.get(nome)
            ganho_anterior = 0
            if anterior:
                preenchidos = d["linhas"] - estatisticas[nome]["vazios"]
                largura = (anterior["distintos"] - 1).bit_length()
                ids_esparsos = (preenchidos * largura + 7) // 8
                if preenchidos < d["linhas"]:
                    ids_esparsos += (d["linhas"] + 7) // 8
                ganho_anterior = anterior["original_bytes"] - anterior["dicionario_bytes"] - min(ids_esparsos, anterior["ids_bytes"])
            melhor_hibrido += max(ganho, ganho_anterior)
            texto.append(
                f"| {tabela} | {nome} | {mb(d['parquet_bytes'], 3)} | "
                f"{mb(d['dicionario_bytes'], 3)} | {mb(d['ids_bytes'], 3)} | "
                f"{d['melhor']} | {mb(local, 3)} | {mb(ganho, 3)} |"
            )
    teto = (1 << 31) - 1
    projetado = originais - dv - economia
    hibrido = originais - dv - melhor_hibrido
    orcamento_ids = teto - (originais - dv - originais_testados + dicionarios_globais)
    texto += [
        "",
        f"Os dois Parquets somam {mb(originais, 3)} MB. A melhor representação medida economiza "
        f"{mb(economia, 3)} MB nas sete colunas testadas. Eliminar o DV economiza outros "
        f"{mb(dv, 3)} MB. Mantendo os demais fluxos no custo atual, o total projetado é "
        f"**{mb(projetado, 3)} MB** antes do cabeçalho do contêiner.",
        "",
        (
            f"O total ainda excede o teto de 2 GiB em **{mb(projetado - teto, 3)} MB**."
            if projetado > teto else
            f"O total fica **{mb(teto - projetado, 3)} MB** abaixo de 2 GiB antes dos metadados finais."
        ),
        "",
        f"Escolhendo por coluna também o melhor modo fixo da medição anterior, a projeção é "
        f"**{mb(hibrido, 3)} MB**, com saldo de **{mb(teto-hibrido, 3)} MB** em relação ao teto.",
        "",
        f"Com os demais fluxos inalterados e mantendo todos os dicionários globais medidos, "
        f"o orçamento disponível para os sete fluxos de IDs e seus índices é de "
        f"**{mb(orcamento_ids, 3)} MB**.",
        "",
        "O resultado descreve as representações testadas. Outros esquemas podem aproveitar "
        "prefixos, dependências entre colunas e repetição entre blocos de maneiras diferentes.",
        "",
    ]
    (cache.parent / "ids-por-bloco.md").write_text("\n".join(texto), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release")
    parser.add_argument("diretorio", type=Path)
    parser.add_argument("--temporarios", type=Path, default=Path.home() / ".cache")
    parser.add_argument("--memoria", default="2GB", help="limite de memória do DuckDB")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.release):
        parser.error("release deve usar o formato AAAA-MM")
    cache = RAIZ / "stats" / args.release / "cache"
    args.temporarios.mkdir(parents=True, exist_ok=True)
    for tabela, nomes in CAMPOS.items():
        arquivo = args.diretorio / f"{tabela}.parquet"
        assinatura = hash_arquivo(arquivo)
        base = json.loads((cache / f"{tabela}.json").read_text())
        if assinatura != base["sha256"]:
            raise ValueError(f"estatísticas desatualizadas para {arquivo}")
        destino = cache / "ids-blocos" / f"{tabela}.json"
        chave = [assinatura, VERSAO]
        resultado = carregar(destino, chave) or {}
        tamanhos, _, linhas = colunas(arquivo)
        for nome in nomes:
            if nome not in resultado:
                with TemporaryDirectory(dir=args.temporarios) as temporario, duckdb.connect(
                    config={"threads": 2, "memory_limit": args.memoria, "preserve_insertion_order": False,
                            "temp_directory": str(Path(temporario) / "spill")}
                ) as conexao:
                    dados = medir_coluna(conexao, arquivo, nome, Path(temporario),
                                         linhas, base["colunas"][nome]["distintos"])
                if dados["ids_zero"] != base["colunas"][nome]["vazios"]:
                    raise ValueError(f"contagem de IDs zero divergente para {tabela}.{nome}")
                dados["parquet_bytes"] = dict(tamanhos)[nome]
                dados["economia_bytes"] = dados["parquet_bytes"] - dados["total_bytes"]
                resultado[nome] = dados
                salvar(destino, chave, resultado)
            if "local" not in resultado[nome]:
                resultado[nome]["local"] = medir_locais(arquivo, nome)
                salvar(destino, chave, resultado)
            print(tabela, nome, resultado[nome], flush=True)
    escrever_relatorio(args.diretorio, cache)


if __name__ == "__main__":
    main()
