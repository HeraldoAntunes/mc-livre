# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O valor numérico que cai num número curto (curto.py): a folha não se contradiz. Se u − 8 dá 0, u == 8 dá 1, u < 8 dá 0, floor e ceil dão 8. Com prova, sem aviso; sem ela, a
resposta em cima do empate diz que os dois coincidem."""
import random
import threading
import time
from fractions import Fraction as Q

import pytest

from mc_motor import confirmar as K
from mc_motor.calculo import calcular_formulas

PROVADAS = [("integral(3*x^2; x; 0; 2)", 8), ("integral(se(t<2;5;3); t; 0; 4)", 16), ("integral(abs(x-1); x; 0; 3)", Q(5, 2)), ("integral(42; x; 0; 1)", 42), ("integral(120*(1-x/6); x; 0; 6)", 360), ("integral(sin(x); x; 0; π)", 2), ("integral(1/x; x; 1; e)", 1),
            ("integral(exp(-x); x; 0; ∞)", 1), ("integral(sqrt(x); x; 0; 9)", 18), ("integral(exp(-x^2/2)/sqrt(2*π); x; -∞; ∞)", 1), ("integral(x^2; x; 0; 1)", Q(1, 3)),
            ("resolver(x = 28; x; 1)", 28), ("resolver(2*x+3 = 13; x; 1)", 5), ("resolver(x^2-5*x+6 = 0; x; 2,8)", 3), ("resolver(100*1,1^n = 121; n; 1)", 2), ("resolver(2^n = 1024; n; 5)", 10),
            ("resolver(ln(x) = 0; x; 2)", 1), ("derivada(x^3; x; 2)", 12), ("derivada(5*t; t; 1)", 5), ("derivada(exp(x); x; 0)", 1), ("raizes(x^2-5*x+6; x)_[1]", 2), ("lim(sin(x)/x; x; 0)", 1),
            ("sum(k; 1; ∞; 1/2^k)", 1), ("sum(k; 0; ∞; e^-3*3^k/fact(k))", 1), ("ln(1000)/ln(10)", 3), ("integral(x; x; 0; 1)+integral(x; x; 0; 1)", 1)]
SEM_PROVA = [("integral(floor(x); x; 0; 5)", 10), ("ajusteexp([0|1|2];[1|2|4])_[3]", 1), ("integral(abs(x^3-1); x; 0; 2)", Q(7, 2)), ("sum(k; 1; ∞; (4*k-1)/(4*k^2+2*k)-(4*k+3)/(4*k^2+10*k+6))", Q(1, 2)),
             ("integral(1/x; x; 1; 2)+integral(1/x; x; 2; e)", 1)]


def linhas(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])


def esc(q):
    q = Q(q)
    return f"({q.numerator}/{q.denominator})" if q.denominator > 1 else f"({q.numerator})"


def perguntas(u, w):
    """(pergunta, o valor certo, se a resposta está em cima do empate, do salto ou do zero)."""
    w = Q(w)
    n, inteiro, menos = esc(w), w.denominator == 1, w.numerator // w.denominator
    lado = [(f"{u} == {n}", 1), (f"{u} <> {n}", 0), (f"{u} < {n}", 0), (f"{u} > {n}", 0), (f"{u} <= {n}", 1), (f"{u} >= {n}", 1), (f"se({u} >= {n}; 10; 20)", 10), (f"se({u} < {n}; 10; 20)", 20),
            (f"se({u}-{n}; 10; 20)", 20), (f"{n} == {u}", 1), (f"mod({u}; {n})", 0), (f"div({u}; {n})", 1), (f"sign({u}-{n})", 0)]
    casa = [(f"floor({u})", menos), (f"ceil({u})", menos if inteiro else menos + 1), (f"trunc({u})", menos if w > 0 or inteiro else menos + 1)]
    return [(p, v, True) for p, v in lado] + [(p, v, inteiro) for p, v in casa] + [(f"{u} < {n}+1", 1, False), (f"round({u}; 3)", None, False), (f"{u}-{n}", 0, None), (f"{u}/{n}", 1, None)]


def confere(conta, w, provada, u="u"):
    antes = [f"u := {conta}"] if u == "u" else ["g(x) := x", f"u := {conta}"]
    ps = perguntas(u, w)
    r = linhas(*antes, *(f"{p} =" for p, _v, _e in ps), f"1/({u}-{esc(w)}) =", f"d := se({u} == {esc(w)}; 3; 4)", "d*2 =")[len(antes):]
    for (p, v, em_cima), q in zip(ps, r):
        assert q.valor is not None, (conta, p, q.erro, q.aviso)
        assert v is None or abs(q.numero - v) < 1e-9, (conta, p, q.valor, v)
        if em_cima is not None:
            assert (q.aviso is not None and K.COINCIDEM in q.aviso) == (em_cima and not provada), (conta, p, q.aviso)
    zero, d, dobro = r[-3:]
    assert zero.valor is None and "divisão por zero" in zero.erro and (K.COINCIDEM in zero.erro) == (not provada)
    assert (d.valor, dobro.valor) == ("3", "6")
    assert (d.aviso, dobro.aviso) == ((None, None) if provada else (K.COINCIDEM, K.VEM_DE_COINCIDEM))


@pytest.mark.parametrize("conta, w", PROVADAS)
def test_com_prova_responde_sem_aviso(conta, w):
    confere(conta, w, True)


@pytest.mark.parametrize("conta, w", SEM_PROVA)
def test_sem_prova_responde_e_diz(conta, w):
    r = linhas(f"u := {conta}", f"u == {esc(w)} =", f"u < {esc(w)} =", f"u >= {esc(w)} =", f"u-{esc(w)} =", f"1/(u-{esc(w)}) =")
    if "sum" not in conta:
        return confere(conta, w, False)
    assert [q.valor for q in r[1:]] == ["1", "0", "1", "0", None]  # a série pode sair provada ou não, conforme a forma fechada


@pytest.mark.parametrize("semente", range(6))
def test_a_folha_nao_se_contradiz(semente):
    """Integrais, raízes, derivadas e séries sorteadas, com o valor conhecido por outra conta."""
    g = random.Random(semente)
    for _ in range(5):
        a, b, c, n = g.randint(1, 9), g.randint(1, 5), g.randint(-6, 6), g.randint(1, 4)
        conta, w = g.choice([(f"integral({a}*x^{n}+{esc(c)}; x; 0; {b})", Q(a * b ** (n + 1), n + 1) + c * b), (f"integral({a}*exp(-{b}*x); x; 0; ∞)", Q(a, b)), (f"integral({a}*abs(x-{b}); x; 0; {2 * b})", Q(a * b * b)),
                             (f"integral(se(x<{b};{a};{n}); x; 0; {b + 1})", Q(a * b + n)), (f"resolver({a}*x+{esc(c)} = {b}; x; 1)", Q(b - c, a)), (f"resolver({b + 1}^x = {(b + 1) ** n}; x; 1,3)", Q(n)),
                             (f"derivada({a}*x^{n}+{esc(c)}*x; x; {b})", Q(a * n * b ** (n - 1)) + c), (f"sum(k; 0; ∞; {a}/{b + 1}^k)", Q(a * (b + 1), b)), (f"{a}*integral(1/x; x; 1; {b + 1})/ln({b + 1})", Q(a))])
        if not w:
            continue
        ps = [(p, v) for p, v, _e in perguntas("u", w)]
        r = linhas(f"u := {conta}", *(f"{p} =" for p, _v in ps))[1:]
        for (p, v), q in zip(ps, r):
            assert q.valor is not None and (v is None or abs(q.numero - v) < 1e-9), (conta, str(w), p, q.valor, v, q.erro)


@pytest.mark.parametrize("conta, w", [PROVADAS[0], SEM_PROVA[0]])
def test_por_dentro_de_funcao_e_direto(conta, w):
    confere(conta, w, conta == PROVADAS[0][0], u="g(u)")
    a, b = linhas(f"floor({conta}) =", f"{conta} == {w} =")
    assert (a.valor, b.valor) == (str(w), "1") and bool(a.aviso) == bool(b.aviso) == (conta != PROVADAS[0][0])


@pytest.mark.parametrize("conta, exato", [("integral(3*x^2; x; 0; 2)", "8"), ("integral(1/x; x; 1; 2)", "ln(2)"), ("integral(se(t<2;5;3); t; 0; 4)", "16")])
def test_a_diferenca_de_verdade_continua(conta, exato):
    _u, mais, menos, igual, chao = linhas(f"u := {conta}", f"u < {exato}+10^-40 =", f"u < {exato}-10^-40 =", f"u == {exato}+10^-40 =", f"floor(u-{exato}+7-10^-40) =")
    assert mais.valor in ("1", None) and menos.valor in ("0", None) and igual.valor in ("0", None) and chao.valor in ("6", None)
    if exato != "ln(2)":
        assert [mais.valor, menos.valor, igual.valor, chao.valor] == ["1", "0", "0", "6"]


def test_o_nome_redefinido_perde_o_aviso():
    r = linhas("u := integral(floor(x); x; 0; 5)", "u == 10 =", "u := 10", "u == 10 =", "v := [integral(floor(x); x; 0; 5); 3]", "v_[1] == 10 =")
    assert [q.valor for q in r[1::2]] == ["1", "1", "1"]
    assert r[1].aviso == K.COINCIDEM and r[3].aviso is None and r[5].aviso == K.COINCIDEM


@pytest.mark.parametrize("conta, w, d", [("integral(abs(x-1)+10^-30; x; 0; 3)", "(5/2)", 3e-30), ("integral(max(x;1)+10^-31; x; 0; 2)", "(5/2)", 2e-31), ("integral(9*x^2-3*10^-35; x; 0; 1)", "3", -3e-35),
                                         ("resolver(3*x=6-6*10^-35; x; 2,3)", "2", -2e-35), ("derivada(6*abs(x)*x+5*10^-50*x; x; 2)", "24", 5e-50)])
def test_a_parcela_pequena_de_verdade_nao_vira_zero(conta, w, d):
    """Com 30 algarismos, u − w daria um zero que não é, e sign, floor, max e abs acreditavam nele."""
    r = linhas(f"u := {conta}", f"u-{w} =", f"abs(u-{w}) =", f"sign(u-{w}) =", f"max(u-{w}; 0) =", f"u < {w} =", f"u == {w} =", f"1/(u-{w}) =")[1:]
    for q, v in zip(r, (d, abs(d), 1 if d > 0 else -1, max(d, 0), int(d < 0), 0, 1 / d)):
        assert q.valor is None and "divisão" not in q.erro or q.valor is not None and abs(q.numero - v) <= 1e-8 * abs(v), (q.valor, q.erro, v)
    assert abs(r[0].numero - d) <= 1e-8 * abs(d)


def test_a_parcela_pequena_ao_lado_do_corte_nao_sai_errada_sem_aviso():
    r = linhas("u := integral(se(x<2;6;2)-7*10^-30; x; 0; 3)", "(u-14)*10^30 =", "u == 14 =")
    assert r[1].valor is None or abs(r[1].numero + 21) < 1e-6 or r[1].aviso
    assert r[2].valor in ("0", None) or r[2].aviso


def test_a_diferenca_que_da_zero_por_coincidencia_avisa():
    r = linhas("u := integral(floor(x); x; 0; 5)", "u-10 =", "(u-10)*10^32 =", "v := integral(3*x^2; x; 0; 2)", "v-8 =")
    assert [q.valor for q in r[1::3]] == ["0", "0"] and K.COINCIDEM in r[1].aviso and K.COINCIDEM in r[2].aviso and r[4].aviso is None


@pytest.mark.parametrize("k", ["10^200", "10^(-200)", "10^(-12)"])
def test_a_prova_nao_prende_em_escala_extrema(k):
    inicio = time.monotonic()
    r = linhas(f"k := {k}", "integral(exp(-x/k)*sin(x/k); x; 0; ∞)/k == 1/2 =", "integral((1-x)^100000; x; 0; 1)*100001 == 1 =")
    assert [q.valor for q in r[1:]] == ["1", "1"] and time.monotonic() - inicio < 30


def test_a_linha_que_ja_gastou_o_tempo_nao_comeca_conferencia(monkeypatch):
    from mc_motor import curto
    monkeypatch.setattr(curto, "ATE_AQUI", 0)
    r = linhas("u := integral(se(t<2;5;3); t; 0; 4)", "u-16 =", "v := integral(3*x^2; x; 0; 2)", "v == 8 =")
    assert r[0].valor == "16" and r[1].valor == "0" and (r[3].valor, r[3].aviso) == ("1", None)  # a prova não depende do tempo


@pytest.mark.parametrize("k", ["10^200", "10^(-200)", "10^(-30)", "3"])
@pytest.mark.parametrize("f, u", [("sin", ""), ("cos", ""), ("cos", " [s]")])
def test_a_exponencial_com_onda_responde_em_qualquer_escala(k, f, u):
    inicio = time.monotonic()
    r = linhas(f"k := ({k}){u}", f"integral(exp(-x/k)*{f}(x/k); x; 0{u}; ∞)/k == 1/2 =")
    assert r[1].valor == "1" and time.monotonic() - inicio < 15, r[1].erro


def test_a_prova_em_letras_que_nao_volta_vira_sem_prova(monkeypatch):
    """O teto vale para qualquer integrando: passou do prazo, a conferência numérica decide, e a resposta sai com aviso."""
    from mc_motor import curto
    solta = threading.Event()
    monkeypatch.setattr(curto, "PRAZO_DA_PROVA", 0.3)
    monkeypatch.setattr(curto, "_integral_em_letras", lambda *a: solta.wait(20) and None)
    try:
        inicio = time.monotonic()
        r = linhas("u := integral(3*x^2; x; 0; 2)", "u == 8 =", "2+3 =")
        assert [q.valor for q in r] == ["8", "1", "5"] and r[1].aviso == K.COINCIDEM and time.monotonic() - inicio < 12
    finally:
        solta.set()


@pytest.mark.parametrize("antes, u, w, d", [([], "integral(exp(-x); x; 0; 300)", "1", 5.148200222e-131), (["τ := 0,002"], "integral(exp(-t/τ); t; 0; 1)", "τ", 1.424915281e-220)])
def test_a_diferenca_que_nem_120_algarismos_mostram(antes, u, w, d):
    """25ª auditoria: a prova dizia que não é 1, e 1 − u dava 0 sem aviso."""
    r = linhas(*antes, f"u := {u}", f"{w}-u =", f"u == {w} =", f"u < {w} =", f"se({w}-u > 0; 1; 2) =", f"sign({w}-u) =", f"1/({w}-u) =")[-6:]
    assert abs(float(r[0].preciso) / d - 1) < 1e-8 and [q.valor for q in r[1:4]] == ["0", "1", "1"] and r[4].valor in ("1", None) and r[5].valor is not None


def test_sem_algarismos_para_mostrar_a_diferenca_avisa():
    r = linhas("u := integral(exp(-x); x; 0; 6000)", "1-u =", "se(1-u > 0; 1; 2) =", "u == 1 =")[1:]
    assert all(q.valor is None or K.COINCIDEM in q.aviso for q in r)


@pytest.mark.parametrize("x", ["-700", "-1500", "-300"])
def test_o_nivel_que_nao_enxerga_a_parcela_nao_desmente_o_motor(x):
    """25ª auditoria: com 60 e 120 algarismos ln(1 + 10⁻³⁰⁴) é zero, e a comparação saía trocada."""
    maior, menor = linhas(f"v0 := exp({x})", "v1 := ln(v0+1)*9000", "v0 > v1 =", "v0 < v1 =")[2:]
    assert maior.valor in ("0", None) and menor.valor in ("1", None)
