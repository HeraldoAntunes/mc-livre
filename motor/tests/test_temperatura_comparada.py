# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Uma diferença de temperatura não se compara com uma temperatura: `T1 - T2 > 50 [°C]`, com 80 e 20 °C, comparava 60 K com 323,15 K e respondia falso, sem aviso."""
import pytest

from mc_motor import unidades as U
from mc_motor.calculo import calcular_formulas

PREPARO = ["T1 := 80 [°C]", "T2 := 20 [°C]", "D := T1 - T2", "F1 := 212 [°F]", "F2 := 32 [°F]", "q := 100 [W]/(2 [W/(m^2*K)]*1 [m^2])", "f(x) := se(x > 50 [°C]; 1; 2)"]


def _conta(formula):
    return calcular_formulas([(f"r{k}", t) for k, t in enumerate(PREPARO + [formula])])[-1]


@pytest.mark.parametrize("formula", ["T1-T2 > 50 [°C] =", "D < 50 [°C] =", "D <= 50 [°C] =", "D == 60 [°C] =", "D <> 60 [°C] =", "50 [°C] <= D =", "-D < 50 [°C] =", "2*D > 50 [°C] =",
    "D/2 > 50 [°C] =", "abs(T2-T1) > 50 [°C] =", "D+5 [Δ°C] > 50 [°C] =", "60 [Δ°C] > 50 [°C] =", "se(D > 50 [°C]; 1; 2) =", "f(D) =", "max(D; 10 [°C]) =", "min(10 [°C]; D) =", "não(D > 50 [°C]) ="])
def test_diferenca_contra_temperatura_e_recusada(formula):
    r = _conta(formula)
    assert r.valor is None and "não se comparam" in r.aviso and "[Δ°C]" in r.aviso


def test_o_mesmo_em_fahrenheit():
    assert "[Δ°F]" in _conta("F1-F2 > 100 [°F] =").aviso and _conta("F1-F2 > 100 [Δ°F] =").valor == "1"


@pytest.mark.parametrize("formula, valor", [("D > 50 [K] =", "1"), ("D > 50 [Δ°C] =", "1"), ("D == 60 [Δ°C] =", "1"), ("T1 > 50 [°C] =", "1"), ("T1 > T2 =", "1"), ("T1 > 300 [K] =", "1"), ("T1 == 353,15 [K] =", "1"),
    ("T1+D > 100 [°C] =", "1"), ("T1-5 [K] > 70 [°C] =", "1"), ("300 [K]-5 [K] > 200 [K] =", "1"), ("f(T1) =", "1"), ("max(D; 10 [Δ°C]) =", "60"), ("T1 > F2 =", "1")])
def test_o_que_ja_estava_certo_continua_sem_aviso(formula, valor):
    r = _conta(formula)
    assert (r.valor, r.aviso, r.erro) == (valor, None, None)


@pytest.mark.parametrize("formula, valor", [("q > 40 [°C] =", "0"), ("se(q > 40 [°C]; 1; 2) =", "2")])
def test_kelvin_que_pode_ser_diferenca_ou_temperatura_sai_com_aviso(formula, valor):
    r = _conta(formula)
    assert r.valor == valor and U.AVISO_COMPARADA in r.aviso


@pytest.mark.parametrize("formula, valor", [("T1 + 10 [K] = [°C]", "90"), ("T1 - 5 [K] = [°C]", "75"), ("T1 - 250 [Δ°C] = [°C]", "-170"), ("T1 - D = [°C]", "20")])
def test_variacao_em_kelvin_somada_a_celsius_segue_sem_aviso(formula, valor):
    r = _conta(formula)
    assert (r.valor, r.aviso) == (valor, None)


def test_kelvin_com_tamanho_de_temperatura_avisa():
    r = _conta("T1 - 293,15 [K] =")
    assert r.valor == "-213,15" and U.AVISO_K_VARIACAO in r.aviso


def test_a_incognita_do_resolver_nao_ganha_esse_aviso():
    r = _conta("resolver(500 [W/K]*(T1 - T) = 1 [kW]; T; 50 [°C]) = [K]")
    assert r.valor == "351,15" and U.AVISO_K_VARIACAO not in (r.aviso or "")
