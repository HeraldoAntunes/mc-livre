# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Composição de provas. Referências por primitivas e derivadas de aula."""
import math

import pytest

from mc_motor import calculo as C, linear as L, selos


def folha(*linhas):
    return C.calcular_formulas([(str(i), linha) for i, linha in enumerate(linhas)])


@pytest.mark.parametrize("linhas,alvo", [
    (["integral(x;x;0;2)+integral(x^2;x;0;1)"], 7/3),
    (["integral(x*e^x;x;0;1)+1"], 2),
    (["2*π*integral(x*(4-x^2);x;0;2)"], 8*math.pi),
    (["A := integral(4-x^2;x;0;2)", "integral(x*(4-x^2);x;0;2)/A"], 0.75),
    (["f(x) := x^2", "π*integral(f(x)^2;x;0;1)"], math.pi/5),
    (["2*derivada(sin(x)*x;x;1)"], 2*(math.sin(1)+math.cos(1))),
    (["a := 2", "f(t) := a*t", "a := 8", "integral(f(x);x;0;2)+3"], 7),
    (["sqrt(integral(3*x^2;x;0;2))"], math.sqrt(8)),
    (["exp(derivada(t^2;t;1/2))"], math.e),
    (["ln(integral(2*x;x;0;2))"], math.log(4)),
    (["(integral(x;x;0;3)-2)^(-2)"], 0.16),
    (["integral(x;x;0;2)*derivada(x^3;x;2)"], 24),
    (["integral(sen(x);x;0;π)+1"], 3),
])
def test_a_conta_inteira(linhas, alvo):
    r = folha(*linhas[:-1], linhas[-1]+" =")[-1]
    assert r.numero == pytest.approx(alvo, rel=1e-10)
    assert r.selo == "conferido", (r.formula, r.valor, r.selo)


@pytest.mark.parametrize("expr", [
    "integral(1/x;x;-1;1)+1",
    "integral(sin(x)/x;x;0;∞)*2",
    "integral(x;x;0;2)+integral(sin(x);x;0;∞)",
    "integral(x;x;0;2)/(integral(x;x;0;2)-2)",
    "integral(x;x;0;2)+integral(1/(x-1)^2;x;0;2)",
    "integral(x;x;0;2)^(1/2)", "ln(integral(x;x;-1;0))",
    "integral(x;x;0;2) + integral(abs(sin(x));x;0;2)",
    "integral(x;x;0;2)*3 [°]",
    "exp(integral(x;x;0;2)-integral(sin(t)/t;t;0;∞))",
])
def test_sem_prova_de_uma_parte_nao_confere(expr):
    r, = folha(expr+" =")
    assert r.selo != "conferido", r


def test_multiplo_com_unidade_racional_exata():
    # O fator 3 m compõe a área 2 com unidade exata. O vizinho em graus
    # continua sem prova, pois a conversão para radianos envolve π.
    r, = folha("integral(x;x;0;2)*3 [m] =")
    assert (r.valor, r.unidade, r.selo) == ("6", "m", "conferido")


def test_cancelamento_e_denominador_incerto(monkeypatch):
    from fractions import Fraction as Q
    from mc_motor import intervalos as I
    real = I.envolver

    def largo(op,*args,**kw):
        if op.nome == "integral":
            return Q(2)-Q(1,10**14), Q(2)+Q(1,10**14)
        return real(op,*args,**kw)
    monkeypatch.setattr(I, "envolver", largo)
    for expr in ("integral(x;x;0;2)-(2-10^(-12))", "1/(integral(x;x;0;2)-(2-10^(-16)))"):
        r, = folha(expr+" =")
        assert r.selo != "conferido", r


def test_valor_impresso_e_valor_interno():
    from copy import copy
    expr = "integral(x;x;0;2)+1 ="
    r, = folha(expr)
    assert r.selo == "conferido"
    for campo in ("valor", "preciso"):
        ruim = copy(r)
        setattr(ruim, campo, "4")
        assert not selos.conferir(L.ler_formula(expr), ruim, {})


def test_redefinicao_e_folhas_separadas():
    a,b,c,d = folha("A := integral(2*x;x;0;1)", "integral(x;x;0;2)/A =",
                    "A := integral(abs(sin(t));t;0;2)", "integral(x;x;0;2)/A =")
    assert [a.selo,b.selo] == ["conferido"]*2
    assert c.selo == d.selo == selos.ALERTA
    assert folha("integral(x;x;0;2)/A =")[0].valor is None


@pytest.mark.parametrize("linhas,esperado", [
    (["f(x) := x^2-4*x", "resolver(derivada(f(x);x;t)=0;t;1)"], 2),
    (["resolver(derivada(3*z^2+9*z+7;z;w)=0;w;-1)"], -1.5),
    (["derivada(derivada(x^3;x;u);u;3)"], 18),
    (["derivada(derivada(2*t^4;t;z);z;-1)"], 24),
    (["integral(sqrt(1+4*x^2);x;0;1)"], math.sqrt(5)/2+math.asinh(2)/4),
    (["integral(sqrt(x)^2;x;0;4)"], 8),
    (["integral(sqrt(3*x+2)^2;x;2;0)"], -10),
])
def test_redutivel_a_cercos_existentes(linhas,esperado):
    r = folha(*linhas[:-1], linhas[-1]+" =")[-1]
    assert r.numero == pytest.approx(esperado,rel=1e-10)
    assert r.selo == "conferido", r


@pytest.mark.parametrize("expr", [
    "resolver(derivada(x^3-x;x;t)=0;t;1)",
    "derivada(derivada(x^3;x;2*u);u;3)",
    "derivada(derivada(x^3+u*x;x;u);u;3)",
    "integral(sqrt(x)^2;x;-1;1)",
    "integral(sqrt(x^2-1);x;-2;2)",
])
def test_nao_reduzir_sem_dominio_ou_unicidade(expr):
    linha = expr+" ="
    r = C.Resultado("a", linha)
    r.tipo_valor, r.valor, r.preciso, r.numero = "real","1","1",1
    assert not selos.conferir(L.ler_formula(linha), r, {})


def test_ultima_casa_mostrada_nao_esconde_incerteza_interna():
    expr = "integral(x;x;0;2)+1 ="
    r, = folha(expr)
    r.preciso = "3.000000000000001"
    assert not selos.conferir(L.ler_formula(expr), r, {})


def test_prova_do_nome_eh_da_definicao_e_nao_da_aproximacao(monkeypatch):
    from mc_motor import intervalos as I
    real = I.envolver
    def sem_prova(op, *a, **kw):
        if op.nome == "integral":
            raise I.Fora
        return real(op, *a, **kw)
    monkeypatch.setattr(I, "envolver", sem_prova)
    a, b = folha("A := integral(x^2;x;0;3)", "derivada(t^2;t;1)/A =")
    assert a.valor == "9" and b.valor is not None
    assert b.selo == selos.ALERTA


def test_uma_conta_sem_calculo_nao_recebe_prova_de_composicao():
    linha = "3+4 ="
    r, = folha(linha)
    assert not selos.conferir(L.ler_formula(linha), r, {})


@pytest.mark.parametrize("expr", [
    "integral(x;x;0;2)+integral(x;x;0;2)",
    "integral(x;x;0;2)*integral(x;x;0;2)",
    "integral(x;x;0;2)-integral(x;x;0;2)",
])
def test_nao_basta_a_parcela_que_deu_certo(expr, monkeypatch):
    from mc_motor import intervalos as I
    anterior = I.envolver
    vezes = 0

    def interromper(*args):
        nonlocal vezes
        vezes += 1
        if vezes == 2:
            raise ArithmeticError
        return anterior(*args)

    monkeypatch.setattr(I, "envolver", interromper)
    r, = folha(expr+" =")
    assert r.selo == selos.ALERTA, r
