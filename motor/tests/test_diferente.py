# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""`5!=` é o fatorial e o pedido do resultado, na tela e no texto. `a!=b` é recusado nos dois, e a mensagem ensina o ≠; o ≠ vem do menu ou de `<>`."""
import pytest

from mc_motor import dicas
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_regioes_latex


def _tela(tex):
    return calcular_regioes_latex([{"id": "a", "x": 0, "y": 0, "latex": "a:=2"}, {"id": "b", "x": 0, "y": 9, "latex": "b:=3"}, {"id": "c", "x": 0, "y": 18, "latex": tex}], None)["blocos"][2]


@pytest.mark.parametrize("tex, linear, valor", [
    ("5!=", "5! =", "120"), ("3!+5!=", "3! + 5! =", "126"), ("\\frac62!=", "(6 / 2)! =", "6"), ("5!=\\left\\lbrack \\%\\right\\rbrack ", "5! = [%]", "12000"), ("a\\ne b=", "a <> b =", "1"),
    ("a<>b=", "a <> b =", "1"), ("3!==6=", "3! == 6 =", "1"), ("3!\\ne6=", "3! <> 6 =", "0"), ("\\operatorname{resolver}\\left(x!=6;x;3\\right)=", "resolver(x! = 6; x; 3) =", None),
    ("5+-3=", "5 + -3 =", "2")])
def test_fatorial_e_igual_ou_o_sinal_do_menu(tex, linear, valor):
    r = _tela(tex)
    assert r["linear"] == linear and (valor is None or r["valor"] == valor), r


@pytest.mark.parametrize("tex", ["3!=4=", "a!=b=", "a!=b", "a!=-2=", "a!=\\frac{4}{2}=", "3!!=6=", "\\operatorname{se}\\left(a!=b;1;0\\right)=", "\\operatorname{resolver}\\left(\\operatorname{se}\\left(a!=b;x;0\\right)=6;x;3\\right)="])
def test_na_tela_a_comparacao_com_exclamacao_e_recusada_e_ensina(tex):
    r = _tela(tex)
    assert r["valor"] is None and dicas.DIFERENTE in r["erro"], r


@pytest.mark.parametrize("texto", ["a != b", "a != b =", "a!=3 =", "se(a != b; 1; 0) =", "3!! = 6 ="])
def test_no_texto_tambem(texto):
    r = calcular_formulas([("a", "a := 2"), ("b", "b := 3"), ("c", texto)])[-1]
    assert r.valor is None and dicas.DIFERENTE in r.erro, r


@pytest.mark.parametrize("texto, valor", [("5! =", "120"), ("5!=", "120"), ("a <> b =", "1"), ("se(a <> b; 1; 0) =", "1"), ("5+-3 =", "2"), ("5±3 =", "[8 | 2]")])
def test_no_texto_o_que_vale(texto, valor):
    assert calcular_formulas([("a", "a := 2"), ("b", "b := 3"), ("c", texto)])[-1].valor == valor
