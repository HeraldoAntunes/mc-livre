# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral de uma função da folha com `se`, abs ou max. O valor médio e o eficaz de uma onda quadrada, com v(t) definida acima, saíam "tempo esgotado": os cortes e a
forma rápida só enxergavam o `se` escrito na própria integral."""
import math
import time

import pytest

from mc_motor import calculo as C

ONDA = ["V_p := 10 [V]", "T := 20 [ms]", "ω := 2*π/T", "v(t) := V_p*sin(ω*t)"]
TRIANGULAR = "y(t) := se(t<T/2; 4*V_p*t/T-V_p; 3*V_p-4*V_p*t/T)"


def ultima(linhas):
    return C.calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


@pytest.mark.parametrize("linhas, certo", [
    (["P(t) := se(t < 8 [h]; 2 [kW]; se(t < 18 [h]; 5 [kW]; 3 [kW]))", "integral(P(t); t; 0 [h]; 24 [h]) = [kWh]"], 84),
    (["v(t) := se(t < 3; 12; 0)", "sqrt(integral(v(t)^2; t; 0; 10)/10) ="], 12 * math.sqrt(0.3)),
    (["L := 6 [m]", "M(x) := se(x < 2 [m]; 10 [kN]*x; 30 [kN*m] - 5 [kN]*x)", "integral(M(x); x; 0 [m]; L) = [kN*m^2]"], 60),
    ([*ONDA, "q(t) := se(t<0,3*T; V_p; 0 [V])", "1/T*integral(q(t); t; 0; T) = [V]"], 3),
    ([*ONDA, "w(t) := se(t<T/2; V_p; -V_p)", "1/T*integral(w(t); t; 0; T) = [V]"], 0),
    ([*ONDA, TRIANGULAR, "sqrt(1/T*integral(y(t)^2; t; 0; T)) = [V]"], 10 / math.sqrt(3)),
    ([*ONDA, TRIANGULAR, "1/T*integral(abs(y(t)); t; 0; T) = [V]"], 5),
    ([*ONDA, "sqrt(1/T*integral(max(v(t); 0 [V])^2; t; 0; T)) = [V]"], 5),
    ([*ONDA, "1/T*integral(se(v(t)>0 [V]; v(t); 0 [V]); t; 0; T) = [V]"], 10 / math.pi),
    ([*ONDA, "sqrt(1/T*integral((v(t)+V_p/3*sin(3*ω*t)+V_p/5*sin(5*ω*t))^2; t; 0; T)) = [V]"], math.sqrt((100 + 100 / 9 + 4) / 2)),
    (["A := 5", "n := 3", "T := 2*π", "f(t) := se(t<T/2; A; -A)", "2/T*integral(f(t)*sin(n*t); t; 0; T) ="], 20 / (3 * math.pi)),
    (["A := 5", "n := 3", "T := 2*π", "f(t) := se(t<T/2; A; -A)", "2/T*integral(f(t)*cos(n*t); t; 0; T) ="], 0),
    ([*ONDA, "w(t) := se(t<T/2; V_p; -V_p)", "2/T*integral(w(t)*sin(3*ω*t); t; 0; T) = [V]"], 40 / (3 * math.pi)),
    (["1/(2*π)*integral(max(max(sin(θ); sin(θ-2*π/3)); sin(θ+2*π/3)); θ; 0; 2*π) ="], 3 * math.sqrt(3) / (2 * math.pi)),
    ([*ONDA, "m(t) := max(v(t); 0 [V])", "1/T*integral(abs(m(t)); t; 0; 2*T) = [V]"], 20 / math.pi),
])
def test_medio_e_eficaz_respondem_em_poucos_segundos(linhas, certo):
    inicio = time.thread_time()
    r = ultima(linhas)
    assert r.valor is not None and abs(r.numero - certo) <= 1e-9 * max(1, abs(certo)), (r.valor, r.erro)
    assert time.thread_time() - inicio < 6  # medido: até 3 s, e quase todas abaixo de 1; antes, de 5 a 23 s


@pytest.mark.parametrize("linhas, certo", [
    (["a := 2", "f(x) := se(x<1; a; 5)", "a := 100", "integral(f(x); x; 0; 3) ="], 12),
    (["x := 7", "f(t) := se(t<1; x; 5)", "integral(f(x); x; 0; 3) ="], 17),
    (["f(t) := se(t<1; π; 0)", "π := 3", "integral(f(t); t; 0; 2) ="], math.pi),
    (["f(t) := se(t<1; sin(t); 0)", "sin(t) := 5", "integral(f(t); t; 0; 2) ="], 1 - math.cos(1)),
    (["abs(t) := t^2", "f(t) := se(t<3; abs(t-1); 0)", "integral(f(t); t; 0; 4) ="], 3),
    (["max(a; b) := se(a<b; a; b)", "integral(max(x; 1); x; 0; 2) ="], 1.5),
    (["f(a; b) := se(a<b; a; b)", "b := 1", "a := 50", "integral(f(b; a); a; 0; 2) ="], 1.5),
    (["f(a; b) := se(a<b; a; b)", "integral(f(x; 2-x); x; 0; 2) ="], 1),
    (["g(t) := se(t<1; 1; 2)", "f(t) := g(t+1)+g(t-1)", "g(t) := 100", "integral(f(t); t; 0; 3) ="], 10),
    (["k := 3", "f(t) := se(t<1; k; 0)", "k := 4", "g(t) := f(t)+se(t<2; k; 0)", "k := 5", "integral(g(t)+k; t; 0; 3) ="], 26),
])
def test_cada_funcao_fica_com_os_nomes_que_guardou(linhas, certo):
    r = ultima(linhas)
    assert r.valor is not None and abs(r.numero - certo) <= 1e-9 * abs(certo), (r.valor, r.erro)


@pytest.mark.parametrize("corpo, ate, onde", [("se(t<1; 1/(t-1); 0)", 2, "1"), ("se(t<1; 1/t; 2)", 2, "0"), ("se(t<1; 5; 1/(t-3))", 4, "3"), ("se(t<1; 5; 1/(t-3)^2)", 4, "3")])
def test_o_polo_dentro_de_um_ramo_e_recusado_com_a_razao(corpo, ate, onde):
    for linhas in ([f"integral({corpo}; t; 0; {ate}) ="], [f"f(t) := {corpo}", f"integral(f(t); t; 0; {ate}) ="]):
        r = ultima(linhas)
        assert r.valor is None and r.erro == f"a integral não existe: a expressão cresce sem limite em t = {onde}", (linhas, r.valor, r.erro)


@pytest.mark.parametrize("corpo, certo", [("se(t<1; 1/sqrt(t); 0)", 2), ("se(t<1; ln(1-t); 0)", -1), ("se(t<1; 5; 1/(t-0,5))", 5 + math.log(3)), ("se(abs(t-1)<0,1; 100; 1/(t-1)^2)", 38)])
def test_o_que_cresce_mas_tem_area_continua_respondendo(corpo, certo):
    r = ultima([f"f(t) := {corpo}", "integral(f(t); t; 0; 2) ="])
    assert r.valor is not None and abs(r.numero - certo) <= 1e-9 * abs(certo), (r.valor, r.erro)


@pytest.mark.parametrize("conta, certo", [("integral(1/x^3; x; (5*10^(-15)); 10) =", 2e28), ("integral(1/x^2; x; (8*10^(-35)); 1) =", 1.25e34), ("integral(1/(x+10^(-30)); x; 0; 1) =", 69.0775527898213)])
def test_o_polo_vizinho_nao_vira_area_que_nao_existe(conta, certo):
    """A conferência ao lado dos cortes é do polo dentro de um ramo. Fora dele, dizia que 1/x³ a partir de 5·10⁻¹⁵ não tem área."""
    r = C.calcular_formulas([("a", conta)])[0]
    assert r.valor is not None and abs(r.numero - certo) <= 1e-8 * certo, (r.valor, r.erro)
