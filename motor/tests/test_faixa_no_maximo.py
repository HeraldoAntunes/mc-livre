# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""max, min, hypot, mdc e mmc com faixa e outro argumento: um valor para cada x, como no gráfico. Com vetor ou matriz, um número só. Os valores são de conta à mão."""
import pytest

from mc_motor.calculo import calcular_formulas


def _um(folha, sinal=" ="):
    linhas = folha.split(" // ")
    r = calcular_formulas([(str(k), l) for k, l in enumerate(linhas[:-1] + [linhas[-1] + sinal])])[-1]
    return r.valor, r.unidade or "", r.erro or r.aviso or ""


@pytest.mark.parametrize("folha, certo", [
    ("x := -1..3 // max(0; x)", "[0 | 0 | 1 | 2 | 3]"), ("x := -1..3 // max(x; 0)", "[0 | 0 | 1 | 2 | 3]"), ("x := -1..3 // max(x)", "3"), ("max(0; 1..3)", "[1 | 2 | 3]"),
    ("x := -1..3 // y := x^2 // max(0; y)", "[1 | 0 | 1 | 4 | 9]"), ("x := -1..3 // y := x^2 // max(y; x + 1)", "[1 | 1 | 2 | 4 | 9]"), ("x := 1..3 // max(0; x) + x", "[2 | 4 | 6]"),
    ("x := 1..4 // min(x; 2,5)", "[1 | 2 | 2,5 | 2,5]"), ("x := 0; 4..12 // hypot(3; x)", "[3 | 5 | 8,544003745 | 12,36931688]"), ("x := 1..4 // mdc(x; 12; 8)", "[1 | 2 | 1 | 4]"),
    ("x := 1..4 // mmc(x; 6)", "[6 | 6 | 6 | 12]"), ("x := 1..4 // min(x; [2 | 3])", "[1 | 2 | 2 | 2]"), ("max(0; [3 | 7 | 5])", "7"), ("max(0; [3; 7 | 5; 1])", "7"), ("max(0; ±2)", "[2 | 0]"), ("x := 3 ± 1 // max(3; x)", "[4 | 3]"), ("x := 3 ± 1 // min(3; x)", "[3 | 2]"), ("x := 3 ± 1 // max(x)", "4"), ("x := 4 ± 2 // mdc(x; 4)", "[2 | 2]"), ("x := 4 ± 2 // mmc(x; 4)", "[12 | 4]"),
    ("f(t) := max(0; t) // x := -1..1 // f(x)", "[0 | 0 | 1]"), ("x := -1..3 // max(max(x); 0)", "3"), ("x := -1..3 // media(max(0; x))", "1,2"),
])
def test_um_valor_para_cada_x(folha, certo):
    assert _um(folha)[0] == certo


def test_unidade_tamanho_e_seta():
    assert _um("x := 0..2 // max(x*(1 [m]); 1 [m])") == ("[1 | 1 | 2]", "m", "")
    assert "não combinam" in _um("x := 0..2 // max(x; 1 [m])")[2]
    assert "faixas de tamanhos diferentes" in _um("x := -1..3 // z := 1..3 // max(x; z)")[2]
    for conta in ("max(0; x)", "max(x)", "min(x; 2)", "hypot(3; x)", "mdc(x; 12)", "mmc(x; 12)", "max(0; x) + x", "2*mdc(x; 12)"):
        for x in ("1..3", "3 ± 1"):
            valor, _, resto = _um(f"x := {x} // {conta}", " →")
            assert valor is None and "com faixa ou ± não vale no →: use =" in resto
    assert _um("max(0; ±2)", " →")[0] is None and _um("x := 1..3 // max(media(x); 1)", " →")[0] == "2" and _um("x := 1..3 // x^2", " →")[0] == "[1 | 4 | 9]"
