# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Cadeias que gastam os algarismos aos poucos. Cada nome passa por uma volta que devolve o mesmo número e perde os algarismos do começo; no fim, o que resta vale
10⁻⁵⁰ ou menos. O valor certo sai do mpmath com 260 algarismos. Uma conferência que repete o motor, ou que entrega o número dela no lugar do provado, erra aqui."""
import mpmath
import pytest

from mc_motor import calculo as C

VOLTAS = {"direto": "{v}", "raiz": "sqrt({v}^2)", "potência": "({v}^3)^(1/3)", "raiz quinta": "root({v}^5;5)", "abs": "abs({v})", "exp(ln)": "exp(ln({v}))", "função": "f({v})", "inverso": "1/(1/{v})",
          "produto": "{v}*7/7", "se": "se({v}>0;{v};0)", "max": "max({v};0)", "média": "media([{v};{v}])", "mediana": "mediana([{v};{v};{v}])", "det": "det([{v};0|0;1])",
          "traço": "traço([{v};0|0;0])", "norma": "norma([{v};0])", "Σ": "sum(i;1;1;{v})", "Π": "prod(i;1;1;{v})", "complexo": "Re({v}+2i)", "módulo complexo": "abs({v}*i)",
          "unidade": "({v}*1 [m])/(100 [cm])", "tan(atan)": "tan(atan({v}))", "integral": "integral({v};t;0;1)", "derivada": "derivada({v}*t;t;0)", "índice": "[{v}|1]_[1]"}


def cadeia(volta, texto, valor, passo, tamanho):
    m = mpmath.mp.clone()
    m.dps = 260
    x, linhas = valor(m), ["f(t) := t", f"v_0 := {texto}"]
    certos = [x]
    for k in range(1, tamanho + 1):
        d = int(m.floor(x * m.mpf(10) ** (passo * k)))
        linhas.append(f"v_{k} := {volta.format(v=f'v_{k - 1}')} - {d}*10^(-{passo * k})")
        x -= m.mpf(d) / m.mpf(10) ** (passo * k)
        certos.append(x)
    errados = []
    for r, certo in zip(C.calcular_formulas([(str(i), t) for i, t in enumerate(linhas)])[1:], certos):
        if r.preciso is None or abs(m.mpf(r.preciso) - certo) > abs(certo) * m.mpf(10) ** -9:
            errados.append((r.formula, r.preciso, m.nstr(certo, 15), r.erro or r.aviso))
    return errados


@pytest.mark.parametrize("volta", VOLTAS)
@pytest.mark.parametrize("texto, valor, passo, tamanho", [("π", lambda m: +m.pi, 5, 11), ("sqrt(11)", lambda m: m.sqrt(11), 4, 14), ("exp(1/3)", lambda m: m.exp(m.mpf(1) / 3), 9, 7),
                                                          ("ln(3)", lambda m: m.log(3), 12, 5), ("sinh(1)", lambda m: m.sinh(1), 7, 3)])
def test_todo_valor_da_cadeia_sai_certo(volta, texto, valor, passo, tamanho):
    assert cadeia(VOLTAS[volta], texto, valor, passo, tamanho) == []
