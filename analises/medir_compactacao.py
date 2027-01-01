"""Mede dicionários materializados e bitmaps de estabelecimentos."""
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from stats import hash_arquivo
from tabela import RAIZ, colunas, mb

CANDIDATAS = {
    "empresas": ["razao_social"],
    "estabelecimentos": ["telefone_1", "nome_fantasia"],
    "estabelecimentos-anexo": ["correio_eletronico", "logradouro", "cnae_fiscal_secundaria", "bairro"],
    "socios": ["nome_socio", "cnpj_basico"],
    **{tabela: ["descricao", "codigo"] for tabela in
       ("cnaes", "motivos", "municipios", "naturezas", "paises", "qualificacoes")},
}
FLAGS = (
    ("complemento", "telefone_2", "situacao_especial", "pais"),
    ("correio_eletronico", "fax", "cnae_fiscal_secundaria", "bairro"),
)
VERSAO = 1


def medir_dicionario(conexao, arquivo, nome, saida):
    coluna = '"' + nome.replace('"', '""') + '"'
    conexao.execute(f"""
        COPY (
            SELECT {coluna} AS valor
            FROM read_parquet(?)
            WHERE {coluna} IS NOT NULL AND {coluna} <> ''
            GROUP BY {coluna}
            ORDER BY {coluna}
        ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 131072)
    """, [str(arquivo), str(saida)])
    return saida.stat().st_size, pq.read_metadata(saida).num_rows


def medir_bitmaps(arquivos):
    lotes = [pq.ParquetFile(arquivo).iter_batches(batch_size=131072, columns=nomes)
             for arquivo, nomes in zip(arquivos, FLAGS, strict=True)]
    total = dict(linhas=0, blocos=0, bruto=0, separados=0, planos_juntos=0, linha=0)
    for a, b in zip(*lotes, strict=True):
        if len(a) != len(b):
            raise ValueError("lotes de estabelecimentos desalinhados")
        mascaras = []
        for coluna in (*a.columns, *b.columns):
            mascaras.append(pc.fill_null(pc.not_equal(coluna, ""), False))
        planos = [bytes(m.buffers()[1])[:(len(a) + 7) // 8] for m in mascaras]
        palavra = pc.cast(mascaras[0], pa.uint8())
        for i, mascara in enumerate(mascaras[1:], 1):
            palavra = pc.bit_wise_or(palavra, pc.shift_left(pc.cast(mascara, pa.uint8()), pa.scalar(i, pa.uint8())))
        total["linhas"] += len(a)
        total["blocos"] += 1
        total["bruto"] += sum(map(len, planos))
        total["separados"] += sum(pa.compress(p, codec="zstd").size for p in planos)
        total["planos_juntos"] += pa.compress(b"".join(planos), codec="zstd").size
        total["linha"] += pa.compress(palavra.buffers()[1], codec="zstd").size
    return total


def carregar(caminho, hashes):
    if caminho.exists():
        cache = json.loads(caminho.read_text())
        if cache["versao"] == VERSAO and cache["sha256"] == hashes:
            return cache["resultado"]
    return None


def salvar(caminho, hashes, resultado):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(json.dumps({
        "versao": VERSAO, "sha256": hashes, "resultado": resultado,
    }, indent=2, ensure_ascii=False) + "\n")
    temporario.replace(caminho)


def escrever_relatorio(origem, pasta, bitmap):
    def numero(n):
        return f"{n:,}".replace(",", ".")

    texto = [
        "# Medição de compactação", "",
        "Os dicionários foram materializados com os valores preenchidos distintos, em ordem, "
        "como um Parquet de uma coluna com Zstd. O tamanho medido inclui o cabeçalho e o rodapé "
        "do dicionário. A posição do valor dá o ID. Os fluxos de IDs abaixo têm tamanho "
        "calculado a partir da largura fixa, sem compressão adicional.", "",
        "O modo denso reserva um código para ausência quando necessário. O modo esparso grava "
        "um bitmap bruto e empacota IDs apenas dos preenchidos. Para colunas sem vazios, "
        "os dois modos têm o mesmo custo. A tabela exclui índices extras e considera o vazio "
        "literal e o nulo equivalentes para os Parquets desta competência.", "",
        "| Tabela | Coluna | Parquet MB | Dicionário MB | IDs densos MB | Saldo denso MB | Saldo esparso MB |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    arquivo_cache = pasta / "cache"
    total_denso = total_ganho = total_uniao = 0
    economizam = 0
    for tabela in sorted(CANDIDATAS):
        dicionarios = json.loads((arquivo_cache / "compactacao" / f"{tabela}.json").read_text())["resultado"]
        base = json.loads((arquivo_cache / f"{tabela}.json").read_text())["colunas"]
        linhas = pq.read_metadata(origem / f"{tabela}.parquet").num_rows
        for nome, d in dicionarios.items():
            e = base[nome]
            bits = max(0, d["distintos"] - 1).bit_length()
            vazios = e["vazios"]
            ids_esparsos = ((linhas - vazios) * bits + 7) // 8
            if vazios:
                ids_esparsos += (linhas + 7) // 8
            esparso = d["original_bytes"] - d["dicionario_bytes"] - ids_esparsos
            saldo = max(d["saldo_bytes"], esparso)
            total_denso += d["saldo_bytes"] > 0
            economizam += saldo > 0
            total_ganho += max(0, saldo)
            if tabela.startswith("estabelecimentos"):
                total_uniao += max(0, saldo)
            texto.append(
                f"| {tabela} | {nome} | {mb(d['original_bytes'], 3)} | "
                f"{mb(d['dicionario_bytes'], 3)} | {mb(d['ids_bytes'], 3)} | "
                f"{mb(d['saldo_bytes'], 3)} | {mb(esparso, 3)} |"
            )
    tabelas = ("estabelecimentos", "estabelecimentos-anexo")
    arquivos = [origem / f"{t}.parquet" for t in tabelas]
    original = sum(arquivo.stat().st_size for arquivo in arquivos)
    teto = (1 << 31) - 1
    tamanhos = dict(colunas(arquivos[0])[0])
    dv = tamanhos["cnpj_dv"]
    cep = tamanhos["cep"]
    enums = ("uf", "situacao_cadastral", "motivo_situacao_cadastral", "identificador_matriz_filial")
    custo_enums = sum(tamanhos[nome] for nome in enums)
    bruto_enums = (bitmap["linhas"] * 15 + 7) // 8
    base = json.loads((arquivo_cache / "estabelecimentos.json").read_text())["colunas"]
    cardinalidade = base["cep"]["distintos"]
    # Até quatro bytes UTF-8 por caractere e quatro por comprimento de entrada.
    limite_cep = (bitmap["linhas"] * cardinalidade.bit_length() + 7) // 8 + cardinalidade * (4 * base["cep"]["maximo"] + 4)
    saldo_cep = max(0, cep - limite_cep)
    restante = original - dv - total_uniao - saldo_cep
    texto += [
        "",
        f"Saldo positivo em {total_denso} colunas no modo denso e em {economizam} colunas "
        f"escolhendo o melhor dos dois modos. A soma dos saldos positivos é {mb(total_ganho, 3)} MB.",
        "", "## Unificar estabelecimentos", "",
        f"- Os dois arquivos somam {numero(original)} bytes ({mb(original, 3)} MB). Para caber "
        f"abaixo de 2 GiB, é preciso retirar {mb(original-teto, 3)} MB.",
        f"- O DV derivável retira {mb(dv, 3)} MB. As substituições de dicionário favoráveis "
        f"deste teste retiram {mb(total_uniao, 3)} MB. O modelo conservador de CEP acrescenta "
        f"{mb(saldo_cep, 3)} MB de economia.",
        f"- O cenário fica em {mb(restante, 3)} MB e ainda excede o teto em "
        f"{mb(restante-teto, 3)} MB, antes dos metadados novos. Mantém os demais chunks no orçamento "
        f"pelo custo comprimido atual.",
        "- Um contêiner próprio com offsets para as duas partes sincronizadas já produz um único "
        "arquivo de aproximadamente 3,47 GB. Para demonstrar menos de 2 GiB, é preciso medir "
        "os fluxos completos, em especial os textos de endereço e contato, IDs comprimidos por "
        "bloco, dicionários locais, prefixos e dependências entre colunas. O orçamento acima "
        "não estabelece um limite inferior para outros codecs.",
        "", "## Bitmap", "",
        f"Teste integral sobre {numero(bitmap['linhas'])} linhas e {numero(bitmap['blocos'])} blocos. "
        "As oito flags de presença são " + ", ".join((*FLAGS[0], *FLAGS[1])) + ".", "",
        "| Representação das mesmas flags | MB |", "|---|---:|",
        f"| Bitplanes sem compressão | {mb(bitmap['bruto'], 3)} |",
        f"| Oito bitplanes comprimidos separadamente com Zstd | {mb(bitmap['separados'], 3)} |",
        f"| Oito bitplanes concatenados, um frame Zstd por bloco | {mb(bitmap['planos_juntos'], 3)} |",
        f"| Máscara de oito bits por linha, um frame Zstd por bloco | {mb(bitmap['linha'], 3)} |",
        "",
        "Agrupar flags usa os mesmos bits antes da compressão. A disposição muda o que o "
        "compressor consegue aproveitar e o custo para ler uma flag isolada. Esses valores "
        "medem presença, não substituem os fluxos com os valores preenchidos. Um bitmap já "
        "contabilizado no modo esparso não deve ser descontado novamente da projeção da união.",
        f"UF, situação cadastral, motivo e matriz/filial juntos precisam de 5 + 3 + 6 + 1 "
        f"= 15 bits por linha. São {mb(bruto_enums, 3)} MB empacotados sem compressão, ante "
        f"{mb(custo_enums, 3)} MB nos chunks atuais. Para valer a pena, comprima a palavra ou "
        f"os planos em mais de {100*(1-custo_enums/bruto_enums):.1f}% e inclua o custo do índice. "
        "Para flags raras, compare listas de posições e RLE.",
        "",
    ]
    (pasta / "medicao-compactacao.md").write_text("\n".join(texto), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release")
    parser.add_argument("diretorio", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.release):
        parser.error("release deve usar o formato AAAA-MM")
    pasta = RAIZ / "stats" / args.release / "cache"
    destino = pasta / "compactacao"
    hashes = {}
    temporarios = Path.home() / ".cache"
    temporarios.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=temporarios) as temporario, duckdb.connect(
        config={"threads": 2, "memory_limit": "1GB", "preserve_insertion_order": False,
                "temp_directory": str(Path(temporario) / "spill")}
    ) as conexao:
        for tabela, nomes in CANDIDATAS.items():
            arquivo = args.diretorio / f"{tabela}.parquet"
            assinatura = hash_arquivo(arquivo)
            hashes[tabela] = assinatura
            base = json.loads((pasta / f"{tabela}.json").read_text())
            if assinatura != base["sha256"]:
                raise ValueError(f"cache desatualizado para {arquivo}")
            cache = destino / f"{tabela}.json"
            resultado = carregar(cache, [assinatura]) or {}
            tamanhos, _, linhas = colunas(arquivo)
            for nome in nomes:
                if nome in resultado:
                    continue
                d = base["colunas"][nome]
                prov = Path(temporario) / "dicionario.parquet"
                tamanho, distintos = medir_dicionario(conexao, arquivo, nome, prov)
                prov.unlink()
                if distintos != d["distintos"]:
                    raise ValueError(f"cardinalidade divergente em {tabela}.{nome}")
                bits = max(0, distintos + bool(d["vazios"]) - 1).bit_length()
                ids = (linhas * bits + 7) // 8
                original = dict(tamanhos)[nome]
                resultado[nome] = {
                    "bits": bits, "distintos": distintos, "dicionario_bytes": tamanho,
                    "ids_bytes": ids, "original_bytes": original, "saldo_bytes": original - tamanho - ids,
                }
                salvar(cache, [assinatura], resultado)
                print(tabela, nome, resultado[nome], flush=True)
    tabelas = ("estabelecimentos", "estabelecimentos-anexo")
    cache = destino / "bitmaps.json"
    assinaturas = [hashes[t] for t in tabelas]
    resultado = carregar(cache, assinaturas)
    if resultado is None:
        resultado = medir_bitmaps([args.diretorio / f"{t}.parquet" for t in tabelas])
        salvar(cache, assinaturas, resultado)
    print("bitmaps", resultado, flush=True)
    escrever_relatorio(args.diretorio, pasta.parent, resultado)


if __name__ == "__main__":
    main()
