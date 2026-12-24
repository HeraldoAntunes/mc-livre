# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Oráculos de Pitágoras, identidades hiperbólicas, recíproco e d(ln x)/dx."""
from decimal import Decimal
from itertools import product

import pytest

from mc_motor import calculo as C


def folha(*f):
    return C.calcular_formulas([(str(i), expr) for i,expr in enumerate(f)])


def recusa(b):
    assert (b.valor,b.valor_latex,b.preciso,b.numero) == (None,)*4
    assert b.erro or b.aviso


@pytest.mark.parametrize("t", ["1", "2", "1/3", "-5/7"])
@pytest.mark.parametrize("op,ok", [("==", True),("<>",False),("<=",True),(">=",True),("<",False),(">",False)])
def test_comparar_na_folha_e_dentro_de_log(t,op,ok):
    a,b = (1,2) if ok else (2,1)
    expr=f"se(v{op}1;{a};{b})"
    v=folha(f"v := sin({t})^2+cos({t})^2", f"{expr} =", f"u := log(2;{expr})",
            "u+9 =", f"log(2;se(v{op}1;{b};{a})) =", "se(v-1==0;7;1/0) =",
            "se(v-1;log(2;1);8) =","se(v==1;1;0) =")
    assert v[1].valor=="1"
    recusa(v[2])
    recusa(v[3])
    assert [q.valor for q in v[4:]]==["1","7","8","1"]


@pytest.mark.parametrize("unidade", [
    "sin(1)^2+cos(1)^2", "cosh(1)^2-sinh(1)^2", "exp(2/7)*exp(-2/7)",
    "2*sin(1/2)^2+cos(1)", "sin(6)^2+cos(6)^2",
])
def test_divisor_e_inverso_conservam_origem(unidade):
    v=folha(f"b := {unidade}", "d := b-1", "p := -2", "g(t) := 1/t", "h(t) := t^p",
            "z := 1/d", "z+1 =", "d^(-1) =", "g(d) =", "h(b-1) =", f"0/(({unidade})-1) =",
            "v := [d;d+10^(-60)]", "1/v_[1] =", "v_[2]^(-1) =", "1/(d-10^(-60)) =",
            "se(d>0;1/d;3) =", "d =")
    for i in (5,6,7,8,9,10,12):
        recusa(v[i])
    assert Decimal(v[13].preciso)==Decimal("1e60")
    assert Decimal(v[14].preciso)==Decimal("-1e60")
    assert v[15].valor=="3" and v[16].numero==0


def test_comparacao_e_reciproco_nas_definicoes_anteriores():
    v=folha("t := 1", "a := sin(t)", "p(w) := se(a^2+w^2==1;2;1/0)",
            "inv(w) := w^(-1)", "f(x) := inv(x+a^2-1)", "t := 2",
            "p(cos(1)) =", "f(cos(1)^2) =", "log(2;p(cos(1))) =", "3+5 =")
    assert v[6].valor=="2"
    recusa(v[7])
    assert v[8].valor=="1" and v[9].valor=="8"


@pytest.mark.parametrize("sinal", ["+", "-"])
def test_deslocamentos_reais_nao_viram_zero(sinal):
    for p in (30,60,100,180):
        d=f"(b-1{sinal}10^(-{p}))"
        r=folha("b := sin(2)^2+cos(2)^2", f"1/{d} =", f"{d}^(-1) =", f"se({d}==0;1;0) =")
        for q in r[1:3]:
            assert Decimal(q.preciso)==Decimal(sinal+"1e"+str(p))
        assert r[-1].valor=="0"


def test_indefinicao_nao_produz_pontos_e_condicao_nao_vira_salto():
    curvas=["1/(sin(x)^2+cos(x)^2-1)", "se(sin(x)^2+cos(x)^2==1;3;7)",
            "1/(sin(1)^2+cos(1)^2-1)+x", "se(sin(x)^2+cos(x)^2<>1;1/0;x)"]
    for expr, sentido in product(curvas,[1,-1]):
        texto=f"variavel: x\nde: {-sentido}\nate: {sentido}\npontos: 22\ncurva: {expr}"
        g=C.calcular_formulas([("g",texto,"grafico")])[0]
        serie,=g.grafico['series']
        if expr.startswith("se"):
            assert serie['y']==([3]*22 if ";3;" in expr else serie['x'])
            assert serie['tracado']['trechos']==[[0,21]]
        else:
            assert serie['y']==[None]*22 and not serie['tracado']['trechos']


def test_reciproco_simbolico_e_identidade_em_potencia():
    r=folha("b := sin(1)^2+cos(1)^2","1/(b-1) ->", "(b-1)^(-1) ->",
            "se((b-1)^2==0;3;4) =", "b-1 =","1/(x-1) ->")
    recusa(r[1])
    recusa(r[2])
    assert r[3].valor=="3" and r[4].numero==0 and r[5].valor_latex


@pytest.mark.parametrize("d,limite", [
    ("cos(10^(-90))-1", "-2e180"),
    ("sqrt(1+10^(-220))-1","2e220"),
    ("exp(10^(-260))-1","1e260"),
])
def test_divisor_nao_racional_muito_pequeno(d,limite):
    for q in folha(f"1/({d}) =", f"({d})^(-1) ="):
        assert q.preciso and abs(Decimal(q.preciso)/Decimal(limite)-1)<Decimal("1e-16")


def test_precisao_insuficiente_nao_autoriza_um_numero_nem_uma_dependencia():
    r=folha("d := cos(10^(-800))-1","a := 1/d","a+2 =","d^(-1) =","2/3 =")
    for q in r[1:4]:
        recusa(q)
    assert r[-1].numero==pytest.approx(2/3)


def test_comparacoes_de_malha_reutilizam_referencia_sem_decidir_por_tolerancia(monkeypatch):
    # Uma quadratura repete comparações com a mesma constante de corte.
    import sympy as sp
    from mc_motor import dominio as D
    from mc_motor import unidades as U
    normal = D.sinal
    caras = []

    def observado(v):
        if v.is_Add and v.has(sp.Float):
            caras.append(v)
        return normal(v)

    monkeypatch.setattr(D, "sinal", observado)
    for expr in (sp.exp(-1), sp.sqrt(2), sp.pi / 4, sp.log(3)):
        for k in range(80):
            x = sp.Float(k, 80)/40
            esperado = float(x) < float(expr)
            assert bool(C._comparar("<", U.pura(x), U.pura(expr)).valor) == esperado
            assert bool(C._comparar(">", U.pura(expr), U.pura(x)).valor) == esperado
    assert len(caras) < 10
    # Amostra mais próxima que uma representação decimal curta. Não confundir
    # coincidência aproximada com prova matemática de igualdade.
    for precisao in (35, 80, 160):
        x = sp.Float(1, precisao)
        for sinal in (-1,1):
            y = 1 + sinal*sp.exp(-200)
            assert bool(C._comparar("<", U.pura(x), U.pura(y)).valor) == (sinal>0)
            assert not bool(C._comparar("==", U.pura(x), U.pura(y)).valor)


def test_intervalo_estreito_com_fronteiras_exponenciais_respeita_o_orcamento():
    # A distância entre as duas fronteiras é a área do pulso de altura 1.
    import time
    t = time.perf_counter()
    q, = folha("integral(se(x>exp(-1);se(x<exp(-0.9999);1;0);0);x;0;1) =")
    assert q.numero == pytest.approx(float(Decimal('-0.9999').exp()-Decimal(-1).exp()),rel=1e-12,abs=0)
    assert q.selo.startswith("⚠")
    assert time.perf_counter()-t < C.ORCAMENTO_NUMERICO / 2


@pytest.mark.parametrize("linhas, valor", [
    (("v1 := ln(6)*10^3", "v4 := derivada(sin(x);x;v1)", "v4 == 3 ="), "0"), (("v1 := ln(6)*10^3", "v4 := derivada(sin(x);x;v1)", "v4 < 3 ="), "1"), (("v1 := ln(6)*9*10^6", "v4 := derivada(sin(x);x;v1)", "se(v4 > 0; 1; 2) ="), "2"),
    (("a := 7*10^(-6)", "v2 := ln(9*10^6+1)*800", "v5 := 800^(1/3)-abs(v2-9*10^6)", "v6 := derivada(a*sin(x);x;v5/801)", "v6 == 3 ="), "0")])
def test_comparar_a_derivada_num_ponto_grande(linhas, valor):
    """O motor refaz a derivada, e o último algarismo dos 30 muda. Isso não são duas respostas para o mesmo ponto."""
    r = folha(*linhas)[-1]
    assert r.valor == valor and not r.erro, r
