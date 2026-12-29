# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Raízes da unidade: a soma de uma progressão geométrica de razão não trivial e período completo é zero."""
from decimal import Decimal
import pytest

from mc_motor.calculo import calcular_formulas


def ler(*linhas):
    return calcular_formulas([(f"r{i}", t) for i, t in enumerate(linhas)])


def fases(grau, delta=0):
    g = Decimal(grau)
    return [f"V_{k} := {str(Decimal(220)+a).replace('.',',')} [V] ∠ {str(g+d).replace('.',',')}°"
            for k, a, d in (("a", 0, 0), ("b", 0, -120), ("c", Decimal(delta), 120))]


@pytest.mark.parametrize("grau", ["-36.87", "21", "4.1", "0", "13.34", "-0.01"])
def test_neutro_e_sequencia_zero(grau):
    soma = "V_a + V_b + V_c"
    itens = ler(*fases(grau), soma + " =", soma + " + 1 [V] =", f"abs({soma}) = [V]",
                f"abs(({soma})/3) = [V]", "abs(V_a - V_b) = [V]")
    for r, esperado in zip(itens[3:7], ("0", "1", "0", "0"), strict=True):
        assert (r.valor, r.tipo_valor, r.unidade) == (esperado, "real", "V")
    assert itens[-1].numero == pytest.approx(220 * 3**0.5, rel=1e-12)


@pytest.mark.parametrize("delta", ["0.001", "1e-20"])
def test_neutro_pequeno_nao_vira_zero(delta):
    r = ler(*fases("-36.87", delta), "abs(V_a + V_b + V_c) = [V]")[-1]
    assert r.numero == pytest.approx(float(delta), rel=1e-12, abs=0)


@pytest.mark.parametrize("expr", [
    "(1 ∠ 21°) + (1 ∠ -99°) + (1 ∠ 141°)",
    "abs(z)*exp(j*arg(z)) - z",
])
def test_somar_constante_depois_da_identidade(expr):
    r = ler("z := 5 ∠ 15°", expr+" + 2 =")[-1]
    assert (r.valor, r.tipo_valor, r.partes) == ("2", "real", None)


def test_desvio_angular_quase_equilibrado_nao_desaparece():
    # A corda que fecha o triângulo tem comprimento 2 V sen(delta/2).
    import mpmath as mp
    a, b, c = fases("-36.87")
    c = c.replace("83,13°", "83,13000000000000000001°")
    r = ler(a, b, c, "abs(V_a + V_b + V_c) = [V]")[-1]
    with mp.workdps(80):
        esperado = 440 * mp.sin(mp.radians(mp.mpf("1e-20")) / 2)
        assert r.numero == pytest.approx(float(esperado), rel=1e-12, abs=0)
