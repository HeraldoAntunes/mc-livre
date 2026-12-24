# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral com seta do seno retificado e irmãs (ondas.py): por mais de um período ela saía só com o primeiro, sem aviso."""
import math
import random

import pytest

from mc_motor.calculo import calcular_formulas


def seta(*linhas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(linhas)])[-1]


def numero(r):
    return calcular_formulas([("a", r.valor.replace(" ", "") + " =")])[0].numero


@pytest.mark.parametrize("conta, certo", [
    ("abs(sin(x)); x; 0; 4*π", 8), ("abs(sin(x)); x; 0; 10", 7 + math.cos(10)), ("abs(sin(5*x)); x; 0; 10", (31 + math.cos(50)) / 5), ("abs(sin(x)); x; -2*π; 5*π", 14),
    ("max(sin(x); 0); x; 0; 2*π", 2), ("max(sin(x); 0); x; 0; 4*π", 4), ("min(cos(x); 0); x; 0; 4*π", -4), ("sign(sin(x)); x; 0; 10", 4 * math.pi - 10), ("sqrt(sin(x)^2); x; 0; 10", 7 + math.cos(10)),
    ("abs(sin(2*π*60*t)); t; 0; 1/60", 1 / (30 * math.pi)), ("abs(sin(2*π*60*t)); t; 0; 1", 2 / math.pi), ("abs(sin(x)); x; 4*π; 0", -8), ("abs(sin(x)+cos(2*x)); x; 0; 4*π", None)])
def test_mais_de_um_periodo(conta, certo):
    r = seta(f"integral({conta}) →")
    if certo is None:  # duas frequências: certa ou recusada
        f = lambda x: abs(math.sin(x) + math.cos(2 * x))  # noqa: E731
        certo = sum(f((k + 0.5) * 4 * math.pi / 40000) for k in range(40000)) * 4 * math.pi / 40000
        if r.valor is None:
            return
    assert r.erro is None and abs(numero(r) - certo) < 1e-6 * max(1, abs(certo)), (r.valor, r.erro)


def test_com_letra_recusa_o_que_so_vale_num_periodo():
    assert seta("f(t) := integral(abs(sin(x)); x; 0; t) →").erro  # guardava cos(t) − 1, que só vale de −π a 0
    assert seta("integral(sqrt(sin(x)^2); x; 0; T) →").erro
    assert seta("integral(A*abs(sin(x)); x; 0; π) →").valor == "2 * A"
    assert numero(seta("T := 10", "integral(abs(sin(x)); x; 0; T) →")) == pytest.approx(7 + math.cos(10))


def test_a_onda_que_se_apaga():
    """O pedaço perdido vale 0,2%: ou sai inteiro, ou é recusado."""
    assert seta("integral(abs(sin(x))*exp(-x); x; 0; 10) →").valor is None
    r = seta("integral(abs(sin(x))*exp(-x); x; 0; 2*π) →")
    assert r.valor is None or abs(numero(r) - 0.5 * (1 + math.exp(-math.pi)) * (1 + math.exp(-math.pi))) < 1e-6


@pytest.mark.parametrize("semente", range(3))
def test_sorteadas_contra_a_soma_direta(semente):
    g = random.Random(semente)
    for _ in range(4):
        w, c, b, k = g.randint(1, 4), g.randint(0, 3), g.randint(1, 14), g.choice(["abs(sin({w}*x+{c}))", "abs(cos({w}*x)+1/{d})", "max(sin({w}*x); 1/{d})", "sign(cos({w}*x+{c}))"])
        d = g.randint(2, 5)
        r = seta(f"integral({k.format(w=w, c=c, d=d)}; x; -1; {b}) →")
        if r.valor is None:
            continue
        py = {"abs(sin({w}*x+{c}))": lambda x: abs(math.sin(w * x + c)), "abs(cos({w}*x)+1/{d})": lambda x: abs(math.cos(w * x) + 1 / d), "max(sin({w}*x); 1/{d})": lambda x: max(math.sin(w * x), 1 / d),
              "sign(cos({w}*x+{c}))": lambda x: math.copysign(1, math.cos(w * x + c))}[k]
        n = 100000
        certo = sum(py(-1 + (j + 0.5) * (b + 1) / n) for j in range(n)) * (b + 1) / n
        assert abs(numero(r) - certo) < 1e-2 if "sign" in k else abs(numero(r) - certo) < 1e-6, (k, w, c, d, b, r.valor, certo)


REDE = ["V_m := 311 [V]", "f := 60 [Hz]", "ω := 2*π*f", "T := 1/f", "R := 10 [Ω]", "v(t) := V_m*sin(ω*t)"]


@pytest.mark.parametrize("conta, certo", [("integral(abs(V_m*sin(ω*t)); t; 0; T) →", 311 / (30 * math.pi)), ("integral(abs(v(t)); t; 0; 2*T) →", 311 / (15 * math.pi)), ("integral(max(v(t); 0 [V]); t; 0; 2*T) →", 311 / (30 * math.pi)),
                                          ("integral(abs(v(t))/R; t; 0; T) →", 31.1 / (30 * math.pi))])
def test_com_unidade(conta, certo):
    """Regressão do começo da rc.25: "não consegui calcular (TypeError)"."""
    r = calcular_formulas([(str(i), x) for i, x in enumerate([*REDE, "q := " + conta, "q ="])])[-1]
    assert r.valor is not None and abs(r.numero - certo) < 1e-6 * certo, (r.valor, r.erro)


@pytest.mark.parametrize("conta, certo", [("1/T*integral(abs(v(t)); t; 0; T) = [V]", 622 / math.pi), ("1/T*integral(max(v(t); 0 [V]); t; 0; T) = [V]", 311 / math.pi), ("sqrt(1/T*integral(v(t)^2; t; 0; T)) = [V]", 311 / math.sqrt(2)),
                                          ("sqrt(1/T*integral(abs(v(t))^2; t; 0; T)) = [V]", 311 / math.sqrt(2)), ("sqrt(1/T*integral(max(v(t); 0 [V])^2; t; 0; T)) = [V]", 155.5), ("1/T*integral(abs(v(t)-100 [V]); t; 0; T) = [V]", 208.3148464)])
def test_medio_e_eficaz_do_retificador_no_igual(conta, certo):
    """A busca dos zeros por amostras gastava quase os 10 s, e num computador ocupado a conta era recusada. Os zeros do seno saem exatos."""
    r = calcular_formulas([(str(i), x) for i, x in enumerate([*REDE, conta])])[-1]
    assert r.valor is not None and abs(r.numero - certo) < 1e-7 * certo, (r.valor, r.erro)


@pytest.mark.parametrize("conta, certo", [("integral(abs(sin(x)-1); x; 0; 2*π) =", 2 * math.pi), ("integral(abs(sin(x)-2); x; 0; 2*π) =", 4 * math.pi), ("integral(abs(sin(x)); x; 0; 100) =", 63.86231887), ("integral(abs(sin(x)); x; 4*π; 0) =", -8),
                                          ("integral(sign(cos(3*x+1)); x; -2; 5) =", None), ("integral(1/(5+4*cos(2*π*x)); x; 0; 1) =", 1 / 3)])
def test_os_zeros_do_seno(conta, certo):
    r = seta(conta)
    if certo is None:
        n = 200000
        certo = sum(math.copysign(1, math.cos(3 * (-2 + (k + 0.5) * 7 / n) + 1)) for k in range(n)) * 7 / n
        assert abs(r.numero - certo) < 1e-3
    else:
        assert r.valor is not None and abs(r.numero - certo) < 1e-7 * abs(certo), (r.valor, r.erro)


@pytest.mark.parametrize("conta, certo", [("101325 + 0,02*abs(sen(x)); x; 0; 6*π", "6 / 25 + 607950 * π"), ("8*10^6 + 2*abs(sen(x)); x; 0; 4*π", "16 + 32000000 * π"), ("10 + max(sen(x); 0)/10^6; x; 0; 6*π", "3 / 500000 + 60 * π"),
                                          ("1 + 10^-8*sign(sen(x)); x; 0; 5*π", "(500000001 * π) / 100000000"),
                                          ("1000*cos(x)^2 + 0,00001*abs(sen(x)); x; 0; 6*π", "3 / 25000 + 3000 * π"), ("220*sen(x)^2 + 0,000005*max(sen(x); 0); x; 0; 4*π", "1 / 50000 + 440 * π"),
                                          ("10^6*(1 + cos(x)) + 0,1*abs(sen(x)); x; 0; 4*π", "4 / 5 + 4000000 * π"), ("max(10^6 + 0,1*sen(x); 10^6); x; 0; 4*π", "2 / 5 + 4000000 * π")])
def test_a_onda_pequena_sobre_um_fundo_grande_nao_perde_periodos(conta, certo):
    """A folga era a do fundo: dois períodos de uma onda de 0,02 somem em um milionésimo de 101325."""
    from mc_motor.calculo import calcular_formulas
    assert calcular_formulas([("a", f"integral({conta}) →")])[0].valor == certo
