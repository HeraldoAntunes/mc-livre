# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""fórmula em linha dentro do texto.

No texto formatado (docs/FORMATO.md 7), `[LaTeX]{formula}` é uma fórmula pequena dentro do parágrafo: o LaTeX do
editor, com os escapes da marcação (`\\` antes de `\\`, `*`, `[`, `]`, `{` e `}`). Ela calcula como as outras, na
ordem da posição do texto: todas as fórmulas de um texto ficam no lugar dele (página, x e y), na ordem em que aparecem,
cada uma um milésimo de mm à direita da anterior. O id de cada uma é `<id do texto>~f<k>`, com k a partir de 1 (o
mesmo da tela: web/src/folha/texto.ts, idDaFormulaNoTexto). Este módulo só lê o texto e monta os blocos; quem calcula
é o calculo.py, como sempre.
"""
from __future__ import annotations

import re

from .arquivo import Bloco

PASSO_X_MM = 0.001
MAX_FORMULA = 2000


def id_da_formula(id_texto: str, k: int) -> str:
    return f"{id_texto}~f{k}"


def _desescapar(texto: str) -> str:
    saida, i = [], 0
    while i < len(texto):
        if texto[i] == "\\" and i + 1 < len(texto):
            saida.append(texto[i + 1])
            i += 2
            continue
        saida.append(texto[i])
        i += 1
    return "".join(saida)


def formulas_do_texto(marcacao: str) -> list[str]:
    """As fórmulas em linha da marcação do texto, em ordem (LaTeX já sem os escapes da marcação)."""
    # O editor reconhece trechos por linha, nunca cruzando um parágrafo.
    return [t for linha in (marcacao or "").replace("\r\n", "\n").split("\n") for t in _trechos(linha)]


def _trechos(s: str) -> list[str]:
    saida: list[str] = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 2
            continue
        if c == "[":
            nivel, j = 1, i + 1
            while j < len(s) and nivel:
                if s[j] == "\\":
                    j += 2
                    continue
                if s[j] == "[":
                    nivel += 1
                elif s[j] == "]":
                    nivel -= 1
                j += 1
            fim_attr = s.find("}", j) if j < len(s) and s[j] == "{" else -1
            if nivel == 0 and fim_attr > 0:
                atributos = s[j + 1:fim_attr].split()
                if any(a == "formula" or a.startswith("formula=") for a in atributos):
                    # Mesmos comandos de marcação retirados por latexSeguro em texto.ts.
                    latex = re.sub(r"\\(?:href|url|html[A-Za-z]*|class|cssId|style|includegraphics|data)\b",
                                   "", _desescapar(s[i + 1:j - 1]).replace("\r", " "), flags=re.ASCII)
                    saida.append(latex[:MAX_FORMULA])
                    i = fim_attr + 1
                    continue
        i += 1
    return saida


def blocos_do_texto(texto: Bloco) -> list[tuple[Bloco, str]]:
    """As fórmulas em linha de um bloco de texto como blocos de fórmula na posição dele, cada um com o LaTeX. A
    conversão para o texto linear (e o erro de leitura) é de quem chama."""
    a = texto.atributos
    if "x" not in a or "y" not in a:
        return []
    try:
        x = float(str(a["x"]).replace(",", "."))
    except ValueError:
        return []
    saida = []
    for k, latex in enumerate(formulas_do_texto(texto.conteudo), start=1):
        attrs = {"id": id_da_formula(texto.id, k), "pagina": a.get("pagina", "1"), "x": repr(x + k * PASSO_X_MM),
                 "y": a["y"]}
        if a.get("secao"):
            attrs["secao"] = a["secao"]
        saida.append((Bloco("formula", attrs, "", texto.linha), latex))
    return saida
