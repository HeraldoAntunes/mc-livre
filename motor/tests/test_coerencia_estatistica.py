# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A estatística dá o mesmo valor que a folha usa nas outras contas, e a moda conta por igualdade
matemática. O gabarito é feito em frações, com fórmulas escritas aqui, sem passar pelo motor."""
import random
from collections import Counter
from fractions import Fraction as Q

import pytest

from mc_motor import calculo as C
from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial
from mc_motor.mcp.servidor import _resultados

# Cada texto vale exatamente 1, mas o motor o guarda aproximado.
UNS = ['exp(2)*exp(-2)', 'sin(1)^2+cos(1)^2', 'exp(3)/exp(3)', 'cosh(1)^2-sinh(1)^2']
RESIDUOS = [(6, 1), (28, -1), (40, 1), (40, -1), (121, 1)]


def folha(*formulas):
    return C.calcular_formulas([(f"r{i}", f) for i, f in enumerate(formulas)])


def valores(r):
    """As respostas das perguntas, na ordem."""
    return [x for x in r if x.tipo == 'pergunta']


def conferir(r, alvo, folga=Q(1, 10**12)):
    assert r.tipo_valor == 'real' and r.valor and not (r.erro or r.aviso), r
    alvo = Q(alvo)
    assert abs(Q(r.preciso) - alvo) <= abs(alvo) * folga, (r, alvo)


def recusou(r):
    assert r.valor is None and (r.erro or r.aviso), r


def fr(x):
    x = Q(x)
    return f'(({x.numerator})/({x.denominator}))'


# ---------- soma e média ----------

@pytest.mark.parametrize('um', UNS)
@pytest.mark.parametrize('p,s', RESIDUOS)
def test_soma_e_media_guardam_a_parcela(um, p, s):
    r = valores(folha(
        f'a := {um}', f'h := ({s})*10^(-{p})', 's := soma([a;h;-1])', 'm := media([a;h;-1])', 'd := 3*m',
        'a := 13', 's =', 'sum([1;h;-1]) =', 'm =', 'd =', '1/d =', 'd/d =', 'd/h =', 'se(d==h;1;-1) =',
        'se(s>0;1;-1) =', 'u := d/d', 'u+2 =', '1/(d-h) =', 'w := 1/(d-h)', 'w+1 =', '3+4 ='))
    h = Q(s, 10**p)
    for x, alvo in zip(r[:10], [h, h, h/3, h, 1/h, 1, 1, 1, s, 3], strict=True):
        conferir(x, alvo)
    recusou(r[10])
    recusou(r[11])
    conferir(r[12], 7)


@pytest.mark.parametrize('um', UNS[:2])
def test_o_mesmo_nas_entradas_com_unidade_com_argumentos_soltos_e_em_funcao(um):
    r = valores(folha(
        f'a := {um}', 'h := 10^(-40)', 'f(x) := soma([x;h;-1])', 'g(x;y) := 3*media(x;y;-1)', 'v := [a;h]',
        'soma([a [m];h [m];-1 [m]]) = [mm]', 'media(a [m];h [m];-100 [cm]) = [mm]', 'soma(v;-1) =', 'soma(a;-1;h) =',
        'f(a) =', 'g(a;h) =', 'sum(x;[a;a];soma([x;h;-1])) =', 'sum(x;[a;a];x+h-1) =', 'sum(k;1;2;soma([a;k*h;-1])) =',
        'soma([a;-1]) =', 'se(1==1;soma([a;h;-1]);1/0) =', 'soma([a;0;-1;h]) ='))
    h = Q(1, 10**40)
    for x, alvo in zip(r, [1000*h, 1000*h/3, h, h, h, h, 2*h, 2*h, 3*h, 0, h, h], strict=True):
        conferir(x, alvo)
    assert r[0].unidade == r[1].unidade == 'mm'


def test_cancelamento_aos_poucos_nao_passa_despercebido():
    # Cada passo perde só 12 algarismos. O conjunto perde 40.
    partes = 'a;-(1-10^(-12));-(10^(-12)-10^(-24));h;-10^(-24)'
    r = valores(folha('a := exp(2)*exp(-2)', 'h := 10^(-40)', f'v := [{partes}]',
                      'sum(v) =', 'soma(v) =', '5*media(v) =', 'soma(v)/h ='))
    for x, alvo in zip(r, [Q(1, 10**40)]*3 + [1], strict=True):
        conferir(x, alvo)


@pytest.mark.parametrize('semente', range(24))
def test_pares_opostos_em_qualquer_ordem(semente):
    """Pares que se anulam mais um resíduo conhecido, em posições e escalas sorteadas."""
    sorte = random.Random(1900 + semente)
    h = Q(sorte.choice([-1, 1]) * sorte.randint(1, 9), 10**sorte.choice([18, 33, 47, 90]))
    termos = [fr(h)]
    for _ in range(sorte.randint(1, 5)):
        k = Q(sorte.randint(1, 999), sorte.randint(1, 99)) * Q(10)**sorte.randint(-6, 6)
        um = sorte.choice(UNS)
        termos += [f'{fr(k)}*({um})', f'-{fr(k)}'] if sorte.random() < 0.6 else [f'{fr(k)}*sin(2)', f'-{fr(k)}*sin(2)']
    sorte.shuffle(termos)
    n = len(termos)
    r = valores(folha(f"v := [{';'.join(termos)}]", 'soma(v) =', 'sum(v) =', f'{n}*media(v) =',
                      f'soma(v)/{fr(h)} =', '1/soma(v) =', 'soma(v)/soma(v) ='))
    for x, alvo in zip(r, [h, h, h, 1, 1/h, 1], strict=True):
        conferir(x, alvo)


# ---------- as outras contas que somam ----------

def gabarito(x, y):
    n = len(x)
    mx, my = sum(x)/n, sum(y)/n
    sxx, syy = sum((a-mx)**2 for a in x), sum((b-my)**2 for b in y)
    sxy = sum((a-mx)*(b-my) for a, b in zip(x, y))
    return dict(n=n, sxx=sxx, syy=syy, sxy=sxy, inc=sxy/sxx, inter=my-sxy/sxx*mx, r2=sxy**2/(sxx*syy))


@pytest.mark.parametrize('um', UNS[:2])
@pytest.mark.parametrize('p', [6, 20, 40, 90])
def test_dispersao_e_regressao_de_dados_muito_proximos(um, p):
    h = Q(1, 10**p)
    x, y = [1, 1+h, 1+3*h, 1-h], [Q(2), Q(5), Q(4), Q(1)]
    g = gabarito(x, y)
    r = valores(folha(
        f'a := {um}', f'h := 10^(-{p})', 'x := [a;1+h;a+3*h;1-h]', 'y := [2;5;4;1]', 'c := regressao(x;y)',
        'k := regressao(y;x)', 'variancia(x) =', 'variancap(x) =', 'desvio(x)^2 =', 'desviop(x)/h =',
        'correlacao(x;y)^2 =', 'correlacao(y;x) =', 'c_[1] =', 'c_[2] =', 'c_[3] =', 'k_[1] =', 'k_[2]-1 =',
        'variancia(x)/h^2 =', '1/variancap(x) =', 'v := variancia(x)', 'v/v ='))
    inv = gabarito(y, x)
    raiz = Q(str(C.sp.N(C.sp.sqrt(C.sp.Rational(g['r2'].numerator, g['r2'].denominator)), 30)))
    dp = Q(str(C.sp.N(C.sp.sqrt(C.sp.Rational(*(g['sxx']/4/h**2).as_integer_ratio())), 30)))
    alvos = [g['sxx']/3, g['sxx']/4, g['sxx']/3, dp, g['r2'], raiz, g['inc'], g['inter'], g['r2'],
             inv['inc'], inv['inter']-1, g['sxx']/3/h**2, 4/g['sxx'], 1]
    for x_, alvo in zip(r, alvos, strict=True):
        conferir(x_, alvo)


@pytest.mark.parametrize('um', UNS[:2])
def test_dados_iguais_tem_dispersao_zero(um):
    r = valores(folha(f'a := {um}', 'v := [a;1;1]', 'variancia(v) =', 'desviop(v) =', '1/desvio(v) =',
                      'correlacao(v;[1;2;3]) =', 'regressao(v;[1;2;3]) =', 'c := regressao([1;2;3];v)', 'c_[1] =',
                      'c_[2] =', 'correlacao([1;2;3];v) =', '3+4 ='))
    conferir(r[0], 0)
    conferir(r[1], 0)
    for x in r[2:5]:
        recusou(x)
    conferir(r[5], 0)
    conferir(r[6], 1)
    recusou(r[7])
    conferir(r[8], 7)


def test_reta_exata_e_dados_sem_correlacao():
    r = valores(folha('x := [sin(1);sin(2);sin(3)]', 'c := regressao(x;[2*sin(1);2*sin(2);2*sin(3)])', 'c_[1] =',
                      'c_[2] =', 'c_[3] =', 'k := regressao(x;[1-sin(1);1-sin(2);1-sin(3)])', 'k_[1] =', 'k_[2] =',
                      'a := exp(1)*exp(-1)', 'correlacao([1;2;3];[a;2;1]) ='))
    for x, alvo in zip(r, [2, 0, 1, -1, 1, 0], strict=True):
        conferir(x, alvo)


@pytest.mark.parametrize('um', UNS[:2])
def test_mediana_e_quartil_escolhem_e_interpolam_pela_origem(um):
    r = valores(folha(
        f'a := {um}', 'h := 10^(-40)', 'v := [1+2*h;1;a+h]', 'w := [1;a+h;1+2*h]', '(mediana(v)-1)/h =',
        '(mediana(w)-1)/h =', '(quartil(v;1)-1)/h =', '(percentil(w;1)-1)/h =', 'mediana([a;-1+2*h]) =',
        'mediana([a;-1]) =', 'percentil([-1;a+4*h];0.5)/h ='))
    for x, alvo in zip(r, [1, 1, Q(1, 2), 2, Q(1, 10**40), 0, 2], strict=True):
        conferir(x, alvo)


@pytest.mark.parametrize('um', UNS)
@pytest.mark.parametrize('p', [31, 40, 90])
def test_maximo_e_minimo_nao_prometem_um_exato_que_nao_conferiram(um, p):
    r = valores(folha(
        f'a := {um}', f'h := 10^(-{p})', 'm := max(1;a+h)', 'n := min([a;1-h;1+h])', 'g(x) := max(x;1)',
        '(m-1)/h =', '(max([1;a-h])-1)/h =', '(n-1)/h =', '(min(a+h;1)-1)/h =', '(g(a+h)-1)/h =', 'max(a;1) =',
        '1/(max(a;1)-1) =', '1/(max(1;a+h)-1) =', 'max(3;a) =', 'max(a [m];99 [cm]) = [cm]'))
    for i, alvo in [(0, 1), (1, 0), (2, -1), (3, 0), (4, 1), (5, 1), (7, 10**p), (8, 3), (9, 100)]:
        conferir(r[i], alvo)
    recusou(r[6])


def test_dados_comuns_nao_mudam():
    """Sem perda de algarismos, o valor é o de antes, até o último algarismo."""
    import mpmath as mp
    r = valores(folha('i := 1..40', 'v := sin(i)', 'media(v) =', 'variancia(v) =', 'desviop(v) =', 'soma(v) =',
                      'correlacao(v;cos(i)) =', 'mediana(v) ='))
    with mp.workdps(60):
        x, y = [mp.sin(k) for k in range(1, 41)], [mp.cos(k) for k in range(1, 41)]
        mx, my = mp.fsum(x)/40, mp.fsum(y)/40
        sxx, syy = mp.fsum((a-mx)**2 for a in x), mp.fsum((b-my)**2 for b in y)
        o = sorted(x)
        alvos = [mx, sxx/39, mp.sqrt(sxx/40), mp.fsum(x),
                 mp.fsum((a-mx)*(b-my) for a, b in zip(x, y))/mp.sqrt(sxx*syy), (o[19]+o[20])/2]
        for q, alvo in zip(r, alvos, strict=True):
            conferir(q, Q(mp.nstr(alvo, 40)), Q(1, 10**26))


# ---------- moda ----------

@pytest.mark.parametrize('um', UNS)
def test_moda_conta_por_igualdade_matematica(um):
    r = valores(folha(
        f'a := {um}', 'h := 10^(-40)', 'm := moda([a;a;1;1;2;2;2])', 'c := 1+h', 'b := a+h', 'f(x) := moda([x;x;1;2;2])',
        'se(a==1;1;0) =', 'm =', 'm+10 =', 'moda([2;1;a]) =', 'se(c==1;1;0) =', 'moda([c;c;1;1;2;2;2]) =',
        'moda([b;b;1;1;2;2;2]) =', 'moda([b;c;1;2;2;b]) =', '(moda([b;c;2;2;b])-1)/h =', 'f(a) =',
        'sum(x;[a;a];moda([x;x;1;2;2])) =', 'moda([a [m];100 [cm];2 [m]]) = [cm]'))
    for x, alvo in zip(r, [1, 1, 11, 1, 0, 2, 2, 1+Q(1, 10**40), 1, 1, 2, 100], strict=True):
        conferir(x, alvo)


@pytest.mark.parametrize('um', UNS[:2])
def test_moda_empate_ausencia_de_repeticao_e_vizinhos(um):
    r = valores(folha(
        f'a := {um}', 'h := 10^(-40)', 'moda([2;2;1;a]) =', 'moda([a;a+h;a-h]) =', 'moda([a;a+h;a-h;2;2]) =',
        '(moda([a+h;1;1+h;a;a-h;1-h])-1)/h =', 'moda([sin(1);sin(1)+h;3;3]) =', 'moda([sin(1);sin(1)+h;4]) =',
        'moda([a-1;0;5;5;0]) =', 'moda([3+2*sqrt(2);(1+sqrt(2))^2;7]) =', '3+4 ='))
    for i, alvo in [(0, 1), (2, 2), (3, -1), (4, 3), (6, 0), (8, 7)]:
        conferir(r[i], alvo)
    for i in (1, 5):
        assert r[i].valor is None and 'nenhum valor se repete' in (r[i].erro or ''), r[i]
    conferir(r[7], Q('5.8284271247461900976033774484193961571'), Q(1, 10**25))


@pytest.mark.parametrize('semente', range(24))
def test_moda_sorteada_nao_depende_da_ordem(semente):
    sorte = random.Random(2000 + semente)
    base = Q(sorte.randint(1, 9), sorte.randint(1, 4))
    h = Q(1, 10**sorte.choice([20, 40, 75]))
    dados = [base + sorte.choice([-1, 0, 0, 1])*h if sorte.random() < 0.7 else Q(sorte.randint(10, 12))
             for _ in range(sorte.randint(5, 9))]
    escritos = [(x, f'{fr(x)}*({sorte.choice(UNS)})' if sorte.random() < 0.6 else fr(x)) for x in dados]
    n = Counter(dados)
    maior = max(n.values())
    alvo = min(x for x, c in n.items() if c == maior)
    for _ in range(3):
        sorte.shuffle(escritos)
        q = f"moda([{';'.join(t for _x, t in escritos)}])"
        r = valores(folha(f'{q} =', f'({q}-{fr(base)})/{fr(h)} ='))
        if maior == 1:
            recusou(r[0])
            continue
        conferir(r[0], alvo)
        conferir(r[1], (alvo-base)/h)


def test_moda_de_iguais_escritos_de_formas_diferentes():
    # ln(6) e ln(2)+ln(3) contam como o mesmo valor, e no empate sai o menor.
    r = valores(folha('u := ln(6)', 'w := ln(2)+ln(3)', 'se(u==w;1;0) =', 'moda([u;w;5]) =', 'x := moda([u;w;5])',
                      'x+1 =', 'moda([u;w;5;5]) =', 'moda([u;w;5;5;5]) =', 'moda([u;u;w;5]) =', '3+4 ='))
    ln6 = Q('1.7917594692280550008124773583807')
    conferir(r[0], 1)
    for i, certo in ((1, ln6), (2, ln6 + 1), (3, ln6), (5, ln6)):
        conferir(r[i], certo, Q(1, 10**25))
    conferir(r[4], 5)
    conferir(r[6], 7)


def test_moda_grande_nao_compara_todos_os_pares():
    import time
    t = time.perf_counter()
    r = valores(folha('i := 1..600', 'moda(sin(mod(i;7))) =', 'moda(sin(i)) =', 'moda(1+10^(-20)*sin(i)) =',
                      'moda(mod(i;50)) ='))
    conferir(r[0], Q('-0.95892427466313846889315440615599'), Q(1, 10**25))
    recusou(r[1])
    recusou(r[2])
    conferir(r[3], 0)
    assert time.perf_counter() - t < 60


# ---------- a mesma resposta em cada via ----------

def test_mesmo_resultado_no_memorial_e_no_agente():
    contas = ['a := sin(1)^2+cos(1)^2', 'h := 10^(-40)', 'd := 3*media([a;h;-1])', 'u := d/d', 'u+2 =',
              'moda([a;a;1;1;2;2;2]) =', 'soma([a;h;-1]) =']
    texto = 'mc-livre 1\n\n' + '\n\n'.join(
        f'::: formula {{id=r{i} x=20 y={20+i*20}}}\n{x}\n:::' for i, x in enumerate(contas)) + '\n'
    m = ler_texto(texto)
    for rota in [calcular_memorial(m), _resultados(m)]:
        assert [r.get('valor') for r in rota['blocos'][4:]] == ['3', '1', '1e-40']
