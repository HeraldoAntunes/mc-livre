# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Prova da 1.0.0-rc.1 na máquina virtual: achados corrigidos no motor."""
import pytest

from mc_motor.cli import MAX_REGIOES, REGIOES_DEMAIS, calcular_regioes_latex


def test_achado4_regioes_demais_diz_o_limite():
    """10.001 regiões: o aviso diz que são regiões demais e o limite, e não "regiões inválidas"."""
    regioes = [{"id": f"r{k}", "x": 0, "y": k, "latex": "1+1="} for k in range(MAX_REGIOES + 1)]
    with pytest.raises(ValueError) as e:
        calcular_regioes_latex(regioes, None)
    assert str(e.value) == REGIOES_DEMAIS == "regiões demais (o limite é 10.000)"
    assert "inválidas" not in str(e.value)


def test_achado4_o_que_nao_e_lista_segue_invalido():
    with pytest.raises(ValueError, match="regiões inválidas"):
        calcular_regioes_latex({"a": 1}, None)

