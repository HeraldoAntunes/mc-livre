# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Duas funções, classes ou constantes com o mesmo nome no mesmo lugar: a segunda toma o lugar da primeira sem erro nenhum, e quem chamava a primeira quebra."""
import ast
from collections import Counter
from pathlib import Path

import pytest

import mc_motor

ARQUIVOS = sorted(Path(mc_motor.__file__).parent.rglob("*.py"))


def _repetidos(corpo, onde: str) -> list:
    nomes, saida = Counter(), []
    for no in corpo:
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not any(isinstance(d, ast.Attribute) and d.attr in ("setter", "getter", "deleter") or getattr(d, "id", getattr(d, "attr", "")) == "overload" for d in no.decorator_list):
                nomes[no.name] += 1
            saida += _repetidos(no.body, f"{onde}{no.name}.") if isinstance(no, ast.ClassDef) else []
        elif isinstance(no, ast.Assign):
            nomes.update({t.id for t in no.targets if isinstance(t, ast.Name)} - {"_"})
    return saida + [onde + n for n, k in nomes.items() if k > 1]


@pytest.mark.parametrize("arquivo", ARQUIVOS, ids=lambda p: p.stem)
def test_nenhum_nome_definido_duas_vezes(arquivo):
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    funcoes = {n.name for n in arvore.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    importados = {a.asname or a.name for n in arvore.body if isinstance(n, ast.ImportFrom) for a in n.names}
    assert not _repetidos(arvore.body, "") and not funcoes & importados, arquivo.name


def test_o_teste_ve_a_repeticao():
    assert _repetidos(ast.parse("def f(a): pass\ndef g(): pass\ndef f(a, b): pass\nclass C:\n    def m(self): pass\n    def m(self, x): pass").body, "") == ["C.m", "f"]
