# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Referência por Pitágoras, com a corrente de 10 A escrita como 5√3 − 5i."""
from decimal import Decimal, localcontext

import pytest

from mc_motor.calculo import calcular_formulas


def folha(*formulas):
    return calcular_formulas([(f"r{i}", f) for i, f in enumerate(formulas)])


def conferir(r, esperado, unidade=None):
    assert not r.erro and not r.aviso and r.tipo_valor == "real", r
    assert r.unidade == unidade
    assert abs(Decimal(r.preciso) - esperado) <= esperado * Decimal("1e-27")


@pytest.mark.parametrize("expressao, unidade, fator", [
    ("abs(E)", "V", 1),
    ("abs(E*conj(I))", "VA", 10),
])
def test_modulo_da_tensao_e_da_potencia(expressao, unidade, fator):
    r = folha("V := 220 [V] ∠ 0°", "I := 10 [A] ∠ -30°", "Z := (0,5 + 0,8i) [Ω]",
              "E := V - Z*I", f"{expressao} = [{unidade}]")
    with localcontext() as ctx:
        ctx.prec = 50
        # E = (216 − 5√3/2) + (5/2 − 4√3)i e |E·conj(I)| = 10 |E|.
        tensao = (46729 - 1100 * Decimal(3).sqrt()).sqrt()
        conferir(r[-1], fator * tensao, unidade)


@pytest.mark.parametrize("expressao, quadrado", [
    ("1 - polar(1; 120°)^2", 3),  # 3/2 + i√3/2
    ("(1 + sqrt(2)*i)^2 + 1", 8),  # 2i√2
])
def test_modulo_de_soma_com_potencia_complexa(expressao, quadrado):
    a, b = folha(f"m := abs({expressao})", "m^2 =")
    conferir(a, Decimal(quadrado).sqrt())
    conferir(b, Decimal(quadrado))


def test_modulo_preserva_a_componente_pequena_antes_de_elevar_ao_quadrado():
    a, b = folha("abs(1+i*10^(-80))^2 - 1 =", "abs((3+4i)^(-2)) =")
    conferir(a, Decimal("1e-160"))
    conferir(b, Decimal("0.04"))


@pytest.mark.parametrize("angulo", ["13°", "30°"])
def test_rotacoes_consecutivas_preservam_o_modulo_exato(angulo):
    # |exp(iθ)| = 1 para θ real. Se o expoente tiver parte real, ela permanece.
    _, a, b = folha(f"z := polar(3; {angulo})", "abs(z*exp(i))-3 =", "abs(z*exp(1+i)) =")
    conferir(a, Decimal(0))
    conferir(b, 3 * Decimal(1).exp())
