# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Máximos e mínimos com o resolver: o cercado de perímetro 0,3 era recusado, e o de 0,5 respondia (derivar.py)."""
import math

import mpmath
import pytest

from mc_motor import calculo as C
from mc_motor import derivar
from mc_motor import linear as L


def ultima(*linhas):
    return C.calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


def certo(r, valor):
    assert r.valor is not None and abs(r.numero - valor) <= 1e-9 * abs(valor) and not r.aviso, (r.valor, r.erro, r.aviso, valor)


@pytest.mark.parametrize("p", "0,2 0,3 0,4 0,5 0,6 0,7 0,8 0,9 1 1,1 1,5 2,4 10".split())
def test_o_cercado_de_area_maxima(p):
    v = float(p.replace(",", "."))
    chute = str(round(v / 5, 4)).replace(".", ",")
    certo(ultima(f"A(x) := x*({p}-2*x)", f"resolver(derivada(A(x); x; x) = 0; x; {chute}) ="), v / 4)
    certo(ultima(f"P := {p} [m]", "A(x) := x*(P-2*x)", f"resolver(derivada(A(x); x; x) = 0; x; {chute} [m]) = [cm]"), v * 25)
    certo(ultima(f"A(x) := x*({p}-2*x)", "dA(x) := derivada(A(x); x; x)", f"resolver(dA(x) = 0; x; {chute}) ="), v / 4)


@pytest.mark.parametrize("linhas, valor", [
    (["f(x) := x^3-3*x+1", "resolver(derivada(f(x); x; x) = 0; x; 2) ="], 1), (["f(x) := x^3-3*x+1", "resolver(derivada(f(x); x; x) = 0; x; -2) ="], -1),
    (["V(x) := x*(30-2*x)^2", "resolver(derivada(V(x); x; x) = 0; x; 4) ="], 5), (["C(x) := 7/x+0,3*x", "resolver(derivada(C(x); x; x) = 0; x; 1) ="], math.sqrt(7 / 0.3)),
    (["D := 1000", "S := 50", "H := 2,5", "C(Q) := D/Q*S+Q/2*H", "resolver(derivada(C(Q); Q; Q) = 0; Q; 100) ="], 200),
    (["V := 330 [cm^3]", "A(r) := 2*π*r^2+2*V/r", "resolver(derivada(A(r); r; r) = 0; r; 3 [cm]) = [cm]"], (165 / math.pi) ** (1 / 3)),
    (["V_t := 12 [V]", "r_i := 0,5 [Ω]", "P(R) := V_t^2*R/(R+r_i)^2", "resolver(derivada(P(R); R; R) = 0; R; 1 [Ω]) ="], 0.5),
    (["f(x) := x*exp(-x/3)", "resolver(derivada(f(x); x; x) = 0; x; 1) ="], 3), (["f(x) := ln(x)/x", "resolver(derivada(f(x); x; x) = 0; x; 2) ="], math.e),
    (["f(x) := sqrt(x^2+9)+sqrt((10-x)^2+16)", "resolver(derivada(f(x); x; x) = 0; x; 3) ="], 30 / 7), (["s(t) := 5+20*t-4,9*t^2", "resolver(derivada(s(t); t; t) = 5; t; 1) ="], 15 / 9.8),
    (["y(x) := x^4-4*x^3", "resolver(derivada(derivada(y(x); x; x); x; x) = 0; x; 1,7) ="], 2), (["f(x) := x*(0,3-2*x)", "resolver(derivada(f(x); x; x) = 0; x; 0,075) ="], 0.075),
    (["a := 0,3", "f(x) := x*(a-2*x)", "a := 50", "x := 9", "resolver(derivada(f(x); x; x) = 0; x; 0,06) ="], 0.075),
    (["f(x) := x*(0,3-2*x)", "resolver(f(derivada(f(y); y; x)) = 0; x; 0,06) ="], 0.075), (["resolver(x^2 - 4 [m^2] = 0; x; 1 [m]) ="], 2)])
def test_maximos_e_minimos(linhas, valor):
    certo(ultima(*linhas), valor)


@pytest.mark.parametrize("f", ["x^3+x", "e^x", "1/x", "sqrt(x)+x", "x+sin(x)/2"])
def test_sem_ponto_critico_continua_recusada(f):
    r = ultima(f"f(x) := {f}", "resolver(derivada(f(x); x; x) = 0; x; 1) =")
    assert r.valor is None and "não convergiu" in r.erro, (r.valor, r.erro)


def test_a_raiz_so_da_conta_em_letras_nao_vale():
    """A derivada de ln(x) + x é 1/x + 1, que zera em −1, onde a função não existe."""
    for chute in ("-2", "-0,9", "1"):
        r = ultima("f(x) := ln(x)+x", f"resolver(derivada(f(x); x; x) = 0; x; {chute}) =")
        assert r.valor is None and r.erro, (chute, r.valor)


def test_unidade_diferente_de_zero_continua_recusada():
    r = ultima("resolver(x^2 - 4 [m^2] = 1; x; 1 [m]) =")
    assert r.valor is None and "não combinam" in f"{r.erro}{r.aviso}"


@pytest.mark.parametrize("f", ["x^5-3*x^2+7", "(x+1)/(x^2+2)", "x^(1/3)", "x^x", "2^(3*x)", "x^-2", "sin(3*x)*cos(x)", "tan(x/2)", "exp(-x^2)", "ln(x^2+1)", "log(x)", "sqrt(1+x^3)", "root(x+1; 5)", "sinh(x)-cosh(2*x)", "tanh(x)",
                               "asin(x/3)", "acos(x/3)", "atan(x^2)", "-(x-4)/x", "5-x/3", "(2-x)/(1-x^2)"])
def test_as_regras_contra_a_diferenca_central(f):
    amb = C.Ambiente()
    arvore = derivar._derivar(L.ler_expressao(f), "x", amb)
    for x in ("0.7", "1.3"):
        with mpmath.workdps(40):
            avalia = lambda no, t: mpmath.mpf(str(C.sp.N(C.avaliar(no, amb, {"x": C.U.pura(C.sp.Float(str(t), 40))}), 35)))  # noqa: E731
            central = mpmath.diff(lambda t: avalia(L.ler_expressao(f), t), mpmath.mpf(x), h=mpmath.mpf("1e-8"))
            assert abs(avalia(arvore, mpmath.mpf(x)) - central) < mpmath.mpf("1e-6") * (1 + abs(central)), (f, x)


GRAUS = "cos(40°)*x^3 - sin(40°)*x"


@pytest.mark.parametrize("linhas, valor", [
    ([f"derivada(max({GRAUS}; 0); x; 2) ="], lambda c, s: 12 * c - s), ([f"derivada(min({GRAUS}; 100); x; 2) ="], lambda c, s: 12 * c - s),
    ([f"derivada(max({GRAUS}; 0); x; -1/2) ="], lambda c, s: 3 * c / 4 - s), ([f"f(x) := max({GRAUS}; 0)", "derivada(f(x)^2; x; 2) ="], lambda c, s: 2 * (8 * c - 2 * s) * (12 * c - s)),
    ([f"derivada(max({GRAUS}; 5*x); x; -3) ="], lambda c, s: 5), (["derivada(max(4*cos(10°)*x^3 - 4*sin(10°)*x; 0*x); x; -3) + 1 ="], lambda c, s: 1),
    (["derivada(max(sqrt(3)*x^3 - sqrt(2)*x; 0); x; 2) ="], lambda c, s: 12 * mpmath.sqrt(3) - mpmath.sqrt(2)),
    (["f(x) := max(cos(40°)*x^3 - 2 [m^2]*x; 0 [m^3])", "derivada(f(x); x; 2 [m]) ="], lambda c, s: 12 * c - 2),
    (["g(z) := cos(40°)*z^3", "derivada(max(g(x) - x; min(x; 1)); x; 2) ="], lambda c, s: 12 * c - 1)])
def test_max_e_min_com_angulo_ou_raiz_nos_coeficientes(linhas, valor):
    """O SymPy fatorava números enormes para comparar os dois argumentos com x em letra, e a conta passava do tempo."""
    a = mpmath.radians(40)
    certo(ultima(*linhas), float(valor(mpmath.cos(a), mpmath.sin(a))))


@pytest.mark.parametrize("conta", ["derivada(max(x; x^2); x; 1) =", "derivada(max(x; 10*sign(x-2)); x; 2) =", f"derivada(max({GRAUS}; 0); x; 0) =", f"derivada(max({GRAUS}; 0); x; sqrt(tan(40°))) ="])
def test_no_bico_e_no_salto_do_max_nao_ha_derivada(conta):
    """No empate não há um ramo só. E o argumento menor no ponto pode saltar por cima do outro logo ao lado."""
    assert ultima(conta).valor is None


def test_o_max_que_a_folha_redefiniu():
    certo(ultima("max(a; b) := a", "derivada(max(x; x^2); x; 3) ="), 1)
