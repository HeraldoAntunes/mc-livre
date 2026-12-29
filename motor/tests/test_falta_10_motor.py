# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Falta para a 1.0, grupo (a), motor: unidade composta com nome, raízes com unidade, autovalores com unidades por
linha e coluna, faixa e ± no →, → ao atribuir um elemento e o \\div."""
import pytest

from mc_motor import unidades as U
from mc_motor.calculo import calcular_formulas
from mc_motor.unidades import _d


def _ultimo(*formulas):
    return calcular_formulas([(f"r{k}", t) for k, t in enumerate(formulas)])[-1]


def _ok(*formulas):
    r = _ultimo(*formulas)
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    return r


# ---------- unidade bonita de dimensão composta ----------

@pytest.mark.parametrize("dims, nome", [
    (_d(2, 4, -6, -2), "V^2"),          # variância de uma tensão
    (_d(2, 4, -6, -4), "Ω^2"),          # determinante de uma matriz de resistências
    (_d(3, 6, -9, -3), "V^3"),
    (_d(2, 2, -4), "N^2"),
    (_d(1, 3, -3, -2), "Ω*m"),          # resistividade
    (_d(1, 1, -3, -1), "V/m"),          # campo elétrico
    (_d(-1, -3, 4, 2), "F/m"),          # ε0
    (_d(1, 1, -2, -2), "H/m"),          # μ0
])
def test_dimensao_composta_sai_com_nome(dims, nome):
    assert U.nome_por_dimensao(dims) == nome


@pytest.mark.parametrize("dims, nome", [
    (_d(0, 1, -1), "m/s"), (_d(1, -3), "kg/m^3"), (_d(1, 1, -1), "kg*m/s"), (_d(0, 2, -2), "m^2/s^2"), (_d(1, 2, -1), "kg*m^2/s"),
    (_d(corrente=2), "A^2"), (_d(0, 4), "m^4"), (_d(1, 2, -3, -1), "V"), (_d(tempo=1, corrente=1), "C"),
])
def test_dimensao_simples_continua_como_antes(dims, nome):
    assert U.nome_por_dimensao(dims) == nome


def test_no_resultado_v2_e_ohm2():
    assert _ok("a := 2 [V]", "a^2 =").unidade == "V^2"
    r = _ok("R := [1 [Ω]; 0 | 0; 2 [Ω]]", "det(R) =")
    assert (r.valor, r.unidade) == ("2", "Ω^2")
    assert "\\mathrm{\\Omega}^{2}" in r.valor_latex
    assert _ok("ρ := 2 [Ω] * 3 [m]", "ρ =").unidade == "Ω*m"
    # a unidade composta volta a ser lida (o → e o "= [V^2]" usam o mesmo nome)
    assert _ok("a := 2 [V]", "a^2 ->").valor == "4 [V^2]"
    assert _ok("a := 2 [V]", "a^2 = [mV^2]").valor == "4000000"


# ---------- raizes com x que tem unidade ----------

def test_raizes_com_x_em_metro():
    # a·x² + b·x + c com a em N/m², b em N/m e c em N: x em metro, raízes 2 m e 3 m
    r = _ok("a := 1 [N/m^2]", "b := -5 [N/m]", "c := 6 [N]", "raizes(a * x^2 + b * x + c; x) =")
    assert (r.valor, r.unidade) == ("[2 | 3]", "m")


def test_raizes_com_unidade_escrita_no_polinomio():
    r = _ok("raizes(x^2 - 4 [m^2]; x) =")
    assert (r.valor, r.unidade) == ("[-2 | 2]", "m")
    r = _ok("raizes(x^3 - 8 [s^3]; x) =")
    assert r.unidade == "s" and r.valor.startswith("[2 |")
    # e a raiz numa unidade pedida
    assert _ok("raizes(x^2 - 4 [m^2]; x) = [cm]").valor == "[-200 | 200]"


def test_raizes_com_x_definido_acima_com_unidade():
    r = _ok("x := 1 [V]", "k := 2 [V]", "raizes(x^2 - k^2; x) =")
    assert (r.valor, r.unidade) == ("[-2 | 2]", "V")


def test_raizes_sem_unidade_continua_igual():
    assert _ok("raizes(x^2 - 5 * x + 6; x) =").valor == "[2 | 3]"
    assert _ok("raizes(x^2 - 5 * x + 6; x) =").unidade is None


def test_raizes_com_termos_que_nao_combinam_explica():
    r = _ultimo("raizes(x^2 + 1 [m] * x + 1 [s]; x) =")
    assert r.aviso and "raizes" in r.aviso and "mesma unidade" in r.aviso


# ---------- autovalores com unidades diferentes por linha e coluna ----------

def test_autovalores_de_matriz_de_estado_com_unidades_por_linha_e_coluna():
    # x' = A·x com x = [posição em m | velocidade em m/s]: A = [0; 1 | −k/m; −c/m], elementos em 1/s, 1 e 1/s²;
    # os autovalores saem em 1/s (aqui −1 e −2: s² + 3s + 2)
    r = _ok("A := [0; 1 | -2 [1/s^2]; -3 [1/s]]", "autovalores(A) =")
    assert (r.valor, r.unidade) == ("[-2 | -1]", "1/s")


def test_autovalores_com_a_diagonal_dando_a_unidade():
    # o elemento ij em Ω·u_i/u_j, com u = [A | 1]: a diagonal em Ω, fora dela Ω·A e Ω/A
    r = _ok("Z := [2 [Ω]; 1 [Ω*A] | 1 [Ω/A]; 2 [Ω]]", "autovalores(Z) =")
    assert (r.valor, r.unidade) == ("[1 | 3]", "Ω")


def test_autovalores_com_a_mesma_unidade_continua_igual():
    assert _ok("A := [2 [V]; 1 [V] | 1 [V]; 2 [V]]", "autovalores(A) =").unidade == "V"
    assert _ok("A := [0; 1 [m] | 1 [m]; 0]", "autovalores(A) =").valor == "[-1 | 1]"


@pytest.mark.parametrize("matriz", [
    "[1 [V]; 0 | 0; 1 [A]]",            # diagonal com duas unidades
    "[1 [V]; 2 [V] | 3 [A]; 4 [V]]",    # o par fora da diagonal não soma 2 V
])
def test_autovalores_sem_unidade_definida_da_erro_claro(matriz):
    r = _ultimo(f"A := {matriz}", "autovalores(A) =")
    assert r.aviso and "unidade definida" in r.aviso


# ---------- faixa e ± no → ----------

def test_mais_menos_no_seta_da_as_duas_formas():
    r = _ok("x ± 2 ->")
    assert (r.valor, r.dimensao, r.tipo_valor) == ("[x + 2 | x - 2]", [2, 1], "simbolico")
    r = _ok("(-b ± sqrt(b^2 - 4 * a * c)) / (2 * a) ->")
    assert r.valor == "[(-b + sqrt(-4 * a * c + b^2)) / (2 * a) | (-b - sqrt(-4 * a * c + b^2)) / (2 * a)]"
    assert _ok("a := ±3", "a * y ->").valor == "[3 * y | -3 * y]"


def test_faixa_no_seta_da_uma_forma_por_valor():
    assert _ok("x := 0..3", "x^2 * y ->").valor == "[0 | y | 4 * y | 9 * y]"
    assert _ok("(1..3) * y ->").valor == "[y | 2 * y | 3 * y]"
    assert _ok("x := 1..3", "sin(x * y) ->").valor == "[sin(y) | sin(2 * y) | sin(3 * y)]"
    assert _ok("f(t) := t^2 * a", "x := 1..3", "f(x) ->").valor == "[a | 4 * a | 9 * a]"
    # duas faixas do mesmo tamanho andam juntas, como no =
    assert _ok("x := 1..3", "w := 4..6", "x * w * y ->").valor == "[4 * y | 10 * y | 18 * y]"
    # a definição com → guarda o vetor
    assert _ok("x := 1..2", "g := x * y ->", "g ->").valor == "[y | 2 * y]"


def test_faixa_como_argumento_inteiro_continua_igual():
    assert _ok("sum(i; 1..3; i) ->").valor == "6"
    assert _ok("x := 1..3", "sum(x) ->").valor == "6"
    assert _ok("(1..3) * sum(i; 1..2; i) * y ->").valor == "[3 * y | 6 * y | 9 * y]"


@pytest.mark.parametrize("formulas, trecho", [
    (("x := 1..3", "y := 1..2", "x * y ->"), "tamanhos diferentes"),
    (("x := 1..3", "x ± 1 ->"), "não junta faixa e ±"),
    (("x := 1..3", "x - media(x) ->"), "ao mesmo tempo"),
    (("x := 1..300", "x * y ->"), "faixa longa demais"),
])
def test_faixa_e_mais_menos_no_seta_explicam(formulas, trecho):
    r = _ultimo(*formulas)
    assert r.erro and trecho in r.erro, r.erro


# ---------- → ao atribuir um elemento ----------

def test_seta_ao_atribuir_um_elemento_que_da_numero():
    r = _ok("a := 2", "v := [1 | 2]", "v_[2] := a * 3 ->")
    assert (r.valor, r.tipo_valor, r.nome) == ("6", "simbolico", "v")
    assert _ok("a := 2", "v := [1 | 2]", "v_[2] := a * 3 ->", "v =").valor == "[1 | 6]"


def test_seta_ao_atribuir_um_elemento_simbolico_guarda_a_forma():
    r = _ok("v := [1 | 2]", "v_[3] := a * b ->")
    assert r.valor == "a * b"
    assert _ok("v := [1 | 2]", "v_[3] := a * b ->", "v ->").valor == "[1 | 2 | a * b]"
    # um elemento depois do outro, começando do nada
    assert _ok("v_[2] := y ->", "v_[1] := z ->", "v ->").valor == "[z | y]"
    # na matriz, com dois índices; e o = abaixo avisa que a forma tem nomes sem valor
    assert _ok("M := [1; 2 | 3; 4]", "M_[1; 2] := t ->", "M ->").valor == "[1; t | 3; 4]"
    assert _ultimo("v_[1] := y ->", "v =").aviso


def test_seta_ao_atribuir_elemento_explica_e_ida_e_volta():
    from mc_motor.escrita import latex, linear
    from mc_motor.linear import ler_formula
    assert "um número, não um vetor" in _ultimo("v := [1 | 2]", "v_[1] := [x | y] ->").erro
    assert "é um número" in _ultimo("v := 3", "v_[1] := x ->").erro
    no = ler_formula("v_[2] := a * b ->")
    assert no.simbolica and linear(no) == "v_[2] := a * b ->"
    assert latex(no).endswith("\\to ")
    assert not ler_formula("v_[2] := a * b").simbolica


# ---------- \div ----------

def test_div_do_latex_e_a_divisao():
    from mc_motor.escrita import linear
    from mc_motor.latex import ler_latex
    assert linear(ler_latex("6\\div 3=")) == "6 / 3 ="
    assert linear(ler_latex("a:=6\\div 3\\cdot 2")) == "a := 6 / 3 * 2"  # da esquerda para a direita, como a /
    assert linear(ler_latex("1+6\\div 2=")) == "1 + 6 / 2 ="
    assert _ok(linear(ler_latex("12\\div 4\\div 3="))).valor == "1"
