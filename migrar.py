"""Substitui exclusivamente as partições de 2026-12, após validar os novos anexos."""
from hashlib import file_digest
from pathlib import Path
import json
import subprocess

from mensal import FILES

TAG = "2026-12"
PARTS = {f"{x}.parquet" for x in FILES if x[-1].isdigit()}
SINGLE = {f"{x}.parquet" for x in FILES if not x[-1].isdigit()}
NEW = {"estabelecimentos-00.parquet", "estabelecimentos-01.parquet", "empresas.parquet", "socios.parquet"}


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def assets():
    release = json.loads(gh("api", "repos/{owner}/{repo}/releases/tags/" + TAG))
    return {a["name"]: a for a in release["assets"]}


def verify(remote, expected):
    for name, digest in expected.items():
        if remote[name]["digest"] != digest or remote[name]["state"] != "uploaded":
            raise ValueError(name)


def main():
    old = {}
    for line in Path("originais.sha256").read_text().splitlines():
        digest, name = line.split()
        old[name] = "sha256:" + digest
    if old.keys() != SINGLE | PARTS:
        raise ValueError("inventário original inesperado")
    final = {}
    for name in NEW | {x.lower() for x in SINGLE}:
        path = Path("final") / name
        if not 0 < path.stat().st_size < 2**31:
            raise ValueError(name)
        with path.open("rb") as f:
            final[name] = "sha256:" + file_digest(f, "sha256").hexdigest()
    remote = assets()
    if remote.keys() - (old.keys() | final.keys()):
        raise ValueError("anexos inesperados")
    verify(remote, {n:old[n] for n in PARTS & remote.keys()})
    for n in SINGLE:
        if old[n] != final[n.lower()]:
            raise ValueError(n)
        verify(remote, {n if n in remote else n.lower():old[n]})
    verify(remote, {n:final[n] for n in NEW & remote.keys()})
    missing = sorted(NEW - remote.keys())
    if missing:
        gh("release", "upload", TAG, *["final/" + n for n in missing])
    verify(assets(), {n:final[n] for n in NEW})
    for n in sorted(SINGLE & remote.keys()):
        gh("api", "-X", "PATCH", "repos/{owner}/{repo}/releases/assets/" + str(remote[n]["id"]), "-f", "name=" + n.lower())
    remote = assets()
    verify(remote, final)
    gh("release", "edit", TAG, "--notes-file", "notas.md")
    for n in sorted(PARTS & remote.keys()):
        gh("api", "-X", "DELETE", "repos/{owner}/{repo}/releases/assets/" + str(remote[n]["id"]))
    remote = assets()
    verify(remote, final)
    if remote.keys() != final.keys():
        raise ValueError("inventário final inesperado")
    print("11 anexos validados com SHA-256")


if __name__ == "__main__":
    main()
