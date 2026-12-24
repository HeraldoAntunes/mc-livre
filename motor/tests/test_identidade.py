# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Valores iguais escritos de formas diferentes: o programa prova que são iguais, e nunca diz isso de dois valores só próximos."""
import random
import time

import mpmath
import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import confirmar as K
from mc_motor import estatistica as E
from mc_motor import identidade as I


def folha(*formulas):
    return C.calcular_formulas([(f"r{i}", f) for i, f in enumerate(formulas)])


def numero(r):
    assert r.preciso is not None and not r.erro and not r.aviso, r
    return sp.Rational(r.preciso)


IGUAIS = [("ln(6)", "ln(2)+ln(3)"), ("ln(8)/ln(2)", "3"), ("ln(1/2)", "-ln(2)"), ("ln(sqrt(2))", "ln(2)/2"), ("ln(12)-ln(4)", "ln(3)"),
          ("ln(27)/ln(9)", "3/2"), ("ln(3+2*sqrt(2))", "2*ln(1+sqrt(2))"), ("ln(2*π)", "ln(2)+ln(π)"), ("2^ln(3)", "3^ln(2)"),
          ("exp(ln(2)+ln(3))", "6"), ("exp(1/3)^3", "e"), ("sqrt(2)*sqrt(3)", "sqrt(6)"), ("sqrt(8)", "2*sqrt(2)"),
          ("sqrt(3+2*sqrt(2))", "1+sqrt(2)"), ("1/(sqrt(2)-1)", "1+sqrt(2)"), ("2^(1/3)*4^(1/3)", "2"), ("root(2+sqrt(5);3)", "(1+sqrt(5))/2"),
          ("sin(π/3)", "sqrt(3)/2"), ("cos(π/5)", "(1+sqrt(5))/4"), ("cos(π/7)-cos(2*π/7)+cos(3*π/7)", "1/2"), ("sin(1)^2+cos(1)^2", "1"),
          ("sin(2)", "2*sin(1)*cos(1)"), ("tan(1)", "sin(1)/cos(1)"), ("sqrt(2)*cos(π/7)", "cos(π/7+π/4)+sin(π/7+π/4)"),
          ("4*atan(1/5)-atan(1/239)", "π/4"), ("asin(3/5)", "atan(3/4)"), ("cosh(1)^2-sinh(1)^2", "1"), ("1/3+0,1", "13/30")]
CONTAS = [("moda([{a};{b};100]) =", None), ("({a})==({b}) =", 1), ("se(({a})<>({b});1;0) =", 0), ("sign(({a})-({b})) =", 0),
          ("max({a};{b})-({b}) =", 0), ("min({a};{b})-({b}) =", 0), ("mediana([{a};{b};{b}])-({b}) =", 0), ("variancap([{a};{b}]) =", 0),
          ("desvio([{a};{b};{b}]) =", 0), ("(({a})-({b}))^2 =", 0), ("floor(({a})/({b})) =", 1)]


@pytest.mark.parametrize("a, b", IGUAIS)
def test_a_familia_inteira_reconhece_o_mesmo_valor(a, b):
    certo = numero(folha(f"{b} =")[0])
    for conta, valor in CONTAS:
        for r in (folha(conta.format(a=a, b=b))[-1], folha(f"p := {a}", f"q := {b}", conta.format(a="p", b="q"))[-1]):
            assert abs(numero(r) - (certo if valor is None else valor)) <= abs(certo) / 10**25, r


@pytest.mark.parametrize("d", (12, 40, 100, 300, 420))
@pytest.mark.parametrize("a, b", [IGUAIS[0], IGUAIS[1], IGUAIS[13], IGUAIS[20]])
def test_quase_iguais_ficam_separados(a, b, d):
    perto = f"({b})+10^(-{d})"
    assert folha(f"moda([{a};{perto}]) =")[0].erro == "moda: nenhum valor se repete"
    assert folha(f"moda([{a};{perto};100;100]) =")[0].valor == "100"
    assert folha(f"moda([{a};{perto};{perto}]) =")[0].valor is not None
    # muito perto, o == pode recusar, mas nunca dizer que são iguais
    for conta, certo in ((f"({a})==({perto}) =", "0"), (f"sign(({a})-({perto})) =", "-1")):
        valor = folha(conta)[0].valor
        assert valor == certo or (valor is None and d > 100)


@pytest.mark.parametrize("d", (12, 40, 100, 130))
def test_parcela_pequena_nao_se_perde(d):
    """Um lado já arredondado engole a parcela, e a diferença sai como um zero inteiro. Isso não é prova."""
    r = folha(f"ln(6)-(ln(2)+ln(3)+10^(-{d})) =", f"sign(ln(6)-(ln(2)+ln(3)+10^(-{d}))) =", f"ceil(ln(6)-(ln(2)+ln(3)-10^(-{d}))) =",
              f"p := ln(2)+ln(3)+10^(-{d})", "ln(6)-p =", "sign(ln(6)-p) =", "se(p>ln(6);1;0) =", "max(p;ln(6))-ln(6) =")
    assert abs(numero(r[0]) + sp.Rational(1, 10**d)) <= sp.Rational(1, 10**(d + 20))
    assert [q.valor for q in (r[1], r[2], r[5], r[6])] == ["-1", "1", "-1", "1"]
    assert numero(r[4]) == numero(r[0]) == -numero(r[7])


def test_comparacao_solta_dentro_da_soma():
    assert [q.valor for q in folha("(3>2)+1 =", "(3>2)-(5>1) =", "(sqrt(2)>1)+(ln(6)==ln(2)+ln(3)) =")] == ["2", "0", "2"]
    # com o outro lado arredondado
    r = folha("(5>1)+ln(6) =", "ln(6)-(2<3) =", "(5>1)+sin(1) =", "p := 5>1", "p+ln(6) =", "soma([5>1;ln(6)]) =", "((5>1)+ln(6))-ln(6) =")
    ln6 = sp.log(6)
    for q, certo in zip([*r[:3], *r[4:]], (1 + ln6, ln6 - 1, 1 + sp.sin(1), 1 + ln6, 1 + ln6, 1)):
        assert abs(numero(q) - sp.N(certo, 40)) < sp.Rational(1, 10**27), q


def test_moda_com_unidade_empate_e_ordem():
    assert folha("moda([ln(6)*1[m];(ln(2)+ln(3))*1[m];3[m]]) =")[0].unidade == "m"
    assert folha("moda([sqrt(2)*1[km];sqrt(8)*500[m];1[m]]) =")[0].valor == "1414,213562"
    assert folha("moda([0,5[m];50[cm];1[m]]) =")[0].valor == "0,5"
    # mais de uma moda: a menor, em qualquer ordem
    for v in ("5;ln(6);ln(2)+ln(3);2;2;5", "ln(2)+ln(3);5;2;5;2;ln(6)"):
        assert folha(f"moda([{v}]) =")[0].valor == "1,791759469"


def test_lista_de_200_valores():
    dados = [f"ln({6 * k})" if i else f"ln({2 * k})+ln(3)" for i in range(2) for k in range(1, 100)] + ["ln(6)", "ln(24)-ln(4)"]
    inicio = time.process_time()
    assert folha(f"moda([{';'.join(dados)}]) =")[0].valor == "1,791759469"
    assert folha(f"moda([{';'.join(f'ln({2 ** k})/{k}' for k in range(1, 201))}]) =")[0].valor == "0,6931471806"
    assert folha(f"moda([{';'.join(f'ln(6)+{k}*10^(-60)' for k in range(1, 201))}]) =")[0].erro == "moda: nenhum valor se repete"
    assert time.process_time() - inicio < 30  # folgado: uma região sozinha tem 15 s


SEM_PROVA = "(ln(root(sqrt(5)+2;3)-root(sqrt(5)-2;3)+7)/ln(2))"  # vale 3


def test_sem_prova_so_a_moda_responde_e_avisa():
    r = folha(f"m := moda([{SEM_PROVA};3;1])", "m+1 =", "se(m>0;1;0) =", "m := 2", "m =", f"moda([{SEM_PROVA};3;7;7;7]) =")
    assert r[0].valor == "3" and r[0].aviso == E.MODA_SEM_PROVA
    assert [q.aviso for q in r[1:]] == [K.VEM_DE_RESSALVA, K.VEM_DE_RESSALVA, None, None, None]
    for conta in ("{x}==3 =", "se({x}>=3;1;0) =", "sign({x}-3) =", "({x}-3)^2 =", "1/desviop([{x};3;3]) ="):
        q = folha(conta.format(x=SEM_PROVA))[0]
        assert q.preciso is None and q.erro, q
    for d in (12, 40, 100, 420):
        assert folha(f"moda([{SEM_PROVA};3+10^(-{d})]) =")[0].erro == "moda: nenhum valor se repete"


def test_sem_a_prova_a_familia_volta_a_recusar(monkeypatch):
    """O teste enxerga o erro que ele guarda."""
    monkeypatch.setattr(I, "zero", lambda v: False)
    r = folha("moda([ln(6);ln(2)+ln(3);1]) =", "x := ln(8)/ln(2)", "x==3 =", "se(x>=3;1;0) =", "sign(x-3) =", "variancap([x;3]) =", "(x-3)^2 =")
    assert r[0].aviso == E.MODA_SEM_PROVA and all(q.preciso is None and q.erro for q in r[2:]), r


def sorteada(g: random.Random, fundo: int):
    """Uma expressão real ao acaso, com peças que se repetem para que haja igualdades de verdade."""
    if fundo == 0:
        return g.choice([sp.Integer(g.randint(1, 6)), sp.Rational(g.randint(1, 5), g.randint(2, 6)), sp.sqrt(g.randint(2, 6)), sp.pi, sp.E])
    a, b = sorteada(g, fundo - 1), sorteada(g, fundo - 1)
    return g.choice([lambda: a + b, lambda: a - b, lambda: a * b, lambda: a / b if b != 0 else a, lambda: sp.log(sp.Abs(a) + 1), lambda: sp.sin(a),
                     lambda: sp.cos(a), lambda: sp.atan(a), lambda: sp.sqrt(a**2 + 1), lambda: sp.exp(a / 7), lambda: a**2])()


def test_a_prova_nunca_aceita_o_que_nao_e_zero():
    """Contas ao acaso, e as mesmas contas reescritas: o que a prova aceita vale zero com 200 algarismos."""
    g, aceitas = random.Random(21), 0
    for k in range(1500):
        v = sorteada(g, g.randint(1, 3))
        if k % 3 == 0:
            v = v - sp.expand(v, trig=True, deep=False)
        elif k % 3 == 1:
            v = v - sorteada(g, 1)
        if not v.is_number or v.has(sp.zoo, sp.nan, sp.oo) or v.is_Rational:
            continue
        if I.zero(v):
            aceitas += 1
            with mpmath.workdps(220):
                assert abs(sp.lambdify((), v, "mpmath")()) < mpmath.mpf(10) ** -200, v
    assert aceitas >= 10


@pytest.mark.parametrize("v", [sp.exp(sp.pi * sp.sqrt(163)) - 640320**3 - 744, 2 * sp.log(1 + sp.sqrt(2)), sp.atan(2) + sp.atan(3) + sp.pi / 4,
                               sp.atan(2) + sp.atan(sp.Rational(1, 2)) - sp.pi / 2 + 2 * sp.pi, sp.root(2 + sp.sqrt(5), 4) + sp.root(9 + 4 * sp.sqrt(5), 8)])
def test_igualdades_falsas_conhecidas(v):
    assert not I.zero(v)


def test_o_trabalho_tem_limite():
    x = sum(sp.sqrt(p) for p in sp.primerange(2, 60)) + sp.pi + sp.log(7)
    for v in (x**12 - sp.expand(x**2) ** 6, x**64 - 1, sp.log(10**1500 + 1) - sp.log(10**1500 + 3)):
        inicio = time.process_time()
        I.zero(v)
        assert time.process_time() - inicio < 5


def test_conta_em_cadeia_que_cresce_nao_e_avaliada_a_toa(monkeypatch):
    """Cada nome triplica o tamanho da expressão. Nem a prova nem a amostra que decide se vale procurá-la podem custar a conta."""
    grandes = []
    de_verdade = I.cabe
    monkeypatch.setattr(I, "cabe", lambda v: de_verdade(v) or grandes.append(v) or False)
    monkeypatch.setattr(C.D, "nulo", lambda v: pytest.fail("procurou prova numa expressão grande") if not de_verdade(v) else False)
    r = folha("d_0 := sqrt(2)", *[f"d_{k + 1} := d_{k}*sin(1)+d_{k}*sin(2)+d_{k}*sin(3)" for k in range(5)], "d_5 =")
    assert grandes and abs(float(r[-1].preciso) - 2 ** 0.5 * sum(mpmath.sin(k) for k in (1, 2, 3)) ** 5) < 1e-12


@pytest.mark.parametrize("taxa, n", [("12%", 3), ("12%", 12), ("8,5%", 12), ("12%", 24), ("12%", 360)])
def test_o_saldo_final_do_financiamento_e_zero(taxa, n):
    """A taxa mensal que sai da anual é uma raiz de índice 12, e o SymPy levava meio minuto no polinômio mínimo."""
    import time

    from mc_motor.calculo import calcular_formulas

    def saldo(pmt, mais=""):
        return calcular_formulas([("i", f"i := (1 + {taxa})^(1/12) - 1"), ("p", f"PMT := {pmt}"), ("s", f"1000*(1 + i)^{n} - PMT*((1 + i)^{n} - 1)/i{mais} =")])[-1]
    pmt, antes = f"1000*i/(1 - (1 + i)^(-{n}))", time.process_time()
    r = saldo(pmt)
    assert (r.valor, r.aviso, r.erro) == ("0", None, None) and time.process_time() - antes < 5
    assert saldo(pmt, " + 10^(-20)").valor == "1e-20"
    assert saldo(f"round({pmt}; 2)").valor not in (None, "0")
