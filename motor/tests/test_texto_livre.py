# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""o que não tem := nem = é escrita livre: não calcula e não leva aviso."""
from mc_motor.calculo import calcular_formulas, sem_pedido
from mc_motor.cli import calcular_regioes_latex


def _bloco(latex):
    return calcular_regioes_latex([{"id": "r1", "x": 20, "y": 20, "latex": latex}], None)["blocos"][0]


def test_texto_digitado_no_ponto_nao_tem_aviso():
    for latex in ("teste\\:de\\:texto", "a+b", "x", "\\frac{1}{2}", "f(x"):
        b = _bloco(latex)
        assert b["tipo"] == "livre" and b["erro"] is None and b["aviso"] is None, latex


def test_com_pedido_calcula_como_antes():
    assert _bloco("34+5=")["valor"] == "39"
    assert _bloco("a+=")["erro"]  # tem "=": o erro de escrita continua aparecendo


def test_livre_nao_define_nome():
    r = calcular_formulas([("1", "a"), ("2", "a := 2"), ("3", "a =")])
    assert r[0].tipo == "livre" and r[2].valor == "2"
    assert sem_pedido("a+b") and not sem_pedido("a := 1") and not sem_pedido("a =")
