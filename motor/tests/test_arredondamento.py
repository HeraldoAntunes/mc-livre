# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" casos de tests/referencia/arredondamento.csv (regra: meio para longe do zero).

A regra entrou na F6: `round` com casas (em calculo._round) e a exibição com casas escolhidas (calculo.formatar).
Os casos "tela(x; casas=n)" conferem a exibição.
"""
import re
import csv
from pathlib import Path

import pytest

from mc_motor import linear as L
from mc_motor.calculo import Ambiente, avaliar, calcular_formulas, formatar

CSV = Path(__file__).resolve().parents[2] / "tests" / "referencia" / "arredondamento.csv"


def _casos():
    linhas = [l for l in CSV.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    leitor = csv.DictReader(linhas, delimiter=";")
    # o separador de argumentos também é ";": a expressão vai até o primeiro ")" seguido de ";"
    casos = []
    for linha in linhas[1:]:
        corte = linha.index(");") + 1
        expressao = linha[:corte]
        esperado, fonte = linha[corte + 1:].split(";", 1)
        casos.append(pytest.param(expressao, esperado, id=expressao))
    assert leitor.fieldnames[0] == "expressao"
    return casos


def test_arquivo_de_casos_existe():
    assert len(_casos()) == 18


@pytest.mark.parametrize("expressao, esperado", _casos())
def test_arredondamento(expressao, esperado):
    tela = re.fullmatch(r"tela\((.+); casas=(-?\d+)\)", expressao)
    if tela:
        valor = avaliar(L.ler_expressao(tela.group(1)), Ambiente())
        assert formatar(valor, int(tela.group(2)))[0] == esperado
        return
    r = calcular_formulas([("b", f"{expressao} =")])[0]
    assert r.erro is None and r.aviso is None, r.erro or r.aviso
    assert r.valor == esperado
