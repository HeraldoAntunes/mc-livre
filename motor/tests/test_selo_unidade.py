# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O selo da integral e da derivada com unidade, com nomes e com funções da folha: a viga com carga triangular dava 36 kN, certo, e saía "não conferido"."""
import copy
import math

import mpmath as mp
import pytest

from mc_motor import linear as L
from mc_motor import selos
from mc_motor.calculo import calcular_formulas

VIGA = ["L := 6 [m]", "q_0 := 12 [kN/m]", "q(x) := q_0*x/L", "E := 200 [GPa]", "J := 8000 [cm^4]", "M(x) := 12 [kN]*x - q_0*x^3/(6*L)"]
MOVE = ["v_0 := 10 [m/s]", "a := 2 [m/s^2]", "v(t) := v_0 + a*t", "m := 2 [kg]", "k := 50 [N/m]", "τ := 0,5 [s]", "P := 1,2 [kW]", "V_m := 311 [V]", "R := 10 [Ω]", "ω := 377 [rad/s]"]
GAS = ["n := 2 [mol]", "p_0 := 100 [kPa]", "V_1 := 0,02 [m^3]", "c := 4,18 [kJ/(kg*K)]", "ρ := 1000 [kg/m^3]", "g_0 := 9,81 [m/s^2]", "h := 3 [m]", "b := 80 [cm]"]
# (linhas antes, conta, integrando em unidades de base, de, até, quanto vale 1 da unidade mostrada)
CONTAS = [(VIGA, *c) for c in [
    ("q(x); x; 0 [m]; L) = [kN]", lambda x: 2000 * x, 0, 6, 1e3), ("q(x); x; 0; L) = [kN]", lambda x: 2000 * x, 0, 6, 1e3), ("q(x)*x; x; 0; L) = [kN*m]", lambda x: 2000 * x * x, 0, 6, 1e3),
    ("q_0; x; 0; L) = [kN]", lambda x: 12000, 0, 6, 1e3), ("q_0*(1-x/L); x; 0; L) = [kN]", lambda x: 12000 * (1 - x / 6), 0, 6, 1e3), ("q(x); x; 1 [m]; 4 [m]) = [N]", lambda x: 2000 * x, 1, 4, 1),
    ("q_0*(x/L)^2; x; 0; L) = [kN]", lambda x: 12000 * (x / 6) ** 2, 0, 6, 1e3), ("M(x); x; 0; L) = [kN*m^2]", lambda x: 12000 * x - 12000 * x**3 / 36, 0, 6, 1e3), ("M(x)*x; x; 0; L) = [kN*m^3]", lambda x: (12000 * x - 12000 * x**3 / 36) * x, 0, 6, 1e3),
    ("M(x)/(E*J); x; 0; L) =", lambda x: (12000 * x - 12000 * x**3 / 36) / 1.6e7, 0, 6, 1), ("q_0*sin(π*x/L); x; 0; L) = [kN]", lambda x: 12000 * mp.sin(mp.pi * x / 6), 0, 6, 1e3), ("q(x); x; 0; 300 [cm]) = [kN]", lambda x: 2000 * x, 0, 3, 1e3),
    ("(q_0*x-q_0*x^2/L); x; 0; L) = [kN*m]", lambda x: 12000 * (x - x * x / 6), 0, 6, 1e3), ("q(x)*(L-x); x; 0; L) = [kN*m]", lambda x: 2000 * x * (6 - x), 0, 6, 1e3), ("x^2; x; 0 [cm]; 20 [cm]) = [cm^3]", lambda x: x * x, 0, 0.2, 1e-6),
    ("15 [cm]*y^2; y; -20 [cm]; 20 [cm]) = [cm^4]", lambda y: 0.15 * y * y, -0.2, 0.2, 1e-8), ("q_0*exp(-x/L); x; 0; L) = [kN]", lambda x: 12000 * mp.exp(-x / 6), 0, 6, 1e3)]] + [(MOVE, *c) for c in [
    ("v(t); t; 0 [s]; 5 [s]) = [m]", lambda t: 10 + 2 * t, 0, 5, 1), ("v(t); t; 0; 5 [s]) =", lambda t: 10 + 2 * t, 0, 5, 1), ("a*t; t; 0; 4 [s]) = [m]", lambda t: 2 * t, 0, 4, 1), ("v(t); t; 1 [s]; 3 [s]) = [cm]", lambda t: 10 + 2 * t, 1, 3, 1e-2),
    ("k*x; x; 0; 20 [cm]) = [J]", lambda x: 50 * x, 0, 0.2, 1), ("m*a; x; 0; 3 [m]) = [J]", lambda x: 4, 0, 3, 1), ("m*v(t)*a; t; 0; 5 [s]) = [J]", lambda t: 4 * (10 + 2 * t), 0, 5, 1), ("P; t; 0; 2 [h]) = [kWh]", lambda t: 1200, 0, 7200, 3.6e6),
    ("P*exp(-t/τ); t; 0; 1 [s]) = [J]", lambda t: 1200 * mp.exp(-2 * t), 0, 1, 1), ("v_0*exp(-t/τ); t; 0; τ) = [m]", lambda t: 10 * mp.exp(-2 * t), 0, 0.5, 1), ("V_m*sin(ω*t); t; 0; 8 [ms]) = [V*s]", lambda t: 311 * mp.sin(377 * t), 0, 0.008, 1),
    ("V_m*sin(ω*t)/R; t; 0; 5 [ms]) = [mA*s]", lambda t: 31.1 * mp.sin(377 * t), 0, 0.005, 1e-3), ("(V_m*sin(ω*t))^2/R; t; 0; 1 [s]/60) = [J]", lambda t: (311 * mp.sin(377 * t)) ** 2 / 10, 0, mp.mpf(1) / 60, 1), ("3 [N/s^2]*t^2; t; 0; 2 [s]) = [N*s]", lambda t: 3 * t * t, 0, 2, 1),
    ("5 [A]*t/(2 [s]); t; 0; 2 [s]) = [C]", lambda t: 2.5 * t, 0, 2, 1), ("v_0-a*t; t; 0; 5 [s]) = [m]", lambda t: 10 - 2 * t, 0, 5, 1), ("v(t)^2; t; 0; 2 [s]) =", lambda t: (10 + 2 * t) ** 2, 0, 2, 1)]] + [(GAS, *c) for c in [
    ("p_0; V; V_1; 3*V_1) = [kJ]", lambda V: 1e5, 0.02, 0.06, 1e3), ("p_0*V_1/V; V; V_1; 3*V_1) = [kJ]", lambda V: 2000 / V, 0.02, 0.06, 1e3), ("p_0*V_1/V; V; V_1; 2*V_1) = [J]", lambda V: 2000 / V, 0.02, 0.04, 1), ("c; T; 300 [K]; 350 [K]) = [kJ/kg]", lambda T: 4180, 300, 350, 1e3),
    ("ρ*g_0*y; y; 0; h) = [kN/m]", lambda y: 9810 * y, 0, 3, 1e3), ("ρ*g_0*y*b; y; 0; h) = [kN]", lambda y: 7848 * y, 0, 3, 1e3), ("ρ*g_0*(h-y)*y; y; 0; h) = [kN]", lambda y: 9810 * (3 - y) * y, 0, 3, 1e3), ("2*π*r; r; 0; b) = [m^2]", lambda r: 2 * mp.pi * r, 0, 0.8, 1),
    ("π*(b*z/h)^2; z; 0; h) = [m^3]", lambda z: mp.pi * (0.8 * z / 3) ** 2, 0, 3, 1), ("1/r; r; 5 [cm]; 8 [cm]) =", lambda r: 1 / r, 0.05, 0.08, 1), ("ρ*g_0; z; 0; h) = [bar]", lambda z: 9810, 0, 3, 1e5), ("g_0*(6371 [km]/r)^2; r; 6371 [km]; 7371 [km]) = [MJ/kg]", lambda r: 9.81 * (6.371e6 / r) ** 2, 6.371e6, 7.371e6, 1e6),
    ("(1 [kJ/(kg*K)]+0,0002 [kJ/(kg*K^2)]*T); T; 300 [K]; 500 [K]) = [kJ/kg]", lambda T: 1000 + 0.2 * T, 300, 500, 1e3), ("n*8,314 [J/(mol*K)]; T; 300 [K]; 400 [K]) = [J]", lambda T: 16.628, 300, 400, 1), ("sqrt(2*g_0*y); y; 1 [m]; 2 [m]) =", lambda y: mp.sqrt(19.62 * y), 1, 2, 1),
    ("p_0/(1+V/V_1); V; V_1; 2*V_1) = [J]", lambda V: 1e5 / (1 + V / 0.02), 0.02, 0.04, 1)]]


def test_cinquenta_integrais_de_aula():
    """Todas certas contra uma conta independente; quase todas com selo; e nenhuma com selo depois de o valor ser adulterado."""
    assert len(CONTAS) == 50
    selados = 0
    for antes, conta, f, de, ate, unidade in CONTAS:
        r = calcular_formulas([(str(i), x) for i, x in enumerate([*antes, "integral(" + conta])])[-1]
        certo = mp.quad(f, [mp.mpf(de), mp.mpf(ate)]) / unidade
        assert r.valor is not None and abs(r.numero - certo) <= 1e-9 * abs(certo), (conta, r.valor, r.erro, certo)
        selados += r.selo == "conferido"
    assert selados >= 45, selados


def _folha(antes, conta):
    from mc_motor import calculo as C
    amb = C.Ambiente()
    guardado = {}
    original = selos.marcar

    def espia(r, no, origens, definidos, opcoes=None):
        guardado["ultimo"] = r, no, set(origens), dict(definidos), opcoes
        return original(r, no, origens, definidos, opcoes)
    selos.marcar = espia
    try:
        calcular_formulas([(str(i), x) for i, x in enumerate([*antes, conta])])
    finally:
        selos.marcar = original
    return guardado["ultimo"], amb


def test_valor_adulterado_nao_ganha_selo():
    from decimal import Decimal, getcontext
    getcontext().prec = 40
    for antes, conta, *_resto in CONTAS:
        (r, no, origens, definidos, opcoes), _amb = _folha(antes, "integral(" + conta)
        for fator in ("1.000001", "0.9999999", "-1", "1000", "0.001", "1.00000000001"):
            falso = copy.copy(r)
            falso.preciso = str(Decimal(r.preciso) * Decimal(fator))
            assert selos.conferir(no, falso, definidos, opcoes, origens) is False, (conta, fator)
        falso = copy.copy(r)
        falso.unidade = "Gm"
        assert selos.conferir(no, falso, definidos, opcoes, origens) is False, conta


def test_o_aviso_nao_se_espalha_do_valor_conferido():
    r = calcular_formulas([(str(i), x) for i, x in enumerate([*VIGA, "F := integral(q(x); x; 0; L)", "F/2 = [kN]", "G := integral(abs(x-3 [m])*1 [N/m^2]; x; 0; L)", "2*G ="])])
    # Antes ALERTA em G e 2*G. Com a divisão exata em x=3 m, G é a soma dos triângulos.
    assert [q.selo for q in r[-4:]] == ["conferido", None, "conferido", None]
    assert [q.numero for q in r[-2:]] == [9, 18]
    v = calcular_formulas([("g", "G := integral(abs(sin(x));x;0;1)"), ("r", "2*G =")])
    assert [q.selo for q in v] == [selos.ALERTA, selos.ALERTA]


@pytest.mark.parametrize("linhas,alvo", [
    (["G := integral(abs(x-3); x; 0; 6)", "integral(G*x; x; 0; 1) ="], 4.5),
    (["f(x) := abs(x-1 [m])", "integral(f(x); x; 0; 2 [m]) ="], 1),
])
def test_modulo_afim_com_origem_provada(linhas, alvo):
    # Antes ALERTA. O módulo é afim por trechos e a unidade já foi conferida.
    r = calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]
    assert r.selo == "conferido" and r.numero == alvo


@pytest.mark.parametrize("linhas", [["G := integral(abs(sin(x)); x; 0; 6)", "integral(G*x; x; 0; 1) ="], ["T_1 := 20 [°C]", "integral(T_1*x; x; 0; 1) ="], ["f(x) := abs(sin(x/(1 [m])))", "integral(f(x); x; 0; 2 [m]) ="],
                                    ["f(t) := integral(abs(x); x; 0; t)", "integral(f(t); t; 0; 1) ="], ["v := [1; 2]", "integral(v_[1]*x; x; 0; 1) ="]])
def test_o_que_nao_se_prova_segue_sem_selo(linhas):
    assert calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1].selo != "conferido"


def test_o_nome_da_folha_igual_ao_da_variavel_nao_entra():
    r = calcular_formulas([("a", "x := 100"), ("f", "f(u) := u*x"), ("b", "integral(x; x; 0; 2) ="), ("c", "integral(f(x); x; 0; 2) =")])
    assert (r[2].valor, r[2].selo, r[3].valor) == ("2", "conferido", "200") and math.isclose(r[3].numero, 200)
