# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Uma integral que vale zero mostra 0, não o ruído da quadratura. Uma integral pequena de verdade nunca vira zero."""
import mpmath
import pytest

from mc_motor import calculo as C


def calcular(expr, a, b, *antes):
    return C.calcular_formulas([(f'd{i}', d) for i, d in enumerate(antes)] + [('i', f'integral({expr};x;{a};{b}) =')])[-1]


@pytest.mark.parametrize('expr,a,b', [
    ('cos(x)', '0', 'pi'), ('sin(x)', '0', '2*pi'), ('sin(x)', '2*pi', '0'), ('x^4-1/5', '0', '1'), ('x^4-1/5', '1', '0'),
    ('x^4-1/5', '-1', '1'), ('x*exp(-x^2)', '-∞', '∞'), ('exp(x)-(e-1)', '0', '1'), ('sin(3*x)*cos(2*x)', '-pi', 'pi'),
    ('x^3*cos(x)', '-2', '2'), ('10^6*cos(x)', '0', 'pi'), ('se(x<sqrt(2);1;-1)', '0', '2*sqrt(2)'), ('se(x<1;1;-1)', '0', '2'),
    ('se(x<1/3;2;-1)', '0', '1'), ('sin(x)^2-1/2', '0', 'pi'), ('ln(x)-2*ln(2)+1', '1', '2'), ('k*cos(x)', '0', 'pi'),
    ('sin(x)-2*sin(1/2)^2', '0', '1'), ('max(x;0)+min(x;0)', '-1', '1'), ('abs(x)-1/2', '-1', '1'), ('se(x<0.7;1;-1)', '1.4', '0'),
])
def test_integral_nula_mostra_zero(expr, a, b):
    r = calcular(expr, a, b, 'k := 7/3')
    assert r.valor == '0' and not r.erro and float(r.preciso) == 0, r


@pytest.mark.parametrize('expr,a,b,alvo', [
    ('10^(-40)', '0', '1', '1e-40'), ('x', '0', '10^(-20)', '5e-41'), ('10^(-20)*sin(x)', '0', 'pi', '2e-20'),
    ('10^(-20)*exp(-x)', '0', '∞', '1e-20'), ('se(x<10^(-20);1;0)', '0', '1', '1e-20'),
    ('cos(x)+10^(-45)', '0', 'pi', 'pi*1e-45'), ('cos(x)-10^(-50)', '0', 'pi', '-pi*1e-50'),
    ('x^4-1/5+10^(-60)', '0', '1', '1e-60'), ('x+10^(-55)', '-1', '1', '2e-55'), ('sin(x)', '-1', '1+10^(-60)', 'sin(1)*1e-60'),
    ('x*exp(-x^2)+10^(-50)*exp(-x^2)', '-∞', '∞', 'sqrt(pi)*1e-50'),
])
def test_integral_pequena_de_verdade_continua_com_o_numero(expr, a, b, alvo):
    r = calcular(expr, a, b)
    with mpmath.workdps(60):
        certo = eval(alvo.replace('1e-', 'mpf(10)**-').replace('2e-', '2*mpf(10)**-').replace('5e-', '5*mpf(10)**-'),
                     {'mpf': mpmath.mpf, 'pi': mpmath.pi, 'sin': mpmath.sin, 'sqrt': mpmath.sqrt, 'exp': mpmath.exp})
        assert r.valor and r.valor != '0' and not r.erro, r
        assert abs(mpmath.mpf(r.preciso) - certo) <= abs(certo) * mpmath.mpf('1e-9'), (r, certo)


@pytest.mark.parametrize('expr,a,b', [
    ('se(x<10^(-40);1;0)', '0', '1'), ('se(abs(x-1/2)<10^(-45);1;0)', '0', '1'),
])
def test_pequena_demais_para_a_quadratura_nao_vira_zero(expr, a, b):
    r = calcular(expr, a, b)
    if r.valor is None:
        assert r.selo == 'inconclusivo', r
    else:  # a escala de x acha o degrau encostado na ponta
        assert (expr, r.valor) == ('se(x<10^(-40);1;0)', '1e-40') and r.selo != 'conferido', r


@pytest.mark.parametrize('expr,a,b,certo', [
    ('10^(-40)*exp(-x)', '0', '∞', '1e-40'), ('exp(-1000*x)', '1', '2', '5.0759588975494567653e-438'), ('10^(-300)*sin(x)', '0', 'pi', '2e-300'),
])
def test_a_area_pequena_sai_na_escala_dela(expr, a, b, certo):
    # eram recusadas: a quadratura parava por um erro fixo, maior que a área inteira
    r = calcular(expr, a, b)
    with mpmath.workdps(40):
        assert abs(mpmath.mpf(r.preciso) / mpmath.mpf(certo) - 1) < mpmath.mpf('1e-12'), r


def test_sem_prova_avisa_em_vez_de_mostrar_ruido(monkeypatch):
    monkeypatch.setattr(C, '_trechos_exatos', lambda *a: None)
    r = calcular('cos(x)', '0', 'pi')
    assert r.valor is None and 'confirmar se o resultado é zero' in r.erro and r.selo == 'inconclusivo'


def test_dentro_de_outra_conta_nada_muda():
    r = C.calcular_formulas([('a', 'integral(integral(x*y;y;-1;1);x;0;1) ='), ('b', 'k := integral(cos(x);x;0;pi)'),
                             ('c', 'k+2 ='), ('d', 'integral(cos(x);x;0;1) =')])
    assert r[0].valor == '0' and r[2].valor == '2' and r[3].valor.startswith('0,84147')


@pytest.mark.parametrize("n", (40, 80, 150))
def test_o_seno_num_trecho_minusculo_nao_e_zero(n):
    """De 0 a pi·10^-n a área é 1 − cos(pi·10^-n), quase pi²·10^(-2n)/2: 4,93·10^-160 com n = 80. O gabarito que diz 0 está errado."""
    r = C.calcular_formulas([("a", f"integral(sin(x); x; 0; pi*10^(-{n})) =")])[0]
    with mpmath.workdps(400):
        certo = 2 * mpmath.sin(mpmath.pi * mpmath.mpf(10) ** -n / 2) ** 2
        assert r.valor is not None and abs(mpmath.mpf(r.valor.replace(",", ".")) - certo) < certo * mpmath.mpf("1e-9"), (r.valor, r.erro)
