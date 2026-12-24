# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A recusa por tamanho diz a causa verdadeira. A do logaritmo continua sendo a do logaritmo."""
import threading
import time

import mpmath
import pytest

from mc_motor import calculo as C


def perguntas(*formulas):
    return [r for r in C.calcular_formulas([(f'r{i}', f) for i, f in enumerate(formulas)]) if r.tipo == 'pergunta']


DUZENTOS = ('i := 1..200', 'v := sin(i)')


def referencia(n):
    with mpmath.workdps(50):
        v = [mpmath.sin(k) for k in range(1, n + 1)]
        m = mpmath.fsum(v) / n
        return m, mpmath.sqrt(mpmath.fsum((x - m)**2 for x in v) / (n - 1))


def test_lista_grande_responde_quando_ha_divisao_ou_comparacao(monkeypatch):
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)  # confere o valor, não a velocidade da máquina
    r = perguntas(*DUZENTOS, 's := desvio(v)', '1/s =', '1/media(v) =', 's/media(v) =', '1/(s-s) =', 'se(s>1/2;1;0) =',
                  'moda([media(v);media(v);1]) =')
    m, s = referencia(200)
    for x, alvo in zip(r[:3], [1/s, 1/m, s/m], strict=True):
        assert x.valor and abs(mpmath.mpf(x.preciso) - alvo) <= abs(alvo) * mpmath.mpf('1e-25'), x
    assert r[3].valor is None and 'zero' in r[3].erro
    assert r[4].valor == '1' and r[5].valor and not r[5].erro


@pytest.mark.parametrize('antes,conta', [
    (['q := sum(k;1;2000;sin(k))'], '1/q ='), (['p := prod(k;1;200;1+sin(k)/k)'], '1/p ='),
    (['q := sum(j;1;20;sum(k;1;20;sin(j*k)))'], '1/q ='), (['f(a;b) := sin(a+b)', 'p := matriz(6;6;f)^3'], '1/p_[1;2] ='),
])
def test_somas_produtos_e_matrizes_grandes_respondem(antes, conta, monkeypatch):
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)
    r, = perguntas(*antes, conta)
    assert r.valor and not r.erro, r


def test_o_que_passa_do_limite_e_recusado():
    dobra = ['d0 := sin(1)'] + [f'd{k} := d{k-1}^2+d{k-1}*cos({k})' for k in range(1, 21)]
    r = perguntas(*dobra, '1/d12 =', '1/d20 =', *DUZENTOS[:1], 'w := exp(i/50)*sqrt(i)*ln(i+1)', '1/desvio(w) =', '3+4 =')
    for x in r[:3]:
        assert x.valor is None and 'termos demais' in x.erro and 'logaritmo' not in x.erro, x
    assert r[3].valor == '7'


def test_a_potencia_que_vai_ser_recusada_nao_chega_a_ser_calculada(monkeypatch):
    """O SymPy leva segundos numa potência destas, e o tamanho do resultado já se sabe pela base."""
    maiores, original = [], C.U.Grandeza.__pow__

    def anotar(base, expoente):
        if C.D.preservar.get():
            maiores.append(int(C.sp.count_ops(base.valor)))
        return original(base, expoente)
    monkeypatch.setattr(C.U.Grandeza, '__pow__', anotar)
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)
    dobra = ['d0 := sin(1)'] + [f'd{k} := d{k-1}^2+d{k-1}*cos({k})' for k in range(1, 13)]
    r, = perguntas(*dobra, '1/d12 =')
    assert r.valor is None and r.erro == C.CONTA_GRANDE
    assert maiores and max(maiores) < C.MAX_NOS_RELEITURA, maiores


def test_a_potencia_no_limite_responde_e_acima_dele_e_recusada(monkeypatch):
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)
    monkeypatch.setattr(C, 'MAX_NOS_EXATO', 1)
    base = C.sp.sin(1) + C.sp.cos(2) + C.sp.exp(3)
    for expoente in (2, 3):
        nos = int(C.sp.count_ops(base ** expoente))
        with C.D.durante(C.D.preservar):
            monkeypatch.setattr(C, 'MAX_NOS_RELEITURA', nos)
            assert C._aplicar('^', C.U.pura(base), C.U.pura(expoente)).valor == base ** expoente
            monkeypatch.setattr(C, 'MAX_NOS_RELEITURA', nos - 1)
            with pytest.raises(C.DominioIncerto):
                C._aplicar('^', C.U.pura(base), C.U.pura(expoente))


@pytest.mark.parametrize('v', ['sin(1)+cos(2)', '2*sin(1)+2*sqrt(3)', 'sin(1)+I*cos(2)', '(sin(1)+pi)**2+sin(1)*cos(5)',
                               'sqrt(2)+sqrt(3)', '1+I'])
def test_a_potencia_de_soma_e_a_mesma_do_sympy(v, monkeypatch):
    monkeypatch.setattr(C, 'MAX_NOS_EXATO', 0)
    volt = C.U.grandeza_da_unidade(C.L.ler_unidade('V'))
    kelvin = C.dataclasses.replace(C.U.pura(C.sp.sympify(v)), absoluta=True, escala='°C')
    for base in (C.U.pura(C.sp.sympify(v)), C.dataclasses.replace(volt, valor=C.sp.sympify(v)), kelvin):
        for n in (2, 3, 7):
            with C.D.durante(C.D.preservar):
                assert C._potencia_de_soma(base, C.U.pura(n)) == base ** C.U.pura(n)


def test_a_conta_grande_e_funda_e_recusada_antes_de_conferir_o_divisor(monkeypatch):
    """A última operação de 1/d11 é um +. O divisor sai da releitura com 5.116 termos."""
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)
    monkeypatch.setattr(C, '_valor_divisor', lambda v: pytest.fail('conferiu um divisor acima do limite')
                        if C.sp.count_ops(v) > C.MAX_NOS_RELEITURA else v)
    dobra = ['d0 := sin(1)'] + [f'd{k} := d{k-1}^2+d{k-1}*cos({k})' for k in range(1, 12)]
    r = perguntas(*dobra, '1/d8 =', '1/d11 =', '3+4 =')
    assert r[0].valor and r[1].valor is None and r[1].erro == C.CONTA_GRANDE and r[2].valor == '7', r


def test_o_limite_de_niveis_deixa_folga_para_um_computador_lento(monkeypatch):
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)
    dobra = ['d0 := sum(j;1;34;sin(j)/8)'] + [f'd{k} := d{k-1}^2+d{k-1}*cos({k})' for k in range(1, 7)]
    r, = perguntas(*dobra, '1/d6 =')  # 6.716 termos e 7 níveis
    assert r.valor is None and r.erro == C.CONTA_GRANDE


def test_a_conta_grande_e_rasa_continua_respondendo(monkeypatch):
    """São 4.397 termos na releitura inteira, mas com poucas somas dentro de somas: calcula-se depressa."""
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', 60.0)
    r, = perguntas(*DUZENTOS, 'w := cos(i)', 'media(v)*media(w)/(desvio(v)*desvio(w)) =')
    assert r.valor == '-0,00000171747119' and not r.erro, r


def test_a_soma_simples_que_nunca_dependeu_do_limite_continua_respondendo(monkeypatch):
    monkeypatch.setattr(C, 'MAX_NOS_RELEITURA', 250)
    r, = perguntas('1/(' + '+'.join(f'sin({k})' for k in range(1, 201)) + ') =')
    assert r.valor and not r.erro, r


def test_o_prazo_da_releitura_nao_corta_a_conta_pequena(monkeypatch):
    monkeypatch.setattr(C, 'PRAZO_RELEITURA', -1.0)
    r = perguntas('a := exp(2)*exp(-2)', 'soma([a;10^(-40);-1]) =', '1/(sin(1)+cos(2)) =')
    assert r[0].valor == '1e-40' and r[1].valor
    r, = perguntas(*DUZENTOS, '1/desvio(v) =')
    assert r.valor is None and 'termos demais' in r.erro


def test_o_conselho_da_mensagem_resolve():
    r = perguntas('i := 1..100', 'v := sin(i)', 'w := round(v; 12)', '1/desvio(w) =', 'media(w)/desvio(w) =')
    assert r[0].valor == '1,403365574' and r[1].valor and not r[1].erro


def test_a_duvida_no_logaritmo_continua_com_a_mensagem_dela():
    # vale ln(0), mas o motor não tem como provar
    r, = perguntas('ln(ln(root(sqrt(5)+2;3)-root(sqrt(5)-2;3)+7)-3*ln(2)) =')
    assert r.valor is None and 'logaritmo' in (r.erro or ''), r


def test_logaritmo_de_um_zero_provado_responde_como_ln_de_zero():
    zero, provado = perguntas('ln(0) =', 'ln(ln(6)-ln(2)-ln(3)) =')
    assert zero.valor is None and provado.valor is None and provado.erro == zero.erro


def test_cancelar_e_prazo_valem_no_meio_da_releitura():
    from mc_motor import prazo as P
    dobra = [('d0', 'd0 := sin(1)')] + [(f'd{k}', f'd{k} := d{k-1}^2+d{k-1}*cos({k})') for k in range(1, 13)]
    t = P.Trabalhadores()
    try:
        relogio = threading.Timer(4.0, t.cancelar.set)
        relogio.start()
        inicio = time.monotonic()
        with pytest.raises(P.Cancelado):
            while True:  # o Cancelar pode chegar em qualquer ponto da conta
                P.calcular_com_prazo([*dobra, ('q', '1/d10 =')], trabalhadores=t)
        assert time.monotonic() - inicio < 12
    finally:
        relogio.cancel()
        t.fechar()
    # 0,3 s, e não 1: num computador rápido e calmo a conta acaba em perto de 1 s
    r = P.calcular_com_prazo([*dobra, ('q', '1/d10 ='), ('z', '3+4 =')], prazo=0.3)
    assert r[-2].erro == P.DEMOROU and r[-1].valor == '7'
