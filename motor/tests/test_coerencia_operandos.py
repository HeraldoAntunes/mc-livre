# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Referências independentes, exp(x) exp(-x) = 1 e (d/k) k = d."""
from decimal import Decimal

import pytest

from mc_motor.calculo import calcular_formulas


def folha(*exprs):
    return calcular_formulas([(f"r{i}", expr) for i, expr in enumerate(exprs)])


def conferir(r, esperado):
    assert r.preciso is not None and not r.erro and not r.aviso, r
    esperado = Decimal(esperado)
    assert abs(Decimal(r.preciso) - esperado) <= abs(esperado) * Decimal("1e-15"), r
    assert abs(Decimal(r.valor.replace(",", ".")) - esperado) <= abs(esperado) * Decimal("1e-9"), r


@pytest.mark.parametrize("identidade", [
    "exp(1)*exp(-1)", "exp(-1)*exp(1)", "exp(-1)*exp(2)/exp(1)",
    "(exp(1)*exp(-1))^3", "sqrt(7)*exp(-1)*exp(1)/sqrt(7)",
])
@pytest.mark.parametrize("p", [20, 40, 101, 210, 310])
@pytest.mark.parametrize("s", [-1, 1])
def test_mesmo_valor_em_toda_ocorrencia(identidade, p, s):
    r = folha(f"b := {identidade}", f"d := b-1+({s})*10^(-{p})", "c := 1/d",
              "b-1 =", "d =", "c =", "c*d =", "d/d =", "se(d>0;1;-1) =",
              f"d*10^{p} =", "u := d/d", "u+2 =", "1/(b-1) =", "3+4 =")
    for i, alvo in enumerate((0, f"{s}e-{p}", f"{s}e{p}", 1, 1, s, s, 1, 3), 3):
        conferir(r[i], alvo)
    assert r[12].valor is None and (r[12].erro or r[12].aviso)
    conferir(r[13], 7)


@pytest.mark.parametrize("expressao", [
    "b-1", "b+(-1)", "1-b", "(b+q)-1-q", "m(b)", "m(exp(1)*exp(-1))", "m(v_[1])",
])
def test_origem_em_funcao_vetor_e_redefinicao(expressao):
    r = folha("a := -1", "b := exp(1)*exp(a)", "q := 10^(-75)", "v := [b;2]",
              "m(t) := t-1", "a := 3", f"d := ({expressao})+q", "b := 8",
              "d =", "1/d =", "q/d =", "d/q =", "7*d/(2*q) =", "d^(-1)*q =")
    for v, alvo in zip(r[8:], ("1e-75", "1e75", 1, 1, "3.5", 1), strict=True):
        conferir(v, alvo)


def test_diferenca_nao_nula_preserva_sinal_e_escala():
    # exp(1) exp(-1+h) - 1 = exp(h) - 1, com primeiro termo h.
    r = folha("f(t) := exp(1)*exp(t-1)-1", "d := f(-10^(-125))", "d =",
              "d*10^125 =", "1/d =", "d/(2*d) =", "se(d<0;1;0) =")
    for v, alvo in zip(r[2:], ("-1e-125", -1, "-1e125", "0.5", 1), strict=True):
        conferir(v, alvo)
