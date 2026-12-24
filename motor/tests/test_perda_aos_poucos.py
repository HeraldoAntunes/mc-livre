# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Cada operação pode perder poucos algarismos e o conjunto perder todos. O gabarito é uma conta de frações."""
import random
from fractions import Fraction as Q

import pytest

from mc_motor import calculo as C

UNS = ['exp(2)*exp(-2)', 'sin(1)^2+cos(1)^2', '1']


def valores(*formulas):
    return [r for r in C.calcular_formulas([(f"r{i}", f) for i, f in enumerate(formulas)]) if r.tipo == 'pergunta']


def conferir(r, alvo):
    assert r.valor and not (r.erro or r.aviso), r
    assert abs(Q(r.preciso) - Q(alvo)) <= abs(Q(alvo)) / 10**12, (r, alvo)


@pytest.mark.parametrize('um', UNS)
def test_cadeia_de_somas_na_mesma_conta_e_por_variaveis(um):
    r = valores(f'a := {um}', 'h := 10^(-40)', 'p := 10^(-12)', 'k := a-(1-p)', 'm := k-(p-p^2)', 'n := m-(p^2-h)',
                'a := 7', 'n =', 'n/n =', 'm-p^2 =', 'se(n>0;1;0) =', 'n/h =')
    for x, alvo in zip(r, [Q(1, 10**40), 1, 0, 1, 1], strict=True):
        conferir(x, alvo)
    r = valores(f'a := {um}', 'h := 10^(-40)', 'p := 10^(-12)', 'a-(1-p)-(p-p^2)+h-p^2 =', 'h-p^2+(a-(1-p)-(p-p^2)) =',
                '(a-(1-p))*10^12-(1-p)-p+h =', '((a-1+p)/p-1+p)/p-1+h =', '1/(a-(1-p)-(p-p^2)-p^2) =')
    for x, alvo in zip(r, [Q(1, 10**40)]*4, strict=False):
        conferir(x, alvo)
    assert r[4].valor is None and r[4].erro


@pytest.mark.parametrize('semente', range(20))
def test_cadeias_sorteadas(semente):
    s = random.Random(3100 + semente)
    passo, total = s.randint(3, 13), 45
    termos, atual = [], Q(1)
    for k in range(passo, total, passo):
        prox = Q(s.randint(1, 9), 10**k)
        termos.append(atual - prox)
        atual = prox
    h = Q(s.choice([-1, 1]) * s.randint(1, 9), 10**60)
    termos.append(atual - h)
    conta = s.choice(UNS[:2]) + ''.join(f'-(({t.numerator})/({t.denominator}))' for t in termos)
    r = valores(f'd := {conta}', 'd =', 'd/d =', f'd*10^60 =')
    for x, alvo in zip(r, [h, 1, h*10**60], strict=True):
        conferir(x, alvo)


@pytest.mark.parametrize('s', [1, -1])
@pytest.mark.parametrize('t', [1, 3])
def test_produto_de_vetores_que_da_um_numero_complexo(s, t):
    r = valores(f't := {t}', f'h := ({s})*10^(-6)', 'v := (cos(t)+i*sin(t))/exp(i*t)', 'd := [v;1-i*h]*[1|-1]', 'Re(d) =',
                'Im(d) =', 'd/(i*h) =', '[sin(1);2]*[1|3]-6 =')
    for x, alvo in zip(r[:3], [0, Q(s, 10**6), 1], strict=True):
        conferir(x, alvo)
    conferir(r[3], Q('0.841470984807896506652502321630298999622563'))
