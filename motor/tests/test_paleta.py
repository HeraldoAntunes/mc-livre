# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""a paleta de funções só tem botões que o motor entende.

A lista mora em `web/src/paleta.json`. Para cada botão, o exemplo (LaTeX como o MathLive escreve) tem de calcular sem
erro, e o começo do que o botão insere tem de estar no exemplo (para o exemplo testar o próprio botão).
"""
import json
from pathlib import Path

import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.prazo import PRAZO_PADRAO, Trabalhadores

PALETA = json.loads((Path(__file__).resolve().parents[2] / "web" / "src" / "paleta.json").read_text(encoding="utf-8"))
TODOS = [(g["id"], b) for g in PALETA["grupos"] for b in g["botoes"]]
# os desligados ("em breve") e os que rodam um comando da janela não inserem LaTeX: ficam fora da conta
BOTOES = [(g, b) for g, b in TODOS if not b.get("emBreve") and not b.get("comando")]


def test_grupos_da_spec():
    assert [g["id"] for g in PALETA["grupos"]] == ["teclado", "operadores", "comparacoes", "funcoes", "gregas",
                                                   "gregas_maiusculas", "constantes", "unidades", "matrizes",
                                                   "complexos", "faixas", "sistemas", "estatistica", "simbolico",
                                                   "texto", "programacao", "graficos"]
    ids = [f"{g}:{b['id']}" for g, b in TODOS]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("grupo, botao", BOTOES, ids=[f"{g}-{b['id']}" for g, b in BOTOES])
def test_exemplo_usa_o_botao(grupo, botao):
    prefixo = botao["latex"].split("#")[0].strip()
    if prefixo:
        assert prefixo in botao["exemplo"].replace(" ", "") or prefixo.replace(" ", "") in botao["exemplo"].replace(" ", "")


def test_em_breve_so_o_que_o_motor_ainda_nao_aceita():
    # matrizes, ± e ∞ acenderam; falta para a 1.0: o 3D acendeu (insere o modelo de superfície).
    # Só a programação em bloco (fora da 1.0) fica apagada
    desligados = {(g, b["id"]) for g, b in TODOS if b.get("emBreve")}
    assert desligados == {("programacao", "se_bloco"), ("programacao", "para"), ("programacao", "enquanto")}


def _nome_do_botao(latex: str) -> str | None:
    """O nome de função que o botão escreve (\\operatorname{mdc}, \\Gamma, \\frac{d}{dx}, \\int), já sem apelido."""
    import re
    from mc_motor.calculo import APELIDOS
    if latex.startswith("\\frac{\\mathrm{d}}{\\mathrm{d}"):
        return "derivada"
    if latex.startswith("\\int_"):
        return "integral"
    if latex.startswith("\\Gamma\\left("):
        return "gamma"
    m = re.match(r"\\operatorname\{([^}]+)\}", latex)
    return APELIDOS.get(m.group(1), m.group(1)) if m else None


def test_cada_funcao_nova_do_lote_tem_botao():
    # as funções novas da lista do agente (listar_funcoes) têm botão na paleta, e os
    # lógicos do grupo "lógicos" também
    from mc_motor.mcp.servidor import _GRUPOS
    novas = set(_GRUPOS["inteiros e combinatória"] + _GRUPOS["geometria e conversões"] + _GRUPOS["funções especiais"])
    novas |= {"derivada", "integral", "resolver"}
    nomes = {_nome_do_botao(b["latex"]) for _g, b in BOTOES}
    assert novas - nomes == set()
    logicos = {b["latex"].strip() for g, b in BOTOES if g == "comparacoes"}
    # cada função dos grupos novos da lista do agente tem botão
    from mc_motor import estatistica as E, textos as TX
    from mc_motor.matrizes import FUNCOES as FM
    grandes = set(_GRUPOS["números complexos"]) | set(E.FUNCOES) | set(TX.FUNCOES) | (set(FM) - {"transposta", "inversa"})
    grandes |= {"raizes", "simplificar", "expandir", "fatorar"}
    assert grandes - nomes == set()
    for lat in ("\\operatorname{e}", "\\operatorname{ou}", "\\operatorname{não}", "\\operatorname{xor}", "\\equiv"):
        assert lat in logicos, lat


def test_o_motor_calcula_todos_os_exemplos():
    regioes = [{"id": f"r{k}", "x": 20, "y": 20 + 10 * k, "latex": b["exemplo"]} for k, (_g, b) in enumerate(BOTOES)]
    trab = Trabalhadores()
    try:
        r = calcular_regioes_latex(regioes, PRAZO_PADRAO, trab)
    finally:
        trab.fechar()
    ruins = [(b["id"], b["exemplo"], bl.get("erro")) for (_g, b), bl in zip(BOTOES, r["blocos"])
             if bl.get("erro") or bl.get("valor") is None]
    assert ruins == []
