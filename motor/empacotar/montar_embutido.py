# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Monta o mc-motor com o Python embutido oficial do python.org, sem PyInstaller: a mesma receita do servidor do
Giz Livre desde a 1.16.0, que passa no VirusTotal com zero alertas (o pacote com PyInstaller a59c2512 deu 2 de 73).

Saída em build/dist/mc-motor/:
  python/   o Python embutido oficial (python.exe assinado pela PSF), com o python313._pth apontando para ../codigo
  codigo/   mc_motor, sympy e mpmath (Python puro), já compilados em .pyc
  licencas/ textos das licenças; LICENSE
e build/mc-motor-<versão>.zip com SHA256SUMS.txt. A janela abre `python\\python.exe -m mc_motor servir`; o agente,
`python\\python.exe -m mc_motor mcp`.

Uso: .venv-build\\Scripts\\python.exe -I empacotar\\montar_embutido.py   (depois de `empacotar\\montar.ps1 -SoDependencias`
ou de instalar empacotar\\requirements-build.txt no .venv-build)."""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

MOTOR = Path(__file__).resolve().parent.parent
RAIZ = MOTOR.parent
PY_VERSAO = "3.13.15"
PY_ZIP = f"python-{PY_VERSAO}-embed-amd64.zip"
PY_SHA256 = "d1f04d990aee1253d8569e8e5104e30fa9f5fa830899f14843448872d936a2cf"  # o mesmo fixado no Giz Livre
DIST = MOTOR / "build" / "dist" / "mc-motor"
PACOTES = ("sympy", "mpmath")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def python_embutido() -> Path:
    arq = MOTOR / "build" / "cache" / PY_ZIP
    if not arq.exists():
        sys.exit(f"falta {arq} (baixe de https://www.python.org/ftp/python/{PY_VERSAO}/{PY_ZIP} e confira o SHA-256)")
    if sha256(arq) != PY_SHA256:
        sys.exit(f"{PY_ZIP}: SHA-256 não confere com o fixado")
    return arq


def site_packages() -> Path:
    sp = MOTOR / ".venv-build" / "Lib" / "site-packages"
    if not (sp / "sympy").is_dir():
        sys.exit("falta o .venv-build com as dependências fixadas (empacotar\\requirements-build.txt)")
    return sp


def conferir_sem_caminho_do_pc(pasta: Path) -> None:
    """Nenhum arquivo do pacote pode levar o caminho deste PC (projeto, pasta do usuário, unidade C:). Os binários
    oficiais da PSF em python/ só são conferidos quanto ao projeto e ao usuário: trazem "C:\\" de fábrica."""
    proibidos = {str(Path.home()).encode("utf-8"), str(RAIZ).encode("utf-8")}
    achados = []
    for arq in sorted(p for p in pasta.rglob("*") if p.is_file()):
        dados = arq.read_bytes()
        oficial = arq.parent == pasta / "python" and arq.suffix.lower() in (".dll", ".exe", ".pyd", ".zip", ".cat")
        lista = proibidos if oficial else proibidos | {b"C:\\", b"c:\\"}
        for marca in lista:
            if marca and marca in dados:
                achados.append(f"{arq.relative_to(pasta)}: {marca.decode('utf-8', 'replace')}")
                break
    if achados:
        sys.exit(f"o pacote leva caminho do PC em {len(achados)} arquivo(s):\n" + "\n".join(achados[:20]))


def compilar(py, codigo: Path):
    # O portátil padroniza as datas. O Python deve conferir o conteúdo e reaproveitar
    # a compilação sem perder a validação da fonte. -d mantém o caminho do PC fora do .pyc.
    subprocess.run([str(py), "-m", "compileall", "-q", "-j", "0", "--invalidation-mode", "checked-hash",
                    "-d", "codigo", str(codigo)], check=True)


def montar() -> Path:
    from mc_motor import VERSAO  # noqa: E402 (rodado com o .venv-build e o motor no caminho)

    shutil.rmtree(DIST, ignore_errors=True)
    (DIST / "codigo").mkdir(parents=True)
    with zipfile.ZipFile(python_embutido()) as z:
        z.extractall(DIST / "python")
    # o ._pth manda no sys.path do Python embutido: só a biblioteca dele e o nosso código (modo isolado)
    (DIST / "python" / "python313._pth").write_text("python313.zip\n.\n..\\codigo\n", encoding="ascii")
    ignorar = shutil.ignore_patterns("__pycache__", "*.pyc", "tests", "testing")
    shutil.copytree(MOTOR / "mc_motor", DIST / "codigo" / "mc_motor", ignore=ignorar)
    sp = site_packages()
    for pacote in PACOTES:
        shutil.copytree(sp / pacote, DIST / "codigo" / pacote, ignore=ignorar)
    py = DIST / "python" / "python.exe"
    compilar(py, DIST / "codigo")

    lic = DIST / "licencas"
    lic.mkdir()
    shutil.copy2(RAIZ / "LICENSE", DIST / "LICENSE")
    shutil.copy2(DIST / "python" / "LICENSE.txt", lic / "python-LICENSE.txt")
    for nome in ("SymPy-LICENSE.txt", "mpmath-LICENSE.txt", "EngineeringPaper-LICENSE.txt"):
        shutil.copy2(RAIZ / "licencas" / nome, lic / nome)
    (DIST / "LEIA-ME.txt").write_text(
        f"mc-motor {VERSAO}: motor de cálculo do MC Livre, no Python embutido oficial {PY_VERSAO} (python.org).\n"
        "Uso: python\\python.exe -m mc_motor calcular memorial.mcl | servir | mcp\n", encoding="utf-8")

    # prova de vida: calcula o exemplo e responde ao MCP
    r = subprocess.run([str(py), "-m", "mc_motor", "calcular", str(MOTOR / "exemplos" / "divisor.mcl")],
                       capture_output=True)
    if b'"valor": "4,307692308"' not in r.stdout:
        sys.exit(f"o pacote não calculou o exemplo:\n{r.stdout.decode('utf-8', 'replace')}\n{r.stderr.decode('utf-8', 'replace')}")

    conferir_sem_caminho_do_pc(DIST)

    destino = MOTOR / "build" / f"mc-motor-{VERSAO}-embutido.zip"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(DIST.rglob("*")):
            if p.is_file():
                z.write(p, Path("mc-motor") / p.relative_to(DIST))
    tamanho = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file()) / 2**20
    linhas = [f"{sha256(destino)}  {destino.name}", f"{sha256(py)}  python.exe (oficial, PSF)",
              f"# mc-motor {VERSAO} - Python embutido {PY_VERSAO} - sem PyInstaller - pasta {tamanho:.1f} MB"]
    (MOTOR / "build" / "SHA256SUMS.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    return destino


if __name__ == "__main__":
    sys.path.insert(0, str(MOTOR))
    montar()
