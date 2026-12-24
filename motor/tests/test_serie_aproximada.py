# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A soma infinita leva o próprio erro até o fim da folha (24ª auditoria). Σ k²/3^|k| de −∞ a ∞ é 3, e guardava 2,9999999999999999044: a comparação
com 3 respondia "menor", sem aviso."""
import mpmath
import pytest

from mc_motor.calculo import calcular_formulas

OPS = ("<", ">", "<=", ">=", "==")
PERTO = [("", "00111"), (" + 10^-40", "10100"), (" - 10^-40", "01010"), (" + 10^-16", "10100"), (" - 10^-16", "01010")]


def linhas(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])


EXATAS = [("sum(k; -∞; ∞; k^2/3^abs(k))", "3"), ("sum(k; -∞; ∞; 1/2^abs(k))", "3"), ("sum(k; 0; ∞; 2^k/fact(k))", "exp(2)"), ("sum(k; -2; ∞; abs(k)/2^k)", "12")]


@pytest.mark.parametrize("serie, exato", EXATAS)
def test_a_forma_fechada_decide(serie, exato):
    _s, dif, igual, menor, divide, raiz, se = linhas(
        f"s := {serie}", f"s - {exato} =", f"s == {exato} =", f"s < {exato} =", f"1/(s - {exato}) =", f"sqrt({exato} - s) =", f"se(s < {exato}; 1; 2) =")
    assert (dif.valor, igual.valor, menor.valor, raiz.valor, se.valor) == ("0", "1", "0", "0", "2")
    assert divide.valor is None and "divisão por zero" in divide.erro


APROXIMADAS = [("sum(k; 1; ∞; sin(k*π/2)/k)", "π/4"), ("sum(k; 1; ∞; (-1)^(k+1)/k)", "ln(2)")]


@pytest.mark.parametrize("conta, exato", APROXIMADAS)
@pytest.mark.parametrize("perto, certo", PERTO)
def test_no_empate_a_resposta_e_a_certa_ou_nenhuma(conta, exato, perto, certo):
    _s, *respostas = linhas(f"s := {conta}", *(f"s {op} {exato}{perto} =" for op in OPS))
    for op, r, c in zip(OPS, respostas, certo):
        assert r.valor in (None, c), (op, r.valor, r.aviso)
        if "16" in perto:  # aqui a conta alcança, e tem de responder
            assert r.valor == c, (op, r.erro)


@pytest.mark.parametrize("conta, exato", APROXIMADAS)
def test_o_que_falta_nao_vira_numero(conta, exato):
    _s, dif, divide, raiz = linhas(f"s := {conta}", f"s - {exato} =", f"1/(s - {exato}) =", f"sqrt({exato} - s) =")
    assert dif.valor in (None, "0") and divide.valor is None and raiz.valor in (None, "0")


@pytest.mark.parametrize("conta", ["sum(k; 1; ∞; 1/(k^3+2^k))"])
def test_a_mesma_conta_e_igual_a_ela_e_diferente_do_vizinho(conta):
    r = linhas(f"s := {conta}", f"t := {conta}", "s == s =", "s == t =", "s < t =", "s <= t =", "s == t + 10^-40 =", "s < t + 10^-40 =")
    assert [q.valor for q in r[2:6]] == ["1", "1", "0", "1"]
    assert r[6].valor in (None, "0") and r[7].valor in (None, "1")


def test_os_algarismos_que_a_diferenca_mostra_sao_os_certos():
    # Σ 1/(k³ + 2^k) contra os quinze primeiros algarismos dela: sobra o resto da soma, e não o que faltava somar
    with mpmath.workdps(50):
        certo = mpmath.fsum(1 / (mpmath.mpf(k) ** 3 + mpmath.mpf(2) ** k) for k in range(1, 400))
        perto = mpmath.nstr(certo, 15)
        falta = certo - mpmath.mpf(perto)
        r = linhas("s := sum(k; 1; ∞; 1/(k^3+2^k))", f"s - {perto.replace('.', ',')} =")[1]
        assert abs(mpmath.mpf(r.numero) / falta - 1) < mpmath.mpf("1e-9")
