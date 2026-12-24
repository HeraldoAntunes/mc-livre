# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Leitor do texto linear: gramática fechada, número exato, precedência."""
from fractions import Fraction

import pytest

from mc_motor import linear as L
from mc_motor.calculo import calcular_formulas


def _valor(texto):
    return calcular_formulas([("b", texto)])[0]


def test_numero_digitado_fica_exato():
    no = L.ler_formula("x := 2,675")
    assert no.expr == L.Numero("2,675", Fraction(2675, 1000))
    assert L.ler_formula("x := 1,5e3").expr.valor == 1500


@pytest.mark.parametrize("texto, esperado", [
    ("2 + 3*4 =", "14"), ("(2 + 3)*4 =", "20"), ("2^3^2 =", "512"), ("-2^2 =", "-4"),
    ("2*-3 =", "-6"), ("10/4 =", "2,5"), ("1/3 =", "0,3333333333"), ("2/3 =", "0,6666666667"),
    ("2·3 =", "6"), ("7 − 2 =", "5"), ("sqrt(16) =", "4"), ("log(1000) =", "3"), ("log(8; 2) =", "3"),
    ("abs(-3) =", "3"), ("0,1 + 0,2 =", "0,3"), ("1e20 =", "1e20"), ("1e-9 =", "1e-9"),
])
def test_contas(texto, esperado):
    r = _valor(texto)
    assert r.erro is None and r.valor == esperado


def test_nomes_com_subscrito_e_gregos():
    r = calcular_formulas([("a", "V_{out} := 3"), ("b", "V_out ="), ("c", "α_1 := 2"), ("d", "α_1*π =")])
    assert r[1].valor == "3"
    assert r[3].valor == "6,283185307"


@pytest.mark.parametrize("texto", [
    "__import__('os') =", "x := os.system", "eval(1) =", "x := 1; y := 2", "x := 'a'", "x := [V",
    "x := 1 2", "f(1) := 2", "f(x; x) := 1",
])
def test_recusa_o_que_nao_esta_na_gramatica(texto):
    r = _valor(texto)
    assert r.valor is None and (r.erro or r.aviso)


def test_sem_definir_nem_pedir_e_escrita_livre():
    # sem := e sem =, não calcula e não avisa (antes: "falta :=...")
    r = _valor("2 + 2")
    assert r.tipo == "livre" and r.valor is None and r.erro is None and r.aviso is None


def test_limites():
    with pytest.raises(L.ErroDeLeitura):
        L.ler_formula("x := " + "(" * 300 + "1" + ")" * 300)
    with pytest.raises(L.ErroDeLeitura):
        L.ler_formula("x := " + "1+" * 6000 + "1")
