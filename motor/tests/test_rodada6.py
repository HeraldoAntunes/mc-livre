# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Sexta auditoria externa, reproduzida no motor: derivada em que o arredondamento cobre a inclinação (D01),
integral que perde o pico na raiz de uma quadrática (D02) e integral até o infinito que perde o suporte de um
triângulo (D03).

Nos três, os dois cálculos concordaram porque erraram juntos. Os controles são identidades que não dependem do
motor: somar uma constante não muda a derivada; trocar a variável, partir o intervalo ou ampliar o intervalo por
onde a função é zero não muda a integral; inverter os limites troca o sinal. O número certo ou "inconclusivo";
nunca o número errado."""
import pytest

from mc_motor.calculo import calcular_formulas


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


def _certo_ou_inconclusivo(formula, certo):
    r = _uma(formula)
    if r.erro is None:
        assert r.valor == certo, (formula, r.valor)
    else:
        assert "inconclusivo" in r.erro, (formula, r.erro)
    return r


# ---------- D01: a constante que somava ruído à inclinação ----------
# Fonte dos valores: a derivada de c + g(x) é a de g(x) para toda constante c (regra da soma); d/dx x = 1,
# d/dx sin(x) = cos(x) = 1 em 0, d/dx x^2 = 2x = 2 em 1, d/dx (10^-50·x) = 10^-50.

@pytest.mark.parametrize("formula, certo", [
    ("derivada(10^50+x;x;0) =", "1"),
    ("derivada(10^50+x;x;1) =", "1"),
    ("derivada(10^(-50)*x;x;0) =", "1e-50"),
    ("derivada(1+10^(-50)*x;x;0) =", "1e-50"),
    ("derivada(1+10^(-50)*x;x;0)*10^50 =", "1"),
    ("derivada(1+10^(-51)*x;x;0) =", "1e-51"),
    ("derivada(10^50+sin(x);x;0) =", "1"),
])
def test_d01_memorial_do_auditor(formula, certo):
    """derivadas.mcl, r1 a r6 e r9: a rc.4 deu 0, 0, 5,34552942e-51, 0,534552942, 0 e 0."""
    _certo_ou_inconclusivo(formula, certo)


@pytest.mark.parametrize("constante", ["10^20", "10^35", "10^45", "10^50", "-10^50", "10^80", "1/3*10^60"])
@pytest.mark.parametrize("corpo, ponto, certo", [
    ("x", "0", "1"),
    ("x", "1", "1"),
    ("sin(x)", "0", "1"),
    ("x^2", "1", "2"),
    ("x^2", "0", "0"),
    ("3*x", "-2", "3"),
])
def test_d01_somar_constante_nao_muda_a_derivada(constante, corpo, ponto, certo):
    """Controle por identidade: a mesma derivada com e sem a constante (ou inconclusivo com ela)."""
    sem = _uma(f"derivada({corpo};x;{ponto}) =")
    assert sem.erro is None and sem.valor == certo, (corpo, sem.valor, sem.erro)
    _certo_ou_inconclusivo(f"derivada({constante}+{corpo};x;{ponto}) =", certo)


@pytest.mark.parametrize("formula", [
    "derivada(x+abs(x);x;0) =",
    "derivada(10^45+x+abs(x);x;0) =",
    "derivada(10^20+x+abs(x);x;0) =",
    "derivada(10^50+x+abs(x);x;0) =",
    "derivada(10^45+abs(x);x;0) =",
    "derivada(-10^45+abs(x-1);x;1) =",
    "derivada(10^50*x+abs(x);x;0) =",
    "derivada(10^50*(x-1)+abs(x-1);x;1) =",
])
def test_d01_bico_com_constante_nunca_vira_numero(formula):
    """derivadas.mcl, r7 e r8: o bico segue "não existe" ou inconclusivo; a rc.4 deu 1 com a constante 10^45, e
    10^50 em 10^50·x + abs(x), em que o salto 2 entre as laterais ficava no ruído da inclinação 10^50."""
    r = _uma(formula)
    assert r.valor is None and r.erro is not None, (formula, r.valor)
    assert "não existe" in r.erro or "inconclusivo" in r.erro, (formula, r.erro)


@pytest.mark.parametrize("formula, certo", [
    ("derivada(10^300+x;x;0) =", "1"),
    ("derivada(10^50*x+x*abs(x);x;0) =", "1e50"),
    ("derivada(10^20*x+abs(x)^(3/2);x;0) =", "1e20"),
])
def test_d01_inclinacao_grande_ou_constante_enorme(formula, certo):
    """A mesma ideia com a escala na inclinação: a parcela x·|x| e |x|^(3/2) têm derivada 0 em 0."""
    _certo_ou_inconclusivo(formula, certo)


def test_d01_controles_que_continuam():
    """Contas simples com resposta exigida e as decisões que continuam valendo."""
    for formula, certo in [("derivada(x;x;0) =", "1"), ("derivada(x^2;x;3) =", "6"), ("derivada(sin(x);x;0) =", "1"),
                           ("derivada(10^(-35)*x;x;1) =", "1e-35"), ("derivada(exp(x);x;0) =", "1")]:
        r = _uma(formula)
        assert r.erro is None and r.valor == certo, (formula, r.valor, r.erro)
    r = _uma("derivada(abs(x)^(10001/10000);x;0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)
    r = _uma("derivada(abs(x);x;0) =")
    assert r.valor is None and "não existe" in (r.erro or ""), (r.valor, r.erro)
    r = _uma("derivada(sign(x)*sqrt(abs(x));x;0) =")
    assert r.valor is None and "não existe" in (r.erro or ""), (r.valor, r.erro)


# ---------- D02: o pico que mora na raiz da quadrática ----------
# Fonte dos valores: com u = x^2 (du = 2x·dx), ∫ de 0 a 1 de 20000·x·exp(−((x^2 − 1/3)/0,0001)^2) dx = 10000·∫ de
# 0 a 1 de exp(−((u − 1/3)/0,0001)^2) du = 10000·0,0001·√π = √π (as caudas fora de [0; 1] são desprezíveis), e a
# parcela 1 soma 1: o total é 1 + √π = 2,772453851. Com largura 0,001 e 2000·x, a mesma conta dá 1 + √π.

Q = "1+20000*x*exp(-((x^2-1/3)/0.0001)^2)"


@pytest.mark.parametrize("formula, certo", [
    (f"integral({Q};x;0;1) =", "2,772453851"),
    (f"integral({Q};x;1;0) =", "-2,772453851"),
    ("integral(20000*x*exp(-((x^2-1/3)/0.0001)^2);x;0;1) =", "1,772453851"),
    ("integral(1+2000*x*exp(-((x^2-1/3)/0.001)^2);x;0;1) =", "2,772453851"),
    ("integral(1+2000*x*exp(-((x^2-1/3)/0.001)^2);x;1;0) =", "-2,772453851"),
    ("integral(1+20000*x*exp(-((1/3-x^2)/0.0001)^2);x;0;1) =", "2,772453851"),
])
def test_d02_memorial_do_auditor(formula, certo):
    """quadratica.mcl, r0, r4 e r6, e a largura 0,001: a rc.4 deu 1 e −1."""
    r = _certo_ou_inconclusivo(formula, certo)
    assert r.valor not in ("1", "-1"), (formula, r.valor)


def test_d02_mudanca_de_variavel_e_partes_dao_a_mesma_area():
    """Controles: a integral em u (r1), as duas partes (r2 + r3) e o trecho do pico (r5)."""
    r1 = _uma("integral(1+10000*exp(-((x-1/3)/0.0001)^2);x;0;1) =")
    assert r1.erro is None and r1.valor == "2,772453851", (r1.valor, r1.erro)
    r5 = _uma(f"integral({Q};x;0.57;0.59) =")
    assert r5.erro is None and r5.valor == "1,792453851", (r5.valor, r5.erro)
    r2 = _uma(f"integral({Q};x;0;sqrt(1/3)) =")
    r3 = _uma(f"integral({Q};x;sqrt(1/3);1) =")
    r0 = _uma(f"integral({Q};x;0;1) =")
    if None not in (r0.numero, r2.numero, r3.numero):
        assert abs(r2.numero + r3.numero - r0.numero) < 1e-9 * r0.numero, (r0.numero, r2.numero, r3.numero)


def test_d02_controle_simples_segue():
    r = _uma("integral(x^2;x;0;1) =")
    assert r.erro is None and r.valor == "0,3333333333", (r.valor, r.erro)


# ---------- D03: o triângulo que some quando o limite vira infinito ----------
# Fonte dos valores: max(1 − 1000·|x − 1/3|; 0) é um triângulo de altura 1 e base 0,002 (área 0,001) e vale zero fora
# dele; max(1 − |x − 100|; 0) tem altura 1 e base 2 (área 1). Ampliar o intervalo por onde a função é zero não muda
# a área. ∫ de −∞ a ∞ de exp(−x^2) = √π e ∫ de 0 a ∞ de exp(−x) = 1.

T1 = "max(1-1000*abs(x-1/3);0)"
T2 = "max(1-abs(x-100);0)"


@pytest.mark.parametrize("formula, certo", [
    (f"integral({T1};x;0;∞) =", "0,001"),
    (f"integral({T1};x;-∞;∞) =", "0,001"),
    (f"integral({T1};x;-∞;1) =", "0,001"),
    (f"integral({T2};x;-∞;∞) =", "1"),
    (f"integral({T2};x;0;∞) =", "1"),
    (f"integral({T2};x;-∞;200) =", "1"),
])
def test_d03_memorial_do_auditor(formula, certo):
    """triangulo.mcl, r1 a r4: a rc.4 deu 0 nos quatro."""
    r = _certo_ou_inconclusivo(formula, certo)
    assert r.valor != "0", (formula, r.valor)


@pytest.mark.parametrize("limites, certo", [
    ("0;1", "0,001"), ("0;10", "0,001"), ("-1000;1000", "0,001"), ("0;1000", "0,001"),
])
def test_d03_ampliar_intervalo_finito_nao_muda_a_area(limites, certo):
    _certo_ou_inconclusivo(f"integral({T1};x;{limites}) =", certo)


def test_d03_controles_que_continuam():
    for formula, certo in [(f"integral({T1};x;0;1) =", "0,001"), (f"integral({T2};x;99;101) =", "1"),
                           ("integral(exp(-x^2);x;-∞;∞) =", "1,772453851"), ("integral(exp(-x);x;0;∞) =", "1")]:
        r = _uma(formula)
        assert r.erro is None and r.valor == certo, (formula, r.valor, r.erro)
