# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O sinal não prende menos que a operação que vem antes dele. 2^-1/4 dava 2^(-1/4) = 0,8409 e 6/-2/3 dava 6/(-(2/3)) = −9, sem aviso; 10^-20/(3*10^-20*2) travava
o cálculo. A referência do sorteio é o leitor do Python, que segue a mesma regra."""
import random

import pytest

from mc_motor import escrita, latex
from mc_motor import linear as L
from mc_motor.calculo import calcular_formulas

NOMES = {"x": 4, "x_1": 3, "t": 0.5, "τ": 2.5}


def conta(texto):
    return calcular_formulas([("e", "v := [2; 5]"), *((k, f"{k} := {str(v).replace('.', ',')}") for k, v in NOMES.items()), ("a", f"{texto} =")])[-1]


# o texto, e a mesma conta com todos os parênteses
@pytest.mark.parametrize("texto, inteiro", [
    ("2^-1/4", "(2^(-1))/4"), ("2^-1*3", "(2^(-1))*3"), ("2^-x/4", "(2^(-x))/4"), ("2^-3^2", "2^(-(3^2))"), ("2^-3!", "2^(-(3!))"), ("2^+1/4", "(2^1)/4"), ("2^--1/4", "(2^1)/4"),
    ("e^-t/τ", "(e^(-t))/τ"), ("e^-(t/τ)", "e^(-(t/τ))"), ("e^-t/τ*3", "((e^(-t))/τ)*3"), ("x_1^-1/2", "(x_1^(-1))/2"), ("2 ^ -1 / 4", "(2^(-1))/4"), ("2^- 1/4", "(2^(-1))/4"),
    ("v_[2]^-1/2", "((v_[2])^(-1))/2"), ("2^-v_[1]/4", "(2^(-(v_[1])))/4"), ("2^-sqrt(4)/4", "(2^(-(sqrt(4))))/4"), ("sqrt(4)^-1/4", "((sqrt(4))^(-1))/4"), ("-2^2", "-(2^2)"),
    ("-2^-2/2", "-((2^(-2))/2)"), ("6/-2/3", "(6/(-2))/3"), ("6/-2*3", "(6/(-2))*3"), ("6/-x*t", "(6/(-x))*t"), ("6*-2/3", "(6*(-2))/3"), ("6/-2^2/3", "(6/(-(2^2)))/3"), ("6 - -2/3", "6-(-(2/3))"),
    ("10^-20/(3*10^-20*2)", "(10^(-20))/((3*(10^(-20)))*2)"), ("(3 [m])^-1/2", "((3 [m])^(-1))/2"), ("(2 [s])^-2/4*8", "(((2 [s])^(-2))/4)*8"),
    ("6 [m]/-2/3", "((6 [m])/(-2))/3")])
def test_o_mesmo_que_com_todos_os_parenteses(texto, inteiro):
    a, b = conta(texto), conta(inteiro)
    assert b.valor is not None and (a.valor, a.unidade, a.erro) == (b.valor, b.unidade, b.erro)


@pytest.mark.parametrize("texto", ["10^-3 [m]/2", "10^-3 [m]", "10^3 [m]"])
def test_unidade_colada_no_expoente_recusa(texto):
    r = conta(texto)
    assert r.valor is None and f"Escreva ({texto.split(' ')[0]}) [m]" in r.erro


@pytest.mark.parametrize("tela, certo", [(r"6\div-2\div3=", "-1"), (r"6/-2/3=", "-1"), (r"6\div-2\cdot3=", "-9"), (r"2^{-1}/4=", "0,125"), (r"6\cdot-2/3=", "-4")])
def test_na_tela(tela, certo):
    texto = escrita.expr_linear(latex.ler_expressao_latex(tela.rstrip("=")))
    assert conta(texto).valor == certo


def _sorteia(g, fundo=0):
    texto, py = "", ""
    for i in range(g.randint(2, 5)):
        if i:
            op = g.choice("^^^//*+-")
            texto, py = texto + g.choice(["", " "]) + op, py + {"^": "**"}.get(op, op)
        sinal = g.choice(["-", "-", "+", ""]) if i else g.choice(["-", ""])
        if fundo < 2 and g.random() < 0.15:
            a, b = _sorteia(g, fundo + 1)
            a, b = f"({a})", f"({b})"
        else:
            a, b = g.choice([("2", "2.0"), ("3", "3.0"), ("1", "1.0"), ("2!", "2.0"), ("x", "4.0"), ("x_1", "3.0"), ("t", "0.5"), ("sqrt(4)", "2.0"), ("v_[1]", "2.0")])
        texto, py = texto + sinal + a, py + sinal + b
    return texto, py


@pytest.mark.parametrize("semente", range(5))
def test_sorteio_contra_o_leitor_do_python(semente):
    g, feitas = random.Random(semente), 0
    while feitas < 40:
        texto, py = _sorteia(g)
        try:
            certo = eval(py)  # noqa: S307 - texto feito aqui mesmo
        except (ArithmeticError, ValueError):
            continue
        if isinstance(certo, complex) or not 1e-9 < abs(certo) < 1e9:
            continue
        feitas += 1
        r = conta(texto)
        assert r.valor is not None and abs(float(r.preciso.replace(",", ".")) / certo - 1) < 1e-9, (texto, py, r.valor, certo, r.erro)
        no = L.ler_formula(f"y := {texto}").expr
        assert escrita.expr_linear(L.ler_formula(f"y := {escrita.expr_linear(no)}").expr) == escrita.expr_linear(no)
