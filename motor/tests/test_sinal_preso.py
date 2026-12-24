# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O sinal que ficou dentro do expoente, da fração ou da raiz é recusado, e a mensagem diz qual é e como sair."""
import pytest

from mc_motor import linear as L
from mc_motor.latex import ler_latex


@pytest.mark.parametrize("latex, sinal", [("2^{3+1=}", "="), ("\\frac{1}{2+1=}", "="), ("\\max\\left(2^{3+1;5}\\right)=", ";"), ("x^{\\frac{2}{2=}}", "="), ("\\frac{3}{4+\\frac{5}{6}\\to}", "->")])
def test_a_mensagem_diz_o_sinal_e_a_seta(latex, sinal):
    with pytest.raises(L.ErroDeLeitura, match=f"o {sinal} ficou dentro do expoente, da raiz ou da fração.*seta →"):
        ler_latex(latex)
