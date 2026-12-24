# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A derivada de uma integral por partes: a velocidade a partir da posição, a carga a partir do cortante. Saía 0, porque os limites 3 − h e 3 + h eram arredondados para o mesmo 3.
Agora é o próprio integrando no limite, onde ele é contínuo. E o determinante que usa os algarismos que o dado traz."""
import math

import pytest

from mc_motor.calculo import calcular_formulas

F = "F(x) := integral(abs(t - 1); t; 0; x)"
V = ("v(t) := se(t < 2 [s]; 3 [m/s^2]*t; 6 [m/s])", "s(t) := integral(v(u); u; 0 [s]; t)")
W = ("w(x) := se(x < 2 [m]; 10 [kN/m]; 0 [kN/m])", "V(x) := 13 [kN] - integral(w(u); u; 0 [m]; x)")
G = "G(x) := integral(se(t < 1; 1; 5); t; 0; x)"


def ultima(*linhas):
    return calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


@pytest.mark.parametrize("linhas, certo", [
    ((F, "derivada(F(x); x; 3) ="), 2), ((F, "derivada(F(x); x; 0,5) ="), 0.5), ((F, "derivada(F(x); x; 1/3) ="), 2 / 3), ((F, "derivada(F(x); x; 1) ="), 0), ((F, "derivada(F(x); x; 1,23456789) ="), 0.23456789),
    ((F, "derivada(F(x); x; sqrt(2)) ="), math.sqrt(2) - 1), ((*V, "derivada(s(t); t; 1 [s]) ="), 3), ((*V, "derivada(s(t); t; 2 [s]) ="), 6), ((*V, "derivada(s(t); t; 4 [s]) ="), 6), ((*W, "derivada(V(x); x; 1 [m]) = [kN/m]"), -10),
    ((*W, "derivada(V(x); x; 3 [m]) = [kN/m]"), 0), ((F, "derivada(x*F(x); x; 3) ="), 8.5), ((F, "derivada(x + F(x); x; 3) ="), 3), ((F, "se(derivada(F(x); x; 3) > 1; 10; 20) ="), 10), ((F, "derivada(F(x^2); x; 2) ="), 12),
    ((F, "resolver(derivada(x^2 - 6*x + F(x); x; x) = 0; x; 3,1) ="), 7 / 3), ((G, "derivada(G(x); x; 3) ="), 5), (("H(x) := integral(max(sin(t); 0); t; 0; x)", "derivada(H(x); x; 1) ="), math.sin(1)),
    (("derivada(integral(1/sqrt(t); t; 0; x); x; 4) =",), 0.5), (("a := 1 + 10^(-13)*sin(0,3)", "integral(se(x > 1; 1; 5)*10^13; x; 1 - 10^(-13); a) ="), 5 + math.sin(0.3))])
def test_a_derivada_e_o_integrando(linhas, certo):
    r = ultima(*linhas)
    assert r.valor is not None and abs(r.numero - certo) <= 1e-9 * max(1, abs(certo)), (r.valor, r.erro)


@pytest.mark.parametrize("linhas", [(G, "derivada(G(x); x; 1) ="), (*W, "derivada(V(x); x; 2 [m]) =")])
def test_no_salto_do_integrando_nao_ha_derivada(linhas):
    assert ultima(*linhas).valor is None


@pytest.mark.parametrize("funcao, curva, ate, certo", [((F,), "derivada(F(x); x; x)", "3", lambda x: abs(x - 1)), (W, "derivada(V(x); x; x)", "4 [m]", lambda x: -10000 if x < 2 else None if x == 2 else 0)])
def test_o_grafico_acompanha(funcao, curva, ate, certo):
    zero = "0 [m]" if "[m]" in ate else "0"
    s = calcular_formulas([*((str(i), x) for i, x in enumerate(funcao)), ("g", f"variavel: x\nde: {zero}\nate: {ate}\npontos: 13\ncurva: {curva}", "grafico")])[-1].grafico["series"][0]
    assert len(s["x"]) == 13
    for x, y in zip(s["x"], s["y"]):
        assert (y is None) == (certo(x) is None) and (y is None or abs(y - certo(x)) < 1e-9), (x, y)


S = "s := integral(1 + 10^(-90)*e^(-x^2); x; 0; 1)"


@pytest.mark.parametrize("conta, certo", [("det([s; 1 | 1; 1])", 7.468241328e-91), ("det([s; 2 | 2; 4])", 4 * 7.468241328e-91), ("det([s; 1 | 1; 1]) == 0", 0), ("traço([s; 1 | 1; -1])", 7.468241328e-91), ("autovalores([s; 1 | 1; 1])*[1 | 0]", None)])
def test_o_determinante_usa_os_algarismos_do_dado(conta, certo):
    if certo is None:
        r = ultima(S, "autovalores([s; 1 | 1; 1]) =")
        assert r.valor.startswith("[3,734120664e-91 | 2")
    else:
        assert abs(ultima(S, f"{conta} =").numero - certo) <= 1e-9 * abs(certo)


@pytest.mark.parametrize("linhas", [("derivada(integral(floor(t); t; 0; x); x; 2) =",), ("derivada(integral(mod(t; 1); t; 0; x); x; 2) =",), ("derivada(integral(floor(2*t)*t; t; 0; x); x; 1,5) =",), ("derivada(integral(round(t); t; 0; x); x; 2,5) =",),
                                    ("derivada(integral(ceil(t); t; 0; x); x; 2) =",), ("derivada(integral(trunc(t); t; 0; x); x; 2) =",), ("derivada(integral(atan2(t; -1); t; -1; x); x; 0) =",), ("derivada(integral(floor(t); t; 0; x^2); x; 2) =",),
                                    ("derivada(integral(se(t < 5; floor(t); 9); t; 0; x); x; 3) =",), ("f(t) := floor(t/(1 [s]))*2 [m/s]", "s(t) := integral(f(u); u; 0 [s]; t)", "derivada(s(t); t; 3 [s]) =")])
def test_no_salto_de_funcao_em_degraus_nao_ha_derivada(linhas):
    assert ultima(*linhas).valor is None


def test_so_funcao_continua_entra_pela_regra_do_integrando():
    """Função nova do programa fica de fora até alguém provar que é contínua: as que saltam não podem estar na lista."""
    from mc_motor import calculo as C
    from mc_motor import pedacos
    assert pedacos._CONTINUAS <= set(C.FUNCOES_PRONTAS)
    assert not pedacos._CONTINUAS & {"floor", "ceil", "trunc", "round", "mod", "sign", "atan2", "div", "mround", "fact", "gcd", "lcm", "cot", "sec", "csc", "gamma", "root"}


@pytest.mark.parametrize("conta", ["autovalores([s; 0 | 0; 1]) - [1 | 1]", "autovalores([1; 0 | 0; s]) - [1 | 1]"])
def test_o_autovalor_guarda_os_algarismos_do_dado(conta):
    assert sorted(ultima(S, f"{conta} =").valor.strip("[]").split(" | ")) == ["0", "7,468241328e-91"]


def test_o_determinante_perto_de_um_tambem():
    assert abs(ultima(S, "det([s; 0 | 0; 1]) - 1 =").numero - 7.468241328e-91) < 1e-99


@pytest.mark.parametrize("conta", ["max(x; 1); x; 1", "min(x; 1); x; 1", "max(x; 1)^2; x; 1", "max(2*x; 4) + x; x; 2", "max(x; 1 - x); x; 1/2"])
def test_a_seta_nao_da_meia_derivada_no_bico(conta):
    r = ultima(f"derivada({conta}) →")
    assert r.valor is None and "use =" in r.erro and ultima(f"derivada({conta}) =").valor is None


@pytest.mark.parametrize("conta, certo", [("max(x; 1); x; 3", "1"), ("max(x; 1); x; 0", "0"), ("min(x; 1)^2; x; 1/2", "1"), ("abs(x); x; -3", "-1"), ("max(x; 0)^2; x; 0", "0"), ("min(x; 1) + max(x; 1); x; 1", "1")])
def test_a_seta_fora_do_bico_continua(conta, certo):
    assert ultima(f"derivada({conta}) →").valor == certo


@pytest.mark.parametrize("integral, ponto", [("sqrt(4 - t^2); t; 0; x", "2"), ("asin(t); t; 0; x", "1"), ("se(t < 1; t; sqrt(2 - t)); t; 0; x", "2"), ("sqrt(x^2 - t^2); t; 0; 2", "2")])
def test_na_borda_do_dominio_nao_ha_derivada(integral, ponto):
    assert ultima(f"derivada(integral({integral}); x; {ponto}) =").valor is None


@pytest.mark.parametrize("integral, ponto, certo", [("sqrt(4 - t^2); t; 0; x", "1", math.sqrt(3)), ("root(t; 3); t; 0; x", "8", 2), ("root(t; 3); t; -8; x", "0", 0), ("se(t < 1; t; sqrt(2 - t)); t; 0; x", "1,5", math.sqrt(0.5)),
                                                     ("sqrt(x^2 - t^2); t; 0; x", "2", math.pi), ("sqrt(x - t); t; 0; x", "2", math.sqrt(2)), ("x/sqrt(t); t; 0; 4", "1", 4)])
def test_dentro_do_dominio_ha(integral, ponto, certo):
    assert abs(ultima(f"derivada(integral({integral}); x; {ponto}) =").numero - certo) < 1e-9


def test_o_integrando_infinito_no_limite_nao_ganha_frase_falsa():
    """d/dx de ∫ 1/sqrt(x − t) de 0 a x é 1/sqrt(x): existe, e a conta só não a confirma."""
    r = ultima("derivada(integral(1/sqrt(x - t); t; 0; x); x; 2) =")
    assert r.valor is None and "não se confirmou" in r.erro and "não existe" not in r.erro
