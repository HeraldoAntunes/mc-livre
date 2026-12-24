# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Autovalores de matriz 3×3 e 4×4 comum: a fórmula exata da cúbica passa por números complexos, e a conta era recusada. Tensões principais e vibração são conta de aula."""
import random

import mpmath
import pytest

from mc_motor.calculo import calcular_formulas


def lidos(matriz):
    r = calcular_formulas([("a", f"autovalores({matriz}) =")])[0]
    assert r.valor is not None, r.erro or r.aviso
    return [complex(v.replace(" ", "").replace(",", ".").replace("i", "j")) for v in r.valor.strip("[]").split("|")], r


@pytest.mark.parametrize("matriz, certos", [
    ("[2;-1;0|-1;2;-1|0;-1;1]", [0.1980622642, 1.554958132, 3.246979604]), ("[1;2;3;4|2;1;0;1|3;0;1;2|4;1;2;1]", [-3.407820709, -1.215449419, 1.015497411, 7.607772718]), ("[2;0;0|0;3;4|0;4;9]", [1, 2, 11]),
    ("[1;1;0|0;1;1|0;0;1]", [1, 1, 1]), ("[2;1;0|1;2;1|0;1;2]", [2 - 2**0.5, 2, 2 + 2**0.5]), ("[80;30;0|30;40;20|0;20;10]", [-2.61148646, 35.48142679, 97.13005967])])
def test_de_aula(matriz, certos):
    v, r = lidos(matriz)
    assert [round(x.real, 7) for x in v] == [round(x, 7) for x in certos] and not any(x.imag for x in v) and r.aviso is None


def test_com_unidade():
    r = calcular_formulas([("a", "S := [80;30;0|30;40;20|0;20;10] [MPa]"), ("b", "autovalores(S) = [MPa]")])[1]
    assert r.valor == "[-2,61148646 | 35,48142679 | 97,13005967]" and r.unidade == "MPa"


def test_a_raiz_da_unidade_sai_sem_residuo():
    assert calcular_formulas([("a", "autovalores([0;0;1|1;0;0|0;1;0]) =")])[0].valor == "[-0,5 - 0,8660254038i | -0,5 + 0,8660254038i | 1]"


@pytest.mark.parametrize("semente", range(3))
def test_sorteadas_contra_outra_conta(semente):
    g = random.Random(semente)
    for _ in range(12):
        n = g.choice([3, 3, 4, 4, 5])
        A = [[g.choice([g.randint(-9, 9), g.randint(-40, 40) / 8]) for _ in range(n)] for _ in range(n)]
        if g.random() < 0.7:
            A = [[A[min(i, j)][max(i, j)] for j in range(n)] for i in range(n)]
        v, _r = lidos("[" + " | ".join("; ".join(str(x).replace(".", ",") for x in linha) for linha in A) + "]")
        certos = mpmath.eig(mpmath.matrix(A), left=False, right=False)
        assert len(v) == n and all(min(abs(complex(c) - x) for x in v) < 1e-6 * max(1, abs(c)) for c in certos), A


def test_quase_iguais_respondem():
    """O polinômio com quatro raízes quase iguais não converge, e quem responde é a conta da matriz."""
    v, _r = lidos("[5; 0,000008; 0,000004; 0,000007 | 0,000008; 5; 0,000008; 0,000003 | 0,000004; 0,000008; 5; 0,000009 | 0,000007; 0,000003; 0,000009; 5]")
    assert [round(x.real, 8) for x in v] == [4.99998743, 4.99999541, 4.99999763, 5.00001953]
