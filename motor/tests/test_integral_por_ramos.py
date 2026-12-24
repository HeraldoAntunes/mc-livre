# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral de uma expressão com `se` avalia os pontos por uma forma rápida, com a mesma resposta do avaliador da
folha. Perto da troca de ramo, em erro ou em dúvida, o ponto volta ao avaliador."""
from fractions import Fraction as Q

import mpmath
import pytest

from mc_motor import calculo as C
from mc_motor import linear as L

PULSO = 'se((0.000001*x)^2>2;se((0.000001*x)^2<2.000001;1;0);0)'


def funcao(texto, definicoes=()):
    amb = C.Ambiente()
    for nome, expr in definicoes:
        no = L.ler_formula(expr + ' =').expr
        amb.definir(nome, C.avaliar_grandeza(no, amb), no)
    return C._FuncaoNumerica(L.ler_formula(texto + ' =').expr, 'x', C.U.SEM, amb, {}, 'integral')


def test_a_conta_dificil_avalia_poucos_pontos_pelo_caminho_lento(monkeypatch):
    lentos = [0]
    original = C._FuncaoNumerica.grandeza

    def contar(self, valor):
        lentos[0] += 1
        return original(self, valor)
    monkeypatch.setattr(C._FuncaoNumerica, 'grandeza', contar)
    r, = C.calcular_formulas([('a', f'integral({PULSO};x;-∞;∞) =')])
    alvo = 2 / (mpmath.mpf('2.000001')**0.5 + mpmath.mpf(2)**0.5)
    assert r.valor and abs(mpmath.mpf(r.preciso) - alvo) < 1e-12 and r.selo.startswith('⚠')
    assert lentos[0] < 1500, lentos  # eram cerca de 30 mil


@pytest.mark.parametrize('texto,defs', [
    (PULSO, ()),
    ('se(x>k;x^2;se(x<-k e x>-3;exp(x);-1))', [('k', 'sin(1)')]),
    ('2*se(x>1 ou não(x>-1);sin(x);3)-x/7', ()),
    ('-(se(x<=1/3;1/3;x))', ()),
])
def test_mesmo_valor_do_avaliador_em_cada_ponto(texto, defs):
    with mpmath.workdps(C.DPS_NUMERICO):
        rapida, lenta = funcao(texto, defs), funcao(texto, defs)
        C._forma_rapida(rapida, mpmath.mpf(-4), mpmath.mpf(4))
        assert rapida.rapida is not None
        borda = mpmath.mpf(10) ** -35
        pontos = [mpmath.mpf(k) / 13 for k in range(-52, 53)] + [mpmath.mpf(1) / 3 + s * borda for s in (-1, 0, 1)]
        pontos += [s * (mpmath.sin(1) + d) for s in (-1, 1) for d in (-borda, 0, borda)]
        pontos += [s * mpmath.sqrt(2) * 10**6 * (1 + d) for s in (-1, 1) for d in (-borda, 0, borda, mpmath.mpf('1e-7'))]
        for x in pontos:
            a, b = rapida(x), lenta(x)
            assert abs(a - b) <= abs(b) * mpmath.mpf('1e-20'), (texto, x, a, b)


def test_ramo_que_nunca_vale_nao_da_erro_e_ramo_com_erro_da():
    r = C.calcular_formulas([('a', 'integral(se(x>2;ln(x-9);x);x;0;1) ='), ('b', 'integral(se(x>2;1/(x-x);x);x;0;3) ='),
                             ('c', 'integral(se(x>1 [m];1 [m];1 [s]);x;0 [m];2 [m]) =')])
    assert abs(Q(r[0].preciso) - Q(1, 2)) < Q(1, 10**20)
    assert r[1].valor is None and r[1].erro
    assert r[2].valor is None and (r[2].erro or r[2].aviso)
