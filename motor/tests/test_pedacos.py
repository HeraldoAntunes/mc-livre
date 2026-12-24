# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral de função por partes sai exata, pedaço a pedaço (pedacos.py). Pela quadratura, com o se dentro de uma função da folha, cada uma levava de 6 a 8 s."""
import math
import random
import time

import pytest

from mc_motor import pedacos
from mc_motor.calculo import calcular_formulas

ONDAS = ["T := 20 [ms]", "D := 0,3", "V_p := 10 [V]", "q(t) := se(t<D*T; V_p; 0 [V])", "s(t) := se(t<T/2; V_p; -V_p)", "y(t) := se(t<T/2; V_p*(4*t/T-1); V_p*(3-4*t/T))", "v(t) := V_p*sin(2*π*t/T)", "R := 5 [Ω]"]
CARGA = ["P(t) := se(t < 6 [h]; 2 [kW]; se(t < 18 [h]; 5 [kW]; 2 [kW]))"]


def ultima(*formulas):
    return calcular_formulas([(str(i), f) for i, f in enumerate(formulas)])[-1]


@pytest.mark.parametrize("antes, conta, certo", [
    (ONDAS, "1/T*integral(q(t); t; 0; T) = [V]", 3), (ONDAS, "sqrt(1/T*integral(q(t)^2; t; 0; T)) = [V]", 10 * math.sqrt(0.3)), (ONDAS, "sqrt(1/T*integral(s(t)^2; t; 0; T)) = [V]", 10), (ONDAS, "sqrt(1/T*integral(y(t)^2; t; 0; T)) = [V]", 10 / math.sqrt(3)),
    (ONDAS, "1/T*integral(abs(y(t)); t; 0; T) = [V]", 5), (ONDAS, "1/T*integral(q(t)^2/R; t; 0; T) = [W]", 6), (ONDAS, "1/T*integral(se(t<T/2; v(t); 0 [V]); t; 0; T) = [V]", 10 / math.pi), (CARGA, "integral(P(t); t; 0; 24 [h]) = [kWh]", 84),
    (["v(t) := se(t < 3; 12; 0)"], "sqrt(integral(v(t)^2; t; 0; 10)/10) =", 6.57267069), ([], "integral(abs(x^2-2); x; -3; 3) =", 2 * (9 - 6) + 2 * (8 * math.sqrt(2) / 3)), ([], "integral(max(x; 1-x; 2*x-3); x; 0; 5) =", None), ([], "integral(se(x>1 e x<2; x; 0); x; 0; 3) =", 1.5),
    ([], "integral((x<1)*x+(x>=1); x; 0; 2) =", 1.5), ([], "integral(abs(x-1); x; 3; 0) =", -2.5), ([], "integral(sign(x-π)*x; x; 0; 5) =", 12.5 - math.pi**2)])
def test_conhecidas(antes, conta, certo):
    if certo is None:
        n = 100000
        certo = sum(max(x, 1 - x, 2 * x - 3) for x in ((k + 0.5) * 5 / n for k in range(n))) * 5 / n
    t = time.process_time()
    r = ultima(*antes, conta)
    assert r.valor is not None and abs(r.numero - certo) < 1e-6 * max(1, abs(certo)) and r.aviso is None, (r.valor, r.erro, certo)
    assert time.process_time() - t < 3


def test_a_unidade_errada_num_ramo_continua_recusada():
    assert "unidade da expressão muda" in ultima("integral(se(t<1; 2 [m]; 3 [s]); t; 0; 2) =").aviso
    assert ultima("f(x) := se(x<1; 1; 1/(x-2))", "integral(f(x); x; 0; 3) =").valor is None  # polo num dos pedaços


@pytest.mark.parametrize("semente", range(4))
def test_sorteadas_contra_a_soma_direta(semente):
    g = random.Random(semente)
    nomes = {"abs": abs, "max": max, "min": min, "se": lambda a, b, c: b if a else c}

    def lin():
        return f"({g.randint(-3, 3)}*x+{g.randint(-3, 3)}/{g.randint(1, 4)})"

    def ex(k):
        if k == 0:
            return g.choice([lin(), f"{lin()}*{lin()}"])
        return g.choice([f"se({lin()}<{lin()}; {ex(k - 1)}; {ex(k - 1)})", f"abs({ex(0)})", f"max({ex(0)}; {ex(k - 1)})", f"min({ex(k - 1)}; {lin()})+{ex(k - 1)}"])
    for _ in range(12):
        t, a, b = ex(2), g.randint(-3, 0), g.randint(1, 4)
        f = eval("lambda x:" + t.replace(";", ","), nomes)
        n = 40000
        certo = sum(f(a + (k + 0.5) * (b - a) / n) for k in range(n)) * (b - a) / n
        r = ultima(f"f(x) := {t}", f"integral(f(x); x; {a}; {b}) =")
        assert r.valor is None or abs(r.numero - certo) < 2e-3 * max(1, abs(certo)), (t, a, b, r.valor, certo)


def test_o_caminho_novo_e_mesmo_usado(monkeypatch):
    achou, original = [], pedacos.integral
    monkeypatch.setattr(pedacos, "integral", lambda *a: achou.append(q := original(*a)) or q)
    ultima(*ONDAS, "integral(y(t)^2; t; 0; T) =")
    assert achou[0] is not None


@pytest.mark.parametrize("linha, valor, unidade", [("integral(abs(x) [m]; x; -1 [s]; 2 [s]) =", "2,5", "m*s^2"), ("integral(abs(x) [kN]; x; -1; 2) = [kN]", "2,5", "kN"), ("integral((max(x; 1) + 2) [V]; x; 0; 2) =", "6,5", "V"),
                                                   ("integral(se(x < 1; x; 2) [N]; x; 0; 2 [m]) =", None, None)])
def test_a_unidade_depois_da_expressao(linha, valor, unidade):
    r = calcular_formulas([("a", linha)])[0]
    assert (r.valor, r.unidade) == (valor, unidade)
