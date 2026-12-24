# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""isolar com duas e três letras (isolar_sistema.py): a fórmula certa, a condição do determinante e a recusa do que não é linear. A referência dos sorteios é a
eliminação com frações, feita aqui, que não usa o motor."""
import random
from fractions import Fraction

import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import isolar_sistema as Z


def folha(*linhas, **op):
    return C.calcular_formulas([(str(i), t, "formula", op) for i, t in enumerate(linhas)])


def isolar(equacoes, letras, *antes, **op):
    return folha(*antes, f"isolar([{equacoes}]; [{letras}]) ->", **op)[-1]


@pytest.mark.parametrize("equacoes, letras, valor, condicoes", [
    ("x + y = S | x - y = D", "x | y", "[(D + S) / 2 | (S - D) / 2]", None),
    ("a*x+b*y = m | c*x+d*y = n", "x | y", "[(d * m - b * n) / (a * d - b * c) | (a * n - c * m) / (a * d - b * c)]", ["a * d ≠ b * c"]),
    ("a*x+b*y = m | c*x+d*y = n", "y | x", "[(a * n - c * m) / (a * d - b * c) | (d * m - b * n) / (a * d - b * c)]", ["a * d ≠ b * c"]),
    ("R_A + R_B = q*L | R_B*L = q*L^2/2", "R_A | R_B", "[(L * q) / 2 | (L * q) / 2]", ["L ≠ 0"]),
    ("x/k+y = 1 | x-y = 2", "x | y", "[(3 * k) / (k + 1) | (k - 2) / (k + 1)]", ["k ≠ -1", "k ≠ 0"]),
    ("x+y = 1 | x+z = 2", "x | y", "[2 - z | z - 1]", None), ("x+y+z = 6 | x-y = 0 | z = a", "x | y | z", "[3 - a / 2 | 3 - a / 2 | a]", None),
    ("x+y = 3; x-y = 1", "x; y", "[2 | 1]", None), ("x^2-x^2+x = 1 | y = 2*x", "x | y", "[1 | 2]", None),
])
def test_formulas(equacoes, letras, valor, condicoes):
    r = isolar(equacoes, letras)
    assert (r.valor, r.condicoes, r.erro, r.aviso, r.tipo_valor) == (valor, condicoes, None, None, "simbolico")
    assert r.valor_latex.startswith("\\begin{array}{l}\\displaystyle " + letras.split("|")[0].split(";")[0].strip() + "=") and ("\\text{se }" in r.valor_latex) == bool(condicoes)
    assert r.valor_latex.count("\\\\") >= r.dimensao[0] - 1


@pytest.mark.parametrize("equacoes, letras, motivo", [
    ("x*y = 1 | x+y = 3", "x | y", "a equação 1 não é linear em x e y"), ("x+y = 1 | x^2 = y", "x | y", "a equação 2 não é linear"),
    ("1/x+y = 1 | x+y = 3", "x | y", "a equação 1 não é linear"), ("x+sen(y) = 1 | x = y", "x | y", "a equação 1 não é linear"),
    ("x/y = 2 | x+y = 3", "x | y", "não é linear"), ("abs(x)+y = 2 | x+y = 3", "x | y", "não é linear"), ("2^x+y = 2 | x+y = 3", "x | y", "não é linear"),
    ("x+y = 1 | 2*x+2*y = 3", "x | y", "o determinante do sistema é zero"), ("x+y = 1 | 2*x+2*y = 2", "x | y", "o determinante do sistema é zero"),
    ("a*x+b*y = 1 | 2*a*x+2*b*y = c", "x | y", "o determinante do sistema é zero"),
    ("x+y+z = 1 | x-y+z = 2 | 2*x+2*z = 3", "x | y | z", "o determinante do sistema é zero"),
    ("(cos(t)^2+sen(t)^2-1)*x+y = 1 | y = 2", "x | y", "determinante"),
    ("x+y = 1 | x = 2 | y = 3", "x | y", "há 3 equações e 2 letras"), ("x+y = 1 | a = b", "x | y", "a equação 2 não tem nenhuma"),
    ("x+a = 1 | x = b", "x | y", "a letra y não aparece"), ("x+y = 1 | x = 2", "x | x", "letra repetida"),
    ("x = 1 | y = 1 | z = 1 | w = 1", "x | y | z | w", "até 3 letras"), ("x+y = 1 | x > 2", "x | y", "pede uma equação"), ("x+y = 1 | x-y", "x | y", "pede uma equação"),
    ("x+y = 1 | x = π", "x | π", "é uma constante"), ("x+y = i | x = 2", "x | y", "unidade imaginária"), ("x+y = 1 | x = 2", "x | 3", "use dois vetores"),
])
def test_recusas(equacoes, letras, motivo):
    r = isolar(equacoes, letras)
    assert r.valor is None and r.condicoes is None and motivo in (r.erro or ""), r.erro


def test_a_condicao_da_propria_equacao_entra():
    """x/k pede k ≠ 0, e uma raiz pede o que está dentro dela positivo ou zero, mesmo que a resposta não mostre."""
    assert "a ≥ 0" in isolar("sqrt(a)*x+y = 1 | y = 2-x", "x | y").condicoes
    r = isolar("x+y = ln(a) | x-y = 0", "x | y")
    assert r.valor == "[ln(a) / 2 | ln(a) / 2]" and r.condicoes == ["a > 0"]


def test_letras_com_valor_ficam_letras_e_o_numero_fica_a_um_passo():
    antes = ("S := 10 [V]", "D := 4 [V]", "x := 99")
    assert isolar("x + y = S | x - y = D", "x | y", *antes).valor == "[(D + S) / 2 | (S - D) / 2]"
    r = folha(*antes, "r := isolar([x + y = S | x - y = D]; [x | y])", "r_[1] = [V]", "r_[2] = [V]", "s := isolar([x + y = S | x - y = D]; [x | y]) ->", "s_[2] = [V]", "x =")
    assert [q.valor for q in r[4:6]] == ["7", "3"] and r[7].valor == "3" and r[8].valor == "99"


def test_unidades_diferentes_em_cada_letra():
    r = folha("F := 12 [N]", "a := 2 [m]", "b := 1 [m]", "k := isolar([R_1 + R_2 = F | M = R_1*a | R_1*a = R_2*b]; [R_1 | R_2 | M])", "k_[1] = [N]", "k_[2] = [N]", "k_[3] = [N*m]")
    assert [q.valor for q in r[4:]] == ["4", "8", "8"], [q.erro or q.aviso for q in r]


def test_valor_da_folha_que_zera_o_determinante():
    antes = ("a := 1", "b := 2", "c := 2", "d := 4", "m := 1", "n := 1")
    r = isolar("a*x+b*y = m | c*x+d*y = n", "x | y", *antes)
    assert r.valor and "não vale a condição a * d ≠ b * c" in r.aviso
    r = folha(*antes, "isolar([a*x+b*y = m | c*x+d*y = n]; [x | y]) =")[-1]
    assert r.valor is None and "não vale a condição" in r.erro


def eliminar(A, b) -> list | None:
    n, m = len(A), [list(map(Fraction, linha)) + [Fraction(v)] for linha, v in zip(A, b)]
    for k in range(n):
        p = next((i for i in range(k, n) if m[i][k]), None)
        if p is None:
            return None
        m[k], m[p] = m[p], m[k]
        m[k] = [v / m[k][k] for v in m[k]]
        m = [linha if i == k else [u - linha[k] * v for u, v in zip(linha, m[k])] for i, linha in enumerate(m)]
    return [linha[-1] for linha in m]


@pytest.mark.parametrize("semente", range(12))
def test_contra_a_eliminacao_com_fracoes(semente):
    """Coeficientes em letras, alguns nulos, alguns iguais: a fórmula, com números no lugar das letras, dá o que a eliminação dá."""
    rng = random.Random(semente)
    n, xs, sinal = rng.choice([2, 2, 3]), ["x", "y", "z"], lambda t: t if not t.startswith("-") else f"({t})"
    letras = [f"{c}_{k}" for c in "abc" for k in range(1, 5)]
    forma = [[rng.choice([rng.choice(letras), str(rng.randint(-3, 3)), f"{rng.choice(letras)}*{rng.choice(letras)}"]) for _ in range(n)] for _ in range(n)]
    direito = [rng.choice(["p", "q", "2", "p-q"]) for _ in range(n)]
    eqs = " | ".join("+".join(f"{sinal(c)}*{x}" for c, x in zip(linha, xs)) + f" = {d}" for linha, d in zip(forma, direito))
    certos = 0
    for _ in range(3):
        v = {t: rng.choice([-1, 1]) * rng.randint(1, 9) for t in [*letras, "p", "q"]}
        conta = lambda t: eval(t.replace("^", "**"), {}, v)  # noqa: E731, S307 - texto montado aqui
        ref = eliminar([[conta(c) for c in linha] for linha in forma], [conta(d) for d in direito])
        r = folha(*(f"{t} := {k}" for t, k in v.items()), f"g := isolar([{eqs}]; [{' | '.join(xs[:n])}])", *(f"g_[{k + 1}] =" for k in range(n)))
        if r[-n - 1].erro:
            assert ref is None or "não aparece" in r[-n - 1].erro or "nenhuma das letras" in r[-n - 1].erro or "não vale a condição" in r[-n - 1].erro, (eqs, r[-n - 1].erro)
            continue
        assert ref is not None, eqs
        assert [sp.Rational(str(q.preciso)) if "." not in str(q.preciso) else sp.nsimplify(q.preciso, rational=True) for q in r[-n:]] == pytest.approx([sp.Rational(u.numerator, u.denominator) for u in ref]), eqs
        certos += 1
    CONFERIDOS.append(certos)


CONFERIDOS: list = []


def test_o_sorteio_conferiu_bastante():
    assert len(CONFERIDOS) < 12 or sum(CONFERIDOS) >= 20, CONFERIDOS


def test_a_prova_recusa_resposta_errada():
    """Trocar um sinal, um índice ou uma parcela da resposta certa: a identidade não se anula, e os sorteios não fecham."""
    a, b, c, d, m, n, x, y = sp.symbols("a b c d m n x y", real=True)
    lados, det = [(a * x + b * y, m), (c * x + d * y, n)], a * d - b * c
    certa = {x: (d * m - b * n) / det, y: (a * n - c * m) / det}
    cond = (Z.I.Condicao("≠", det),)
    prova = lambda t: all(Z._nula((e - f).subs(t, simultaneous=True)) for e, f in lados)  # noqa: E731
    assert prova(certa) and Z._confere(lados, certa, cond)
    for errada in ({x: (d * m + b * n) / det, y: certa[y]}, {x: certa[y], y: certa[x]}, {x: -certa[x], y: -certa[y]}, {x: certa[x], y: certa[y] + sp.Rational(1, 10 ** 12)},
                   {x: certa[x].subs(m, n), y: certa[y]}):
        assert not prova(errada) and not Z._confere(lados, errada, cond)


def test_formula_do_editor_em_latex():
    from mc_motor.cli import calcular_regioes_latex
    latex = "\\operatorname{isolar}\\left(\\begin{bmatrix}x+y=S\\\\x-y=D\\end{bmatrix};\\begin{bmatrix}x\\\\y\\end{bmatrix}\\right)\\to"
    b, = calcular_regioes_latex([{"id": "a", "x": 1, "y": 1, "latex": latex}], None)["blocos"]
    assert b["valor"] == "[(D + S) / 2 | (S - D) / 2]" and b["dimensao"] == [2, 1]


def test_decimal_e_nomes_em_portugues():
    assert isolar("2,5*x+y = 1 | y = 0", "x | y", simbolico="decimal").valor == "[0,4 | 0]"
    r = isolar("T_1*cos(α) = T_2*cos(β) | T_1*sen(α)+T_2*sen(β) = P", "T_1 | T_2")
    assert "sen(α)" in r.valor and "sin" not in r.valor
