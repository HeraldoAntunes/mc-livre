# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Regressões do selo. Referências algébricas, vizinhos sem prova e resultados adulterados."""
import math

import pytest

from mc_motor import calculo as C, linear as L, selos


def folha(*linhas):
    return C.calcular_formulas([(str(i), f) for i, f in enumerate(linhas)])


def conferir(monkeypatch, linhas, alvo, unidade=None):
    mostrar = C._mostrar
    r = folha(*linhas)[-1]
    assert r.numero == pytest.approx(alvo, rel=1e-10, abs=1e-13) and r.unidade == unidade, r
    assert r.selo == "conferido", (linhas, r.valor, r.selo, r.erro, r.aviso)

    def adulterar(res, *a, **kw):
        mostrar(res, *a, **kw)
        if res.formula == linhas[-1]:
            # Até o texto e o valor interno concordam entre si, mas não com a prova.
            res.valor = res.preciso = "37"
            res.numero = 37

    monkeypatch.setattr(C, "_mostrar", adulterar)
    falso = folha(*linhas)[-1]
    assert falso.valor == "37" and falso.selo == selos.ALERTA


@pytest.mark.parametrize("linhas,alvo,unidade", [
    (["s(t) := 5*t^3-2*t", "v(t) := derivada(s(t);t;t)", "v(2) ="], 58, None),
    (["F(x) := integral(t^2;t;0;x)", "F(3) ="], 9, None),
    (["x := 7", "f(t) := x*t", "g(t) := derivada(f(t);t;t)", "x := 4", "f(t) := 5*t", "g(2) ="], 7, None),
    (["s(t) := 20 [m]+15 [m/s]*t-4,9 [m/s^2]*t^2", "v(t) := derivada(s(t);t;t)", "v(1 [s]) = [m/s]"], 5.2, "m/s"),
    (["F(x) := integral(x^2;x;0;x)", "F(3) ="], 9, None),
    (["V(a;b) := integral(a*t;t;0;b)", "V(3;2) ="], 6, None),
])
def test_funcao_da_folha(monkeypatch, linhas, alvo, unidade):
    conferir(monkeypatch, linhas, alvo, unidade)


def test_funcao_sem_prova():
    assert folha("F(x) := integral(1/(t-1);t;0;x)", "F(2) =")[-1].selo != "conferido"
    assert folha("v(t) := derivada(abs(t);t;t)", "v(0) =")[-1].selo != "conferido"
    assert folha("F(x) := integral(t;t;0;x)", "F(12 [°C]) =")[-1].selo != "conferido"


@pytest.mark.parametrize("linhas,alvo,unidade", [
    (["derivada(derivada(x^3;x;x);x;2) ="], 12, None),
    (["x := 11","derivada(derivada(x^4;x;x);x;3) ="], 108, None),
    (["s(t) := 5*t^3-2*t","v(t) := derivada(s(t);t;t)","a(t) := derivada(v(t);t;t)","a(2) ="], 60, None),
    (["s(t) := 20 [m]+15 [m/s]*t-4,9 [m/s^2]*t^2","v(t) := derivada(s(t);t;t)",
      "a(t) := derivada(v(t);t;t)","a(1 [s]) ="], -9.8, "m/s^2"),
])
def test_segunda_na_mesma_letra(monkeypatch, linhas, alvo, unidade):
    conferir(monkeypatch, linhas, alvo, unidade)


def test_segunda_com_ponto_transformado_ou_quina():
    for s in ("derivada(derivada(x^3;x;2*x);x;2) =", "derivada(derivada(abs(x);x;x);x;0) ="):
        assert folha(s)[0].selo != "conferido"


@pytest.mark.parametrize("intervalo,alvo", [
    ("-∞;∞", 1), ("-∞;1", (1+math.erf(1/math.sqrt(2)))/2),
    ("0;∞", 0.5), ("-1;1", math.erf(1/math.sqrt(2))),
])
def test_normal(monkeypatch, intervalo, alvo):
    conferir(monkeypatch, [f"integral(1/sqrt(2*π)*exp(-x^2/2);x;{intervalo}) ="], alvo)


def test_normal_sem_cauda_provada():
    for expr in ("exp(x^2/2)", "exp(-x^2/2)/(x-1)", "exp(-x^2/2)*cos(1000*x)"):
        linha = f"integral(1/sqrt(2*π)*{expr};x;-∞;∞) ="
        r=C.Resultado("r", linha)
        r.tipo_valor, r.preciso, r.valor = "real","1","1"
        assert not selos.conferir(L.ler_formula(linha),r,{})


@pytest.mark.parametrize("expr, alvo", [
    ("integral(sin(x)^2;x;0;2*π)", math.pi),
    ("integral(sin(x)^2;x;0;2*π)/(2*π)", 0.5),
    ("sqrt(integral(sin(x)^2;x;0;2*π)/(2*π))", math.sqrt(0.5)),
])
def test_periodo(monkeypatch,expr,alvo):
    conferir(monkeypatch,[expr+" ="],alvo)


def test_eficaz_em_volts(monkeypatch):
    conferir(monkeypatch,["Vp := 311 [V]", "f := 60 [Hz]",
             "sqrt(f*integral((Vp*sin(2*π*f*t))^2;t;0 [s];1/f)) ="], 311/math.sqrt(2), "V")


def test_periodo_nao_inteiro_nao_usa_media_fixa():
    expr = "integral(sin(t)^2;t;0;2*π+1) ="
    r=C.Resultado("r",expr)
    r.valor,r.preciso,r.tipo_valor = "3,141592654", str(math.pi), "real"
    assert not selos.conferir(L.ler_formula(expr),r,{})


@pytest.mark.parametrize("corpo,alvo", [("max(0;x-2)", 4.5), ("max(2-x;0)",2), ("max(x;4-x)", 16.5)])
def test_maximo_afim(monkeypatch,corpo,alvo):
    conferir(monkeypatch,[f"integral({corpo};x;0;5) ="],alvo)


def test_maximo_sem_particao():
    assert folha("integral(max(0;sin(x));x;0;5) =")[0].selo != "conferido"
    assert folha("derivada(max(0;x-2);x;2) =")[0].selo != "conferido"


@pytest.mark.parametrize("expr", ["derivada(x*exp(-x);x;1)", "derivada(cos(x);x;π)", "derivada(sin(x);x;π/2)"])
def test_zero_da_derivada(monkeypatch,expr):
    conferir(monkeypatch,[expr+" ="], 0)


@pytest.mark.parametrize("expr", ["derivada(x*exp(-x);x;1+10^(-35))", "derivada(sin(x);x;π/2+10^(-30))"])
def test_vizinho_nao_e_zero(expr):
    linha = expr+" ="
    r=C.Resultado("r", linha)
    r.tipo_valor, r.preciso, r.valor = "real","0","0"
    assert not selos.conferir(L.ler_formula(linha),r,{})


@pytest.mark.parametrize("expr,valor", [
    ("integral(integral(x*y;y;0;x);x;0;1)", 1/8),
    ("integral(integral(x*y;x;0;1);y;0;2)", 1),
    ("integral(integral(x*y;y;x;0);x;0;1)", -1/8),
    ("integral(integral(x^2+y^2;y;0;x);x;0;2)", 16/3),
])
def test_dupla_polinomial(monkeypatch,expr,valor):
    conferir(monkeypatch,[expr+" ="],valor)


@pytest.mark.parametrize("corpo", ["(x*y)/x", "1/(y-1/2)", "sin(x*y)", "sqrt(y)^2"])
def test_dupla_nao_cancela_furo(corpo):
    linha = "integral(integral("+corpo+";y;0;x);x;0;1) ="
    r=C.Resultado("r",linha)
    r.tipo_valor, r.preciso, r.valor = "real", "1", "1"
    assert not selos.conferir(L.ler_formula(linha), r, {})


@pytest.mark.parametrize("expr,alvo", [
    ("integral(4/(1+x^2);x;0;1)", math.pi),
    ("integral(1/sqrt(2*π)*exp(-x^2/2);x;-1;1)", math.erf(1/math.sqrt(2))),
    ("integral(3/(4+9*x^2);x;0;2/3)", math.pi/8),
])
def test_fator_em_quinze_casas(expr, alvo):
    linha = expr+" ="
    r,=C.calcular_formulas([("a",linha,"formula",{"casas":15})])
    assert r.selo == "conferido" and r.numero == pytest.approx(alvo,rel=1e-12),r
    r.preciso = "37"
    assert not selos.conferir(L.ler_formula(linha),r,{},{"casas":15})


def test_fator_com_polo_no_interior():
    linha = "integral(4/(1-x^2);x;0;2) ="
    r=C.Resultado("a",linha)
    r.tipo_valor, r.preciso, r.valor = "real", "1", "1"
    assert not selos.conferir(L.ler_formula(linha),r,{},{"casas":15})
