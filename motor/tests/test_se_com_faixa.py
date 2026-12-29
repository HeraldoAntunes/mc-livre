# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O se com x em faixa: decide em cada x, e a parte que usa a faixa inteira, como max(x) e media(x), vale para todos. Os valores são de conta à mão."""
import pytest

from mc_motor.calculo import calcular_formulas


def _um(folha):
    linhas = folha.split(" // ")
    r = calcular_formulas([(str(k), l) for k, l in enumerate(linhas[:-1] + [linhas[-1] + " ="])])[-1]
    return r.valor or r.erro or r.aviso


@pytest.mark.parametrize("folha, certo", [
    ("x := -1..3 // se(x > 0 e x < 1,5; 1; 0)", "[0 | 0 | 1 | 0 | 0]"), ("x := -1..2 // se(x < 0 ou x > 1; 1; 0)", "[1 | 0 | 0 | 1]"), ("x := -1..2 // se(não (x > 0); 1; 0)", "[1 | 1 | 0 | 0]"),
    ("x := -1..2 // se(x <> 0 e 1/x > 0,6; 1; 0)", "[0 | 0 | 1 | 0]"),  # o segundo lado só se calcula onde o primeiro vale
    ("x := 1..4 // se(x > max(x)/2; 1; 0)", "[0 | 0 | 1 | 1]"), ("x := 1..4 // se(x > media(x); x; media(x))", "[2,5 | 2,5 | 3 | 4]"), ("x := 1..4 // se(x > 1; sum(x); 0)", "[0 | 10 | 10 | 10]"),
    ("x := 1..4 // se(x > 1; se(x < max(x); media(x); 7); 0)", "[0 | 2,5 | 2,5 | 7]"), ("f(v) := max(v) // x := 1..4 // se(x > 1; f(x); 0)", "[0 | 4 | 4 | 4]"),
    ("f(v) := v/max(v) // x := 1..4 // se(x > 1; f(x); 0)", "[0 | 0,5 | 0,75 | 1]"), ("g(t) := t^2 // x := 1..4 // se(x > 1; g(x); 0)", "[0 | 4 | 9 | 16]"),
    ("x := 1..4 // se(x > 1; det([x; 1 | 1; x]); 0)", "[0 | 3 | 8 | 15]"), ("x := 1..4 // se(x > 1; max(0; x); 0)", "[0 | 2 | 3 | 4]"),
    ("x := 1..3 // se(x > 0; integral(t; t; 0; x); 0)", "[0,5 | 2 | 4,5]"), ("x := 1..3 // se(x < max(x); integral(t; t; 0; x); 0)", "[0,5 | 2 | 0]"),
    ("x := 1..3 // se(x < max(x); derivada(t^2; t; x); 0)", "[2 | 4 | 0]"), ("x := 1..3 // se(x < max(x); sum(k; 1; x; k); 0)", "[1 | 3 | 0]"),
    ("x := 1..4 // se(x > 1; integral(x; x; 0; 2); 0)", "[0 | 2 | 2 | 2]"), ("x := 1..3 // se(max(x) > 2 e 1 > 0; 5; 6)", "5"),
    ("moda([integral(sin(x); x; 0; 1) | 1 - cos(1) | 5 | 5 | 5])", "5"), ("moda([sqrt(8) | 2*sqrt(2) | 3])", "2,828427125"),
])
def test_valor_a_valor_com_a_faixa_inteira_dentro(folha, certo):
    assert _um(folha) == certo


def test_a_moda_nao_afirma_o_que_nao_sabe():
    assert "não foi possível confirmar se dois dos valores são iguais" in _um("moda([integral(sin(x); x; 0; 1) | 1 - cos(1) | 2])")
    assert "não foi possível confirmar" in _um("moda([integral(sin(x); x; 0; 1) | 1 - cos(1) | 5 | 5])")
