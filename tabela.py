"""Gera a tabela de tamanho dos dois Parquets de estabelecimentos."""
import sys
from pathlib import Path

import pyarrow.parquet as pq

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "estabelecimentos.md"
MB = 1_000_000


def colunas(path):
    meta = pq.read_metadata(path)
    tamanho = {}
    for grupo in range(meta.num_row_groups):
        rg = meta.row_group(grupo)
        for i in range(rg.num_columns):
            col = rg.column(i)
            tamanho[col.path_in_schema] = tamanho.get(col.path_in_schema, 0) + col.total_compressed_size
    ordem = sorted(tamanho, key=tamanho.get, reverse=True)
    return [(nome, tamanho[nome]) for nome in ordem], path.stat().st_size, meta.num_rows


def linha(esq, dir_):
    a, am = esq if esq else ("", None)
    b, bm = dir_ if dir_ else ("", None)
    return f"| {a} | {am if am is not None else ''} | {b} | {bm if bm is not None else ''} |"


def mb(n, casas=1):
    return f"{n / MB:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main():
    if len(sys.argv) != 3:
        sys.exit("uso: tabela.py cadastro.parquet anexo.parquet")
    cadastro, anexo = Path(sys.argv[1]), Path(sys.argv[2])
    cols_a, total_a, linhas_a = colunas(cadastro)
    cols_b, total_b, linhas_b = colunas(anexo)
    if linhas_a != linhas_b:
        sys.exit(f"quantidades diferentes: {linhas_a} e {linhas_b}")
    corpo = [
        f"# {cadastro.name} e {anexo.name}",
        "",
        f"{linhas_a:,} linhas na mesma ordem. A linha *i* de um é a linha *i* do outro.".replace(",", "."),
        "Os totais são o tamanho do arquivo. As demais linhas são o tamanho comprimido da coluna.",
        "",
        f"| {cadastro.name} | MB | {anexo.name} | MB |",
        "|---|---:|---|---:|",
    ]
    for i in range(max(len(cols_a), len(cols_b))):
        esq = (cols_a[i][0], mb(cols_a[i][1])) if i < len(cols_a) else None
        direita = (cols_b[i][0], mb(cols_b[i][1])) if i < len(cols_b) else None
        corpo.append(linha(esq, direita))
    corpo.append(f"| **Total** | **{mb(total_a)}** | **Total** | **{mb(total_b)}** |")
    diferenca = abs(total_a - total_b)
    if total_b >= total_a:
        origem, destino = "anexo", "estabelecimento"
    else:
        origem, destino = "estabelecimento", "anexo"
    corpo.append("")
    corpo.append(
        f"A diferença é {mb(diferenca)} MB. Para igualar, transfira {mb(diferenca / 2, 2)} MB do {origem} para o {destino}."
    )
    corpo.append("")
    SAIDA.write_text("\n".join(corpo), encoding="utf-8")
    print(SAIDA)


if __name__ == "__main__":
    main()
