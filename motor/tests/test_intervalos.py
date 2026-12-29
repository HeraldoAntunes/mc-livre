# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O selo por intervalos: contas suaves simples são conferidas, e um valor errado nunca é."""
from decimal import Decimal, localcontext
from fractions import Fraction as Q

import mpmath
import pytest

from mc_motor import calculo as C
from mc_motor import intervalos as I
from mc_motor import linear as L
from mc_motor import selos
from mc_motor.selos import ALERTA

mp = mpmath.mp.clone()
mp.dps = 60


def um(formula):
    r, = C.calcular_formulas([("a", formula)])
    return r


SIMPLES = [
    ("integral(sen(x);x;0;π) =", lambda: mp.mpf(2)), ("integral(exp(-x^2);x;0;2) =", lambda: mp.sqrt(mp.pi) / 2 * mp.erf(2)),
    ("integral(e^(-x^2);x;0;2) =", lambda: mp.sqrt(mp.pi) / 2 * mp.erf(2)), ("integral(x*sen(x);x;0;1) =", lambda: mp.sin(1) - mp.cos(1)),
    ("integral(sen(x)^2;x;0;π) =", lambda: mp.pi / 2), ("integral(1/(1+x^2);x;-1;1) =", lambda: mp.pi / 2),
    ("integral(x*exp(-x);x;0;3) =", lambda: 1 - 4 * mp.exp(-3)), ("integral(sen(x);x;π;0) =", lambda: mp.mpf(-2)),
    ("derivada(x^3*sen(x);x;2) =", lambda: 12 * mp.sin(2) + 8 * mp.cos(2)), ("derivada(ln(x)/x;x;2) =", lambda: (1 - mp.log(2)) / 4),
    ("integral(cos(x);x;0;π) =", lambda: mp.mpf(0)), ("integral(sqrt(x);x;1;4) =", lambda: mp.mpf(14) / 3),
]


@pytest.mark.parametrize("formula, certo", SIMPLES)
def test_conta_simples_certa_e_conferida(formula, certo):
    r = um(formula)
    assert abs(mp.mpf(r.preciso) - certo()) < mp.mpf(10) ** -25
    assert r.selo == "conferido"


@pytest.mark.parametrize("formula, certo", SIMPLES)
@pytest.mark.parametrize("erro", ("1e-11", "1e-6", "0.1", "-1e-11"))
def test_valor_errado_plantado_nao_ganha_selo(formula, certo, erro):
    r = um(formula)
    with localcontext() as c:
        c.prec = 40
        v = Decimal(r.preciso)
        r.preciso = str(v + Decimal(erro) * (abs(v) or 1))
    assert not selos.conferir(L.ler_formula(formula), r, {})


@pytest.mark.parametrize("formula, certo", SIMPLES)
def test_o_intervalo_contem_o_valor(formula, certo):
    op, v = L.ler_formula(formula).expr, certo()
    menor, maior = I.envolver(op, {}, float(abs(v)) or 1.0)
    folga = mp.mpf(10) ** -55
    assert mp.mpf(menor.numerator) / menor.denominator - folga <= v <= mp.mpf(maior.numerator) / maior.denominator + folga


@pytest.mark.parametrize("formula", [
    "integral(exp(-(1000*(x-1/3))^2);x;0;1) =",
    "integral(se(x<1;sen(x);cos(x));x;0;2) =", "integral(abs(sen(x));x;0;4) =",
    "integral(abs(sen(x));x;0;π)+1 =", "integral(max(x;x^2);x;0;1) =", "integral(abs(sen(t));t;0 [rad];2 [m]/1 [m]) =",
])
def test_o_que_o_intervalo_nao_prova_continua_com_aviso(formula):
    r = um(formula)
    assert r.erro or r.aviso or r.selo == ALERTA, r


def test_area_do_seno_mais_um():
    # Somar 1 desloca as duas pontas do cerco da área. O módulo do seno acima ainda fica de fora.
    r = um("integral(sen(x);x;0;π)+1 =")
    assert r.valor == "3" and r.selo == "conferido"


@pytest.mark.parametrize("corpo, a, b", [("1/x", -1, 1), ("tg(x)", 0, 2), ("1/(x-1/3)^2", 0, 1), ("ln(x)", -1, 1), ("sqrt(x)", -1, 1)])
def test_trecho_com_singularidade_nunca_e_envolvido(corpo, a, b):
    with pytest.raises((I.Fora, ZeroDivisionError)):
        I.envolver(L.ler_expressao(f"integral({corpo};x;{a};{b})"), {})


def test_pulso_estreito_ignorado_pela_quadratura_nao_e_conferido():
    """O caso que uma comparação entre duas quadraturas deixaria passar: as duas veem zero."""
    op = L.ler_expressao("integral(1+exp(-(100000*(x-1/3))^2);x;0;1)")
    try:
        menor, maior = I.envolver(op, {})
    except I.Fora:
        return
    assert not menor <= 1 <= maior


EM_LETRAS = [("derivada(x^3*sen(x);x) ->", "x^3*cos(x)+3*x^2*sen(x)"), ("derivada(a*x^2+b;x) ->", "2*a*x"), ("integral(x*sen(x);x) ->", "sen(x)-x*cos(x)"),
             ("integral(1/(1+x^2);x) ->", "atan(x)"), ("integral(ln(x);x) ->", "x*ln(x)-x"), ("derivada(tg(x);x) ->", "1+tg(x)^2"),
             ("derivada(exp(k*x);x) ->", "k*exp(k*x)")]


@pytest.mark.parametrize("formula, certa", EM_LETRAS)
def test_resposta_em_letras_certa_e_conferida_e_errada_nao(formula, certa):
    r = um(formula)
    assert r.selo == "conferido", r
    no = L.ler_formula(formula)
    r.valor = certa
    assert selos.conferir(no, r, {})
    for errada in (f"({certa})*(1+10^(-9))", f"-({certa})", f"({certa})+x/10^9", f"({certa})+sen(x)/10^8", "0"):
        r.valor = errada
        assert not selos.conferir(no, r, {}), errada


def test_constante_na_primitiva_nao_atrapalha_e_abs_fica_de_fora():
    no = L.ler_formula("integral(2*x;x) ->")
    r = um("integral(2*x;x) ->")
    r.valor = "x^2+7"  # outra primitiva certa
    assert selos.conferir(no, r, {})
    assert um("integral(abs(x);x) ->").selo != "conferido"


def test_valor_da_folha_na_resposta_continua_com_aviso():
    r = C.calcular_formulas([("a", "a := 3"), ("b", "derivada(a*x^2;x) ->")])[-1]
    assert r.valor == "6 * x" and r.selo == ALERTA


@pytest.mark.parametrize("formula,alvo,vizinha", [
    # Antes ALERTA. A primitiva da raiz afim tem limite zero na ponta.
    ("integral(sqrt(x);x;0;4) =", 16/3, "integral(sqrt(x+x^2);x;0;4) ="),
    # Antes ALERTA. x ln(x) tende a zero pela direita.
    ("integral(ln(x);x;0;1) =", -1, "integral(ln(2*x+x^2);x;0;1) ="),
    # Antes ALERTA. Meia gaussiana centrada. A exponencial de quarta potência fica fora.
    ("integral(exp(-x^2);x;0;∞) =", float(mp.sqrt(mp.pi)/2), "integral(exp(-x^4);x;0;∞) ="),
])
def test_nova_prova_nas_pontas(formula, alvo, vizinha):
    r = um(formula)
    assert r.selo == "conferido" and r.numero == pytest.approx(alvo, rel=1e-10)
    assert um(vizinha).selo == ALERTA


def test_o_trabalho_tem_limite():
    import time
    t = time.process_time()
    with pytest.raises(I.Fora):
        I.envolver(L.ler_expressao("integral(sen(5000*x)*cos(3000*x)*exp(sen(700*x));x;0;1)"), {})
    assert time.process_time() - t < 3


def test_sem_os_intervalos_as_contas_simples_voltam_ao_aviso(monkeypatch):
    """O teste enxerga a mudança que ele guarda."""
    def fora(*_a, **_k):
        raise I.Fora
    monkeypatch.setattr(I, "envolver", fora)
    monkeypatch.setattr(I, "mesma_formula", fora)
    assert {um(f).selo for f in ("integral(sen(x);x;0;π) =", "integral(exp(-x^2);x;0;2) =", "derivada(x^3*sen(x);x) ->")} == {ALERTA}


def test_fracao_e_exata():
    assert I.envolver(L.ler_expressao("derivada(x^2/4;x;1)"), {}) == (Q(1, 2), Q(1, 2))


@pytest.mark.parametrize("corpo", ["se(x<{k}/3;1;x/{k})", "exp(x/{k})", "abs(x/{k}-1/2)", "sqrt(x/{k})", "max(x/{k};1/2)", "1/(x/{k}+1)"])
@pytest.mark.parametrize("e", [-300, -200, -70, -45, -31, -29, -20, 45, 300])
def test_o_selo_desiste_em_qualquer_escala(corpo, e):
    """Com os limites em 10⁻⁷⁰, a folga dos intervalos deixava o trecho com tamanho possível zero, e o corte ao meio não acabava: a região ia até o corte de 15 s."""
    import time
    k = f"10^({e})"
    t = time.process_time()
    try:
        I.envolver(L.ler_formula(f"integral({corpo.format(k=k)}; x; 0; {k}) =").expr, {}, 1.0)
    except (I.Fora, ZeroDivisionError):
        pass
    assert time.process_time() - t < 2
