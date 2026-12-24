# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A prova de que não há polo num trecho, por intervalos (polos.py), e o gráfico da integral que não existe em parte dele. O zero do denominador pode estar em qualquer
lugar, encostado na ponta, sem troca de sinal ou dentro de um `se`: procurar por amostras sempre deixava um resto."""
import mpmath
import pytest

from mc_motor import calculo as C
from mc_motor import linear as L
from mc_motor import polos
from mc_motor.calculo import calcular_formulas


def _suspeitos(corpo, a, b, antes=()):
    amb = C.Ambiente()
    for nome, params, expr in antes:
        amb.nomes[nome] = nome, C._Funcao(params, L.ler_expressao(expr), C.Ambiente())
    with mpmath.workdps(40):
        return polos.suspeitos(C._conta_de_intervalos(amb, {}), L.ler_expressao(corpo), "x", mpmath.mpf(a), mpmath.mpf(b))


@pytest.mark.parametrize("corpo, a, b", [
    ("1/(1+x^2)", -5, 5), ("1/(2+sin(9*x))", 0, 7), ("1/(e^x-0,999)", 0, 1), ("1/((x-1)^2+0,0001)", 0, 3), ("se(x>1; 1/x; x)", 0, 3), ("1/abs(x+0,001)", 0, 1), ("tan(x)", 0, 1.57), ("1/max(x; 0,1)", -1, 1),
    ("floor(x)/(x+1)", 0, 4), ("1/sqrt(x+0,01)", 0, 1), ("1/ln(x+1,01)", 0, 1), ("x^(1/3)/(x^2+1)", -1, 1), ("1/cosh(x)", -3, 3)])
def test_prova_que_nao_ha_polo(corpo, a, b):
    assert _suspeitos(corpo, a, b) == []


@pytest.mark.parametrize("corpo, a, b, onde", [
    ("1/(e^x-1,0001)", 0, 1, ["0.0000999950003333"]), ("1/(e^x-2,718)", 0, 1, ["0.99989631572895"]), ("1/abs(cos(x))", 0, 3, ["1.5707963267949"]), ("se(x<1; 1; 1/(x-1)^2)", 0, 3, ["1"]), ("1/x", 0, 1, ["0"]), ("1/(x-1)", 0, 1, ["1"]),
    ("1/(cos(x)-0,5)^2", 0, 7, ["1.0471975511966", "5.2359877559830"]), ("1/(abs(x)-1)", -2, 2, ["-1", "1"]), ("ln(x)/(x+1)", 0, 1, ["0"])])
def test_nunca_deixa_um_polo_de_fora(corpo, a, b, onde):
    achados = _suspeitos(corpo, a, b)
    assert len(achados) == len(onde)
    for (p, q), c in zip(achados, onde):
        assert p - 1e-9 <= mpmath.mpf(c) <= q + 1e-9 and q - p < 1e-9, (p, q, c)


def test_polo_em_qualquer_lugar_do_trecho():
    """Quarenta lugares, inclusive a 10^-6 das pontas."""
    for k in range(0, 1000, 25):
        c = mpmath.mpf(k * k + 1) / 1_000_003
        (p, q), = _suspeitos(f"1/(x-{k * k + 1}/1000003)", 0, 1)
        assert p - 1e-12 <= c <= q + 1e-12


def test_do_que_nao_conhece_nao_afirma_nada():
    assert _suspeitos("zeta(x)/x", 1, 2) is None and _suspeitos("sum(k; 1; 3; 1/(x-k))", 0, 4) is None


@pytest.mark.parametrize("corpo, achados", [("e^(-x)/(e^(-x)-2,5)", 0), ("1/(x^2+0,1)", 0), ("se(x<-1; 1/x; x/(x^2+1))", 0), ("e^(-x)/abs(max(x;1,4)-0,5)", 0), ("1/(x-7)^2", 1), ("e^(-x)/(x-500)", 1), ("1/(x-10^5)^2", 1)])
def test_ate_o_infinito(corpo, achados):
    assert len(_suspeitos(corpo, 0, mpmath.inf)) == achados


def test_polo_que_volta_sempre_nao_tem_prova():
    assert _suspeitos("1/(2*sin(x)+1)", 0, mpmath.inf) is None


def test_funcao_da_folha():
    assert _suspeitos("h(x-1)", 0, 3, [("h", ("u",), "1/u")])[0][0] == pytest.approx(1, abs=1e-9)
    assert _suspeitos("h(x+1)", 0, 3, [("h", ("u",), "1/u")]) == []


def _curva(expr, de, ate, antes=()):
    r = calcular_formulas([*((f"p{i}", t) for i, t in enumerate(antes)), ("g", f"variavel: t\nde: {de}\nate: {ate}\ncurva: {expr}", "grafico")])[-1]
    s = r.grafico["series"][0]
    assert len(s["x"]) == 101
    return s["x"], s["y"]


E = 2.718281828459045


@pytest.mark.parametrize("expr, de, ate, existe", [
    ("integral(1/(e^x-t); x; 0; 1)", "0", "4", lambda t: not 1 <= t <= E), ("integral(1/(e^x-t); x; 0; 1)", "2,6", "2,8", lambda t: not 1 <= t <= E), ("integral(1/(e^x-t); x; 0; 1)", "0,98", "1,04", lambda t: not 1 <= t <= E),
    ("integral(1/(cos(x)-t); x; 0; 1)", "0", "2", lambda t: not 0.5403023058681398 <= t <= 1), ("integral(1/(e^x-e^t); x; 0; 1)", "-1", "2", lambda t: not 0 <= t <= 1), ("integral(1/abs(cos(x)); x; 0; t)", "0,1", "3", lambda t: t < 1.5707963267948966),
    ("integral(1/abs(e^x-t); x; 0; 1)", "0", "4", lambda t: not 1 <= t <= E), ("integral(1/ln(x+t); x; 1; 2)", "0", "3", lambda t: t > 0)])
def test_nenhum_numero_onde_a_integral_nao_existe(expr, de, ate, existe):
    xs, ys = _curva(expr, de, ate)
    assert [t for t, y in zip(xs, ys) if (y is not None) != existe(t)] == []


def test_dentro_de_um_se():
    r = calcular_formulas([("g", "variavel: t\nde: -1\nate: 4\npontos: 11\ncurva: integral(se(x < t; 1; 1/(x-t)^2); x; 0; 3)", "grafico")])[0].grafico["series"][0]
    assert [t for t, y in zip(r["x"], r["y"]) if (y is not None) != (not 0 <= t < 3)] == []
    assert r["y"][r["x"].index(3)] == 3  # em t = 3 só a ponta fica sem valor, e a área de 1 entre 0 e 3 é 3


def test_dentro_de_uma_funcao_da_folha():
    xs, ys = _curva("integral(h(e^x-t); x; 0; 1)", "0", "4", ["h(u) := 1/u"])
    assert [t for t, y in zip(xs, ys) if (y is not None) != (not 1 <= t <= E)] == []
