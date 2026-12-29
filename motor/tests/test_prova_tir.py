# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""O índice de uma soma faz parte do valor de cada parcela na prova por intervalos."""
from fractions import Fraction

import pytest

from mc_motor import calculo as C, linear as L, raiz as R


def folha(*linhas):
    return C.calcular_formulas([(str(i), f) for i, f in enumerate(linhas)])


def test_cada_parcela_usa_seu_proprio_indice():
    # De -3 a 4, a soma dos quadrados vale 44. Repetir no mesmo avaliador,
    # como na prova das duas pontas e do intervalo da raiz.
    av = R.Avaliador(C.Ambiente(), {})
    no = L.ler_expressao("sum(j;-3;4;(j^2+1)*x)")
    for k in (1, 7, -2, 3, 1):
        valor = av.ver(no, {"x": av.fixo(av.ponto(k))}).v
        assert valor.a == valor.b == 52*k


@pytest.mark.parametrize("fluxos,raiz", [
    ([-80000, 18000, 22000, 26000, 28000, 30000], "0.151483431301190961099618996693"),
    ([-100,40,80], "0.116515138991168001317609438746"),
])
def test_tir_igual_a_conta_por_extenso(fluxos, raiz):
    f = "F := ["+";".join(map(str,fluxos))+"]"
    soma = f"vpl(r) := sum(j;0;{len(fluxos)-1};F_[j+1]/(1+r)^j)"
    extenso = "vpl(r) := "+"+".join(f"F_[{j+1}]/(1+r)^{j}" for j in range(len(fluxos)))
    resolver = "resolver(vpl(r)=0;r;0,1) ="
    r = folha(f,soma,resolver)[-1]
    controle = folha(f,extenso,resolver)[-1]
    assert r.preciso == controle.preciso == raiz
    assert not r.aviso and not r.erro, r
    # Com 1+r positivo, VPL é estritamente decrescente e troca de sinal.
    def vpl(t):
        return sum(f/(1+t)**j for j,f in enumerate(fluxos))
    t = Fraction(raiz)
    assert vpl(t-Fraction(1,10**25)) > 0 > vpl(t+Fraction(1,10**25))


def test_cache_nao_mistura_capturas_e_somas_aninhadas():
    av = R.Avaliador(C.Ambiente(), {})
    expr = L.ler_expressao("sum(j;1;3;sum(k;1;4;(10*j+k)*x))")
    for t in (1, 0, -1):
        assert av.ver(expr, {"x":av.fixo(av.ponto(t))}).v == 270*t


def test_indice_que_muda_com_a_incognita_nao_vira_constante():
    av = R.Avaliador(C.Ambiente(), {})
    with pytest.raises(R.Fora):
        av.ver(L.ler_expressao("sum(j;1;x;j*x)"), {"x":av.fixo(av.ponto(3))})
