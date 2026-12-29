# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A falha de convergência da confirmação não deve encobrir a forma já calculada."""
import mpmath
import pytest
import sympy as sp

from mc_motor import calculo as C, dominio as D, matrizes as M, unidades as U


def test_qr_falha_so_na_confirmacao(monkeypatch):
    original = mpmath.eig

    def calcular(*args, **kwargs):
        if D.nivel.get() is not None:
            raise RuntimeError("qr: failed to converge after 1001 steps")
        return original(*args, **kwargs)

    monkeypatch.setattr(mpmath, "eig", calcular)
    expr = "autovalores([1;0;0;0;0|0;2;0;0;0|0;0;3;0;0|0;0;0;4;0|0;0;0;0;5])"
    a, b, c = C.calcular_formulas([("a", expr+" ="), ("b", expr+" ->"), ("c", "2+2 =")])
    assert a.valor is None and "Use a seta" in a.erro
    assert b.valor and b.aviso and "não conferido" in b.aviso and not b.erro, b
    assert c.valor == "4"


def test_outra_falha_nao_vira_falta_de_convergencia(monkeypatch):
    def falhar(*args, **kwargs):
        raise RuntimeError("erro distinto")

    monkeypatch.setattr(mpmath, "eig", falhar)
    matriz = M.criar([[U.pura(sp.Integer(int(i == j))) for j in range(5)] for i in range(5)])
    with pytest.raises(RuntimeError, match="erro distinto"):
        M.autovalores(matriz)
