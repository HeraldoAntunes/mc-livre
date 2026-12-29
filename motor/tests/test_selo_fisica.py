# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Áreas e velocidades em SI, raízes da derivada e primitivas de potência."""
from copy import copy

import pytest

from mc_motor import calculo as C, linear as L, selos


def folha(*linhas):
    return C.calcular_formulas([(str(i), s) for i, s in enumerate(linhas)])


@pytest.mark.parametrize("linhas,esperado,unidade", [
    (["F(x) := 5 [N/m]*x", "integral(F(x);x;0 [m];2 [m])+3 [J] ="], 13, "J"),
    (["s(t) := 5 [m/s^2]*t^2+2 [m/s]*t", "2 [kg]*derivada(s(t);t;3 [s]) ="], 64, "kg*m/s"),
    (["F := 3 [N]", "F*integral(x;x;0;2) ="], 6, "N"),
    (["F := 3 [kN]", "F*integral(x;x;0;2) = [N]"], 6000, "N"),
    (["k := 5 [N/m]", "F(x) := k*x", "k := 6 [s]", "integral(F(x);x;0 [m];200 [cm])+3000 [mJ] = [kJ]"], 0.013, "kJ"),
    (["A := integral(x;x;0 [m];2 [m])", "integral(t;t;0 [s];2 [s])/A ="], 1, "s^2/m^2"),
    (["F := 3 [N]", "F := 7 [m]", "F*integral(t;t;0;2) = [cm]"], 1400, "cm"),
    (["integral(x;x;0 [m];2 [m])+100 [cm^2] = [cm^2]"], 20100, "cm^2"),
    (["sqrt(2*integral(x;x;0 [m];2 [m])) ="], 2, "m"),
    (["integral(2 [m/s];t;0 [s];4 [s])-1 [m] ="], 7, "m"),
])
def test_composicao_si(linhas,esperado,unidade):
    r = folha(*linhas)[-1]
    assert r.numero == pytest.approx(esperado) and r.unidade == unidade, (r.valor,r.unidade,r.erro)
    assert r.selo == "conferido", (r.formula,r.selo)


@pytest.mark.parametrize("expr", [
    "integral(x;x;0 [m];2 [m])+3 [s]", "3 [kg]+integral(t;t;0;1)",
    "integral(x;x;0;2)*20 [°C]", "integral(x;x;0;2)*32 [°F]",
    "integral(x;x;0;2)*3 [J/°C]", "integral(1/x;x;1;∞)*2 [N]",
    "integral(1/x;x;-1;1)*1 [kg]", "integral(sin(x)/x;x;0;∞)*2 [N]",
    "integral(x;x;0;2)*2 [°]", "integral(x;x;0;2)*2 [m] / 0 [s]",
])
def test_sem_cerco_ou_dimensao_segura(expr):
    r, = folha(expr+" =")
    assert r.selo != "conferido", r


def test_a_mesma_dimensao_nao_autoriza_trocar_a_unidade_exibida():
    f = "integral(x;x;0;2)*3 [N] ="
    r, = folha(f)
    assert r.selo == "conferido"
    for nome in ("s", "kN", "kg*m/s^2", None):
        falso = copy(r)
        falso.unidade = nome
        assert not selos.conferir(L.ler_formula(f), falso, {})


@pytest.mark.parametrize("expr,esperado", [
    ("resolver(derivada(x*(30-2*x)^2;x;t)=0;t;4)",5),
    ("resolver(derivada(x*(30-2*x)^2;x;t)=0;t;16)",15),
    ("resolver(derivada(x^3-6*x;x;t)=0;t;1)",2**0.5),
    ("integral(x^1,5;x;0;4)",12.8),
    ("integral((2*x+1)^(3/2);x;-1/2;4)",243/5),
    ("integral(x^(1/3);x;8;0)",-12),
])
def test_isolamento_e_potencias(expr,esperado):
    r, = folha(expr+" =")
    assert r.numero == pytest.approx(esperado), r
    assert r.selo == "conferido", r


def test_extremo_com_funcao_da_folha():
    _, r = folha("f(x) := x*(30-2*x)^2", "resolver(derivada(f(t);t;x)=0;x;4) =")
    assert r.valor == "5" and r.selo == "conferido", r


@pytest.mark.parametrize("expr", [
    "integral(x^1,5;x;-1;4)", "integral((x^2-1)^(3/2);x;-2;2)",
    "resolver(derivada(1/(x-1);x;t)=0;t;3)",
])
def test_nao_provar_por_amostra(expr):
    r=C.Resultado("a",expr+" =")
    r.tipo_valor,r.valor,r.preciso,r.numero = "real","1","1",1
    assert not selos.conferir(L.ler_formula(r.formula),r,{})


def test_duas_raizes_na_mesma_casa_nao_identificam_o_extremo():
    # A derivada é (x-1)*(x-1,1). Ambas as raízes aparecem como 1 sem decimais.
    expr = "resolver(derivada(x^3/3-1,05*x^2+1,1*x;x;t)=0;t;0,97) ="
    r = C.Resultado("r", expr)
    r.valor, r.preciso, r.tipo_valor = "1", "1", "real"
    arvore = L.ler_formula(expr)
    assert selos.conferir(arvore, r, {})
    assert not selos.conferir(arvore, r, {}, {"casas": 0, "notacao":"fixa"})
    r.preciso = "1.1"
    assert not selos.conferir(arvore, r, {})


def test_unidade_de_saida_e_prefixo_da_notacao():
    expr = "integral(x;x;0;2)*3000 [N] ="
    r, = C.calcular_formulas([("r",expr,"formula",{"notacao":"engenharia"})])
    assert (r.valor, r.unidade, r.selo) == ("6","kN","conferido")


def test_nome_absoluto_e_fator_angular_nao_sao_escalas_lineares_racionais():
    a,b,c,d=folha("T := 25 [°C]", "T*integral(x;x;0;1) =",
                  "angulo := 30 [°]", "angulo*integral(x;x;0;1) =")
    assert b.selo != "conferido" and d.selo != "conferido"


def test_dimensao_invalida_nao_ganha_selo_mesmo_com_numero_plantado():
    for lado in ["1 [s]+integral(x;x;0 [m];2 [m])", "integral(x;x;0 [m];2 [s])+1 [m^2]"]:
        f = lado+" ="
        r = C.Resultado("r", f)
        r.tipo_valor, r.valor, r.preciso, r.numero, r.unidade = "real","3","3",3,"m^2"
        assert not selos.conferir(L.ler_formula(f),r,{})
