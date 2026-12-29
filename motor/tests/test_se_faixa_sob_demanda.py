# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A posição usa a faixa original. Um ramo inativo não avalia nem agregações nem índices."""
import pytest

from mc_motor.calculo import calcular_formulas


def avaliar(expr, faixa="1..3"):
    return calcular_formulas([("x", "x := "+faixa), ("r", expr+" =")])[-1]


@pytest.mark.parametrize("expr,esperado", [
    ("se(x>1;x_[2];0)", "[0 | 2 | 2]"),
    ("se(x>1;x_[x];0)", "[0 | 2 | 3]"),
    ("se(x>1;x_[x-1];0)", "[0 | 1 | 2]"),
    ("se(x>1;se(x>2;media(x);x_[1]);0)", "[0 | 1 | 2]"),
    ("se(x>5;x_[99];1)", "[1 | 1 | 1]"),
    ("se(x<0;max(1/(x-2));1)", "[1 | 1 | 1]"),
    ("se(x>1;x/max(x);0)", "[0 | 0,6666666667 | 1]"),
])
def test_faixa_inteira_no_ramo_escolhido(expr, esperado):
    r = avaliar(expr)
    assert r.valor == esperado and not r.aviso, r


def test_agregacao_invalida_so_falha_se_for_usada():
    r = avaliar("se(x>5;mdc(x);1)", "0;0,5..2")
    assert r.valor == "[1 | 1 | 1 | 1 | 1]"
    assert "inteiros" in avaliar("se(x>1;mdc(x);1)", "0;0,5..2").erro
    assert avaliar("se(x>1;x_[99];0)").erro
