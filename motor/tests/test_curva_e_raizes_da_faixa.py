# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Na curva, max(x) recebe o x de um ponto só: x/max(x) saía sempre 1, e na tabela saía certo. E raizes não responde um ponto em que a conta escrita tem 0^0."""
import pytest

from mc_motor.calculo import calcular_formulas

FAIXA = "variavel: x\nde: 1\nate: 4\npontos: 4"


def _grafico(curva, *antes, corpo=FAIXA, chave="curva"):
    r = calcular_formulas([*((str(k), a) for k, a in enumerate(antes)), ("g", f"{corpo}\n{chave}: {curva}", "grafico")])[-1]
    series = (r.grafico or {}).get("series") or []
    return [s["y"] for s in series], r.aviso or r.erro or ""


@pytest.mark.parametrize("curva, antes, conselho", [
    ("x/max(x)", (), "M := max(x)"), ("x - media(x)", (), "M := media(x)"), ("se(x > media(x); 1; 0)", (), "M := media(x)"), ("sum(x)", (), "M := sum(x)"), ("norma(x)", (), "M := norma(x)"),
    ("max(2*x + 1)", (), "M := max(2 * x + 1)"), ("(x; x/max(x))", (), "M := max(x)"), ("f(2*x + 1)", ("f(z) := z/max(z^2)",), "M := max((2 * x + 1)^2)"), ("integral(max(x)*t; t; 0; 1)", (), "M := max(x)"),
])
def test_a_curva_recusa_o_maior_de_um_ponto_so(curva, antes, conselho):
    series, aviso = _grafico(curva, *antes)
    assert not series and conselho in aviso


def test_com_a_variavel_em_faixa_tambem_e_a_saida_funciona():
    series, aviso = _grafico("x/max(x)", "x := 1..4", corpo="variavel: x")
    assert not series and "M := max(x)" in aviso
    assert _grafico("x/M", "x := 1..4", "M := max(x)", corpo="variavel: x") == ([[0.25, 0.5, 0.75, 1.0]], "")


@pytest.mark.parametrize("curva, antes, ys", [
    ("max(x; 2)", (), [2, 2, 3, 4]), ("max([x | 2])", (), [2, 2, 3, 4]), ("max(x*v)", ("v := [1 | 5]",), [5, 10, 15, 20]), ("x*max(u)", ("u := 1..4",), [4, 8, 12, 16]),
    ("f(x)", ("f(z) := max([z | 2])",), [2, 2, 3, 4]), ("abs(x)", (), [1, 2, 3, 4]), ("sum(k; 1; x; k)", (), [1, 3, 6, 10]), ("max(3)*x", (), [3, 6, 9, 12]),
])
def test_o_que_compara_valores_do_mesmo_ponto_vale(curva, antes, ys):
    assert _grafico(curva, *antes) == ([ys], "")


def test_na_superficie_tambem():
    r = calcular_formulas([("g", "superficie: x*max(y)\nvariavel: x\nde: 0\nate: 1\nvariavel_y: y\nde_y: 0\nate_y: 1\nmalha: 3", "grafico")])[-1]
    assert "M := max(y)" in r.aviso


def _um(*linhas):
    r = calcular_formulas([(str(k), l) for k, l in enumerate(linhas)])[-1]
    return r.valor or r.erro or r.aviso


@pytest.mark.parametrize("conta", ["(x - 3)^0*(x - 3)", "(x - 3)^0*(x - 3)*(x - 2)", "x^0*x", "sum(k; 0; 2; k*x^k)", "(x^2 - 9)^0*(x - 3)"])
def test_a_raiz_onde_a_conta_tem_0_elevado_a_0_e_recusada(conta):
    for linhas in ((f"raizes({conta}; x) =",), (f"raizes({conta}; x) ->",), (f"f(x) := {conta}", "raizes(f(x); x) =")):
        assert _um(*linhas) == "0^0 não tem valor definido"


@pytest.mark.parametrize("conta, certo", [("x^0 + x - 2", "[1;]"), ("(x - 3)^0*(x - 2)", "[2;]"), ("3^0*x - 2", "[2;]"), ("sum(k; 0; 2; (k + 1)*x^k) - 6", "[-1,666666667 | 1]")])
def test_o_expoente_zero_longe_da_raiz_nao_atrapalha(conta, certo):
    assert _um(f"raizes({conta}; x) =") == certo
