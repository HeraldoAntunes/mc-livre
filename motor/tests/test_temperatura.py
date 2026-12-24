# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" casos de tests/referencia/temperatura.csv (regra T1, aprovada pelo professor em).

Unidades e a regra T1 entraram na F7 (motor/mc_motor/unidades.py).
"""
from pathlib import Path

import pytest

from mc_motor.calculo import calcular_formulas

CSV = Path(__file__).resolve().parents[2] / "tests" / "referencia" / "temperatura.csv"


def _casos():
    linhas = [l for l in CSV.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    assert linhas[0] == "expressao;esperado;aviso;fonte"
    casos = []
    for linha in linhas[1:]:
        expressao, esperado, aviso, _fonte = linha.split(";", 3)
        casos.append(pytest.param(expressao, esperado, aviso or None, id=expressao))
    return casos


def test_arquivo_de_casos_existe():
    assert len(_casos()) == 7


@pytest.mark.parametrize("expressao, esperado, aviso", _casos())
def test_temperatura(expressao, esperado, aviso):
    texto = expressao if "=" in expressao else f"{expressao} ="
    r = calcular_formulas([("b", texto)])[0]
    assert r.erro is None, r.erro
    assert f"{r.valor} [{getattr(r, 'unidade', None)}]" == esperado
    assert r.aviso == aviso
