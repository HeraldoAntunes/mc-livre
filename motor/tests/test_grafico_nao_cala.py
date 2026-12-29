# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Um erro do programa num ponto do gráfico sai como aviso: gráfico vazio e calado parece função sem valor. O ponto fora do domínio não é erro, e não leva este aviso."""
import pytest

from mc_motor import calculo as C
from mc_motor.calculo import calcular_formulas

CURVAS = {"curva": "variavel: x\nde: 0\nate: 2\npontos: 11\ncurva: x + atan(x)", "parametrica": "variavel: t\nde: 0\nate: 2\npontos: 11\ncurva: (t; atan(t))", "polar": "variavel: t\nde: 0\nate: 2\npontos: 11\ncurva: polar(atan(t))",
          "superficie": "variavel: x\nvariavel_y: y\nde: 0\nate: 2\nde_y: 0\nate_y: 1\nmalha: 5\nsuperficie: atan(x)*y", "curva3d": "variavel: t\nde: 0\nate: 2\npontos: 11\ncurva3d: (t; t; atan(t))"}


def _avisos(texto):
    r = calcular_formulas([("g", texto, "grafico")])[0]
    assert r.grafico is not None or r.erro, r
    return " ".join(map(str, (r.grafico or {}).get("avisos", []))) + str(r.erro or "") + str(r.aviso or "")


@pytest.mark.parametrize("tipo", CURVAS)
@pytest.mark.parametrize("erro", [TypeError, ValueError, AttributeError, NameError, KeyError])
def test_o_erro_do_programa_vira_aviso(monkeypatch, tipo, erro):
    assert _avisos(CURVAS[tipo]) == ""
    certo = C.avaliar_grandeza

    def quebra(no, amb, locais=None):
        if getattr(no, "nome", None) == "atan" and locais:
            raise erro("defeito interno")
        return certo(no, amb, locais)
    monkeypatch.setattr(C, "avaliar_grandeza", quebra)
    aviso = _avisos(CURVAS[tipo])
    assert aviso and "defeito interno" not in aviso


@pytest.mark.parametrize("conta", ["ln(x - 1)", "1/(x - 1)", "sqrt(x - 1)", "asin(x)", "x^x", "(x - 1)^0,5", "tan(x*π)", "gamma(x)" if "gamma" in C.FUNCOES_PRONTAS else "acosh(x)", "log(x; x)", "floor(x)", "x!"])
def test_fora_do_dominio_nao_e_erro_do_programa(conta):
    assert "erro do programa" not in _avisos(CURVAS["curva"].replace("x + atan(x)", conta))
