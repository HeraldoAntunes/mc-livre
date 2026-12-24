# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Σ de um termo que oscila com o índice (24ª auditoria): a que cresce como o logaritmo recusa, e a que converge sai certa ou recusa. Antes, a extrapolação
dos primeiros termos dava um número qualquer, com o aviso de aproximação."""
import mpmath
import pytest

from mc_motor.calculo import calcular_formulas


def um(termo, de="1"):
    return calcular_formulas([("a", f"sum(k; {de}; ∞; {termo}) =")])[0]


@pytest.mark.parametrize("termo", ["(1+(-1)^k)/k", "(1-cos(k*π))/k", *(f"mod(k; {m})/k" for m in (2, 3, 4, 5, 6, 7, 8, 12)), "sin(k*π/2)^2/k", "abs(sin(k*π/2))/k", "(1+cos(k))/k",
                                   "se(mod(k;2)==0;1/k;0)", "1/k", "mod(k; 2)"])
def test_a_que_diverge_recusa(termo):
    r = um(termo)
    assert r.valor is None and "série não conver" in r.erro, (r.valor, r.erro)


PI = mpmath.pi
CERTAS = [("abs(sin(k*π/2))/k^2", lambda: PI ** 2 / 8), ("max(sin(k*π/2);0)/k^2", lambda: mpmath.zeta(2, "0.25") / 16), ("abs(cos(k*π/3))/k^2", lambda: PI ** 2 / 12 + PI ** 2 / 108),
          ("(1-(-1)^k)/k^2", lambda: PI ** 2 / 4), ("cos(k*π)/k", lambda: -mpmath.log(2)), ("sin(k)/k", lambda: (PI - 1) / 2), ("mod(k; 2)/k^2", lambda: PI ** 2 / 8),
          ("exp(-k/5)", lambda: 1 / (mpmath.exp("0.2") - 1)), ("se(k>3;1/k^2;0)", lambda: PI ** 2 / 6 - mpmath.mpf(49) / 36)]


@pytest.mark.parametrize("termo, valor", CERTAS, ids=[t for t, _v in CERTAS])
def test_a_que_converge_sai_certa(termo, valor):
    r = um(termo)
    assert r.valor is not None, r.erro
    assert abs(mpmath.mpf(r.preciso.replace(",", ".")) / valor() - 1) < mpmath.mpf("1e-10")


@pytest.mark.parametrize("termo", ["mod(k; 2)*sin(k*3.14)/k^2", "sin(k)/sqrt(k)", "abs(sin(k))/k^2", "sin(k/1000)/k^2"])
def test_o_termo_que_oscila_sem_prova_nao_ganha_numero(termo):
    r = um(termo)
    assert r.valor is None and "não convergiu" in r.erro


@pytest.mark.parametrize("termo", ["exp(-k/5)", "exp(-k)*sqrt(k)", "abs(sin(k*π/2))/k^2", "mod(k;3)/2^k", "sum(j;1;k;j)/2^k"])
def test_a_provada_sai_sem_aviso(termo):
    assert um(termo).aviso is None


GIGANTES = [("sum(k; 0; ∞; 1/2^(2^k))", lambda: mpmath.fsum(mpmath.mpf(2) ** -(2 ** k) for k in range(9))), ("sum(k; 0; ∞; 1/3^(2^k))", lambda: mpmath.fsum(mpmath.mpf(3) ** -(2 ** k) for k in range(9))),
            ("sum(k; 2; ∞; 1/k^(2^k))", lambda: mpmath.fsum(mpmath.mpf(k) ** -(2 ** k) for k in range(2, 9))), ("sum(k; 1; ∞; 1/fact(2^k))", lambda: mpmath.fsum(1 / mpmath.factorial(2 ** k) for k in range(1, 9))),
            ("prod(k; 0; ∞; 1+1/2^(2^k))", lambda: 2), ("sum(k; 1; ∞; 1/2^fact(k))", lambda: mpmath.fsum(mpmath.mpf(2) ** -mpmath.factorial(k) for k in range(1, 7))),
            ("sum(k; 0; ∞; mod(k;2)/2^(2^k))", lambda: mpmath.fsum(mpmath.mpf(2) ** -(2 ** k) for k in range(1, 10, 2))),
            ("sum(k; -∞; ∞; 1/2^(2^abs(k)))", lambda: 2 * mpmath.fsum(mpmath.mpf(2) ** -(2 ** k) for k in range(9)) - 0.5)]


@pytest.mark.parametrize("conta, valor", GIGANTES, ids=[c for c, _v in GIGANTES])
def test_termo_gigante_nao_toma_a_memoria(monkeypatch, conta, valor):
    """1/2^(2^200) não cabe em memória nenhuma: a conta tomava dezenas de GB. Nenhum expoente maior que 2^31 pode ser pedido."""
    from mc_motor import calculo as C
    de_verdade = C._aplicar

    def aplicar(op, a, b):
        if op == "^" and b.valor.is_number and abs(b.valor) > 2 ** 31:
            pytest.fail("pediu um expoente gigante")  # passa por cima de um "except Exception" do motor
        return de_verdade(op, a, b)
    monkeypatch.setattr(C, "_aplicar", aplicar)
    r = calcular_formulas([("a", f"{conta} =")])[0]
    assert r.valor is not None, r.erro
    assert abs(mpmath.mpf(r.preciso.replace(",", ".")) / valor() - 1) < mpmath.mpf("1e-10")


@pytest.mark.parametrize("termo", ["2^(2^k)", "2^fact(k)", "k^(2^k)"])
def test_a_que_explode_recusa(termo):
    assert "não converge" in um(termo).erro
