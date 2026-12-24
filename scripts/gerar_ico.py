# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""o ícone do programa escolhido pelo professor (opção C) vira `janela/icons/icon.ico`.

O SVG (`docs/icone-programa/opcao-c.svg`, de `scripts/icone_programa.py`) é desenhado pelo Edge sem janela
(`--headless`), com fundo transparente, em cada tamanho do .ico (16 a 256 px), e o Pillow junta os PNG. Nada de rede:
o Edge abre só um arquivo local. Rodar: `python -I -X utf8 scripts/gerar_ico.py` (precisa do Edge e do Pillow).
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
ESCOLHIDA = RAIZ / "docs" / "icone-programa" / "opcao-c.svg"
SAIDA_ICO = RAIZ / "janela" / "icons" / "icon.ico"
SAIDA_PNG = RAIZ / "janela" / "icons"
TAMANHOS = (16, 20, 24, 32, 40, 48, 64, 128, 256)
EDGE = Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")


def desenhar(svg: Path, px: int, destino: Path, perfil: Path) -> Image.Image:
    pagina = destino.with_suffix(".html")
    pagina.write_text(f'<!doctype html><html><body style="margin:0;background:transparent">'
                      f'<img src="{svg.as_uri()}" width="{px}" height="{px}" style="display:block"></body></html>',
                      encoding="utf-8")
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={perfil}",
                    "--default-background-color=00000000", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--window-size={px},{px}", f"--screenshot={destino}", pagina.as_uri()],
                   check=True, capture_output=True, timeout=120)
    return Image.open(destino).convert("RGBA").crop((0, 0, px, px))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        imagens = [desenhar(ESCOLHIDA, px, tmp / f"i{px}.png", tmp / "perfil") for px in TAMANHOS]
        for img in imagens:
            assert img.getpixel((0, 0))[3] == 0, "o canto devia sair transparente"
        imagens[-1].save(SAIDA_ICO, format="ICO", sizes=[(i.width, i.height) for i in imagens],
                         append_images=imagens[:-1])
        imagens[-1].save(SAIDA_PNG / "icon.png")
    print(f"{SAIDA_ICO.relative_to(RAIZ)} com {len(TAMANHOS)} tamanhos; {(SAIDA_PNG / 'icon.png').relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
