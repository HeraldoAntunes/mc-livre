# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A derivada que vale zero no ponto: derivada(ln(x)^2; x; 1) era recusada. O zero sai da expressão exata, e a derivada pequena de verdade continua com o valor dela."""
import math

import pytest

from mc_motor import calculo as C


def ultima(*linhas):
    return C.calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


@pytest.mark.parametrize("f, ponto", [("ln(x)^2", "1"), ("ln(x)^3", "1"), ("(ln(x)-1)^2", "e"), ("ln(x)^2*x", "1"), ("ln(x)^2+3", "1"), ("5*ln(2*x)^2", "1/2"), ("ln(x/3)^2", "3"), ("(x-1)*ln(x)", "1"), ("x*ln(x)", "e^-1"),
                                      ("x*ln(x)-x", "1"), ("ln(x)/x", "e"), ("ln(cos(x))", "0"), ("(1+x)^x", "0"), ("x*(0,3-2*x)", "0,075"), ("cos(x)", "0")])
def test_o_zero_sai_provado(f, ponto):
    r = ultima(f"derivada({f}; x; {ponto}) =")
    assert r.valor == "0" and not r.aviso, (r.valor, r.erro, r.aviso)


def test_com_unidade():
    r = ultima("V := 2 [m^3]", "f(x) := V*ln(x/V)^2", "derivada(f(x); x; V) =")
    assert r.valor == "0" and not r.erro


@pytest.mark.parametrize("f, ponto, certo", [("ln(x)^2+10^-30*x", "1", 1e-30), ("ln(x)^2+10^-45*x", "1", 1e-45), ("ln(x)^2+x/10^300", "1", 1e-300), ("ln(x)^2", "1+10^-20", 2e-20), ("ln(x)^2", "1+10^-40", 2e-40),
                                             ("x*(0,3-2*x)", "0,075+10^-35", -4e-35), ("10^-60*sin(x)", "0", 1e-60), ("(x-1)^2+(sin(10^-9)-10^-9)*x", "1", -1.6666666666666666e-28), ("x^x", "1", 1), ("x^x", "2", 4 + 4 * math.log(2))])
def test_a_pequena_de_verdade_nao_vira_zero(f, ponto, certo):
    r = ultima(f"derivada({f}; x; {ponto}) =")
    assert r.valor is not None and abs(r.numero - certo) <= 1e-9 * abs(certo), (r.valor, r.erro)


@pytest.mark.parametrize("f, ponto", [("abs(ln(x))", "1"), ("sqrt(ln(x)^2)", "1"), ("abs(x-1)^3+abs(x-1)", "1"), ("ln(x)^2", "0"), ("ln(x)^2", "-1"), ("1/ln(x)^2", "1"), ("(x-1)*sqrt(x-1)", "1"), ("acos(x)", "1")])
def test_a_que_nao_existe_continua_recusada(f, ponto):
    assert ultima(f"derivada({f}; x; {ponto}) =").valor is None


@pytest.mark.parametrize("derivada, certo", [("derivada(x^x; x; 2)", "4*(1 + ln(2))"), ("derivada(x^x; x; 1/2)", "sqrt(1/2)*(1 - ln(2))")])
def test_o_empate_com_a_derivada_provada_nao_responde_errado(derivada, certo):
    r = C.calcular_formulas([("s", f"s := {derivada}"), *((op, f"s {op} {certo} =") for op in ("<", ">", "==", "<>")), ("longe", f"s < {certo} + 10^(-16) =")])
    assert [q.valor in (None, v) for q, v in zip(r[1:5], ("0", "0", "1", "0"))] == [True] * 4, [q.valor for q in r]
    assert r[5].valor == "1"
