"""Seleciona a primeira competência pendente a partir de dezembro de 2026."""
import json
import os
import re
import subprocess
from datetime import date, datetime
from time import monotonic
from zoneinfo import ZoneInfo

BASE = "https://dados-abertos-rf-cnpj.casadosdados.com.br/arquivos"
FILES = [f"{name}{i}" for name in ("Empresas", "Estabelecimentos", "Socios") for i in range(10)]
FILES += "Cnaes Motivos Municipios Naturezas Paises Qualificacoes Simples".split()


def pending(today, published):
    year, month = 2026, 12
    while date(year, month, 15) <= today:
        tag = f"{year}-{month:02}"
        if tag not in published:
            return tag
        year, month = year + month // 12, month % 12 + 1
    return None


def links(url):
    html = subprocess.check_output(["curl", "-fsSL", "--max-time", "60", url + "/"])
    return set(re.findall(r'href="([^"]+)"', html.decode("latin1")))


def source(tag):
    days = sorted(x[:-1] for x in links(BASE) if re.fullmatch(tag + r"-\d{2}/", x))
    if not days:
        return None
    url = BASE + "/" + days[-1]
    missing = {name + ".zip" for name in FILES} - links(url)
    if missing:
        print("ZIPs pendentes", sorted(missing))
        return None
    return url


def main():
    start = monotonic()
    releases = subprocess.check_output([
        "gh", "api", "--paginate", "repos/{owner}/{repo}/releases?per_page=100",
        "--jq", ".[] | select(.draft == false) | .tag_name",
    ], text=True)
    tag = pending(datetime.now(ZoneInfo("America/Sao_Paulo")).date(), set(releases.splitlines()))
    print(f"Consulta dos releases em {monotonic()-start:.3f}s")
    if not tag:
        print("Nenhuma competência pendente a partir do dia 15.")
        return
    start = monotonic()
    url = source(tag)
    print(f"Consulta do espelho para {tag} em {monotonic()-start:.3f}s")
    if not url:
        print("Competência ainda indisponível. Nova consulta amanhã.")
        return
    print(url)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"mes={tag}", f"origem={url}", f"arquivos={json.dumps(FILES)}", sep="\n", file=out)


if __name__ == "__main__":
    main()
