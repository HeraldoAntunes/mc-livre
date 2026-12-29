# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A seta e o = na mesma conta: ou dão o mesmo valor, ou a seta recusa. O certo de cada linha foi feito à mão."""
import time

import pytest

from mc_motor import condicoes
from mc_motor.calculo import calcular_formulas

SOZINHO, VETOR, SOMA = "só pode aparecer sozinho", "o limite é um número, não um vetor", "o limite do somatório pede um número, não um vetor"


def _um(folha, sinal):
    linhas = folha.split(" // ")
    r = calcular_formulas([(str(k), l) for k, l in enumerate(linhas[:-1] + [linhas[-1] + sinal])])[-1]
    return r.valor, r.unidade or "", r.erro or r.aviso or ""


@pytest.mark.parametrize("folha, igual, seta", [
    ("max([3 | 7 | 5])", "7", "7"), ("v := [3 | 7 | 5] // max(v)*2", "14", "14"), ("v := [3 | 7 | 5] // max(v; 9)", "9", "9"),
    ("M := [2; -1 | 1; 3] // max(M) - min(M)", "4", "4"), ("hypot([3 | 4])", "5", "5"), ("max(1; [3 | 4])", "4", "4"), ("max(2; 5)", "5", "5"),
    ("(-8)^(1/3)", "1 + 1,732050808i", "2 * (-1)^(1 / 3)"), ("root(-8; 3)", "-2", "-2"), ("8^(1/3)", "2", "2"), ("(8 [m^3])^(1/3)", "2 m", "2 [m]"),
    ("20 [°C]", "20 °C", "20 [°C]"), ("-40 [°C]", "-40 °C", "-40 [°C]"), ("T := 20 [°C] // 2*T", "586,3 K", "(5863 / 10) [K]"), ("5 [Δ°C]*2", "10 K", "10 [Δ°C]"),
    ("2 [W/(m*°C)]*3 [m]", "6 W/K", "6 [W/K]"), ("5 [m] + 3 [cm]", "5,03 m", "3 [cm] + 5 [m]"), ("sum(k; 1; 3; k^2)", "14", "14"), ("integral(x; x; 0; 2)", "2", "2"),
    ("integral(1/V; V; 1 [L]; 3 [L])", "1,098612289", "-ln(1 [L]) + ln(3 [L])"),
])
def test_dao_o_mesmo(folha, igual, seta):
    valor, unidade, _ = _um(folha, " =")
    assert f"{valor} {unidade}".strip() == igual
    valor, _, resto = _um(folha, " →")
    assert (valor, resto) == (seta, "")


@pytest.mark.parametrize("folha, motivo", [
    *((f, SOZINHO) for f in ("2*(20 [°C])", "20 [°C] - 10 [°C]", "T := 50 [°C] // T - 0 [°C]", "300 [K] - 0 [°C]", "(20 [°C])/(10 [°C])", "(20 [°C])^2", "sqrt(20 [°C])",
                             "abs(-20 [°C])", "f(x) := 2*x // f(20 [°C])", "[20 [°C] | 30 [°C]]*2", "integral(x; x; 0 [°C]; 10 [°C])", "212 [°F] - 32 [°F]",
                             "max(20 [°C]; 70 [°F])", "x*(20 [°C])", "derivada(x^2; x; 20 [°C])")),
    *((f, SOMA) for f in ("sum(k; 1; [3 | 4]; k)", "prod(k; 1; [3 | 4]; k)", "sum(k; [1 | 2]; 4; k)", "b := [3 | 4] // sum(k; 1; b; k)", "f(n) := sum(k; 1; n; k) // f([3 | 4])")),
    *((f, VETOR) for f in ("integral(k; k; 0; [1 | 2])", "integral(k; k; [0 | 1]; 2)", "lim(x; x; [1 | 2])")),
    ("2 [m] + 3 [s]", "unidades que não combinam"), ("4 [m] + 1 - 4 [m]", "unidades que não combinam"), ("0^0", "0^0 não tem valor definido"), ("x + 0^0", "0^0 não tem valor definido"),
    ("max(-7; 3 [m])", "unidades que não combinam"), ("min(3 [m]; 0)", "unidades que não combinam"), ("integral(x; x; 0 [m]; 3 [s])", "unidades que não combinam"),
    ("sum(k; 1,5; 4; k)", "são números inteiros"), ("1/∞", "∞ só vale como limite"), ("lim(ln(t); t; 2 [m])", "ln pede número sem unidade"),
    ("lim(1/(t - 1); t; 2 [m])", "unidades que não combinam"), ("20 [°C] > 10 [°C]", "o → não trabalha com comparações"),
])
def test_a_seta_recusa(folha, motivo):
    valor, _, resto = _um(folha, " →")
    assert valor is None and motivo in resto


@pytest.mark.parametrize("folha, seta", [("abs([3 | -4])", "[3 | 4]"), ("derivada(x^2; x; [1 | 2])", "[2 | 4]"), ("derivada([x | x^2]; x; 1)", "[1 | 2]"),
                                         ("integral([1 | 2]*x; x; 0; 1)", "[1 / 2 | 1]"), ("x := 1..3 // x!", "[1 | 2 | 6]"), ("lim([x | 1]; x; 0)", "[0 | 1]")])
def test_elemento_a_elemento_so_a_seta_faz_e_avisa(folha, seta):
    valor, _, resto = _um(folha, " →")
    assert (valor, resto) == (seta, condicoes.NAO_CONFERIDA) and _um(folha, " =")[0] is None


def test_o_limite_com_o_igual_leva_a_unidade_do_ponto():
    for folha, motivo in (("lim(ln(t); t; 2 [m])", "ln pede número sem unidade"), ("lim(1/(t - 1); t; 2 [m])", "unidades que não combinam"), ("lim(max(t; 1); t; 2 [m])", "unidades que não combinam"),
                          ("lim(1 + t; t; 0 [s])", "unidades que não combinam")):
        assert _um(folha, " =")[0] is None and motivo in _um(folha, " =")[2]
    for folha, certo in (("lim(t^2; t; 2 [m])", "4 m^2"), ("lim(ln(t/(1 [m])); t; 2 [m])", "0,6931471806"), ("lim((t^2 - 4 [m^2])/(t - 2 [m]); t; 2 [m])", "4 m"), ("lim(sin(x)/x; x; 0)", "1"),
                         ("lim((1 - exp(-t/(2 [s])))/t; t; 0 [s])", "0,5 1/s"), ("lim(3 [V]*(1 - exp(-t)); t; ∞)", "3 V")):
        valor, unidade, _ = _um(folha, " =")
        assert f"{valor} {unidade}".strip() == certo


def test_na_definicao_e_no_elemento_tambem():
    r = calcular_formulas([("1", "a := 2*(20 [°C]) →"), ("2", "v_[1] := max([3 | 7]) →"), ("3", "v ="), ("4", "D := 20 [°C] →"), ("5", "D =")])
    assert SOZINHO in (r[0].erro or r[0].aviso) and r[1].valor == "7" and r[2].valor == "[7;]" and r[3].valor == "20 [°C]" and r[4].valor == "20"


def test_o_que_o_igual_nao_alcanca_sai_com_aviso_e_no_tempo():
    antes = time.monotonic()
    valor, _, resto = _um("integral(integral(integral(x*y*z; x; 0; 1); y; 0; 1); z; 0; 1)", " →")
    assert valor == "1 / 8" and resto == condicoes.NAO_CONFERIDA
    assert time.monotonic() - antes < 12 + condicoes.TETO
    assert _um("integral(1/x; x; 1; ∞)", " →")[0] == "∞"


def test_a_resposta_diferente_nao_aparece(monkeypatch):
    from mc_motor import simbolico
    monkeypatch.setattr(simbolico._Conversor, "so_numero", lambda self, no, amb, livres: simbolico.sp.Integer(41))
    assert _um("media([1 | 3])", " =")[0] == "2"
    valor, _, resto = _um("media([1 | 3])", " →")
    assert valor is None and "deram valores diferentes" in resto


@pytest.mark.parametrize("folha, seta", [
    ("a := sin(1) // a - a/2*2", "0"), ("a := sin(1) // sin(1) - a", "0"), ("a := sinh(1) // a^2 - a", "0,2058966519"), ("a := sin(1) // (a - sin(1))*x", "0"),
    ("a := sin(1) // a*x^2 - sin(1)*x^2 + x", "x"), ("a := sin(1)*2 [m] // a - 2*sin(1) [m]", "0"), ("a := sin(1) // [a - sin(1); 2]", "[0; 2]"), ("a := sin(1) // a*x", "0,8414709848 * x"),
    ("sum(k; 3; 1; k)", "0"), ("prod(k; 3; 1; k)", "1"), ("-10 [°C]", "-10 [°C]"),
])
def test_o_decimal_guardado_e_a_soma_vazia(folha, seta):
    """sin(1) guardado num nome é um decimal: a diferença se faz com todos os algarismos dele. De 3 até 1 não há termo nenhum."""
    valor, _, resto = _um(folha, " →")
    assert (valor, resto) == (seta, "")


def test_o_que_so_se_parece_com_zero_e_recusado():
    assert _um("a := sin(1) // a - sin(1) + 10^(-35)", " =")[0] == "1e-35"
    valor, _, resto = _um("a := sin(1) // a - sin(1) + 10^(-35)", " →")
    assert valor is None and resto
    assert SOZINHO in _um("-(10 [°C])", " →")[2] and "divisão por zero" in _um("a := sin(1) // 1/(a - sin(1))", " →")[2]


def test_a_folga_e_so_relativa_e_o_tamanho_conta():
    from mc_motor import linear as L
    from mc_motor import calculo as C
    q = lambda x: C.avaliar_grandeza(L.ler_expressao(x), C.Ambiente())
    assert not condicoes._perto(q("10^(-30)"), q("2*10^(-30)"), conferido=True) and not condicoes._perto(q("0"), q("10^(-30)"), conferido=True)
    assert not condicoes._perto(q("[1 | 2]"), q("[1 | 2 | 3]")) and condicoes._perto(q("[1 | 2]"), q("[1 | 2]"), conferido=True)


def test_o_aviso_de_coincidencia_vale_para_a_seta():
    from mc_motor import confirmar
    s = "s := sum(k; -∞; ∞; exp(-k^2/18)/(3*sqrt(2*π)))"
    for sinal in (" =", " →"):
        valor, _, resto = _um(f"{s} // ceil(s)", sinal)
        assert valor == "1" and resto == confirmar.COINCIDEM


@pytest.mark.parametrize("conta, errada", [("(x + 1)^(1/3)", "root(x + 1; 3)"), ("(x + 40)^(1/3)", "root(x + 40; 3)"), ("abs(x + 20)", "x + 20")])
def test_o_sorteio_vai_longe_do_zero(conta, errada):
    from mc_motor import linear as L
    from mc_motor import calculo as C
    with pytest.raises(C.ErroDeCalculo):
        condicoes.conferir(L.ler_expressao(conta), L.ler_expressao(errada), [], C.Ambiente(), ("x",))
