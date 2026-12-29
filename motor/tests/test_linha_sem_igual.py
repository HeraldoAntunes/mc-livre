# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""C10: a linha sem = continua escrita livre, sem erro, aviso, valor nem selo. O que o leitor não entende vai à parte, em `leitura`, e só a tela decide se mostra."""
from mc_motor.cli import calcular_regioes_latex


def test_a_linha_que_nao_se_le_diz_por_que_sem_virar_erro():
    casos = ["3+", "a+b", "2,,5", r"\sqrt{}", "x", r"\text{nota}", "7", "a:=2", "a+1="]
    r = calcular_regioes_latex([{"id": f"c{k}", "x": 20, "y": 20 + 10 * k, "latex": t} for k, t in enumerate(casos)], 30)
    b = dict(zip(casos, r["blocos"]))
    for t in casos[:4]:
        assert b[t]["leitura"]["erro"] and b[t]["erro"] is None and b[t]["aviso"] is None and b[t]["valor"] is None and not b[t].get("selo"), t
    assert "=" in b["a+b"]["leitura"]["erro"]
    assert r["erros"] == 0
    assert "leitura" not in b["a:=2"] and b["a+1="]["valor"] == "3" and "leitura" not in b["a+1="]
    desligada = calcular_regioes_latex([{"id": "d", "x": 20, "y": 20, "latex": "3+", "desligada": True}], 30)["blocos"][0]
    assert "leitura" not in desligada
