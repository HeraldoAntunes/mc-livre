# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""uma árvore só, dois leitores (LaTeX do editor e texto linear) e dois escritores.

- cada caso de tests/referencia/latex-mathlive.json: LaTeX → árvore → linear dá o texto esperado, e o linear lido
  dá a mesma árvore;
- LaTeX → linear → LaTeX dá a mesma árvore; linear → LaTeX → linear dá o mesmo texto (o canônico);
- árvores sorteadas (semente fixa) passam pelos dois caminhos.
"""
import json
import random
from fractions import Fraction
from pathlib import Path

import pytest

from mc_motor import linear as L
from mc_motor.escrita import expr_latex, expr_linear, latex, linear
from mc_motor.latex import ler_expressao_latex, ler_latex

CASOS = json.loads((Path(__file__).resolve().parents[2] / "tests" / "referencia" / "latex-mathlive.json")
                   .read_text(encoding="utf-8"))


def _ler(texto, expressao, formula):
    """Primeiro como expressão (um pedaço do editor); se sobrar := ou =, como fórmula."""
    try:
        return expressao(texto)
    except L.ErroDeLeitura:
        return formula(texto)


def _ler_lx(texto):
    return _ler(texto, ler_expressao_latex, ler_latex)


def _ler_li(texto):
    return _ler(texto, L.ler_expressao, L.ler_formula)


def _esc_li(arv):
    return linear(arv) if isinstance(arv, (L.Definicao, L.DefinicaoDeFuncao, L.Pergunta)) else expr_linear(arv)


def _esc_lx(arv):
    return latex(arv) if isinstance(arv, (L.Definicao, L.DefinicaoDeFuncao, L.Pergunta)) else expr_latex(arv)


@pytest.mark.parametrize("caso", CASOS["casos"], ids=[c["id"] for c in CASOS["casos"]])
def test_caso_de_referencia(caso):
    arvore = _ler_lx(caso["latex"])
    assert _esc_li(arvore) == caso["linear"]
    assert _ler_li(caso["linear"]) == arvore, "o linear lido dá a mesma árvore"
    assert _ler_lx(_esc_lx(arvore)) == arvore, "LaTeX → árvore → LaTeX → árvore"
    assert _esc_li(_ler_lx(_esc_lx(_ler_li(caso["linear"])))) == caso["linear"], "linear → LaTeX → linear"


@pytest.mark.parametrize("caso", CASOS["erros"], ids=[c["latex"] for c in CASOS["erros"]])
def test_latex_que_nao_entra(caso):
    with pytest.raises(L.ErroDeLeitura) as e:
        _ler_lx(caso["latex"])
    assert str(e.value) == caso["erro"]


def test_forma_digitada_fica():
    # o SymPy não redesenha a entrada: 2·x/4 continua 2·x/4, 4,70 continua 4,70, a ordem dos termos fica
    for texto in ("y := 2 * x / 4", "R := 4,70", "z := b + a", "w := ((a + b)) / c"):
        assert linear(L.ler_formula(texto)) == texto
        assert linear(ler_latex(latex(L.ler_formula(texto)))) == texto


# ---------- árvores sorteadas ----------

_NUMEROS = ["2", "3,5", "10", "0,125", "4,70", "1e3"]
_NOMES = ["x", "R_2", "V_out", "α", "αb", "k"]


def _sortear(r: random.Random, fundo: int):
    if fundo <= 0 or r.random() < 0.25:
        if r.random() < 0.5:
            t = r.choice(_NUMEROS)
            return L.Numero(t, L._numero_exato(t))
        return L.Nome(r.choice(_NOMES))
    escolha = r.randrange(12)
    if escolha == 11:
        unidade = L.ler_unidade(r.choice(["kΩ", "m/s^2", "°C", "kg*m^2/(s^3*A)", "μF", "Δ°C", "m^(-1)"]))
        return L.Medida(_sortear(r, fundo - 1), L.Unidade(unidade))
    if escolha == 9:
        return (L.Fatorial if r.random() < 0.5 else L.Graus)(_sortear(r, fundo - 1))
    if escolha == 10:
        cond = L.Operacao(r.choice(L.COMPARACOES), _sortear(r, fundo - 1), _sortear(r, fundo - 1))
        return L.Chamada("se", (cond, _sortear(r, fundo - 1), _sortear(r, fundo - 1)))
    if escolha <= 3:
        return L.Operacao("+-*/^"[r.randrange(5)], _sortear(r, fundo - 1), _sortear(r, fundo - 1))
    if escolha == 4:
        return L.Parenteses(_sortear(r, fundo - 1))
    if escolha == 5:
        return L.Oposto(_sortear(r, fundo - 1))
    if escolha == 6:
        nome = r.choice(["sin", "sqrt", "abs", "ln", "round", "f"])
        return L.Chamada(nome, (_sortear(r, fundo - 1),))
    if escolha == 7:
        return L.Chamada(r.choice(["root", "g"]), (_sortear(r, fundo - 1), _sortear(r, fundo - 1)))
    return L.Chamada(r.choice(["sum", "prod"]), (L.Nome("i"), L.Numero("1", Fraction(1)), _sortear(r, fundo - 1),
                                                 _sortear(r, fundo - 1)))


@pytest.mark.parametrize("semente", range(300))
def test_arvores_sorteadas(semente):
    r = random.Random(semente)
    # a árvore sorteada vira texto e é lida: a árvore lida (T) é a que um leitor pode produzir
    t = L.ler_expressao(expr_linear(_sortear(r, 4)))
    texto = expr_linear(t)
    assert L.ler_expressao(texto) == t, texto
    tex = expr_latex(t)
    assert ler_expressao_latex(tex) == t, tex
    assert expr_linear(ler_expressao_latex(tex)) == texto
