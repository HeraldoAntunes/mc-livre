# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A derivada de uma derivada com o = (segunda.py), a raiz que zera na ponta da integral, a unidade no expoente e a temperatura que passou para kelvin: frente B do ataque à rc.25."""
import math

import pytest

from mc_motor.calculo import calcular_formulas

VIGA = ["L := 6 [m]", "q_0 := 12 [kN/m]", "E := 200 [GPa]", "J := 8000 [cm^4]", "y(x) := -q_0*x*(L^3-2*L*x^2+x^3)/(24*E*J)", "θ(x) := derivada(y(z); z; x)", "M(x) := E*J*derivada(θ(z); z; x)", "W(x) := derivada(M(z); z; x)"]


def ultima(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])[-1]


@pytest.mark.parametrize("linhas, certo", [
    (["derivada(derivada(x^3; x; x); x; 2) ="], 12), (["derivada(derivada(sin(x); x; x); x; 1) ="], -math.sin(1)), (["derivada(derivada(derivada(x^5; x; x); x; x); x; 1) ="], 60), (["derivada(derivada(ln(x); x; x); x; 2) ="], -0.25),
    (["s(t) := 5 [m/s^3]*t^3", "v(t) := derivada(s(t); t; t)", "a(t) := derivada(v(t); t; t)", "a(2 [s]) ="], 60), ([*VIGA, "M(3 [m]) = [kN*m]"], 54), ([*VIGA, "W(1 [m]) = [kN]"], 24), (["f(q) := derivada(q*x^2; x; 3)", "derivada(f(x); x; 1) ="], 6),
    (["f(q) := derivada(q*x^2; x; q)", "derivada(f(x); x; 2) ="], 8)])
def test_derivada_segunda(linhas, certo):
    r = ultima(*linhas)
    assert r.valor is not None and abs(r.numero - certo) < 1e-9 * abs(certo), (r.valor, r.erro)


@pytest.mark.parametrize("conta", ["derivada(derivada(abs(x)*x; x; x); x; 0) =", "derivada(derivada(sqrt(x); x; x); x; 0) =", "derivada(derivada(1/x; x; x); x; 0) ="])
def test_a_segunda_que_nao_existe_continua_recusada(conta):
    assert ultima(conta).valor is None


RAIOS = "0,05 0,1 0,15 0,2 0,3 0,4 0,5 0,6 0,8 1,1 1,2 1,7 2,4 7,3".split()


@pytest.mark.parametrize("R", RAIOS)
def test_a_raiz_que_zera_na_ponta(R):
    v = float(R.replace(",", "."))
    for conta, certo in ((f"integral(sqrt({R}^2 - x^2); x; 0; {R}) =", math.pi * v * v / 4), (f"integral(sqrt({R}-x); x; 0; {R}) =", 2 * v**1.5 / 3), (f"integral(sqrt(x-{R}); x; {R}; {R}+1) =", 2 / 3)):
        r = ultima(conta)
        assert r.valor is not None and abs(r.numero - certo) < 1e-8 * certo, (conta, r.erro)


@pytest.mark.parametrize("conta", ["integral(sqrt(0,3^2-x^2); x; 0; 0,31) =", "integral(sqrt(0,3^2-x^2); x; 0; 0,3000001) =", "integral(sqrt(-x); x; 0; 0,3) =", "integral(1/(0,3-x); x; 0; 0,3) ="])
def test_a_que_e_mesmo_complexa_ou_nao_existe_continua_recusada(conta):
    assert ultima(conta).valor is None


@pytest.mark.parametrize("texto, ensina", [("5*10^-1 [%] =", "(10^-1) [%] ou 10^(-1 [%])"), ("10^2 [°] =", "(10^2) [°] ou 10^(2 [°])"), ("10^2° =", "(10^2)° ou 10^(2°)"), ("2^3% =", "(2^3)% ou 2^(3%)"), ("10^-5 [m/s] =", "(10^-5) [m/s]")])
def test_a_unidade_depois_do_expoente(texto, ensina):
    r = ultima(texto)
    assert r.valor is None and r.erro.endswith(ensina), r.erro


def test_o_expoente_com_unidade_vai_e_volta():
    from mc_motor.escrita import linear
    from mc_motor.latex import ler_latex
    from mc_motor.linear import do_arquivo, ler_formula
    for t in (r"2^{30\degree}=", r"2^{8\%}=", r"10^{-1}\left\lbrack\%\right\rbrack=", r"10^{2}\degree=", r"2^{-3\%}="):
        assert ler_formula(linear(ler_latex(t))) == ler_latex(t)
    assert do_arquivo("2^30° =") == "2^(30°) =" and do_arquivo("e^-2% =") == "e^(-2%) ="  # como a tela gravava até a rc.24


def test_a_temperatura_que_passou_para_kelvin():
    antes = ["T1 := 80 [°C]", "T2 := 20 [°C]", "Tm := (T1 + T2)/2"]
    assert "T - 0 [°C] = [Δ°C]" in ultima(*antes, "Tm = [°C]").aviso
    assert ultima(*antes, "Tm - 0 [°C] = [Δ°C]").valor == "50"


CORTE = ["L := 6 [m]", "q_0 := 12 [kN/m]", "q(x) := q_0*x/L", "R := 12 [kN]", "V(x) := R - integral(q(s); s; 0; x)", "M(x) := R*x - integral(q(s)*(x-s); s; 0; x)"]


@pytest.mark.parametrize("linhas, certo", [
    (["derivada(integral(t^2; t; 0; x); x; 2) ="], 4), (["F(x) := integral(cos(t); t; 0; x)", "derivada(F(x); x; 1) ="], math.cos(1)), (["derivada(integral(sin(t); t; x; x^2); x; 1,5) ="], 3 * math.sin(2.25) - math.sin(1.5)),
    ([*CORTE, "derivada(V(x); x; 3 [m]) = [kN/m]"], -6), ([*CORTE, "derivada(M(x); x; 3 [m]) = [kN]"], 3), (["derivada(x*integral(exp(-t^2); t; 0; x); x; 1) ="], 0.746824132812427 + math.exp(-1)),
    (["derivada(integral(x*t; t; 0; 1); x; 2) ="], 0.5), (["integral(derivada(x^3; x; x); x; 0; 2) ="], 8), (["f(x) := sin(x)", "integral(derivada(f(u); u; x)*x; x; 0; 2) ="], 2 * math.sin(2) + math.cos(2) - 1)])
def test_derivada_e_integral_uma_dentro_da_outra(linhas, certo):
    """A força cortante é a derivada do momento, e a carga, a do cortante."""
    r = ultima(*linhas)
    assert r.valor is not None and abs(r.numero - certo) < 1e-8 * abs(certo), (r.valor, r.erro)


def test_o_polo_no_caminho_continua_recusado():
    assert ultima("derivada(integral(1/(t-2); t; 0; x); x; 3) =").valor is None
