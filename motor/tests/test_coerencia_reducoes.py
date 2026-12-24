# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT


"""Referências exatas por linearidade, definição do determinante
e exp(it) = cos(t) + i sen(t) para t real. Inclui controles que não se anulam."""
from fractions import Fraction

import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial
from mc_motor.mcp.servidor import _resultados


def folha(*formulas):
    return C.calcular_formulas([(f"r{i}", f) for i, f in enumerate(formulas)])


def conferir(r, alvo):
    assert r.tipo_valor == 'real' and r.valor and not (r.erro or r.aviso), r
    assert Fraction(r.preciso) == Fraction(alvo), r


@pytest.mark.parametrize('operacao', [
    'sum([a;-1;h])', 'sum([h;a;-1])', 'sum(v)', 'sum(b;v;b)',
    'sum(b;1;3;v_[b])', '[a;1-h]*[1|-1]', '[a;1-h]*[1;-1]',
    '([a;1-h|0;1]*[1;0|-1;1])_[1;1]', 'det([a;1-h|1;1])',
    '([a;1]-[1-h;1])_[1]', '([a;1]+[h-1;-1])_[1]',
    'f(a;h)', 'det([a;1-h;0|1;1;0|0;0;1])',
])
@pytest.mark.parametrize('p,s', [(6,1), (40,-1), (121,1)])
def test_mesmas_parcelas_na_soma_no_produto_e_no_determinante(operacao, p, s):
    r = folha('f(x;y) := sum([x;-1;y])', f'h := ({s})*10^(-{p})',
              'a := exp(1)*exp(-1)', 'v := [h;a;-1]', 'k := a-1+h',
              'd := '+operacao, 'a := 11', 'd =', 'd/h =', 'u := d/d',
              'u+2 =', '(1/d)*d =', '1/d =', 'se(d*h>0;7;1/0) =', '1/(d-h) =', '3+4 =')
    h = Fraction(s, 10**p)
    for i, alvo in [(4,h),(5,h),(7,h),(8,1),(9,1),(10,3),(11,1),(12,1/h),(13,7),(15,7)]:
        conferir(r[i], alvo)
    assert r[14].valor is None and r[14].erro and 'zero' in r[14].erro


@pytest.mark.parametrize('n', [1,3,5,'7/3','-2'])
@pytest.mark.parametrize('eixo', ['1','i'])
@pytest.mark.parametrize('p,s', [(6,1),(6,-1),(20,1),(20,-1),(40,1),(87,-1)])
def test_fase_recupera_as_duas_componentes_e_a_dependencia(n, eixo, p, s):
    r = folha(f't := {n}',f'h := ({s})*10^(-{p})',
              f'd := (cos(t)+i*sin(t))/exp(i*t)-1+{eixo}*h',
              'Re(d) =', 'Im(d) =', 'u := d/d', 'u =', 'u+2 =', '(1/d)*d =',
              'Re(1/d) =', 'Im(1/d) =', 'd/(h*'+eixo+') =', '3+4 =')
    h = Fraction(s,10**p)
    x,y = (h,0) if eixo=='1' else (0,h)
    for i, alvo in enumerate([x,y,1,1,3,1,x/h**2,-y/h**2,1,7],3):
        conferir(r[i], alvo)
    assert 'TypeError' not in str(r)


def test_determinante_nulo_e_contraprova_com_unidade():
    r = folha('a := exp(1)*exp(-1)', 'b := det([a;1|1;1])', 'b =', '1/b =',
              'h := 10^(-70)', 'q := sum([a [m];-1 [m];h [m]])', 'q = [mm]', '3+4 =')
    conferir(r[2], 0)
    assert r[3].erro and not r[3].valor
    conferir(r[6], '1e-67')
    assert r[6].unidade == 'mm'
    conferir(r[7], 7)


def test_uma_componente_pequena_legitima_continua_ali():
    r = folha('t := 2', 'h := 10^(-65)',
              'd := (cos(t)+i*sin(t))/exp(i*t)-1+h+i*h^2',
              'Re(d) =', 'Im(d) =', 'd/d =', 'Re(d/h) =', 'Im(d/h) =')
    for q, alvo in zip(r[3:],('1e-65','1e-130',1,1,'1e-65'),strict=True):
        conferir(q, alvo)


def test_indeterminacao_nao_e_booleano_nem_zero_confirmado():
    sem_casas = sp.Add(sp.pi,-sp.pi,evaluate=False).evalf(30)
    assert sem_casas.is_Float and sem_casas._prec < 2
    with pytest.raises(C.DominioIncerto):
        C._decimal_real(sem_casas)
    assert C._perdeu_precisao(sp.Symbol('x',real=True),sp.Float(1),sp.Float(2)) is None


def test_sem_algarismos_nao_reentra_pelo_arredondamento_ou_pela_definicao():
    sem_casas = sp.Add(sp.pi,-sp.pi,evaluate=False).evalf(30)
    for casas,modo in [(None,None), (5,'fixa'), (4,'cientifica')]:
        with pytest.raises(C.DominioIncerto):
            C.formatar(sem_casas, casas, modo)
    with pytest.raises(C.DominioIncerto):
        C._conferir_finito(C.U.pura(sem_casas))


def test_esgotamento_pede_reavaliacao_da_fonte_antes_do_decimal():
    v = sp.cos(sp.Rational(1,10**90)) - 1
    assert v.evalf(30)._prec < 2
    # cos(h)-1 = -h²/2 + O(h⁴). A escala aqui é muito menor que a precisão inicial.
    assert C.formatar(v)[0]=='-5e-181'
    assert C.formatar(v, 3, 'cientifica')[1]==-5e-181
    assert C.formatar(sp.sin(1)**2+sp.cos(1)**2-1)[0]=='0'


@pytest.mark.parametrize('expr', ['sum([a;-1;h])','(cos(3)+i*sin(3))/exp(3*i)-1+i*h'])
def test_mesmo_resultado_no_memorial_e_no_agente(expr):
    expressoes=['a := exp(1)*exp(-1)','h := 10^(-40)','d := '+expr,'u := d/d','u =','u+2 =']
    texto='mc-livre 1\n\n'+'\n\n'.join(
        f'::: formula {{id=r{i} x=20 y={20+i*20}}}\n{x}\n:::' for i,x in enumerate(expressoes))+'\n'
    m=ler_texto(texto)
    for rota in [calcular_memorial(m),_resultados(m)]:
        assert [r.get('valor') for r in rota['blocos'][3:]]==['1','1','3']


@pytest.mark.parametrize('forma', [
    'exp(-i*t)/(cos(t)-i*sin(t))',
    '(cos(t)+i*sin(t))^2/exp(2*i*t)',
    'exp(-i*t)*(cos(t)+i*sin(t))',
    '(cos(t)-i*sin(t))*(cos(t)+i*sin(t))',
    '(cos(t)+i*sin(t))/exp(i*t)',
])
def test_diversas_fatoracoes_preservam_a_mesma_fase(forma):
    r = folha('t := 3/10', 'h := 10^(-80)', 'z := '+forma, 'd := z-1+i*h',
              'Re(d) =','Im(d) =','Re(1/d) =','Im(1/d) =','u := d/d','u+2 =',
              '1/(z-1) =', '3+4 =')
    for i,alvo in [(2,1),(4,0),(5,'1e-80'),(6,0),(7,'-1e80'),(8,1),(9,3),(11,7)]:
        conferir(r[i],alvo)
    assert r[10].erro and r[10].valor is None


@pytest.mark.parametrize('conta', [
    'sum(k;1;128;sin(k))', 'sum(k;1;200;exp(-k))', 'prod(k;1;140;sin(k/140))',
    'sum(k;1;512;sin(k))',
])
def test_series_longas_conservam_a_via_numerica(conta):
    # Gabarito numérico independente da redução de grandezas e do SymPy.
    import mpmath as mp
    with mp.workdps(70):
        n = int(conta.split(';')[2])
        if conta.startswith('prod'):
            alvo = mp.fprod(mp.sin(mp.mpf(i)/n) for i in range(1,n+1))
        else:
            alvo = mp.fsum(mp.sin(i) if 'sin' in conta else mp.exp(-i) for i in range(1,n+1))
        r = folha(conta+' =')[0]
        assert not r.erro and r.preciso, r
        assert abs(mp.mpf(r.preciso)/alvo-1)<mp.mpf('1e-24')


@pytest.mark.parametrize('expr', ['[h;a;-1]', '[a;h;-1]', '[sin(2)^2;cos(2)^2;h;-1]', '[a;-1;h]'])
@pytest.mark.parametrize('p', [64,180])
def test_cancelamento_para_zero_nao_pode_perder_a_parcela(expr,p):
    r = folha(f'h := 10^(-{p})', 'a := sin(2)^2+cos(2)^2', 'd := sum('+expr+')',
              'd =', '1/d =', 'u := d/d', 'u+2 =', 'd/h =')
    for i, alvo in enumerate([f'1e-{p}', f'1e-{p}',10**p,1,3,1],2):
        conferir(r[i],alvo)


def test_produtos_com_somatorio_extenso_mantem_o_numero():
    r = folha('g(t) := t*t', 'b := sum(k;1;128;sin(k))', 'f := b*b','g(b) =')
    for q in r[2:]:
        assert q.valor and not (q.erro or q.aviso)
        assert abs(float(q.preciso) - float(r[1].preciso)**2)<1e-14


@pytest.mark.parametrize('corpo,ponto,coeficiente,base', [
    ('ln(3*x+1)/ln(2)', 1, '3/4', 2),
    ('ln(x)/ln(2)', 4, '1/4', 2),
    ('ln(5*x-1)/ln(3)', 2, '5/9', 3),
    ('ln(2*x+3)/ln(7)', 1, '2/5', 7),
    ('ln(x)/ln(10)', 1, '1', 10),
])
def test_derivada_de_quociente_preserva_precisao_da_amostra(corpo,ponto,coeficiente,base):
    # Oráculo C15 e controles. (ln(ax+b)/ln(c))' = a / ((ax+b) ln(c)).
    r = folha(f'derivada(({corpo});x;{ponto}) =')[0]
    assert r.valor and r.preciso and not r.erro and not r.aviso, r
    alvo = sp.Rational(coeficiente)/sp.log(base)
    assert abs(sp.N(sp.Rational(r.preciso)/alvo-1,40)) < sp.Rational(1,10**12)
    assert r.selo == 'conferido'  # G05: era certo com aviso; os intervalos agora provam o valor
