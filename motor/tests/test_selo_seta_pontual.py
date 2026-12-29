# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A seta só herda uma conferência numérica da mesma conta. Nenhum valor é substituído."""
import math

import pytest

from mc_motor import calculo as C, condicoes, linear as L, selos


def folha(*linhas):
    return C.calcular_formulas([(str(i), texto) for i, texto in enumerate(linhas)])


@pytest.mark.parametrize("expressao", [
    "derivada(x^2*exp(x);x;2)", "integral(x^2;x;0;3)",
    "π*integral((2-x)^2;x;0;2)", "integral(x^2;x;0;3)/3",
    "2*integral(x^2;x;0;3)", "integral(1/x^2;x;1;∞)",
])
def test_seta_com_ponto_ou_extremos(expressao):
    a, b = folha(expressao+" =", expressao+" ->")
    assert a.selo == "conferido" and b.valor and not b.aviso, (a, b)
    assert b.selo == a.selo


def test_apenas_a_linha_validada_e_sem_recalcular_o_motor(monkeypatch):
    chamadas = []
    avaliar = C.confirmar.regiao

    def contar(*args):
        chamadas.append(args[0])
        return avaliar(*args)

    monkeypatch.setattr(C.confirmar, "regiao", contar)
    linha = "derivada(x^2*exp(x);x;2) ->"
    a, = folha(linha)
    assert a.selo == "conferido" and len(chamadas) == 1
    # Outra linha e outra folha, agora sem a prova da trava.
    monkeypatch.setattr(condicoes, "travar", lambda *a, **k: None)
    for b in folha(linha, "integral(x;x;0;1) ->"):
        assert b.valor is not None and b.selo == selos.ALERTA


def test_concordar_com_a_trava_nao_basta():
    a, b, c = folha("integral(x;x;0;2) ->", "integral(x;x;0;2)+1 ->", "integral(x;x;0;2) ->")
    # A soma por 1 passou a ter prova. A comparação da seta com uma
    # soma sem prova não deve herdar a conferência de outra região.
    assert [q.selo for q in (a,b,c)] == ["conferido"]*3
    a, b, c = folha("integral(x;x;0;2) ->", "integral(x;x;0;2)+sin(1) ->", "integral(x;x;0;2) ->")
    assert [q.selo for q in (a,b,c)] == ["conferido", selos.ALERTA, "conferido"]


def test_seta_na_definicao():
    a,b = folha("v := integral(x^2;x;0;3) ->", "v =")
    assert a.selo == "conferido" and b.valor == "9"


@pytest.mark.parametrize("expr,esperado", [
    ("integral(sqrt(9-x^2);x;-3;3)", 9*math.pi/2),
    ("integral(2*x/(1+x^2);x;0;3)", math.log(10)),
    ("integral(-ln(x);x;0;1)", 1),
    ("integral(x*exp(-x^2/8);x;0;∞)", 4),
    ("derivada(x^x;x;2)", 4*(1+math.log(2))),
])
def test_primitiva_ou_derivada_independente(expr,esperado):
    a,b = folha(expr+" =",expr+" ->")
    assert a.numero == pytest.approx(esperado,rel=1e-10),a
    assert a.selo == "conferido", a
    if b.valor and not b.aviso:
        assert b.selo == "conferido", b
    a.preciso = str(esperado+1)
    assert not selos.conferir(L.ler_formula(expr+" ="),a,{})


@pytest.mark.parametrize("expr", [
    "integral(1/x;x;-1;1)", "integral(1/(x-1)^2;x;0;2)",
    "integral(ln(abs(x));x;-1;1)", "integral(atan(tan(x));x;0;4)",
    "integral((x-1)/(x-1);x;0;3)", "integral(exp(-x)*sin(8*x);x;0;∞)",
    "integral(1/(1+10000*(x-2)^2);x;0;5)", "derivada(ln(1+x^2);x;10^7)",
])
def test_polo_ramo_ou_limite_fora_do_contrato(expr):
    for r in folha(expr+" =", expr+" ->"):
        assert r.selo != "conferido", r


def test_trava_atrasada_nao_publica_resultado_apos_o_prazo(monkeypatch):
    from mc_motor import simbolico as S
    from concurrent.futures import ThreadPoolExecutor

    pendentes = []
    primeira, segunda = [], []
    def atrasar(fn, prazo):
        pendentes.append(fn)
        raise C.ErroDeCalculo(C.DEMOROU)

    expr = L.ler_expressao("integral(x;x;0;2)")
    dois = L.ler_expressao("2")
    with monkeypatch.context() as m:
        m.setattr(S, "com_prazo", atrasar)
        assert condicoes.travar(expr, dois, C.Ambiente(), para_selo=primeira) == condicoes.NAO_CONFERIDA
    assert condicoes.travar(expr, dois, C.Ambiente(), para_selo=segunda) is None
    with ThreadPoolExecutor(1) as pool:
        assert pool.submit(pendentes[0]).result()
    assert not primeira and len(segunda) == 1 and segunda[0].valor == 2


def test_valor_incompativel_nao_chega_ao_selo():
    recebidos = []
    with pytest.raises(C.ErroDeCalculo):
        condicoes.travar(L.ler_expressao("integral(x;x;0;2)"), L.ler_expressao("3"), C.Ambiente(), para_selo=recebidos)
    assert not recebidos


@pytest.mark.parametrize("expr,alvo", [
    ("integral(sqrt(16-(x-1)^2);x;-3;5)", 8*math.pi),
    ("integral(6*t/(3*t^2+2);t;2;0)", -math.log(7)),
    ("integral(ln(2*x);x;1/2;0)", 0.5),
    ("integral(3*x*exp(-2*x^2);x;0;∞)", 0.75),
    ("derivada((x+2)^(2*x);x;1)", 9*(2*math.log(3)+2/3)),
])
def test_mesmas_classes_com_outros_parametros(expr, alvo):
    r, = folha(expr+" =")
    assert r.numero == pytest.approx(alvo, rel=1e-10), r
    assert r.selo == "conferido", r
