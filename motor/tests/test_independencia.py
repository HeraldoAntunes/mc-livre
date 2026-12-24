# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O resultado de uma linha não depende das outras linhas nem da ordem (22ª auditoria). O que o motor prova num ponto vale só naquele lugar da conta."""
import random

import pytest

from mc_motor.calculo import calcular_formulas


def valores(*formulas):
    return [r.valor for r in calcular_formulas([(str(k), f) for k, f in enumerate(formulas)])]


@pytest.mark.parametrize("formulas, certos", [
    (["b := ln(1024)/ln(2)", "floor(b) =", "floor(b-10^(-11)) =", "floor(b) ="], ["10", "10", "9", "10"]),
    (["b := ln(1024)/ln(2)", "mod(b*360; 360) =", "mod((b-10^(-11))*360; 360) =", "mod(b*360; 360) ="], ["10", "0", "360", "0"]),
    (["a := (sqrt(2)+1)*(sqrt(2)-1)*6", "ceil(a+10^(-11)) =", "ceil(a) ="], ["6", "7", "6"]),
    (["floor(6-10^(-40)*gamma(1/3))-floor(ln(64)/ln(2)) ="], ["-1"]),
    (["integral(floor(x); x; 0; 5) =", *(f"floor(ln({2 ** k})/ln(2)) =" for k in (2, 3, 4, 5, 10))], ["10", "2", "3", "4", "5", "10"]),
    (["integral(floor(x); x; 0; 12) =", "b := ln(1024)/ln(2)", "floor(b) ="], ["66", "10", "10"]),
    (["f(x) := floor(x)", "b := ln(8)/ln(2)", "f(b)-f(b-10^(-11)) =", "f(b)-f(b-10^(-40)*sqrt(2)) =", "f(b) ="], [None, "3", "1", "1", "3"]),
    (["v := [ln(8)/ln(2); ln(8)/ln(2)-10^(-12); 2]", "floor(v) ="], ["[3; 3; 2]", "[3; 2; 2]"]),
    (["f(a) := integral(t^2+a; t; 0; 1)", "f(1)-f(1+10^(-11)) ="], [None, "-1e-11"]),
])
def test_casos_da_auditoria(formulas, certos):
    assert valores(*formulas) == certos


def test_o_grafico_nao_deixa_nada():
    r = calcular_formulas([("g", "variavel: x\nde: 0\nate: 5\npontos: 51\ncurva: floor(x)", "grafico"), ("a", "floor(ln(8)/ln(2)) ="), ("b", "trunc(ln(4)/ln(2)) =")])
    assert [(q.valor, q.aviso) for q in r[1:]] == [("3", None), ("2", None)]


def test_a_conta_que_estoura_o_tempo_nao_deixa_nada(monkeypatch):
    from mc_motor import calculo
    monkeypatch.setattr(calculo, "ORCAMENTO_NUMERICO", 0.3)
    r = calcular_formulas([("a", "integral(trunc(3*x)/3; x; 0; 2) ="), ("b", "trunc(ln(8)/ln(2)) ="), ("c", "integral(x^2; x; 0; 3) =")])
    assert r[1].valor == "3" and r[2].valor in ("9", None)


def test_a_segunda_tentativa_nao_depende_de_integral_em_outra_linha(monkeypatch):
    """A conferência a fundo só vale para a conta que passa por uma integral, aqui ou nos nomes que ela usa."""
    from mc_motor import confirmar
    vistos = []
    original = confirmar._tem_integral
    monkeypatch.setattr(confirmar, "_tem_integral", lambda no, amb: vistos.append(original(no, amb)) or vistos[-1])
    recusada = "(ln(root(sqrt(5)+2;3)-root(sqrt(5)-2;3)+7)/ln(2)-3)^2 ="
    calcular_formulas([("i", "integral(x^2; x; 0; 1) ="), ("a", recusada)])
    assert vistos == [False]
    r = calcular_formulas([("i", "k := integral(x^2; x; 0; 1)"), ("f", "f(t) := t+k"), ("a", "k+0 ="), ("b", "f(1) =")])
    assert r[2].valor and r[3].valor


def test_o_vetor_com_elemento_exato_sai_sem_aviso():
    r = calcular_formulas([("v", "v := [exp(ln(7)); 2]"), ("a", "floor(v) =")])[1]
    assert (r.valor, r.aviso) == ("[7; 2]", None)


EXATOS = {"ln(1024)/ln(2)": 10, "ln(8)/ln(2)": 3, "sqrt(2)*sqrt(8)": 4, "(sqrt(2)+1)*(sqrt(2)-1)*6": 6, "exp(ln(7))": 7, "ln(243)/ln(3)": 5, "sin(1)^2+cos(1)^2": 1, "2*asin(1)/π": 1, "sqrt(3+2*sqrt(2))-sqrt(2)": 1}


def _linha(r, x):
    n, desvio = EXATOS[x], r.choice(["", "", "", "-10^(-11)", "+10^(-11)", "-10^(-13)", "+10^(-20)*sqrt(2)", "-10^(-35)"])
    forma = r.choice(["floor({})", "ceil({})", "trunc({})", "round({}+1/2)", "mod(({})*360; 360)", "div({}; 1)", f"sign({{}}-{n})", f"se({{}}>={n};1;0)", f"se({{}}=={n};1;0)", f"moda([{{}};{n};9])", "g({})", f"soma(floor([{{}};{n};{n}-10^(-12)]))"])
    return forma.format(x + desvio) + " ="


@pytest.mark.parametrize("semente", range(12))
def test_sozinha_no_meio_e_embaralhada(semente):
    r = random.Random(semente)
    x = list(EXATOS)[semente % len(EXATOS)]
    linhas = list(dict.fromkeys(_linha(r, x) for _ in range(14)))

    def folha(quais):
        return [(q.valor, q.unidade, q.erro, q.aviso) for q in calcular_formulas([("g", "g(t) := trunc(t)"), *((str(k), t) for k, t in enumerate(quais))])[1:]]
    sozinhas = [folha([t])[0] for t in linhas]
    assert folha(linhas) == sozinhas
    ordem = r.sample(range(len(linhas)), len(linhas))
    assert folha([linhas[k] for k in ordem]) == [sozinhas[k] for k in ordem]


@pytest.mark.parametrize("e", [115, 130, 200])
def test_dos_dois_lados_do_salto(e):
    abaixo, acima = f"floor(ln(8)/ln(2)-10^(-{e})) =", f"floor(ln(8)/ln(2)+10^(-{e})) ="
    assert valores(abaixo, acima, abaixo) == ["2", "3", "2"] and valores(acima) == ["3"]


@pytest.mark.parametrize("semente", range(9))
def test_a_memoria_de_velocidade_nao_muda_nada(semente, monkeypatch):
    """Com e sem o que se guarda para não refazer conta: a mesma resposta em todos os campos, inclusive com nome e função redefinidos no meio da folha."""
    from mc_motor import calculo, confirmar, reuso
    r = random.Random(100 + semente)
    x = list(EXATOS)[semente]
    linhas = ["g(t) := trunc(t)", f"b := {x}", "c := b*sqrt(2)+sin(b)", *(_linha(r, x) for _ in range(6)), "1/c =", "b := b-10^(-11)", "floor(b) =", "c := c^2-c", "1/c =", "g(t) := t+c", "g(b) =", "derivada(x^2*b; x; 1) ="]
    folha = [(str(k), t) for k, t in enumerate(linhas)]
    com = [q.como_dict() for q in calcular_formulas(folha)]
    monkeypatch.setattr(reuso, "comecar", reuso.parar)
    monkeypatch.setattr(confirmar, "_quase_se_cancela", confirmar._quase_se_cancela.__wrapped__)
    monkeypatch.setattr(calculo, "_procurar_forma_simples", calculo._procurar_forma_simples.__wrapped__)
    assert [q.como_dict() for q in calcular_formulas(folha)] == com


def test_a_chave_distingue_a_precisao_do_numero():
    import sympy as sp

    curto, longo = sp.Float("0.5", 15), sp.Float("0.5", 40)
    assert curto != longo and curto + sp.pi != longo + sp.pi
