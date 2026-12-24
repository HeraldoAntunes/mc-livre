# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""`8%` direto, sem colchetes: vale 0,08, em qualquer lugar da conta. `8 [%]` continua valendo, com a mesma resposta."""
import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_regioes_latex
from mc_motor.escrita import latex, linear
from mc_motor.latex import ler_latex
from mc_motor.linear import ErroDeLeitura, ler_formula

ANTES = [("x", "x := 8"), ("v", "v := [1; 2]")]
CONTAS = [("8% =", "0,08"), ("1250*(1 + 8%) =", "1350"), ("200 + 8% =", "200,08"), ("200*(1 - 15%) =", "170"), ("(3 + 5)% =", "0,08"), ("x% =", "0,08"), ("-8% =", "-0,08"), ("(8%)^2 =", "0,0064"),
          ("100/8% =", "1250"), ("8%/2 =", "0,04"), ("5!% =", "1,2"), ("12,5 % =", "0,125"), ("v_[2]% =", "0,02"), ("percentil([1; 2; 3]; 50%) =", "2"), ("8% + 5% =", "0,13")]


@pytest.mark.parametrize("conta, valor", CONTAS, ids=[c[0] for c in CONTAS])
def test_conta_e_volta(conta, valor):
    com_colchetes = conta.replace(" %", "%").replace("%", " [%]")
    pela_tela = linear(ler_latex(latex(ler_formula(conta))))
    r = calcular_formulas([*ANTES, ("a", conta), ("b", com_colchetes), ("c", pela_tela)])[2:]
    assert [q.valor for q in r] == [valor] * 3, [(q.formula, q.valor, q.erro) for q in r]
    assert "[%]" not in pela_tela and pela_tela == linear(ler_formula(pela_tela))


def test_com_unidade():
    r = calcular_formulas([("a", "8%*50 [kg] ="), ("b", "5% [m] ="), ("c", "0,08 = [%]")])
    assert [(q.valor, q.unidade) for q in r] == [("4", "kg"), ("0,05", "m"), ("8", "%")]


@pytest.mark.parametrize("tex, texto, valor", [("8\\%=", "8% =", "0,08"), ("\\frac{1}{2}\\%=", "(1 / 2)% =", "0,005"), ("8^2\\%=", "(8^2)% =", "0,64"), ("2^{8\\%}=", "2^(8%) =", "1,057018041"),
                                               ("1250\\cdot\\left(1+8\\%\\right)=", "1250 * (1 + 8%) =", "1350"), ("\\frac{100}{8\\%}=", "100 / 8% =", "1250"), ("\\sqrt{4}\\%=", "sqrt(4)% =", "0,02")])
def test_do_editor(tex, texto, valor):
    b = calcular_regioes_latex([{"id": "a", "x": 0, "y": 0, "latex": tex}], None)["blocos"][0]
    assert (b["linear"], b["valor"]) == (texto, valor)


@pytest.mark.parametrize("ruim", ["%8 =", "2*% ="])
def test_no_lugar_errado_ensina(ruim):
    with pytest.raises(ErroDeLeitura, match="vem depois do número: 8%"):
        ler_formula(ruim)
    with pytest.raises(ErroDeLeitura, match="vem depois do número: 8%"):
        ler_latex(ruim.replace("%", "\\%").replace("*", "\\cdot ").replace(" ", ""))
