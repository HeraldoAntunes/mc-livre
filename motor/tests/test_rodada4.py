# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Quarta auditoria externa, reproduzida no motor: derivada de limite lento (B02) e integral de pico estreito escrito
sem abs nem max (B03)."""
import pytest

from mc_motor.calculo import calcular_formulas


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


# ---------- auditoria 4, achado B02: o quociente chega devagar ao limite ----------
# Fonte dos valores: o quociente incremental de x·|x|^p em 0 é |h|^p pelos dois lados, e tende a 0 para p > 0; somar
# 2x soma 2 à derivada; sign(x)·|x|^(1+p) tem o mesmo quociente |h|^p (definição de derivada como limite do quociente).

@pytest.mark.parametrize("formula, certo", [
    ("derivada(x*abs(x)^(1/100); x; 0) =", "0"),
    ("derivada(2*x + x*abs(x)^(1/100); x; 0) =", "2"),
    ("derivada(sign(x)*abs(x)^(101/100); x; 0) =", "0"),
    ("derivada(x*abs(x)^(1/10); x; 0) =", "0"),
    ("derivada(x*abs(x)^(1/4); x; 0) =", "0"),
    ("derivada(x*abs(x)^(1/50); x; 0) =", "0"),
    ("derivada((x - 2)*abs(x - 2)^(1/100); x; 2) =", "0"),
    ("derivada(3*x + (x - 2)*abs(x - 2)^(1/100); x; 2) =", "3"),
    ("derivada(sign(x - 1)*abs(x - 1)^(11/10); x; 1) =", "0"),
    ("derivada(-x*abs(x)^(1/100); x; 0) =", "0"),
])
def test_limite_lento_nunca_da_numero_errado(formula, certo):
    """Ou o número certo, ou "inconclusivo": nunca 0,363… nem 2,363…"""
    r = _uma(formula)
    if r.erro is None:
        assert r.valor == certo, (formula, r.valor)
    else:
        assert "inconclusivo" in r.erro, (formula, r.erro)


def test_decisao_do_professor_abs_1_0001_segue_inconclusivo():
    r = _uma("derivada(abs(x)^(10001/10000); x; 0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)


@pytest.mark.parametrize("formula", [
    "derivada(sign(x)*sqrt(abs(x)); x; 0) =",
    "derivada(sign(x)*abs(x)^(3/4); x; 0) =",
])
def test_tangente_vertical_segue_recusada(formula):
    r = _uma(formula)
    assert r.valor is None and "não existe" in (r.erro or ""), (r.valor, r.erro)


@pytest.mark.parametrize("formula, esperado", [
    ("derivada(abs(x)^(3/2); x; 0) =", "0"),
    ("derivada(x*abs(x); x; 0) =", "0"),
    ("derivada(x^(1/3); x; 8) =", "0,08333333333"),
    ("derivada(sqrt(x); x; 0.0001) =", "50"),
    ("derivada(sin(x); x; 0) =", "1"),
    ("derivada(x^3; x; 2) =", "12"),
    ("derivada(exp(x); x; 1) =", "2,718281828"),
])
def test_derivadas_que_existem_seguem_com_numero(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


# ---------- auditoria 4, achado B03: o mesmo pico estreito escrito de outro jeito ----------
# Fonte dos valores: com g = 1 − 10^6·(x − 1/3)², g ≥ 0 em |x − 1/3| ≤ 1/1000 e a área de g ali é 4·(1/1000)/3 = 1/750
# (área sob a parábola: 2/3 da base vezes a altura). Para g real, sqrt(g²) = |g| e (g + |g|)/2 = max(g; 0). A gaussiana
# exp(−((x − c)/w)²) tem área w·√π na reta (integral de Gauss); fora de 10·w o resto é menor que 10^-40.

G = "(1 - 1000000*(x - 1/3)^2)"
PARABOLA = [
    f"max({G}; 0)",
    f"({G} + sqrt({G}^2))/2",
    f"({G} + abs({G}))/2",
    f"({G} + ({G}^2)^(1/2))/2",
    f"({G} + root({G}^2; 2))/2",
]


@pytest.mark.parametrize("corpo", PARABOLA)
@pytest.mark.parametrize("limites, esperado", [
    ("0; 1", "0,001333333333"),
    ("1; 0", "-0,001333333333"),
    ("1/3 - 1/1000; 1/3 + 1/1000", "0,001333333333"),
    ("1/3 + 1/1000; 1/3 - 1/1000", "-0,001333333333"),
    ("-5; 7", "0,001333333333"),
])
def test_parabola_estreita_igual_em_toda_escrita(corpo, limites, esperado):
    r = _uma(f"integral({corpo}; x; {limites}) =")
    assert r.erro is None and r.valor == esperado, (corpo, limites, r.valor, r.erro)


@pytest.mark.parametrize("formula, esperado", [
    # picos deslocados e mais estreitos, escritos com sqrt do quadrado
    ("integral(((1 - 100000000*(x - 0.61)^2) + sqrt((1 - 100000000*(x - 0.61)^2)^2))/2; x; 0; 1) =",
     "0,0001333333333"),
    ("integral(((1 - 1000000*(x - 0.9)^2) + sqrt((1 - 1000000*(x - 0.9)^2)^2))/2; x; 1; 0) =", "-0,001333333333"),
    # o triângulo das rodadas anteriores
    ("integral(max(1 - 1000*abs(x - 1/3); 0); x; 0; 1) =", "0,001"),
    ("integral(max(1 - 1000*sqrt((x - 1/3)^2); 0); x; 0; 1) =", "0,001"),
])
def test_picos_deslocados_e_casos_antigos(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (formula, r.valor, r.erro)


@pytest.mark.parametrize("formula, esperado", [
    ("integral(exp(-((x - 1/3)/0.001)^2); x; 0; 1) =", "0,001772453851"),
    ("integral(exp(-((x - 1/3)/0.001)^2); x; 1; 0) =", "-0,001772453851"),
    ("integral(exp(-((x - 1/3)/0.001)^2); x; 1/3 - 0.01; 1/3 + 0.01) =", "0,001772453851"),
    ("integral(exp(-((x - 0.71)/0.0001)^2); x; 0; 1) =", "0,0001772453851"),
    ("integral(exp(-100000000*(x - 0.71)^2); x; 0; 1) =", "0,0001772453851"),
    ("integral(exp(-((x - 0.2)/0.00001)^2); x; -3; 4) =", "0,00001772453851"),
])
def test_controle_suave_gaussiana_estreita(formula, esperado):
    """Sem troca de ramo nenhuma: a área da gaussiana é w·√π, no intervalo inteiro e no trecho que a contém."""
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (formula, r.valor, r.erro)


@pytest.mark.parametrize("corpo", PARABOLA[:2] + ["exp(-((x - 1/3)/0.001)^2)"])
def test_tirar_trecho_de_area_nula_nao_muda_o_resultado(corpo):
    inteiro = _uma(f"integral({corpo}; x; 0; 1) =")
    partes = [_uma(f"integral({corpo}; x; {a}; {b}) =") for a, b in (("0", "0.3"), ("0.3", "0.4"), ("0.4", "1"))]
    trecho = _uma(f"integral({corpo}; x; 0.3; 0.4) =")
    assert inteiro.erro is None and trecho.erro is None and inteiro.valor == trecho.valor, (inteiro, trecho)
    # o trecho de área nula sai como número ou como inconclusivo. As caudas da gaussiana valem 4,23·10^-488 e
    # menos: as duas quadraturas erram nelas já no 3º algarismo, e só apareciam "0" porque a tela trocava todo
    # número minúsculo por zero (N01); sem a troca, não se confirmam e dão inconclusivo (princípio da 5ª auditoria)
    assert all(p.erro is None or "inconclusivo" in p.erro for p in partes), [p.erro for p in partes]
    assert partes[1].erro is None and partes[1].valor == inteiro.valor, [p.valor for p in partes]
