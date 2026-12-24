# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A letra que a função usa por dentro não captura o argumento, com a seta: g(x) := integral(x·t; t; 0; 1), e derivada(g(t); t) → dava 0, sem aviso."""
import pytest

from mc_motor.calculo import calcular_formulas


@pytest.mark.parametrize("linhas, certo", [
    (["g(x) := integral(x*t; t; 0; 1)", "derivada(g(t); t) →"], "1 / 2"), (["M(x) := integral(6*(x-s); s; 0; x)", "V(s) := derivada(M(s); s) →", "V(2) ="], "12"), (["g(a) := derivada(a*x^2; x; 3)", "g(x) →"], "6 * x"),
    (["S(n) := sum(k; 1; 4; n*k)", "derivada(S(k); k) →"], "10"), (["y(t) := integral(e^(-(t-u)); u; 0; t)", "integral(y(u); u; 0; 1) →"], "e^(-1)"), (["g(x) := integral(x+t; t; 0; 1)", "integral(g(t); t; 0; 2) →"], "3"),
    (["s(t) := 5*t^3", "v(t) := derivada(s(t); t; t)", "v(2) →"], "60"), (["s(t) := 5*t^3", "v(t) := derivada(s(t); t; t)", "v(t) →"], "15 * t^2"), (["F(x) := integral(x*t; t)", "F(t) →"], "t^3 / 2"),
    (["h(x) := integral(integral(x*t*u; t; 0; 1); u; 0; 1)", "h(u) →"], "u / 4"), (["f(t) := integral(t*x; x; 0; t)", "g(x) := f(x)", "derivada(g(x); x) →"], "(3 * x^2) / 2")])
def test_a_letra_de_dentro(linhas, certo):
    assert calcular_formulas([(str(i), f) for i, f in enumerate(linhas)])[-1].valor == certo
