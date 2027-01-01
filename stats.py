"""Gera um relatório Markdown por arquivo Parquet."""
import argparse
import json
import re
from hashlib import file_digest
from tempfile import NamedTemporaryFile
from pathlib import Path

import duckdb

from tabela import RAIZ, colunas, mb

# Incremente ao alterar o significado dos resultados das consultas.
VERSAO_CACHE = 1
CAMPOS_CACHE = ("distintos", "vazios", "minimo", "maximo", "media")


def contar_valores(conexao, arquivo, nome):
    coluna = '"' + nome.replace('"', '""') + '"'
    vazio = f"{coluna} IS NULL OR cast({coluna} AS VARCHAR) = ''"
    vazios, minimo, maximo, media = conexao.execute(
        f"""
        SELECT count(*) - count(comprimento),
               min(comprimento), max(comprimento), avg(comprimento)
        FROM (
            SELECT length(nullif(cast({coluna} AS VARCHAR), '')) AS comprimento
            FROM read_parquet(?)
        )
        """,
        [str(arquivo)],
    ).fetchone()
    distintos = conexao.execute(
        f"""
        SELECT count(*)
        FROM (SELECT {coluna} FROM read_parquet(?) WHERE NOT ({vazio}) GROUP BY {coluna})
        """,
        [str(arquivo)],
    ).fetchone()[0]
    return distintos, vazios, minimo, maximo, media


def hash_arquivo(arquivo):
    with arquivo.open("rb") as origem:
        return file_digest(origem, "sha256").hexdigest()


def salvar_cache(cache, assinatura, resultado):
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=cache.parent, delete=False
    ) as temporario:
        caminho = Path(temporario.name)
        try:
            json.dump({
                "versao": VERSAO_CACHE,
                "sha256": assinatura,
                "colunas": {
                    nome: dict(zip(CAMPOS_CACHE, valores, strict=True))
                    for nome, valores in resultado.items()
                },
            }, temporario, ensure_ascii=False, indent=2, sort_keys=True)
            temporario.write("\n")
            temporario.close()
            caminho.replace(cache)
        finally:
            caminho.unlink(missing_ok=True)


def consultar_colunas(conexao, cache, arquivo, tamanhos):
    antes = arquivo.stat()
    assinatura = hash_arquivo(arquivo)
    if cache.is_file():
        entrada = json.loads(cache.read_text(encoding="utf-8"))
        if entrada.get("versao") == VERSAO_CACHE and entrada.get("sha256") == assinatura:
            return {
                nome: tuple(valores[campo] for campo in CAMPOS_CACHE)
                for nome, valores in entrada["colunas"].items()
            }

    resultado = {
        nome: contar_valores(conexao, arquivo, nome) for nome, _ in tamanhos
    }
    depois = arquivo.stat()
    if antes.st_ctime_ns == depois.st_ctime_ns and antes.st_ino == depois.st_ino:
        salvar_cache(cache, assinatura, resultado)
    return resultado


def gerar_relatorio(conexao, arquivo, saida):
    tamanhos, total, registros = colunas(arquivo)
    cache = saida / "cache" / f"{arquivo.stem}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    resultados = consultar_colunas(conexao, cache, arquivo, tamanhos)
    quantidade = f"{registros:,}".replace(",", ".")
    corpo = [
        f"# {arquivo.stem}",
        "",
        f"- Registros: {quantidade}",
        f"- Tamanho do arquivo: {mb(total, 3)} MB",
        "",
        "Os tamanhos das colunas são comprimidos. O percentual é relativo ao arquivo inteiro, incluindo os metadados.",
        "",
        "O percentual de vazios usa o total de registros e inclui textos vazios e nulos. A contagem e o percentual de distintos consideram apenas os valores preenchidos.",
        "",
        "A coluna mmm mostra o comprimento mínimo, médio e máximo em caracteres, considerando apenas os valores preenchidos.",
        "",
        "Os bits mínimos representam os valores preenchidos de comprimento fixo por códigos de dicionário. O número entre parênteses é a capacidade desses bits. Os vazios são tratados à parte.",
        "",
        "| Coluna | Bits | Valores distintos | % de distintos | nil | % de nil | mmm | MB | % do arquivo |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for nome, tamanho in tamanhos:
        distintos, vazios, minimo, maximo, media = resultados[nome]
        preenchidos = registros - vazios
        quantidade_distintos = f"{distintos:,}".replace(",", ".")
        proporcao = 100 * distintos / preenchidos if preenchidos else 0
        percentual_distintos = f"{proporcao:.1f}".replace(".", ",")
        quantidade_vazios = f"{vazios:,}".replace(",", ".")
        proporcao_vazios = 100 * vazios / registros if registros else 0
        percentual_vazios = f"{proporcao_vazios:.1f}".replace(".", ",")
        bits = "—"
        comprimento = "—"
        if distintos and minimo == maximo:
            largura = (distintos - 1).bit_length()
            bits = f"{largura} ({1 << largura})"
        if media is not None:
            comprimento = f"{minimo} {media:.0f} {maximo}"
        nome = nome.replace("|", r"\|")
        percentual = f"{100 * tamanho / total:.1f}".replace(".", ",")
        corpo.append(
            f"| {nome} | {bits} | {quantidade_distintos} | {percentual_distintos} | {quantidade_vazios} | {percentual_vazios} "
            f"| {comprimento} | {mb(tamanho, 3)} | {percentual} |"
        )
    relatorio = saida / f"{arquivo.stem}.md"
    relatorio.write_text("\n".join(corpo) + "\n", encoding="utf-8")
    print(relatorio)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "diretorio", type=Path, nargs="?", default=Path.cwd(),
        help="diretório com os Parquets consolidados (padrão: diretório atual)",
    )
    parser.add_argument("--release", required=True, help="competência do release no formato AAAA-MM")
    parser.add_argument("--saida", type=Path, default=RAIZ / "stats")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.release):
        parser.error("--release deve usar o formato AAAA-MM")

    arquivos = sorted(path for path in args.diretorio.glob("*.parquet") if path.is_file())
    if not arquivos:
        parser.error(f"nenhum arquivo .parquet encontrado em {args.diretorio}")

    saida = args.saida / args.release
    with duckdb.connect(config={"threads": 2, "memory_limit": "1GB"}) as conexao:
        for arquivo in arquivos:
            gerar_relatorio(conexao, arquivo, saida)


if __name__ == "__main__":
    main()
