# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Configuração comum da bateria do motor."""
import mpmath
import pytest

DPS_DO_PROGRAMA = 15  # a precisão padrão do mpmath, a mesma com que o programa calcula


@pytest.fixture(autouse=True)
def _precisao_do_programa():
    """Cada teste roda com a precisão global do programa (15 algarismos) e a devolve como estava ao terminar. Teste
    que precisa de mais algarismos usa mpmath.workdps dentro dele, nunca a global."""
    antes = mpmath.mp.prec
    mpmath.mp.dps = DPS_DO_PROGRAMA
    try:
        yield
    finally:
        mpmath.mp.prec = antes
