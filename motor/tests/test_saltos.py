# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""mod, floor, round e as outras funções de degrau em cima do salto: ângulo, período e encaixe com os dois números irracionais.

As séries anteriores punham o irracional num argumento só, e longe do múltiplo exato. Com os dois irracionais, mexer nos dois juntos não muda o quociente, e
a conferência não via o salto."""
import math
import random
from fractions import Fraction as Q

import mpmath
import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import confirmar


def ultima(*linhas):
    return C.calcular_formulas([(str(i), t) for i, t in enumerate(linhas)])[-1]


@pytest.mark.parametrize("linhas, valor", [
    (("mod(60°*12*cos(π/3); 360°) =",), "0"), (("S := 10*(1+i*1)", "a := arg(S)", "mod(a+315°; 360°) ="), "0"), (("mod(atan(1)*8; 2*π) =",), "0"),
    (("g := 2,54*sqrt(3)", "x := 100*2,54*sqrt(3)", "mod(x; g) ="), "0"), (("floor((sqrt(6)-sqrt(2)*sqrt(3))*10^20+6) =",), "6"),
    (("mod(6*sin(1)^2+6*cos(1)^2; 3) =",), "0"), (("mod((-188)*ln(5); ln(5)*(-1)) =",), "0"), (("ceil(atan(1)*4/π) =",), "1"), (("div(atan(1)*8; 2*π) =",), "1"),
    (("a := cos(1)", "b := 7*a", "floor(b/a) ="), "7"), (("round(2,5*sqrt(2)/sqrt(2)) =",), "3"), (("sign(sqrt(6)-sqrt(2)*sqrt(3)) =",), "0"),
    (("mod(20 [m]*sqrt(3); 200 [cm]*sqrt(3)) =",), "0"), (("mod(-7*π; 2*π) =",), "3,141592654"), (("mod(7,3; -2) =",), "-0,7"), (("v := 0..3", "mod(v*π; 2*π) ="), None),
    (("mod(10^30+sin(1);1) =",), "0,8414709848"), (("floor(3-10^(-40)*sqrt(2)) =",), "2"), (("mod(sum(k;1;10;sin(1)/10);sin(1)) =",), "0"),
])
def test_em_cima_do_salto(linhas, valor):
    r = ultima(*linhas)
    assert not r.erro and not r.aviso
    assert r.valor == valor if valor else r.valor == "[0 | 3,141592654 | 0 | 3,141592654]"


BASES = [("π", mpmath.pi), ("sqrt(3)", mpmath.sqrt(3)), ("sin(1)", mpmath.sin(1)), ("exp(1)", mpmath.e), ("ln(5)", mpmath.log(5)), ("root(7;3)", mpmath.cbrt(7)),
         ("atan(1)", mpmath.pi / 4), ("(2,54*sqrt(2))", 2.54 * mpmath.sqrt(2)), ("1", mpmath.mpf(1))]
ESCRITAS = ("({r})*{b}", "({b}*({r}))/1", "({r})*{b}+4*{b}-4*{b}", "({r})/(1/{b})", "sqrt({b}^2)*({r})", "({r})*({b}*cos(π/3)*2)", "({r})*({b}*(sin(2)^2+cos(2)^2))",
            "({r})*exp(ln({b}))")


@pytest.mark.parametrize("semente", range(6))
def test_multiplos_e_quocientes_sorteados(semente):
    """A resposta sai de frações exatas; a mesma grandeza é escrita de dois jeitos, para o parentesco não aparecer na expressão."""
    g = random.Random(semente)
    for _ in range(25):
        b, valor = g.choice(BASES)
        d = Q(g.choice([1, 1, 2, 3, 5, -1, -2]), g.choice([1, 1, 2, 4]))
        k = Q(g.randint(-40, 400)) if g.random() < 0.6 else Q(g.randint(-400, 400), g.choice([2, 3, 4, 5, 7]))
        escrever = lambda q: g.choice(ESCRITAS).format(r=f"{q.numerator}/{q.denominator}", b=b)  # noqa: E731
        x, y = escrever(k * d), escrever(d)
        n = math.floor(k)
        for formula, certo in ((f"mod({x}; {y})", (k - n) * d), (f"floor(({x})/({y}))", n), (f"ceil(({x})/({y}))", math.ceil(k)),
                               (f"trunc(({x})/({y}))", math.trunc(k)), (f"round(({x})/({y}))", math.floor(abs(k) + Q(1, 2)) * (1 if k > 0 else -1))):
            if g.random() < 0.6:
                continue
            guardado = g.random() < 0.3 and formula.startswith("mod")
            r = ultima(f"g_1 := {y}", f"x_1 := {x}", "mod(x_1; g_1) =") if guardado else ultima(formula + " =")
            alvo = float(Q(certo)) * (float(valor) if formula.startswith("mod") else 1)
            assert r.valor is not None and abs(r.numero - alvo) <= 1e-9 * max(1, abs(alvo)), (formula, r.valor, alvo)


def test_determinante_com_coluna_nula():
    assert ultima("det([0; ln(2)|0; 3]) =").valor == "0"
    assert ultima("det([0; 0; sin(1)|0; 0; 2|1; 2; 3]) =").valor == "0"


@pytest.mark.parametrize("p, q, n", [("sqrt(6)", "sqrt(2)*sqrt(3)", 6), ("(9+4*sqrt(5))^(1/3)", "(3+sqrt(5))/2", 0), ("exp(ln(7))", "7", 3), ("6*sin(1)^2", "6-6*cos(1)^2", 1)])
@pytest.mark.parametrize("e", [13, 20, 26, 35, 80, 150])
@pytest.mark.parametrize("lado", [1, -1])
def test_o_lado_do_salto_sai_da_prova(p, q, n, e, lado):
    """A diferença entre p e q é zero; ao lado dela, uma distância de 10⁻ᵉ. O valor muda de patamar, e o lado se prova com intervalos."""
    t = f"(({p})-({q}){'+' if lado > 0 else '-'}10^(-{e})+{n})"
    baixo = n if lado > 0 else n - 1
    for formula, certo in ((f"floor({t})", baixo), (f"ceil({t})", baixo + 1), (f"round({t}+1/2)", baixo + 1), (f"trunc({t})", math.trunc(baixo) if baixo >= 0 else 0),
                           (f"sign({t}-{n})", lado), (f"mod({t}*π;π)/π", 0 if lado > 0 else 1), (f"div({t}*π;π)", baixo)):
        r = ultima(formula + " =")
        assert not r.erro and not r.aviso and abs(r.numero - certo) <= 1.1 * 10 ** -min(e, 11), (formula, r.valor, r.erro, r.aviso, certo)


def test_sem_prova_do_lado_sai_aviso(monkeypatch):
    """Dois níveis que concordam não são prova: sem ela, o valor sai com aviso."""
    monkeypatch.setattr(confirmar.lados, "sinal", lambda *a: None)
    r = ultima("floor(3-10^(-40)*sqrt(2)) =")
    assert r.valor is None or r.aviso == confirmar.SALTO_SEM_PROVA


def test_os_lados_contra_numeros_conhecidos():
    """O sinal provado confere com 600 algarismos em constantes sorteadas, inclusive nas que quase se anulam."""
    g = random.Random(22)
    partes = [sp.sqrt(2), sp.pi, sp.E, sp.log(7), sp.sin(3), sp.cos(sp.sqrt(5)), sp.atan(4), sp.Rational(7, 3), sp.root(5, 3), sp.sinh(sp.Rational(1, 3)), sp.tan(1), sp.asin(sp.Rational(1, 3))]
    for _ in range(150):
        a, b, c = g.sample(partes, 3)
        v = a * b - c ** g.choice([1, 2, -1])
        if g.random() < 0.5:
            v = v - sp.Rational(str(sp.N(v, 40)))  # quase zero
        assert confirmar.lados.sinal(v) == sp.sign(v.evalf(60, maxn=3000))
    assert confirmar.lados.sinal(sp.sqrt(6) - sp.sqrt(2) * sp.sqrt(3, evaluate=False)) is None and confirmar.lados.sinal(sp.sin(1) ** 2 + sp.cos(1) ** 2 - 1) is None


@pytest.mark.parametrize("linhas, valor", [
    (("t_1 := exp(ln(6))/6*7-3*10^(-31)", "trunc(t_1) ="), 6), (("round(((cosh(2)^2-sinh(2)^2)*4-2*10^(-45))+1/2) =",), 4), (("floor(2^(ln(5)/ln(2))/5*6+9*10^(-130)) =",), 6),
    (("round((2*cos(π/3)*6+9*10^(-130))+1/2) =",), 7), (("div((5*2^(ln(5)/ln(2))/5+3*10^(-130))*sqrt(5);sqrt(5)) =",), 5), (("atan2((tan(π/4)*7+4*10^(-130))-7;-1) =",), math.pi),
    (("h(z) := floor(z)", "h(2*cos(π/3)*6+9*10^(-130)) ="), 6), (("h(z) := mod(z*π;π)", "h((7*tan(π/4)-2*(cosh(2)^2-sinh(2)^2))-1*10^(-31)) ="), math.pi)])
def test_um_numero_arredondado_igual_ao_inteiro_nao_e_prova(linhas, valor):
    """7 − 3·10⁻³¹ com 30 algarismos é 7,000...: a parcela que decide o lado sumiu."""
    r = ultima(*linhas)
    assert r.valor is not None and abs(r.numero - valor) < 1e-9, (r.valor, r.aviso)


@pytest.mark.parametrize("n", [31, 60, 130, 200])
@pytest.mark.parametrize("lado", [1, -1])
def test_ao_lado_de_um_corte(n, lado):
    """atan2 e arg trocam π por −π de um lado para o outro do eixo: o sinal de uma diferença de 10⁻ⁿ é o da expressão exata."""
    d = f"(5*sqrt(3+2*sqrt(2))/(1+sqrt(2))-1*(sin(1)^2+cos(1)^2){'+' if lado > 0 else '-'}10^(-{n})-4)"
    for formula, certo in ((f"atan2({d};-1)", lado * math.pi), (f"arg(-5+{d}*i)", lado * math.pi), (f"Im(sqrt(-4+{d}*i))", lado * 2), (f"Im(ln(-1+{d}*i))", lado * math.pi), (f"max({d};0)*10^{n}", max(lado, 0))):
        r = ultima(formula + " =")
        assert r.valor is not None and abs(r.numero - certo) < 1e-9, (formula, r.valor, r.erro, r.aviso, certo)


@pytest.mark.parametrize("n", [13, 18, 25, 40])
def test_o_argumento_de_uma_funcao_da_folha_leva_a_expressao_exata(n):
    for sinal, certo in (("+", 7), ("-", 6)):
        r = ultima("h(z) := floor(z)", f"h(7*(sin(1)^2+cos(1)^2){sinal}3*10^(-{n})) =")
        assert r.valor == str(certo) and not r.aviso


@pytest.mark.parametrize("texto, base", [("π", "pi"), ("ln(7)", "log(7)"), ("sin(1)", "sin(1)"), ("exp(1)", "e")])
@pytest.mark.parametrize("ida, volta", [("({v}^3)^(1/3)", None), ("sqrt({v}^2)", None), ("1/(1/{v})", None), ("abs({v})", None), ("ln(exp({v}))", None)])
def test_a_cadeia_que_gasta_os_algarismos_aos_poucos(texto, base, ida, volta):
    """Cada passo tira cinco algarismos. O valor provado do motor não pode ser trocado pelo do nível, que perdeu os dele: a série da equipe pegou 174 valores errados assim."""
    mp = mpmath.mp.clone()
    mp.dps = 120
    x = eval(base, {"pi": +mp.pi, "e": +mp.e, "log": mp.log, "sin": mp.sin})
    linhas, passos = [f"v_0 := {texto}"], 3 if "exp" in ida else 11
    for k in range(passos):
        d = int(mp.floor(x * mp.mpf(10) ** (5 * (k + 1))))
        linhas.append(f"v_{k + 1} := {ida.format(v=f'v_{k}')} - {d}*10^(-{5 * (k + 1)})")
        x -= mp.mpf(d) / mp.mpf(10) ** (5 * (k + 1))
    r = ultima(*linhas, f"v_{passos}*10^{5 * passos} =")
    assert r.valor is None or abs(mp.mpf(r.preciso.replace(",", ".")) - x * mp.mpf(10) ** (5 * passos)) < mp.mpf(10) ** -9, (r.valor, r.aviso)
    assert r.valor is not None or "demorou" in r.erro


def test_o_atalho_da_amostragem_nunca_diz_longe_perto_de_um_inteiro():
    """Se `_inteiro_perto` vê um inteiro ao lado, o atalho tem de passar a vez."""
    from mc_motor import unidades as U
    g, longe = random.Random(5), 0
    for _ in range(4000):
        n, e = g.choice([0, 1, 7, 1000, 10 ** 12, 10 ** 17]) * g.choice([1, -1]), g.randint(1, 45)
        v = sp.Float(sp.Rational(n) + sp.Rational(g.randint(-99, 99), 10 ** e), g.choice([15, 30, 45]))
        diz = confirmar._longe_do_salto("floor", [U.pura(v)])
        longe += diz
        assert not (diz and confirmar._inteiro_perto(v, C.PRECISAO - 5) is not None), v
    assert longe > 500
