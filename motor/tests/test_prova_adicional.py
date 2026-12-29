# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Integrais de segunda via e vizinhas sem prova. Identidades por primitiva e área."""
from fractions import Fraction as Q

import pytest

from mc_motor import calculo as C, linear as L, selos


@pytest.mark.parametrize("expr", [
    "integral(e^(-x);x;0;∞)", "integral(exp(-2*t);t;0;∞)",
    "integral(1/(1+x^2);x;-∞;∞)", "integral(1/(4+9*x^2);x;0;∞)",
    "integral(exp(-x^2);x;0;∞)", "integral(ln(x);x;0;1)",
    "integral(1/sqrt(x);x;0;1)", "integral(sqrt(x);x;0;4)",
    "integral(sin(x)/x;x;0;1)", "integral(abs(x-1);x;0;3)",
    "integral(abs(2*x-1);x;2;-1)", "derivada(abs(x);x;2)",
    "integral(abs(t-1 [s]);t;0 [s];2 [s])",
])
def test_selo_por_prova_adicional(expr):
    linha = expr+" ="
    r, = C.calcular_formulas([("r", linha)])
    assert r.selo == "conferido", (linha, r.valor, r.selo, r.aviso, r.erro)
    r.preciso = str(Q(r.preciso)+1)
    assert not selos.conferir(L.ler_formula(linha), r, {})


@pytest.mark.parametrize("n", [2, 7, 13, 29])
@pytest.mark.parametrize("expr", [
    "integral(sin({n}*x);x;0;∞)", "integral(cos({n}*x);x;0;∞)",
    "integral(sin({n}*x)/x;x;0;∞)", "integral(abs(sin({n}*x));x;0;∞)",
    "integral(exp({n}*x);x;0;∞)", "integral(exp({n}*x^2);x;-∞;∞)",
    "integral(1/({n}*x);x;1;∞)", "integral(1/({n}*x^2);x;-1;1)",
    "integral(1/({n}*x^2-1);x;-∞;∞)", "integral(ln({n}*x);x;0;∞)",
])
def test_quarenta_controles_de_oscilacao_e_divergencia(expr, n):
    # Injetar um resultado plausível diretamente no classificador, inclusive
    # onde o motor normalmente encerra antes da chamada ao selo.
    linha = expr.format(n=n)+" ="
    r = C.Resultado("r", linha)
    r.tipo_valor, r.valor, r.preciso, r.numero = "real", "1", "1", 1
    assert not selos.conferir(L.ler_formula(linha), r, {}), linha
    # Mesmo com uma comparação plausível entregue pela trava, a seta
    # ainda precisa que o selo consiga provar a mesma conta pelo igual.
    seta = L.ler_formula(expr.format(n=n)+" ->")
    simbolico = C.Resultado("s", expr.format(n=n)+" ->")
    simbolico.tipo_valor, simbolico.valor = "simbolico", "1"
    selos.marcar(simbolico, seta, set(), {}, validado=C.U.pura(C.sp.S.One))
    assert simbolico.selo == selos.ALERTA
    # Nem uma parcela de área conhecida pode esconder a que falta provar.
    for maior in (f"({linha[:-1]})+integral(x;x;0;2)", f"2*({linha[:-1]})"):
        composta = C.Resultado("c", maior+" =")
        composta.tipo_valor, composta.valor, composta.preciso = "real", "1", "1"
        assert not selos.conferir(L.ler_formula(composta.formula), composta, {})
        seta = L.ler_formula(maior+" ->")
        resposta = C.Resultado("s", maior+" ->")
        resposta.tipo_valor, resposta.valor = "simbolico", "1"
        selos.marcar(resposta, seta, set(), {}, validado=C.U.pura(C.sp.S.One))
        assert resposta.selo == selos.ALERTA
