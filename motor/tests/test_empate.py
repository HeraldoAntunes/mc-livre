# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Perto do empate, a comparação dá a resposta certa ou recusa (24ª auditoria). O "não" de a < b não prova que a = b: pode ser só o sinal do que
falta a uma integral, a uma raiz ou a uma derivada."""
import pytest

from mc_motor.calculo import calcular_formulas

OPS = ("<", ">", "<=", ">=", "==")
PERTO = [("", "00111"), (" + 10^-40", "10100"), (" - 10^-40", "01010"), (" + 10^-16", "10100"), (" - 10^-16", "01010")]


def linhas(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])


APROXIMADAS = [("integral(1/x; x; 1; 2)", "ln(2)"), ("integral(exp(-x^2); x; 0; 1)", "sqrt(π)/2*erf(1)"), ("resolver(exp(x) = 5; x; 1)", "ln(5)"),
               ("resolver(cos(x) = 0; x; 1)", "π/2"), ("derivada(sin(x); x; 1)", "cos(1)"), ("derivada(x^x; x; 2)", "4*(1+ln(2))")]


@pytest.mark.parametrize("conta, exato", APROXIMADAS)
@pytest.mark.parametrize("perto, certo", PERTO)
def test_no_empate_a_resposta_e_a_certa_ou_nenhuma(conta, exato, perto, certo):
    _s, *respostas = linhas(f"s := {conta}", *(f"s {op} {exato}{perto} =" for op in OPS))
    for op, r, c in zip(OPS, respostas, certo):
        assert r.valor in (None, c), (op, r.valor, r.aviso)
        if "16" in perto:  # aqui a conta alcança, e tem de responder
            assert r.valor == c, (op, r.erro)


@pytest.mark.parametrize("conta", ["integral(1/x; x; 1; 2)", "resolver(exp(x) = 5; x; 1)"])
def test_a_mesma_conta_e_igual_a_ela_e_diferente_do_vizinho(conta):
    r = linhas(f"s := {conta}", f"t := {conta}", "s == s =", "s == t =", "s < t =", "s <= t =", "s == t + 10^-40 =", "s < t + 10^-40 =")
    assert [q.valor for q in r[2:6]] == ["1", "1", "0", "1"]
    assert r[6].valor in (None, "0") and r[7].valor in (None, "1")


@pytest.mark.parametrize("prazo", [0, 0.02])
def test_sem_tempo_de_conferir_o_empate_nao_responde(monkeypatch, prazo):
    monkeypatch.setattr("mc_motor.confirmar.PRAZO", prazo)
    r = linhas("s := integral(1/x; x; 1; 2)", "s == s + 10^-40 =", "s < ln(2) =", "s > ln(2) =", "s < 1 =")
    assert [q.valor for q in r[1:4]] == [None, None, None]
    assert r[4].valor == "1"  # longe do empate, o valor sai, com o aviso do tempo


@pytest.mark.parametrize("conta, exato", [APROXIMADAS[0], APROXIMADAS[3]])
def test_dividir_pelo_que_e_quase_zero_recusa(conta, exato):
    """d/d dava 1, e atan2(d; 0) dava π/2 ou −π/2, conforme o ruído de d."""
    r = linhas(f"s := {conta}", *(f.replace("d", f"(s - {exato})") for f in (
        "1/d =", "d/d =", "atan2(d; 0) =", "atan2(d; -1) =", "atan2(1; d) =", "1/(1 + d) =", "s*10^(-20)/(2*10^(-20)*s) =")))
    assert [q.valor for q in r[1:]] == [None] * 4 + ["1,570796327", "1", "0,5"]


def test_a_soma_de_poisson_e_um():
    r = linhas("λ := 6,2", "sum(k; 0; ∞; e^-λ*λ^k/fact(k)) == 1 =", "sum(k; 0; ∞; k*e^-λ*λ^k/fact(k)) == λ =")
    assert [(q.valor, q.aviso) for q in r[1:]] == [("1", None), ("1", None)]


def test_dentro_da_integral_o_empate_de_um_ponto_nao_vira_aviso():
    r = linhas("k := 10^12", "integral(se(x/k<1;1;0); x; 0; ∞)/k =")[1]
    assert (r.valor, r.aviso) == ("1", None)
