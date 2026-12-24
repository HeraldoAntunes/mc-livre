# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Monta a pasta de publicação (conferida no VirusTotal antes), só com zips (nenhum exe solto, como no
Tarja Livre e no Giz na Tela): o Instalar-MCLivre-<versão>.zip (o exe com o nome Instalar-MCLivre-<versão>.exe, que
se instala sozinho ao abrir, janela/src/instalador.rs; a pasta mc-motor; o LEIA-ME e as licenças), o motor embutido
em zip e o zip portátil (exe + pasta mc-motor + licenças), com SHA256SUMS.txt.

Antes: `pwsh -NoProfile -File motor\\empacotar\\montar.ps1` (dentro de motor\\) e `pwsh -NoProfile -File
janela\\montar.ps1`. Saída em `files\\porta-<data>\\` (fora do Git). Nas cópias files/mN, usa
files/porta-<versão> no projeto principal. Falha se algum arquivo levar o caminho do PC.
Rodar: `python -I -X utf8 scripts/montar_porta.py`. Para uma segunda pasta no mesmo dia, sem apagar a primeira, dê o
nome: `python -I -X utf8 scripts/montar_porta.py porta-2026-12-14b`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path


def projeto_da_montagem(raiz: Path) -> Path:
    """Só as cópias de compilação files/mN compartilham o target do projeto."""
    if raiz.parent.name.lower() != "files" or not re.fullmatch(r"m[0-9]+[a-z]?", raiz.name, re.I):
        return raiz
    projeto = raiz.parent.parent
    if not (projeto / "janela/Cargo.toml").is_file() or not (projeto / "scripts/montar_porta.py").is_file():
        raise RuntimeError("Cópia de montagem fora do projeto do MC Livre.")
    return projeto


RAIZ = Path(__file__).resolve().parents[1]
PROJETO = projeto_da_montagem(RAIZ)
DESTINO_CARGO = PROJETO / "janela" / "target"
EXE = DESTINO_CARGO / "release" / "MCLivre.exe"
MOTOR = RAIZ / "motor" / "build" / "dist" / "mc-motor"
# a versão vem do tauri.conf.json (o teste testes/versao-igual.test.mjs confere que os outros lugares batem)
VERSAO = json.loads((RAIZ / "janela" / "tauri.conf.json").read_text(encoding="utf-8"))["version"]
MOTOR_ZIP = RAIZ / "motor" / "build" / f"mc-motor-{VERSAO}-embutido.zip"
LEVAR = ["LICENSE", "THIRD-PARTY-NOTICES.md", "NOTICE-EngineeringPaper.md", "AUTORES.md"]
LEIA_ME = RAIZ / "scripts" / "LEIA-ME-instalar.txt"
# o nome do zip de instalação vem de PUBLICACAO (web/src/versaoNova.ts)
_PREFIXO = re.search(r"prefixoDoInstalador: '([^']+)'", (RAIZ / "web" / "src" / "versaoNova.ts").read_text(encoding="utf-8"))
PREFIXO_INSTALADOR = _PREFIXO.group(1) if _PREFIXO else "Instalar-MCLivre-"
DATA_FIXA = (2026, 1, 1, 0, 0, 0)  # data igual em todo arquivo do zip: o mesmo conteúdo dá o mesmo zip


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def proibidos() -> list:
    perfil = os.environ.get("USERPROFILE", "")
    usuario = os.environ.get("USERNAME", "")
    return [x.encode("latin-1").lower() for x in (perfil, str(PROJETO), f"\\{usuario}\\") if x and len(x) > 2]


def _texto_do_versioninfo(dados: bytes, chave: str) -> str | None:
    """O valor de uma chave do VERSIONINFO (FileVersion, ProductVersion...) do exe: procura só dentro do recurso
    VS_VERSION_INFO (o mesmo nome pode aparecer solto no código) e lê o texto UTF-16 depois do enchimento."""
    inicio = dados.find("VS_VERSION_INFO".encode("utf-16-le"))
    if inicio < 0:
        return None
    i = dados.find((chave + "\0").encode("utf-16-le"), inicio, inicio + 8192)
    if i < 0:
        return None
    i += len(chave) * 2 + 2
    while dados[i:i + 2] == b"\0\0":
        i += 2
    fim = i
    while fim < len(dados) and dados[fim:fim + 2] != b"\0\0":
        fim += 2
    return dados[i:fim].decode("utf-16-le", "replace")


def versao_do_exe(exe: Path) -> dict:
    dados = exe.read_bytes()
    return {k: _texto_do_versioninfo(dados, k) for k in ("FileVersion", "ProductVersion")}


def versao_do_motor(pasta_codigo: Path) -> str | None:
    """A VERSAO de mc_motor/__init__.py do motor montado (a que o motor diz de si)."""
    m = re.search(r'^VERSAO = "([^"]+)"', (pasta_codigo / "mc_motor" / "__init__.py").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else None


def versao_do_motor_no_zip(zip_motor: Path) -> str | None:
    with zipfile.ZipFile(zip_motor) as z:
        nome = next((n for n in z.namelist() if n.endswith("codigo/mc_motor/__init__.py")), None)
        if nome is None:
            return None
        m = re.search(r'^VERSAO = "([^"]+)"', z.read(nome).decode("utf-8"), re.M)
        return m.group(1) if m else None


_CANDIDATA = re.compile(r"^(\d+)\.(\d+)\.(\d+)-rc\.(\d+)$")


def versao_de_teste(versao: str) -> bool:
    """Candidata (achado 18): `X.Y.Z-rc.N`. A publicada é `X.Y.Z` limpa."""
    return bool(_CANDIDATA.match(versao))


def versao_no_exe(versao: str) -> str:
    """O texto do VERSIONINFO que o exe desta versão traz: na candidata, `X.Y.Z-rc.N+N` (o build.rs põe o +N para o
    FILEVERSION sair X.Y.Z.N; janela/src/versao_rc.rs); na final, a própria versão."""
    m = _CANDIDATA.match(versao)
    return f"{versao}+{int(m.group(4))}" if m else versao


def conferir_versoes(versao: str, exe: Path, motor: Path, motor_zip: Path) -> None:
    """Um exe ou motor de outra montagem não entra com o nome da versão nova (auditoria, achado 12): a versão de
    dentro do exe (VERSIONINFO), a do motor montado e a do zip do motor têm de ser a do tauri.conf.json (no exe da
    candidata, com o +N do quarto campo)."""
    esperadas = {f"exe {k}": versao_no_exe(versao) for k in ("FileVersion", "ProductVersion")}
    esperadas["motor montado"] = esperadas["zip do motor"] = versao
    achadas = {f"exe {k}": v for k, v in versao_do_exe(exe).items()}
    achadas["motor montado"] = versao_do_motor(motor / "codigo")
    achadas["zip do motor"] = versao_do_motor_no_zip(motor_zip)
    erradas = {k: v for k, v in achadas.items() if v != esperadas[k]}
    if erradas:
        sys.exit(f"porta fechada: a versão é {versao}, mas " + "; ".join(f"{k} diz {v}" for k, v in erradas.items())
                 + " (monte de novo antes)")


def conferir_sem_caminho(arquivos) -> None:
    ruins = proibidos()
    for p in arquivos:
        if p.suffix.lower() in (".zip",):
            continue
        dados = p.read_bytes().lower()
        for r in ruins:
            if r in dados:
                sys.exit(f"porta fechada: {p} leva um caminho do PC")


def pasta_de_saida(nome: str | None) -> Path:
    if nome is None:
        nome = f"porta-{VERSAO}" if PROJETO != RAIZ else f"porta-{dt.date.today():%Y-%m-%d}"
    if not re.fullmatch(r"porta-[\w.-]+", nome) or nome.endswith("."):
        sys.exit(f"nome de pasta estranho: {nome} (use porta-AAAA-MM-DD ou porta-AAAA-MM-DDb)")
    destino = PROJETO / "files" / nome
    if destino.exists():
        sys.exit(f"A pasta {destino} já existe. Escolha outro nome para preservar a montagem.")
    return destino


def main() -> None:
    if sys.argv[1:] == ["--destino-cargo"]:
        print(DESTINO_CARGO)
        return
    for p in (EXE, MOTOR, MOTOR_ZIP):
        if not p.exists():
            sys.exit(f"falta {p}: monte antes (ver o cabeçalho)")
    conferir_versoes(VERSAO, EXE, MOTOR, MOTOR_ZIP)
    if versao_de_teste(VERSAO):
        print(f"versão de teste {VERSAO}: a porta serve para testar; a publicada é a versão limpa, sem -rc")
    destino = pasta_de_saida(sys.argv[1] if len(sys.argv) > 1 else None)
    destino.mkdir(parents=True)
    arquivos_motor = sorted(p for p in MOTOR.rglob("*") if p.is_file())
    # o motor oficial da PSF (python.exe e afins) é conferido pelo montador do motor; aqui, o nosso
    conferir_sem_caminho([EXE, *[p for p in arquivos_motor if "codigo" in p.parts]])
    shutil.copy2(MOTOR_ZIP, destino / MOTOR_ZIP.name)
    instalar = destino / f"{PREFIXO_INSTALADOR}{VERSAO}.zip"
    leia = LEIA_ME.read_text(encoding="utf-8").replace("__VERSAO__", VERSAO).replace("\r\n", "\n").replace("\n", "\r\n")
    with zipfile.ZipFile(instalar, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def pi(dados: bytes, nome: str):
            info = zipfile.ZipInfo(nome, DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, dados)
        pi(EXE.read_bytes(), f"{PREFIXO_INSTALADOR}{VERSAO}.exe")
        pi("\ufeff".encode("utf-8") + leia.encode("utf-8"), "LEIA-ME.txt")  # BOM: o Bloco de Notas antigo lê certo
        for p in arquivos_motor:
            pi(p.read_bytes(), "mc-motor/" + p.relative_to(MOTOR).as_posix())
        for n in LEVAR:
            pi((RAIZ / n).read_bytes(), n)
        for p in sorted((RAIZ / "licencas").glob("*")):
            if p.is_file():
                pi(p.read_bytes(), f"licencas/{p.name}")
    portatil = destino / f"MCLivre-{VERSAO}-portatil.zip"
    with zipfile.ZipFile(portatil, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        def por(caminho: Path, nome: str):
            info = zipfile.ZipInfo(nome, DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, caminho.read_bytes())
        por(EXE, "MC Livre/MCLivre.exe")
        for p in arquivos_motor:
            por(p, "MC Livre/mc-motor/" + p.relative_to(MOTOR).as_posix())
        for n in LEVAR:
            por(RAIZ / n, f"MC Livre/{n}")
        for p in sorted((RAIZ / "licencas").glob("*")):
            if p.is_file():
                por(p, f"MC Livre/licencas/{p.name}")
    linhas = [f"{sha(p)}  {p.name}" for p in sorted(destino.iterdir()) if p.is_file()]
    (destino / "SHA256SUMS.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
    print(destino)
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
