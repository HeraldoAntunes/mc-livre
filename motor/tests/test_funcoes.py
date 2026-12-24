# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""funções prontas, apelidos em português, condicional em linha, fatorial,
graus e o botão simplificar. Oráculo: valor exato quando existe, senão mpmath na precisão do programa (15 algarismos,
folgada para a tolerância).
Tolerância do A05: |calculado − referência| ≤ max(1e-12·|referência|, 1e-15).
"""
import json
import subprocess
import sys

import mpmath
import pytest

from mc_motor.calculo import Ambiente, avaliar, calcular_formulas
from mc_motor import linear as L


def _numero(texto: str) -> float:
    return float(avaliar(L.ler_expressao(texto), Ambiente()).evalf(30))


def _perto(calculado: float, referencia) -> bool:
    ref = float(referencia)
    return abs(calculado - ref) <= max(1e-12 * abs(ref), 1e-15)


@pytest.mark.parametrize("texto, oraculo", [
    ("sin(1)", mpmath.sin(1)), ("cos(2)", mpmath.cos(2)), ("tan(0,5)", mpmath.tan(0.5)),
    ("cot(1)", mpmath.cot(1)), ("sec(1)", mpmath.sec(1)), ("csc(1)", mpmath.csc(1)),
    ("asin(0,5)", mpmath.asin(mpmath.mpf(1) / 2)), ("acos(0,5)", mpmath.acos(mpmath.mpf(1) / 2)),
    ("atan(2)", mpmath.atan(2)), ("atan2(1; -1)", mpmath.atan2(1, -1)), ("atan2(-1; -1)", mpmath.atan2(-1, -1)),
    ("acot(2)", mpmath.acot(2)),
    ("sinh(1)", mpmath.sinh(1)), ("cosh(1)", mpmath.cosh(1)), ("tanh(1)", mpmath.tanh(1)),
    ("coth(1)", mpmath.coth(1)), ("sech(1)", mpmath.sech(1)), ("csch(1)", mpmath.csch(1)),
    ("asinh(2)", mpmath.asinh(2)), ("acosh(2)", mpmath.acosh(2)), ("atanh(0,5)", mpmath.atanh(mpmath.mpf(1) / 2)),
    ("ln(10)", mpmath.log(10)), ("log(1000)", 3), ("log(8; 2)", 3), ("log(10; 3)", mpmath.log(10, 3)),
    ("exp(1)", mpmath.e), ("sqrt(2)", mpmath.sqrt(2)), ("root(27; 3)", 3), ("root(-8; 3)", -2),
    ("2^0,5", mpmath.sqrt(2)), ("abs(-3,5)", 3.5), ("sign(-2)", -1), ("sign(0)", 0),
    ("floor(-2,5)", -3), ("ceil(-2,5)", -2), ("trunc(-2,7)", -2), ("trunc(2,7)", 2),
    ("mod(7; 3)", 1), ("mod(-7; 3)", 2), ("max(1; 5; 3)", 5), ("min(4; -2; 0)", -2),
    ("5!", 120), ("0!", 1), ("fact(6)", 720),
    ("sum(i; 1; 100; i)", 5050), ("prod(k; 1; 5; k)", 120),
    ("sin(90°)", 1), ("cos(π)", -1), ("sin(30°)", 0.5), ("tan(45°)", 1),
])
def test_a05_funcoes_contra_o_oraculo(texto, oraculo):
    assert _perto(_numero(texto), oraculo), texto


@pytest.mark.parametrize("apelido, oficial", [
    ("sen(1)", "sin(1)"), ("tg(1)", "tan(1)"), ("cotg(1)", "cot(1)"), ("cossec(1)", "csc(1)"),
    ("arcsen(0,5)", "asin(0,5)"), ("arctg(1)", "atan(1)"), ("senh(1)", "sinh(1)"), ("raiz(9)", "sqrt(9)"),
    ("sinal(-4)", "sign(-4)"), ("fatorial(5)", "fact(5)"), ("arcsin(0,5)", "asin(0,5)"),
])
def test_apelidos_em_portugues(apelido, oficial):
    assert _numero(apelido) == _numero(oficial)


def test_o_nome_escrito_fica_na_formula():
    from mc_motor.escrita import linear
    assert linear(L.ler_formula("y := sen(x)")) == "y := sen(x)"


@pytest.mark.parametrize("texto, esperado", [
    ("se(3 > 2; 10; 20) =", "10"), ("se(3 < 2; 10; 20) =", "20"), ("se(2 <= 2; 1; 0) =", "1"),
    ("se(2 >= 3; 1; 0) =", "0"), ("se(2 == 2; 1; 0) =", "1"), ("se(2 <> 2; 1; 0) =", "0"),
    ("se(0,1 + 0,2 == 0,3; 1; 0) =", "1"),
])
def test_condicional_em_linha(texto, esperado):
    assert calcular_formulas([("b", texto)])[0].valor == esperado


@pytest.mark.parametrize("texto, erro", [
    ("0^0 =", "0^0 não tem valor definido"), ("2,5! =", "fatorial só de número inteiro e não negativo"),
    ("(-1)! =", "fatorial só de número inteiro e não negativo"), ("mod(5; 0) =", "mod por zero"),
    ("round(2,5; 0,5) =", "round: as casas são um número inteiro"), ("max() =", None),
])
def test_bordas(texto, erro):
    r = calcular_formulas([("b", texto)])[0]
    assert r.valor is None
    if erro:
        assert r.erro == erro


def test_funcao_do_usuario_usa_o_valor_da_definicao():
    # proposta F-livre
    r = calcular_formulas([("a", "a := 2"), ("f", "f(x) := a*x"), ("q1", "f(3) ="), ("a2", "a := 10"),
                           ("q2", "f(3) =")])
    assert r[2].valor == "6" and r[4].valor == "6"


# ---------- simplificar (A06) ----------

@pytest.mark.parametrize("entrada, saida", [
    (r"\sin\left(x\right)^2+\cos\left(x\right)^2", "1"),
    (r"\operatorname{sen}\left(x\right)^2+\cos\left(x\right)^2", "1"),
    (r"\frac{\sin\left(x\right)}{\cos\left(x\right)}=", r"\tan\left(x\right)="),
    (r"y:=1-\cos\left(\alpha\right)^2", r"y:=\sin\left(\alpha\right)^{2}"),
])
def test_a06_simplificar(entrada, saida):
    from mc_motor.cli import simplificar_latex
    assert simplificar_latex(entrada)["latex"] == saida


def test_a06_seno_de_30_graus_exato():
    import sympy as sp
    assert avaliar(L.ler_expressao("sin(30°)"), Ambiente()) == sp.Rational(1, 2)
    assert calcular_formulas([("b", "sin(30°) =")])[0].valor == "0,5"


def test_identidades_nas_contas_numericas():
    # as contas respeitam as identidades
    for x in ("0,3", "1", "2,5", "-4"):
        assert _perto(_numero(f"sin({x})^2 + cos({x})^2"), 1)
        assert _perto(_numero(f"tan({x}) - sin({x})/cos({x})") + 1, 1)


def test_servir_simplifica():
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        p.stdin.write(json.dumps({"id": 1, "simplificar": r"\sin\left(x\right)^2+\cos\left(x\right)^2"}).encode() + b"\n")
        p.stdin.write(json.dumps({"id": 2, "simplificar": r"\frac{1}{"}).encode() + b"\n")
        p.stdin.flush()
        assert json.loads(p.stdout.readline())["resultado"]["latex"] == "1"
        assert "erro" in json.loads(p.stdout.readline())
    finally:
        p.stdin.close()
        assert p.wait(15) == 0
