# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""As fórmulas que o quadro Tabela de dados põe na folha (web/src/folha/ajusteNaFolha.ts) calculam sem erro nem aviso, e a curva passa onde deve. O LaTeX vem de
web/testes/apoio/ajuste-na-folha.json, que o teste da interface confere."""
import json
import math
from pathlib import Path

import pytest

from mc_motor.cli import calcular_regioes_latex

CASOS = json.loads((Path(__file__).resolve().parents[2] / "web/testes/apoio/ajuste-na-folha.json").read_text(encoding="utf-8"))
DADOS = [("t", ["0", "0{,}5", "1", "1{,}5"], "s"), ("V_{out}", ["8", "4{,}1", "2", "1{,}01"], "mV")]


@pytest.mark.parametrize("caso", CASOS, ids=[c["modelo"] for c in CASOS])
@pytest.mark.parametrize("unidades", [True, False])
def test_as_formulas_do_ajuste(caso, unidades):
    linhas = [("formula", f"{n}:=\\begin{{bmatrix}}{chr(92) * 2}".replace(chr(92) * 2, "") + (chr(92) * 2).join(v) + "\\end{bmatrix}"
               + (f"\\left\\lbrack \\mathrm{{{u}}}\\right\\rbrack " if unidades else "")) for n, v, u in DADOS]
    linhas += [(r["tipo"], r["conteudo"] if unidades else "\n".join(q for q in r["conteudo"].split("\n") if not q.startswith("unidade_"))) for r in caso["regioes"]]
    regioes = [{"id": f"r{i}", "x": 20, "y": 20 + 10 * i, "grafico" if t == "grafico" else "latex": c} for i, (t, c) in enumerate(linhas)]
    blocos = calcular_regioes_latex(regioes, None)["blocos"]
    assert not [b["erro"] or b["aviso"] for b in blocos if b["erro"] or b["aviso"]]
    curva, pontos = blocos[-1]["grafico"]["series"]
    assert pontos["x"] == [0, 0.5, 1, 1.5] and pontos["y"] == pytest.approx([8, 4.1, 2, 1.01])
    assert not blocos[-1]["grafico"]["avisos"] and None not in curva["y"]
    assert curva["tracado"]["trechos"] == [[0, 100]] and not curva["tracado"].get("incerto"), curva["tracado"]
    x, y = [0, .5, 1, 1.5], [8, 4.1, 2, 1.01]
    if caso["modelo"] == "reta":
        k = sum((a - .75) * b for a, b in zip(x, y)) / 1.25
        inicio = sum(y) / 4 - .75 * k
    elif caso["modelo"] == "exponencial":
        ly = [math.log(v) for v in y]
        inicio = math.exp(sum(ly) / 4 - .75 * sum((a - .75) * b for a, b in zip(x, ly)) / 1.25)
    else:
        a = (y[0] - y[1] - y[2] + y[3]) / 4 / .25
        b = sum((u - .75) * v for u, v in zip(x, y)) / 1.25 - 1.5 * a
        inicio = sum(y) / 4 - a * sum(u * u for u in x) / 4 - .75 * b
    assert curva["y"][0] == pytest.approx(inicio, rel=1e-9)


@pytest.mark.parametrize("definicao, curva, trechos", [
    ("v := [2 | 3]", "v_[1]*x+v_[2]", [[0, 20]]), ("v := [2 | 3]", "1/(v_[1]*x-1)", [[0, 14], [16, 20]]),
    ("v := [2 | 3]", "[x/x | 2]_[1]", None), ("g(u) := u_[1]", "g([x/x | 2])", None), ("v := [2 | 3]", "v_[1+floor(x+1)]", None),
])
def test_elemento_de_vetor_na_curva(definicao, curva, trechos):
    """O elemento que não muda é uma constante, e a curva sai ligada; o polo que vem dele continua achado. O que esconde x segue sem prova (trechos None)."""
    from mc_motor.calculo import calcular_formulas
    r = calcular_formulas([("a", definicao), ("b", f"variavel: x\nde: -1\nate: 1\npontos: 21\ncurva: {curva}", "grafico")])[1]
    t = r.grafico["series"][0]["tracado"]
    assert t["incerto"] is (trechos is None) and (trechos is None or t["trechos"] == trechos)
