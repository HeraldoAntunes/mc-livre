# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Gera licencas/THIRD-PARTY-NOTICES-JANELA.md (do Giz na Tela). Lista as bibliotecas que entram no MCLivre.exe
(dependências normais, no Windows), com versão, licença e o texto da licença tirado do próprio pacote baixado pelo
cargo. MIT e Apache pedem que o aviso acompanhe o programa: o arquivo fica em licencas/, que o montador
(scripts/montar_porta.py) e o instalador levam inteira para o zip de instalação e o portátil (auditoria B07).
Uso (com o cargo no PATH, sem rede): python -I -X utf8 scripts/avisos_janela.py"""
import json
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "janela"
SAIDA = RAIZ.parent / "licencas" / "THIRD-PARTY-NOTICES-JANELA.md"

# pacotes que não trazem o texto da licença no crate: o texto completo vem de outro lugar, dito ao lado
MIT_WEBVIEW2 = """MIT License

Copyright (c) 2021 Bill Avery

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE."""
ORIGEM_WEBVIEW2 = ("o `LICENSE` do repositório do pacote, https://github.com/wravery/webview2-rs (o mesmo para "
                   "webview2-com, webview2-com-macros e webview2-com-sys)")
meta = json.loads(subprocess.run(["cargo", "metadata", "--offline", "--format-version", "1", "--filter-platform",
                                  "x86_64-pc-windows-msvc"], cwd=RAIZ, capture_output=True, check=True).stdout)
pacotes = {p["id"]: p for p in meta["packages"]}
nos = {n["id"]: n for n in meta["resolve"]["nodes"]}
raiz = meta["resolve"]["root"]

# só o que vai para o programa: dependências normais (nem de build nem de teste), a partir do mc-livre
vistos, fila = set(), [raiz]
while fila:
    i = fila.pop()
    for d in nos[i]["deps"]:
        if any(k["kind"] is None for k in d["dep_kinds"]) and d["pkg"] not in vistos:
            vistos.add(d["pkg"])
            fila.append(d["pkg"])

lista = sorted((pacotes[i] for i in vistos), key=lambda p: (p["name"], p["version"]))
partes = ["# Avisos de terceiros da janela do MC Livre\n",
          "A janela do MC Livre (licença MIT, ver LICENSE) é feita com as bibliotecas abaixo, cada uma com a sua licença. "
          "Usa também o WebView2 do Windows, que já vem com o sistema e não é distribuído com o programa.\n",
          "| Biblioteca | Versão | Licença |", "|---|---|---|"]
partes += [f"| {p['name']} | {p['version']} | {p.get('license') or 'ver texto'} |" for p in lista]
mpl = [p for p in lista if p.get("license") == "MPL-2.0"]
partes.append("\n## Fontes das bibliotecas MPL 2.0\n")
partes.append("As bibliotecas abaixo estão sob a Mozilla Public License 2.0 e entram no MCLivre.exe sem nenhuma "
              "mudança. O código-fonte de cada uma, na versão usada, está no crates.io (o pacote que o cargo baixa) e "
              "no repositório indicado:\n")
partes += [f"- {p['name']} {p['version']}: https://crates.io/crates/{p['name']}/{p['version']}"
           + (f" (repositório: {p['repository']})" if p.get("repository") else "") for p in mpl]
texto_mpl = None
for p in mpl:  # o texto completo da MPL 2.0, de um pacote que o traz
    for a in sorted(Path(p["manifest_path"]).parent.glob("LICENSE*")):
        t = a.read_text(encoding="utf-8", errors="replace")
        if "Mozilla Public License Version 2.0" in t:
            texto_mpl = texto_mpl or (f"{p['name']} {p['version']}", t.strip())
partes.append("\n## Textos das licenças\n")
for p in lista:
    pasta = Path(p["manifest_path"]).parent
    arqs = sorted(a for a in pasta.iterdir() if a.is_file() and a.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")))
    partes.append(f"### {p['name']} {p['version']}\n")
    if not arqs and p["name"].startswith("webview2-com"):
        partes.append(f"Licença: MIT. O pacote não traz o texto; o texto completo abaixo é {ORIGEM_WEBVIEW2}.\n")
        partes.append(f"```\n{MIT_WEBVIEW2}\n```\n")
    elif not arqs and p.get("license") == "MPL-2.0" and texto_mpl:
        partes.append(f"Licença: MPL-2.0. O pacote não traz o texto; o texto completo da licença, abaixo, é o "
                      f"`LICENSE` do {texto_mpl[0]} (do mesmo projeto Servo).\n")
        partes.append(f"```\n{texto_mpl[1]}\n```\n")
    elif not arqs:
        raise SystemExit(f"{p['name']} {p['version']} não traz o texto da licença ({p.get('license')}): "
                         "acrescente o texto completo neste script antes de gerar")
    for a in arqs:
        partes.append(f"`{a.name}`\n\n```\n{a.read_text(encoding='utf-8', errors='replace').strip()}\n```\n")
SAIDA.write_text("\n".join(partes), encoding="utf-8", newline="\n")
print(f"ok: {len(lista)} bibliotecas em licencas/THIRD-PARTY-NOTICES-JANELA.md")
