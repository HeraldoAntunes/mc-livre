# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral que não existe porque a expressão cresce sem limite: o `=` recusa dizendo onde, e o gráfico deixa o ponto vazio, em vez do número da quadratura."""
import mpmath
import pytest

from mc_motor.calculo import calcular_formulas


def _uma(corpo, a, b):
    return calcular_formulas([("a", f"integral({corpo}; x; {a}; {b}) =")])[0]


@pytest.mark.parametrize("corpo, a, b, onde", [
    ("1/x", "0", "1", "0"), ("1/x", "-1", "1", "0"), ("1/x", "1", "0", "0"), ("1/(x-1/3)", "0", "1", "0,3333333333"), ("tan(x)", "0", "2", "1,570796327"), ("1/sin(x)", "0", "1", "0"), ("1/(exp(x)-1)", "0", "1", "0"),
    ("1/(x^2-2)", "0", "2", "1,414213562"), ("1/(cos(x)-x)", "0", "1", "0,7390851332"), ("1/(x^3-x-1)", "1", "2", "1,324717957"), ("1/(1-x)", "1", "∞", "1"), ("abs(1/(x-1/2))", "0", "1", "0,5"), ("gamma(x)", "0", "1", "0"),
    ("x/(x-1)^2", "0", "2", "1"), ("1/x^1,0001", "0", "1", "0")])
def test_recusa_e_diz_onde(corpo, a, b, onde):
    r = _uma(corpo, a, b)
    assert r.valor is None and r.erro == f"a integral não existe: a expressão cresce sem limite em x = {onde}", r


@pytest.mark.parametrize("corpo, a, b, certo", [
    ("1/sqrt(x)", "0", "1", "2"), ("1/(sqrt(x)*(x+10^(-20)))", "0", "1", "31415926533.8979323846"), ("sin(x)/x", "0", "1", "0.946083070367183014941"), ("1/sqrt(1-x^2)", "0", "1", "1.57079632679489661923"),
    ("1/sqrt(abs(x-1/3))", "0", "1", "2.78769370053708617"), ("exp(-1/x)/x^2", "0", "1", "0.367879441171442321596"), ("1/(x+10^(-30))", "0", "1", "69.0775527898213705205"), ("se(x>1/2; 1/x; 0)", "0", "1", "0.693147180559945309417")])
def test_a_integral_que_existe_continua_respondendo(corpo, a, b, certo):
    r = _uma(corpo, a, b)
    assert r.preciso and abs(mpmath.mpf(r.preciso) - mpmath.mpf(certo)) <= mpmath.mpf("1e-9") * mpmath.mpf(certo), r


def _curva(expr, de, ate):
    r = calcular_formulas([("g", f"variavel: t\nde: {de}\nate: {ate}\ncurva: {expr}", "grafico")])[0]
    s = r.grafico["series"][0]
    return s["x"], s["y"], s.get("motivos", {})


@pytest.mark.parametrize("expr, de, ate, existe, certo", [
    ("integral(1/(x+t); x; 0; 1)", "-2", "1", lambda t: not -1 <= t <= 0, lambda t: mpmath.log(abs((1 + t) / t))),
    ("integral(1/(x-t)^2; x; 0; 1)", "-1", "2", lambda t: not 0 <= t <= 1, lambda t: 1 / (t - 1) - 1 / t),
    ("integral(1/(x^2+t^2); x; 0; ∞)", "-1", "1", lambda t: abs(t) > 1e-9, lambda t: mpmath.pi / 2 / abs(t)),
    ("integral(1/x^t; x; 0; 1)", "-1", "3", lambda t: t < 1, lambda t: 1 / (1 - t)), ("integral(1/(x-1)^t; x; 1; 2)", "0", "3", lambda t: t < 1, lambda t: 1 / (1 - t))])
def test_cada_ponto_do_grafico(expr, de, ate, existe, certo):
    xs, ys, motivos = _curva(expr, de, ate)
    assert len(xs) == 101
    for i, (t, y) in enumerate(zip(xs, ys)):
        if not existe(t):
            assert y is None and motivos[i] == "a integral não existe", (t, y, motivos.get(i))
        elif y is None:  # só onde a singularidade é forte demais para os algarismos da conta
            assert 0.8 < t < 1 and motivos[i] == "a integral não se confirma", (t, motivos.get(i))
        else:
            assert abs(y - certo(mpmath.mpf(repr(t)))) <= 1e-6 * abs(y), (t, y)


@pytest.mark.parametrize("expr, de, ate", [
    ("integral(1/(x^2-t); x; 0; 1)", "-1", "1"), ("integral(tan(x); x; 0; t)", "0", "3"), ("integral(1/x; x; t; 1)", "0", "1"), ("derivada(1/x; x; t)", "-1", "1"), ("derivada(abs(x); x; t)", "-1", "1"), ("lim(1/x; x; t)", "-1", "1"),
    ("sum(k; 1; 20; t^k/k)", "-1", "1"), ("root(t; 3)", "-1", "1"), ("g(t)", "-2", "1")])
def test_o_grafico_mostra_o_que_o_igual_responde(expr, de, ate):
    antes = [("f", "g(a) := integral(x^a; x; 0; 1) →")] if expr == "g(t)" else []
    r = calcular_formulas([*antes, ("g", f"variavel: t\nde: {de}\nate: {ate}\npontos: 13\ncurva: {expr}", "grafico")])[-1]
    s = r.grafico["series"][0]
    for t, y in zip(s["x"], s["y"]):
        q = calcular_formulas([*antes, ("t", f"t := {t!r}".replace(".", ",").replace("e-", "*10^-")), ("a", f"{expr} =")])[-1]
        assert (y is None) == (q.valor is None), (t, y, q)
        assert y is None or abs(mpmath.mpf(q.preciso) - y) <= 1e-9 * max(1, abs(y)), (t, y, q)
