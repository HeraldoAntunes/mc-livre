# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Oitava auditoria. Referências pela definição de derivada e pela área dos pulsos."""
from fractions import Fraction

import pytest

from mc_motor.calculo import calcular_formulas


def _conferir(formula, alvo):
    r = calcular_formulas([("a", formula)])[0]
    assert not r.aviso
    if alvo == "N":
        assert r.valor is None and r.numero is None and not r.valor_latex
        assert r.erro and "não existe" in r.erro
        return
    assert not r.erro and r.valor is not None, r.erro
    if formula.endswith(" [J]"):
        assert r.unidade == "J"
    obtido = Fraction(str(r.valor).replace(",", "."))
    certo = Fraction(alvo)
    assert abs(obtido - certo) <= abs(certo) / 10**9


# O quociente sen(c/h) ou cos(c/h) não tem limite para c não nulo. Já h·sen(c/h) tende a zero.
@pytest.mark.parametrize("formula, alvo", [
    ("derivada(se(x==0;0;x);x;0) =", "1"),
    ("derivada(se(x==0;0;x*cos(2*pi/x));x;0) =", "N"),
    ("derivada(se(x==0;0;x*sin(2*pi/x));x;0) =", "N"),
    ("derivada(se(abs(x)>0;x*cos(2*pi/x);0);x;0) =", "N"),
    ("derivada(se(x>0;x*cos(2*pi/x);x);x;0) =", "N"),
    ("derivada(se(x==0;0;x^2*sin(1/x));x;0) =", "0"),
    ("derivada(se(x==0;0;x*sin(1/x));x;0) =", "N"),
    ("derivada(x*cos(2*pi);x;0) =", "1"),
    ("derivada(se(x==3;6;2*x+(x-3)^2*cos(7/(x-3)));x;3) =", "2"),
    ("derivada(se(x==3;6;2*x+(x-3)*sin(7/(x-3)^2));x;3) =", "N"),
])
def test_oscilacao(formula, alvo):
    _conferir(formula, alvo)


def test_oscilacao_sem_prova_de_limite():
    r = calcular_formulas([("a", "derivada(se(x==0;0;x*cos(2*pi/x)^2);x;0) =")])[0]
    assert r.valor is None and r.erro and ("inconclusivo" in r.erro or "não existe" in r.erro)


# Em qualquer vizinhança aberta vale a inclinação do ramo interno, inclusive quando o centro é 10^30.
@pytest.mark.parametrize("formula, alvo", [
    ("derivada(se(abs(x)<10^(-10);2*x;x);x;0) =", "2"),
    ("derivada(se(abs(x)<10^(-50);2*x;x);x;0) =", "2"),
    ("derivada(se(abs(x)<10^(-50);abs(x);x);x;0) =", "N"),
    ("derivada(se(abs(x)<10^(-50);x;abs(x));x;0) =", "1"),
    ("derivada(se(x^2<10^(-110);2*x;x);x;0) =", "2"),
    ("derivada(se(abs(x-10^30)<1;2*(x-10^30);x-10^30);x;10^30) =", "2"),
    ("derivada(se(abs(x-10^30)<1;abs(x-10^30);x-10^30);x;10^30) =", "N"),
    ("derivada(se(x^2<=10^(-500);-3*x;0);x;0) =", "-3"),
    ("derivada(se(x<10^(-240);se(x>0;x;-x);0);x;0) =", "N"),
    ("derivada(se(abs(x+5)<10^(-90);x+5;0);x;-5) =", "1"),
])
def test_vizinhos(formula, alvo):
    _conferir(formula, alvo)


# floor entre dois inteiros é constante. A parcela linear dá a inclinação, |x| acrescenta ±1.
@pytest.mark.parametrize("formula, alvo", [
    ("derivada(floor(x+1/2);x;0) =", "0"),
    ("derivada(10^50+x+10^30*x^2;x;0) =", "1"),
    ("derivada(10^50+x+10^30*x^2+floor(x+1/2);x;0) =", "1"),
    ("derivada(10^65*x+abs(x);x;0) =", "N"),
    ("derivada(10^65*x+abs(x)+floor(x+1/3);x;0) =", "N"),
    ("derivada(x+abs(x)+10^25*x^2;x;0) =", "N"),
    ("derivada(abs(x)+x+10^25*x^2+floor(x+1/3);x;0) =", "N"),
    ("derivada(10^50+x+10^30*x^2+floor(x+1/2);x;0)*1 =", "1"),
    ("derivada(floor(x+10^(-20));x;0) =", "0"),
    ("derivada(floor(x+10^(-40));x;0) =", "0"),
    ("derivada(ceil(x-10^(-110));x;0) =", "0"),
    ("derivada(floor(x+2);x;0) =", "N"),
    ("derivada(ceil(x+2);x;0) =", "N"),
    ("derivada(floor(1+x^2)+3*x;x;0) =", "3"),
    ("derivada(ceil(1+x^2)+3*x;x;0) =", "N"),
    ("derivada(10^65*x+abs(x)+ceil(x-1/3);x;0) =", "N"),
])
def test_neutro(formula, alvo):
    _conferir(formula, alvo)


# Em zero, tanh(ax) e atan(ax) têm derivada a. Para c positivo, x/√(x²+c) vale zero.
@pytest.mark.parametrize("formula, alvo", [
    ("derivada(tanh(x);x;0) =", "1"),
    ("derivada(tanh(10^25*x);x;0) =", "1e25"),
    ("derivada(tanh(10^200*x);x;0) =", "1e200"),
    ("derivada(atan(10^200*x);x;0) =", "1e200"),
    ("derivada(sqrt(x^2+10^(-200));x;0) =", "0"),
    ("derivada(sqrt(x^2+10^(-500));x;0) =", "0"),
    ("derivada(sqrt(x^2+1);x;0) =", "0"),
    ("derivada(atan(x);x;0) =", "1"),
    ("derivada(tanh(-10^300*x);x;0) =", "-1e300"),
    ("derivada(atan(-10^250*x);x;0) =", "-1e250"),
    ("derivada(sqrt(x^2+10^(-700));x;0) =", "0"),
    ("derivada(sqrt(x^2);x;0) =", "N"),
    ("derivada(sqrt((x-4)^2+10^(-700))+3*x;x;4) =", "3"),
])
def test_suave(formula, alvo):
    _conferir(formula, alvo)


# Área = altura × largura, com troca de sinal se inverter os limites. Pontos isolados não alteram a área.
@pytest.mark.parametrize("formula, alvo", [
    ("integral(floor(x+0.67)-floor(x+0.66);x;0;1) =", "0.01"),
    ("integral(floor(x+0.67)-floor(x+0.66);x;0.33;0.34) =", "0.01"),
    ("integral(100*(floor(x+0.67)-floor(x+0.66));x;0;1) =", "1"),
    ("integral(100*(floor(x+0.67)-floor(x+0.66));x;1;0) =", "-1"),
    ("integral(100*(ceil(x+0.67)-ceil(x+0.66));x;0;1) =", "1"),
    ("integral(100*(floor(x+2/3)-floor(x+2/3-1/100));x;0;1) =", "1"),
    ("integral(100*(floor(x+2/3)-floor(x+2/3-1/100));x;1/3;1/3+1/100) =", "1"),
    ("integral(100*se(x>1/3;se(x<1/3+1/100;1;0);0);x;0;1) =", "1"),
    ("integral(1+10000*(floor(x+2/3)-floor(x+2/3-1/10000));x;0;1) =", "2"),
    ("integral(100*(floor(1.34-x)-floor(1.33-x));x;0;1) =", "1"),
    ("integral(100*(ceil(2*x+0.67)-ceil(2*x+0.66));x;0;1) =", "1"),
    ("integral(100*(floor(x-10+0.67)-floor(x-10+0.66));x;10;11) =", "1"),
    ("integral(10^8*(floor(x+2/3)-floor(x+2/3-10^(-8)));x;0;1) =", "1"),
])
def test_degraus(formula, alvo):
    _conferir(formula, alvo)


def test_excesso_de_degraus_sem_numero():
    r = calcular_formulas([("a", "integral(floor(10^7*x);x;0;1) =")])[0]
    assert r.valor is None and r.erro and "inconclusivo" in r.erro


@pytest.mark.parametrize("expoente", [35, 50])
def test_pulso_mais_estreito_que_a_precisao_da_quadratura(expoente):
    # A área seria 1. Não há casas suficientes para separar os dois cortes com segurança.
    f = f"integral(10^{expoente}*(floor(x+2/3)-floor(x+2/3-10^(-{expoente})));x;0;1) ="
    r = calcular_formulas([("a", f)])[0]
    assert r.valor is None and r.erro and "inconclusivo" in r.erro


# Potência × tempo = 100 W × 0,01 s = 1 J.
@pytest.mark.parametrize("formula, alvo", [
    ("integral(100 [W]*(floor(t/(1 [s])+0.67)-floor(t/(1 [s])+0.66));t;0;1 [s]) = [J]", "1"),
    ("integral(100 [W]*(floor(t/(1 [s])+0.67)-floor(t/(1 [s])+0.66));t;0.33 [s];0.34 [s]) = [J]", "1"),
    ("integral(se(t>0.33 [s];se(t<0.34 [s];100 [W];0 [W]);0 [W]);t;0;1 [s]) = [J]", "1"),
])
def test_energia(formula, alvo):
    _conferir(formula, alvo)


# Larguras 1/3 − 100/301, exp(−0,99) − exp(−1) e exp(−0,9999) − exp(−1).
@pytest.mark.parametrize("formula, alvo", [
    ("integral(se(x>0;se(1/x>3;se(1/x<3.01;1;0);0);0);x;0;1) =", "1/903"),
    ("integral(se(x>0;se(1/x>3;se(1/x<3.01;1;0);0);0);x;1/4;1) =", "1/903"),
    ("integral(se(x>100/301;se(x<1/3;1;0);0);x;0;1) =", "1/903"),
    ("integral(se(x>0;se(ln(x)>-1;se(ln(x)<-0.99;1;0);0);0);x;0;1) =", "0.003697249851"),
    ("integral(se(x>0;se(ln(x)>-1;se(ln(x)<-0.99;1;0);0);0);x;1/4;1) =", "0.003697249851"),
    ("integral(se(x>0;se(ln(x)>-1;se(ln(x)<-0.9999;1;0);0);0);x;0;1) =", "0.00003678978358"),
    ("integral(se(x>0;se(ln(x)>-1;se(ln(x)<-0.9999;1;0);0);0);x;1/4;1) =", "0.00003678978358"),
    ("integral(se(x>exp(-1);se(x<exp(-0.9999);1;0);0);x;0;1) =", "0.00003678978358"),
    # O primeiro pulso tem altura 2 e origem deslocada. Inverter os limites inverte o sinal.
    ("integral(se(x>2;se(1/(x-2)>3;se(1/(x-2)<3.01;2;0);0);0);x;3;2) =", "-2/903"),
    ("integral(se(x<1;se(1/(1-x)>3;se(1/(1-x)<3.01;1;0);0);0);x;0;1) =", "1/903"),
    ("integral(se(x>1;se(ln(x-1)>-1;se(ln(x-1)<-0.9999;1;0);0);0);x;0;2) =", "0.00003678978358"),
    ("integral(se(x>0;se(ln(x)>-1;se(ln(x)<-0.9999;1;0);0);0);x;1;0) =", "-0.00003678978358"),
])
def test_ramos(formula, alvo):
    _conferir(formula, alvo)


def test_nao_descarta_condicao_fora_do_dominio():
    # Sem prova de que pode desprezar o ramo, não aceitar o zero das amostras.
    f = "integral(se(x>0;se(sin(1/x)>0.999999999999;1;0);0);x;0;1) ="
    r = calcular_formulas([("a", f)])[0]
    assert r.valor is None and r.erro and "inconclusivo" in r.erro


@pytest.mark.parametrize("formula", [
    "integral(10^50*se(x>0;se(1/x>1;se(1/x<1+10^(-50);1;0);0);0);x;0;2) =",
    "integral(10^50*se(x>1/3;se(x<1/3+10^(-50);1;0);0);x;0;1) =",
    "integral(10^50*se(x>1/3;se(x<1/3+10^(-50);1;0);0);x;0;∞) =",
    "integral(100*(floor(10^50+x+0.67)-floor(10^50+x+0.66));x;0;1) =",
])
def test_cortes_que_perdem_precisao(formula):
    # As áreas são 1/(1+10^-50), 1, 1 e 1. Não confundir bordas próximas com um intervalo vazio.
    r = calcular_formulas([("a", formula)])[0]
    assert r.valor is None and r.erro and ("inconclusivo" in r.erro or "grande demais" in r.erro)
