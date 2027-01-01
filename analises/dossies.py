"""Gera perfis em cache e dossiês de codificação para os Parquets de uma release."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import struct

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from stats import hash_arquivo
from tabela import RAIZ, colunas, mb

VERSAO = 1
MARCADORES = ("N/A", "NA", "N", "NULL", "NONE", "-", "SEM INFORMACAO", "NÃO INFORMADO", "0")
REFERENCIAS = {
    "data_situacao_cadastral": "data_inicio_atividade",
    "data_situacao_especial": "data_inicio_atividade",
    "data_exclusao_simples": "data_opcao_simples",
    "data_exclusao_mei": "data_opcao_mei",
    "data_opcao_mei": "data_opcao_simples",
}
LAYOUT = "https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf"
MANUAL_DV = "https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj/manual-dv-cnpj.pdf"


def bits(n):
    return max(0, n - 1).bit_length()


def data(valor):
    if not valor or not re.fullmatch(r"[0-9]{8}", valor):
        return None
    try:
        return date(int(valor[:4]), int(valor[4:6]), int(valor[6:]))
    except ValueError:
        return None


def amostra(arquivo):
    parquet = pq.ParquetFile(arquivo)
    grupos = parquet.num_row_groups
    if parquet.metadata.num_rows <= 100_000:
        return parquet.read(), list(range(grupos))
    escolhidos = sorted({i * (grupos - 1) // 7 for i in range(8)})
    partes = []
    for grupo in escolhidos:
        tabela = parquet.read_row_group(grupo)
        partes.append(tabela.take(pa.array(range(0, len(tabela), max(1, len(tabela) // 8192)), type=pa.int64())))
    return pa.concat_tables(partes), escolhidos


def perfil_coluna(valores, nome):
    presentes = [valor for valor in valores if valor not in (None, "")]
    contagem = Counter(presentes)
    conjunto = set(contagem)
    payload = [v.encode() for v in presentes]
    perfil = {
        "preenchidos": len(presentes),
        "nulos": valores.count(None),
        "vazios": valores.count(""),
        "espacos": sum(not v.strip() for v in presentes),
        "bordas": sum(v != v.strip() for v in presentes),
        "nao_ascii": sum(not v.isascii() for v in presentes),
        "digitos": sum(bool(re.fullmatch(r"[0-9]+", v)) for v in presentes),
        "zeros_esquerda": sum(len(v) > 1 and v.startswith("0") for v in presentes),
        "alfanumericos_ascii": sum(bool(re.fullmatch(r"[A-Z0-9]+", v)) for v in presentes),
        "distintos": len(conjunto),
        "trim_distintos": len({v.strip() for v in conjunto}),
        "trim_case_distintos": len({v.strip().upper() for v in conjunto}),
        "mais_frequente": max(contagem.values(), default=0),
        "sequencias": sum(i == 0 or v != valores[i - 1] for i, v in enumerate(valores)),
        "bytes_utf8": sum(map(len, payload)),
        "larguras": dict(Counter(map(len, presentes)).most_common(12)),
    }
    normalizados = Counter(v.strip().upper() for v in presentes)
    perfil["marcadores"] = {m: normalizados[m] for m in MARCADORES if normalizados[m]}
    if nome.startswith("data_"):
        validas = [d for v in presentes if (d := data(v)) is not None]
        perfil["datas_invalidas"] = len(presentes) - len(validas)
        if validas:
            perfil["datas"] = [min(validas).isoformat(), max(validas).isoformat()]
    if nome == "cnae_fiscal_secundaria":
        listas = [v.split(",") for v in presentes]
        perfil["listas"] = {
            "itens": sum(map(len, listas)),
            "maximo": max(map(len, listas), default=0),
            "repetidos": sum(len(set(l)) != len(l) for l in listas),
            "itens_fora_formato": sum(not re.fullmatch(r"[0-9]{7}", item) for l in listas for item in l),
        }
    ordenados = sorted(conjunto)
    ids = {v: i + 1 for i, v in enumerate(ordenados)}
    fluxo = b"".join(struct.pack("<I", ids.get(v, 0)) for v in valores)
    dicionario = b"".join(struct.pack("<I", len(v.encode())) + v.encode() for v in ordenados)
    texto = b"".join(struct.pack("<I", len(v)) + v for v in payload)
    perfil["zstd_texto"] = pa.compress(texto, codec="zstd").size
    perfil["zstd_dict"] = pa.compress(dicionario + fluxo, codec="zstd").size
    return perfil


def validar_dv(conexao, arquivo):
    base = "cnpj_basico || cnpj_ordem"

    def digito(expr, pesos):
        soma = " + ".join(
            f"(ascii(substr({expr}, {i}, 1)) - 48) * {peso}"
            for i, peso in enumerate(pesos, 1)
        )
        return f"((11 - (({soma}) % 11)) % 11 % 10)"

    d1 = digito("base", (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    d2 = digito("base || CAST(d1 AS VARCHAR)", (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    resultado = conexao.execute(f"""
        WITH entrada AS (
            SELECT CASE WHEN regexp_full_match(cnpj_basico, '[A-Z0-9]{{8}}')
                          AND regexp_full_match(cnpj_ordem, '[A-Z0-9]{{4}}')
                        THEN {base} END AS base, cnpj_dv
            FROM read_parquet(?)
        ), primeiro AS (
            SELECT *, CASE WHEN base IS NOT NULL THEN {d1} END AS d1 FROM entrada
        ), segundo AS (
            SELECT *, CASE WHEN base IS NOT NULL THEN {d2} END AS d2 FROM primeiro
        )
        SELECT count(*), count(*) FILTER (WHERE base IS NULL),
               count(*) FILTER (WHERE base IS NOT NULL AND
                   cnpj_dv IS DISTINCT FROM CAST(d1 AS VARCHAR) || CAST(d2 AS VARCHAR))
        FROM segundo
    """, [str(arquivo)]).fetchone()
    return dict(zip(("linhas", "base_invalida", "divergencias"), resultado))


def criar_perfil(arquivo, assinatura):
    tabela, grupos = amostra(arquivo)
    dados = {nome: tabela[nome].to_pylist() for nome in tabela.column_names}
    perfis = {nome: perfil_coluna(valores, nome) for nome, valores in dados.items()}
    for nome, referencia in REFERENCIAS.items():
        if nome not in dados or referencia not in dados:
            continue
        deltas = []
        fallback = 0
        for destino, origem in zip(dados[nome], dados[referencia]):
            fim, inicio = data(destino), data(origem)
            if fim and inicio:
                deltas.append((fim - inicio).days)
            elif fim:
                fallback += 1
        perfis[nome]["offset"] = {
            "referencia": referencia, "pares": len(deltas), "fallback": fallback,
            "minimo": min(deltas, default=None), "maximo": max(deltas, default=None),
            "negativos": sum(d < 0 for d in deltas),
            "zero": deltas.count(0),
            "ate_255": sum(0 <= d <= 255 for d in deltas),
        }
    if {"cnpj_basico", "cnpj_ordem", "cnpj_dv"} <= dados.keys():
        with duckdb.connect(config={"threads": 2, "memory_limit": "1GB"}) as conexao:
            perfis["cnpj_dv"]["validacao"] = validar_dv(conexao, arquivo)
    return {"versao": VERSAO, "sha256": assinatura, "linhas": len(tabela), "grupos": grupos, "colunas": perfis}

DOMINIOS = {
    "natureza_juridica": "naturezas", "qualificacao_responsavel": "qualificacoes",
    "qualificacao_socio": "qualificacoes", "qualificacao_representante_legal": "qualificacoes",
    "motivo_situacao_cadastral": "motivos", "municipio": "municipios", "pais": "paises",
    "cnae_fiscal_principal": "cnaes",
}
ESTRATEGIAS = {
    "uf": "Enum de UFs e códigos especiais. Dicionário de códigos exatos e escape para novos valores.",
    "porte_empresa": "Enum de porte cadastral. O código 00 tem significado próprio no layout da Receita.",
    "identificador_matriz_filial": "Enum matriz/filial. Derivar da ordem só após verificação integral com escape para divergências.",
    "situacao_cadastral": "Enum de estado cadastral. Compare código denso com valor dominante implícito.",
    "situacao_especial": "Evento especial. Teste enum e presença conjunta com a data especial.",
    "faixa_etaria": "Enum de faixa etária. Preserve códigos de ausência e faixas com significado distinto.",
    "identificador_socio": "Tipo de sócio. Pode selecionar o layout dos documentos e dos nomes.",
    "opcao_simples": "Indicador do Simples. N pode significar não e deve ser distinguido de ausência.",
    "opcao_mei": "Indicador do MEI. N pode significar não e deve ser distinguido de ausência.",
    "ente_federativo_responsavel": "Ente federativo. Teste dicionário e presença condicionada à natureza jurídica.",
    "tipo_logradouro": "Tipo do logradouro. Use dicionário de termos preservando grafias e abreviações.",
    "razao_social": "Nome empresarial. Compare UTF-8 em blocos, front coding e tokens recorrentes de sufixos societários.",
    "nome_fantasia": "Nome comercial. Teste referência à razão social em igualdade exata por raiz, com escape literal.",
    "nome_socio": "Nome do sócio. Teste dicionário de nomes e tokens sem tratar nomes iguais como identidade.",
    "nome_representante": "Nome do representante. Teste referência ao nome do sócio apenas em igualdade exata.",
    "logradouro": "Nome de via. Compare dicionários global, por município e por CEP, preservando a grafia.",
    "bairro": "Nome de bairro. Compare dicionário por município e previsão por CEP com escape para divergências.",
    "complemento": "Complemento de endereço. Teste tokens e modelos de sala, andar e bloco com escape literal.",
    "numero": "Número textual de endereço. Separe inteiros canônicos de S/N, intervalos, sufixos e zeros à esquerda.",
    "nome_cidade_exterior": "Cidade no exterior. Teste dicionário condicionado por país e fluxo esparso.",
    "correio_eletronico": "Correio eletrônico. Separe local e domínio reversivelmente, com dicionário de domínios e escape para texto irregular.",
    "cnpj_basico": "Raiz do CNPJ. Oito dígitos cabem em 27 bits com restauração dos zeros; oito símbolos em base 36, em 42 bits. Teste deltas e agrupe filiais por raiz para armazenar a raiz uma vez.",
    "cnpj_ordem": "Ordem do estabelecimento. Quatro dígitos cabem em 14 bits; quatro símbolos em base 36, em 21 bits. Teste delta com reset por raiz e ordem dominante implícita com escape.",
    "cnpj_cpf_socio": "Documento do sócio. Use variantes para documento completo, máscara e demais literais. Guarde os dígitos visíveis e o molde quando confirmado.",
    "representante_legal": "Documento do representante. Guarde o molde e os caracteres visíveis, com escape. Não tente inferir os dígitos ocultos.",
    "cep": "CEP textual. Oito dígitos cabem em 27 bits. Compare prefixos por região, dicionário e exceções de largura. Verifique se CEP→município é funcional.",
    "capital_social": "Montante decimal textual. Teste centavos em inteiro exato, zero implícito e faixa por bloco. Use escape para variações de escala, separador, sinal ou forma literal.",
    "cnae_fiscal_secundaria": "Lista de CNAEs. Compare listas de IDs do catálogo com contagem varint e dicionário de listas recorrentes. Preserve ordem, duplicatas e separadores.",
}


def dominio(tabela, nome):
    if nome in DOMINIOS:
        return f"Chave candidata para {DOMINIOS[nome]}.codigo. Valide cobertura por anti-join e preserve códigos órfãos com escape. IDs estáveis permitem compartilhar o catálogo."
    if nome in ESTRATEGIAS:
        return ESTRATEGIAS[nome]
    if nome.startswith("data_"):
        return "Data textual AAAAMMDD. Compare dias desde uma época, bit packing por bloco e delta a partir de outra data. Guarde formas inválidas em um fluxo de exceções."
    if nome == "cnpj_dv":
        return f"Dígito verificador derivado da raiz e da ordem por módulo 11. [Manual da Receita Federal]({MANUAL_DV})"
    if nome.startswith(("telefone_", "ddd_")) or nome == "fax":
        return "Componente telefônico textual. Compare inteiros com largura conhecida, dicionários por região e escape para exceções. Preserve zeros e variantes."
    if nome == "codigo":
        return f"Chave do catálogo {tabela}. Compare largura decimal, faixa observada, posição densa e delta dos códigos ordenados. Preserve o código original e versione os IDs."
    if nome == "descricao":
        return f"Rótulo UTF-8 do catálogo {tabela}. Compartilhe descrições idênticas por referência sem fundir códigos. Compare front coding com Zstd."
    raise ValueError(f"coluna sem análise de domínio: {tabela}.{nome}")


def analisar_data(p):
    texto = ["", "### Datas e offsets", "",
             f"Valores preenchidos fora do formato AAAAMMDD válido na amostra: {p['datas_invalidas']}."]
    if "datas" in p:
        a, b = p["datas"]
        dias = (date.fromisoformat(b) - date.fromisoformat(a)).days + 1
        texto.append(f"Entre {a} e {b}, dias desde o mínimo exigem {bits(dias)} bits na faixa amostral, mais época no cabeçalho e escape.")
    o = p.get("offset")
    if o and o["pares"]:
        a, b = o["minimo"], o["maximo"]
        texto.append(f"Referência {o['referencia']}: {o['pares']} pares, deltas de {a} a {b} dias, {bits(b-a+1)} bits para a faixa deslocada, {o['negativos']} negativos, {o['zero']} iguais a zero e {o['ate_255']} entre 0 e 255 dias.")
    if o:
        texto.append(f"Fallback absoluto para {o['fallback']} datas válidas sem referência válida na amostra.")
    texto.append("Compare faixa fixa, ZigZag com varint e byte com escape. Inclua o seletor de modo e as datas absolutas no custo total. Uma referência entre tabelas pode usar a data da matriz por raiz, após medir cobertura e ambiguidade.")
    return texto


def escrever_dossie(pasta, tabela, nome, tamanho, linhas, e, p, amostra_linhas):
    distintos, vazios = e["distintos"], e["vazios"]
    largura, com_nil = bits(distintos), bits(distintos + bool(vazios))
    marcadores = ", ".join(f"{k} × {v}" for k, v in p["marcadores"].items()) or "nenhum observado"
    comprimentos = ", ".join(f"{k} → {v}" for k, v in p["larguras"].items()) or "nenhum"
    texto = [
        f"# {tabela}.{nome}", "", "## Tipo e evidências", "", dominio(tabela, nome), "",
        "- Parquet BYTE_ARRAY com tipo lógico UTF-8.",
        f"- Contagem integral: {linhas:,} registros, {linhas-vazios:,} preenchidos, {vazios:,} vazios ou nulos, {distintos:,} distintos preenchidos.",
        f"- Comprimento em caracteres, mínimo / média / máximo: {e['minimo']} / {e['media'] if e['media'] is None else format(e['media'], '.2f')} / {e['maximo']}.",
        f"- Custo comprimido de referência: **{mb(tamanho, 3)} MB** nos chunks Parquet.",
        "", "## Exceções e normalização", "",
        f"Perfil baseado em {amostra_linhas:,} linhas determinísticas da tabela. Esses números descrevem as linhas inspecionadas e podem deixar escapar exceções raras.", "",
        f"- Vazios literais: {p['vazios']}; nulos: {p['nulos']}; somente espaços: {p['espacos']}; espaços nas bordas: {p['bordas']}; não ASCII: {p['nao_ascii']}.",
        f"- Apenas dígitos ASCII: {p['digitos']}; alfanuméricos ASCII maiúsculos: {p['alfanumericos_ascii']}; zero inicial em texto com mais de um caractere: {p['zeros_esquerda']}.",
        f"- Comprimentos mais frequentes, em caracteres e ocorrências: {comprimentos}.",
        f"- Distintos amostrais após normalização diagnóstica: {p['distintos']} originais, {p['trim_distintos']} após trim, {p['trim_case_distintos']} após trim e maiúsculas.",
        f"- Marcadores candidatos após trim e maiúsculas: {marcadores}. N pode significar não e 0 pode ser um valor legítimo. Confirme equivalência no domínio. Para recuperar os bytes originais, guarde a variante em um subcódigo ou fluxo lateral.",
        "", "## Alternativas de armazenamento", "",
        f"- Dicionário global: **{largura} bits** por preenchido. Com ausência no mesmo alfabeto, **{com_nil} bits** por posição e **{mb((linhas * com_nil + 7)//8, 3)} MB** no fluxo bruto de IDs, antes de dicionário e metadados.",
        f"- Presença separada: bitmap bruto de {mb((linhas+7)//8, 3)} MB e fluxo de IDs preenchidos de {mb(((linhas-vazios)*largura+7)//8, 3)} MB. Compare com posições esparsas, bitmap comprimido e RLE.",
        f"- Na amostra, o valor preenchido mais frequente apareceu {p['mais_frequente']} vezes, e houve {p['sequencias']} sequências na ordem amostrada. Meça RLE em grupos consecutivos integrais antes de extrapolar.",
        f"- Microteste Zstd: UTF-8 preenchido com comprimento prefixado = {p['zstd_texto']} bytes; dicionário de strings mais IDs de 32 bits incluindo ausência = {p['zstd_dict']} bytes. As representações tratam a presença de forma diferente, portanto compare também o custo de reconstruí-la.",
        "- Compare dicionário global e por bloco, códigos variáveis para domínio enviesado e escapes para exceções. Inclua dicionários, offsets, checkpoints e índices no tamanho final.",
        "- Valide o round-trip byte a byte, a leitura aleatória e casos de diferença entre releases.",
    ]
    if "datas_invalidas" in p:
        texto += analisar_data(p)
    if "listas" in p:
        l = p["listas"]
        texto += ["", f"Na amostra: {l['itens']} itens, até {l['maximo']} por linha, {l['repetidos']} listas com repetição e {l['itens_fora_formato']} itens fora do padrão de sete dígitos."]
    if nome == "cnpj_dv":
        v = p["validacao"]
        texto += ["", "### Eliminação do DV", "",
                  f"Validação integral: **{v['linhas']:,} linhas**, **{v['base_invalida']}** bases fora do formato e **{v['divergencias']}** DVs divergentes nas bases calculáveis.",
                  f"Remover o fluxo atual de DV elimina **{mb(tamanho, 3)} MB** dos chunks comprimidos. O ganho líquido no binário próprio depende do custo de posições e valores excepcionais.",
                  "Use 0 bits por linha em que o DV possa ser reconstruído. Para divergência ou base inválida, grave posição e DV original. Valide a regra em cada competência."]
    texto += ["", f"[Layout da Receita Federal]({LAYOUT})", ""]
    (pasta / f"{nome}.md").write_text("\n".join(texto), encoding="utf-8")


def gerar(arquivo, pasta):
    tabela = arquivo.stem
    base = json.loads((pasta / "cache" / f"{tabela}.json").read_text(encoding="utf-8"))
    assinatura = hash_arquivo(arquivo)
    if assinatura != base["sha256"]:
        raise ValueError(f"cache de estatísticas desatualizado para {arquivo}")
    cache = pasta / "cache" / "perfis" / f"{tabela}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    perfil = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    if perfil.get("sha256") != assinatura or perfil.get("versao") != VERSAO:
        perfil = criar_perfil(arquivo, assinatura)
        temporario = cache.with_suffix(".tmp")
        temporario.write_text(json.dumps(perfil, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        temporario.replace(cache)
    destino = pasta / tabela
    destino.mkdir(parents=True, exist_ok=True)
    tamanhos, _, linhas = colunas(arquivo)
    for nome, tamanho in tamanhos:
        escrever_dossie(destino, tabela, nome, tamanho, linhas, base["colunas"][nome],
                        perfil["colunas"][nome], perfil["linhas"])
    print(f"{tabela}: {len(tamanhos)} dossiês, {perfil['linhas']} linhas no perfil", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release")
    parser.add_argument("diretorio", type=Path)
    parser.add_argument("--tabela", action="append", help="limita a execução a uma ou mais tabelas")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.release):
        parser.error("release deve usar o formato AAAA-MM")
    pasta = RAIZ / "stats" / args.release
    arquivos = sorted(args.diretorio.glob("*.parquet"))
    if args.tabela:
        arquivos = [a for a in arquivos if a.stem in args.tabela]
        if {a.stem for a in arquivos} != set(args.tabela):
            parser.error("uma ou mais tabelas solicitadas não foram encontradas")
    if not arquivos:
        parser.error("nenhum Parquet encontrado")
    for arquivo in arquivos:
        gerar(arquivo, pasta)


if __name__ == "__main__":
    main()
