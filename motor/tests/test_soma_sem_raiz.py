# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Uma soma identicamente nula não pode dar inclinação à curva no mínimo."""
import mpmath as mp
import pytest

from mc_motor import calculo as C, linear as L, raiz as R


def positiva(n):
    # A soma dos coeficientes 2*j-(n+1) é zero. O mínimo vale 10^-40.
    return f"(x-1)^4*10^12+10^(-40)+10^(-18)*sum(j;1;{n};(2*j-{n+1})*(x-1))"


@pytest.mark.parametrize("n", [16, 32, 64, 128])
def test_prova_nao_inventa_raiz_na_soma(n):
    no = L.ler_expressao(positiva(n))
    with mp.workdps(60):
        def referencia(x):
            return (x-1)**4 * 10**12 + mp.mpf("1e-40")
        assert not R.provar(no, "x", referencia, mp.mpf(1), C.Ambiente(), {})


def test_resolver_recusa_minimo_positivo_na_folha():
    r = C.calcular_formulas([("f", f"resolver({positiva(32)}=0;x;1) =")])[0]
    assert r.numero is None and r.valor is None and r.erro
