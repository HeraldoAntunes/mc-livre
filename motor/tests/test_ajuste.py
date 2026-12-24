# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Ajuste de curva (mc_motor/ajuste.py) contra referências que não usam o código dele: os valores certificados do NIST, as equações normais resolvidas por Cramer
com frações e a regressão da biblioteca padrão do Python."""
import math
import random
import statistics
from fractions import Fraction

import mpmath
import pytest
import sympy as sp

from mc_motor.calculo import calcular_formulas

# NIST StRD, Pontius (parábola): https://www.itl.nist.gov/div898/strd/lls/data/Pontius.shtml. x de 150.000 em 150.000, duas séries.
PONTIUS_Y = """0.11019 .21956 .32949 .43899 .54803 .65694 .76562 .87487 .98292 1.09146 1.20001 1.30822 1.41599 1.52399 1.63194 1.73947 1.84646 1.95392 2.06128 2.16844
.11052 .22018 .32939 .43886 .54798 .65739 .76596 .87474 .98300 1.09150 1.20004 1.30818 1.41613 1.52408 1.63159 1.73965 1.84696 1.95445 2.06177 2.16829""".replace(" .", " 0.").replace("\n.", "\n0.").split()
PONTIUS_X = [150_000 * k for k in range(1, 21)] * 2


def folha(*linhas):
    return calcular_formulas([(f"r{i}", t) for i, t in enumerate(linhas)])


def vetor(v) -> str:
    return "[" + " | ".join(str(q).replace(".", ",") for q in v) + "]"


def coeficientes(nome, x, y, n) -> list:
    r = folha(f"x := {vetor(x)}", f"y := {vetor(y)}", f"g := {nome}(x; y)", *(f"g_[{k}] =" for k in range(1, n + 1)))
    assert not [q.erro for q in r if q.erro], [q.erro for q in r if q.erro]
    assert not [q.aviso for q in r if q.aviso], [q.aviso for q in r if q.aviso]
    return [sp.N(sp.sympify(str(q.preciso)), 30) for q in r[3:]]


def cramer(x, y) -> list:
    """a, b, c e R² pelas somas cheias (sem tirar a média) e determinantes: outra conta, exata."""
    x, y = [Fraction(str(v)) for v in x], [Fraction(str(v)) for v in y]
    s = [sum(v ** k for v in x) for k in range(5)]
    t = [sum(u * v ** k for u, v in zip(y, x)) for k in range(3)]
    A = [[s[4], s[3], s[2]], [s[3], s[2], s[1]], [s[2], s[1], s[0]]]
    b = [t[2], t[1], t[0]]
    det = lambda m: (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])  # noqa: E731
                     + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    abc = [det([[b[i] if j == k else A[i][j] for j in range(3)] for i in range(3)]) / det(A) for k in range(3)]
    media = sum(y) / len(y)
    res = sum((v - abc[0] * u * u - abc[1] * u - abc[2]) ** 2 for u, v in zip(x, y))
    return [*abc, 1 - res / sum((v - media) ** 2 for v in y)]


def perto(a, b, rel=1e-13) -> bool:
    return abs(sp.Float(str(a), 30) - sp.Float(str(b), 30)) <= rel * max(abs(sp.Float(str(b), 30)), sp.Float("1e-300"))


def test_nist_pontius():
    a, b, c, r2 = coeficientes("ajusteparabola", PONTIUS_X, PONTIUS_Y, 4)
    for v, certificado in ((c, "0.673565789473684e-03"), (b, "0.732059160401003e-06"), (a, "-0.316081871345029e-14"), (r2, "0.999999900178537")):
        assert perto(v, certificado, 2e-15 * 10), (v, certificado)


@pytest.mark.parametrize("semente", range(6))
def test_parabola_contra_cramer(semente):
    rng = random.Random(semente)
    n = rng.choice([4, 7, 25])
    desvio = rng.choice([0, 1000, -10 ** 6])
    x = [f"{desvio + rng.uniform(-5, 5):.4f}" for _ in range(n)]
    y = [f"{rng.uniform(-9, 9) * 10 ** rng.choice([-3, 0, 2]):.5f}" for _ in range(n)]
    for v, e in zip(coeficientes("ajusteparabola", x, y, 4), cramer(x, y)):
        assert perto(v, sp.N(sp.Rational(e.numerator, e.denominator), 30), 1e-25), (v, float(e))


@pytest.mark.parametrize("semente", range(6))
def test_exponencial_contra_a_regressao_do_python(semente):
    rng = random.Random(100 + semente)
    n = rng.choice([3, 8, 30])
    k, a = rng.uniform(-2, 2), 10 ** rng.uniform(-6, 6)
    x = [f"{rng.uniform(0, 6):.3f}" for _ in range(n)]
    y = [f"{a * math.exp(k * float(v)) * rng.uniform(.8, 1.2):.12g}" for v in x]
    y = [v if "e" not in v else f"{float(v):.18f}" for v in y]
    A, K, r2 = coeficientes("ajusteexp", x, y, 3)
    ln_y = [math.log(float(v)) for v in y]
    ref = statistics.linear_regression([float(v) for v in x], ln_y)
    assert perto(K, ref.slope, 1e-9) and perto(sp.log(A), ref.intercept, 1e-9)
    assert perto(r2, statistics.correlation([float(v) for v in x], ln_y) ** 2, 1e-9)


def test_a_curva_exata_devolve_os_seus_coeficientes():
    assert folha("ajusteparabola([0 | 1 | 2 | 3]; [1 | 2 | 5 | 10]) =")[0].valor == "[1 | 0 | 1 | 1]"
    assert folha("ajusteparabola([0 | 1 | 2]; [0 | 1/3 | 4/3]) =")[0].valor == "[0,3333333333 | 0 | 0 | 1]"
    r = folha("g := ajusteexp([0 | 1 | 2]; [2 | 4 | 8])", "g_[1] =", "g_[2] - ln(2) =", "g_[3] =", "g_[2] =")
    assert (r[1].valor, r[3].valor, r[4].valor) == ("2", "1", "0,6931471806")
    assert r[2].erro or abs(float(sp.sympify(str(r[2].preciso)))) < 1e-25


def test_dados_com_raiz_e_seno_se_confirmam():
    """x e y irracionais: a parábola 2x² − 3x + 1 volta com os coeficientes certos."""
    r = folha("x := [sin(1) | sqrt(2) | 3 | π]", "f(t) := 2*t^2 - 3*t + 1", "g := ajusteparabola(x; [f(sin(1)) | f(sqrt(2)) | f(3) | f(π)])",
              "g_[1] =", "g_[2] =", "g_[3] =", "g_[4] =")
    assert [q.valor for q in r[3:]] == ["2", "-3", "1", "1"], [(q.valor, q.erro) for q in r]


def test_x_muito_perto_uns_dos_outros_nao_perde_algarismos():
    r = folha("h := 10^(-12)", "x := [1 | 1+h | 1+2*h | 1+3*h]", "g := ajusteparabola(x; [0 | 1 | 4 | 9])", "g_[1]*h^2 =", "g_[4] =")
    assert (r[3].valor, r[4].valor) == ("1", "1")
    r = folha("u := sqrt(2)", "x := [u | u+10^(-14) | u+2*10^(-14) | u+3*10^(-14)]", "g := ajusteparabola(x; [0 | 1 | 4 | 9])", "g_[1]*10^(-28) =")
    assert r[3].erro or r[3].valor == "1", (r[3].valor, r[3].erro)


def test_unidades_dos_coeficientes():
    r = folha("t := [0 | 1 | 2 | 3] [s]", "s := [0 | 5 | 20 | 45] [m]", "g := ajusteparabola(t; s)", "2*g_[1] = [m/s^2]", "g_[2] = [m/s]", "g_[3] = [cm]")
    assert [q.valor for q in r[3:]] == ["10", "0", "0"]
    r = folha("t := [0 | 1 | 2] [ms]", "V := [8 | 4 | 2] [V]", "g := ajusteexp(t; V)", "g_[1] = [V]", "-1/g_[2]*ln(2) = [ms]")
    assert [q.valor for q in r[3:]] == ["8", "1"]


@pytest.mark.parametrize("conta, trecho", [
    ("ajusteparabola([1 | 2]; [3 | 4])", "ao menos 3 valores diferentes de x; aqui há 2"),
    ("ajusteparabola([1 | 1 | 2 | 2]; [3 | 4 | 5 | 6])", "ao menos 3 valores diferentes de x; aqui há 2"),
    ("ajusteexp([1 | 1 | 1]; [3 | 4 | 5])", "ao menos 2 valores diferentes de x; aqui há 1"),
    ("ajusteexp([1 | 2 | 3]; [3 | -4 | 5])", "o 2º valor de y é negativo"),
    ("ajusteexp([1 | 2 | 3]; [3 | 4 | 0])", "o 3º valor de y é zero"),
    ("ajusteexp([1 | 2 | 3]; [-3 | -4 | -5])", "todos os valores de y são negativos"),
    ("ajusteparabola([1 | 2 | 3]; [3 | 4])", "x tem 3 valores e y tem 2"),
    ("ajusteparabola([1 | 2 | 3]; [3 | 4 | i])", "números reais"),
    ("ajusteexp([1 | 2 | 3] [°C]; [3 | 4 | 5])", "use K"),
])
def test_recusas(conta, trecho):
    r = folha(conta + " =")[0]
    assert r.valor is None and trecho in (r.erro or r.aviso), (r.erro, r.aviso)


def test_y_constante():
    assert folha("ajusteparabola([1 | 2 | 3 | 4]; [5 | 5 | 5 | 5]) =")[0].valor == "[0 | 0 | 5 | 1]"
    assert folha("ajusteexp([1 | 2 | 3]; [7 | 7 | 7]) =")[0].valor == "[7 | 0 | 1]"
    assert folha("a := sqrt(2)", "g := ajusteexp([1 | 2 | 3]; [a | a | a])", "g_[2] =")[2].valor == "0"


def test_apelidos():
    a, b = folha("ajustereta([0 | 1 | 2]; [1 | 3 | 5]) =", "ajusteexponencial([0 | 1 | 2]; [2 | 4 | 8])_[1] =")
    assert (a.valor, b.valor) == ("[2 | 1 | 1]", "2")


def test_a_precisao_global_nao_muda():
    antes = mpmath.mp.dps
    folha("ajusteexp([0 | 1 | 3]; [2 | 4 | 9]) =")
    assert mpmath.mp.dps == antes
