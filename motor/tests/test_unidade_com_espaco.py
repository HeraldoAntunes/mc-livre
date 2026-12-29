# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O espaço entre duas unidades é produto, como no SI (Brochura do SI, 5.4.5: N m ou N·m). `W/(m K)` era lido como W por milikelvin, mil vezes maior, sem aviso."""
import itertools

import pytest

from mc_motor import unidades as U
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_regioes_latex
from mc_motor.linear import ErroDeLeitura, ler_unidade


def _vale(texto):
    try:
        return U.avaliar_unidade(ler_unidade(texto))
    except U.ErroDeUnidade:
        return None


def test_nenhum_par_de_unidades_se_junta_por_cima_do_espaco():
    nomes = [n for n in U.UNIDADES if n.isalpha() and not n.startswith("Δ")]
    assert len(nomes) > 40
    assert not [(a, b) for a, b in itertools.product(nomes, nomes) if _vale(f"{a} {b}") != _vale(f"{a}*{b}")]


@pytest.mark.parametrize("escrita, igual_a", [("W/(m K)", "W/(m*K)"), ("m s", "m*s"), ("W m^-2 K^-1", "W/(m^2*K)"), ("kg m/s^2", "N"), ("J/(kg K)", "J/(kg*K)"), ("m / s", "m/s"),
                                             ("mm Hg", "mmHg"), ("A h", "A*h"), ("Ω mm^2/m", "Ω*mm^2/m"), ("m K/W", "m*K/W")])
def test_a_unidade_do_livro(escrita, igual_a):
    assert _vale(escrita) == _vale(igual_a) is not None


@pytest.mark.parametrize("escrita", ["W/m K", "J/kg K", "W / m K"])
def test_barra_e_espaco_tem_duas_leituras(escrita):
    with pytest.raises(ErroDeLeitura, match="tem duas leituras"):
        ler_unidade(escrita)


def test_a_conta_da_conducao():  # 0,8 × 2 × 20 / 0,1 = 320 W, à mão
    r = calcular_formulas([("a", "k := 0,8 [W/(m K)]"), ("b", "k*2 [m^2]*20 [K]/(0,1 [m]) = [W]")])
    assert r[-1].valor == "320" and not r[-1].aviso


@pytest.mark.parametrize("latex, valor, unidade", [
    (r"0{,}8\left\lbrack\frac{W}{\left(m\:K\right)}\right\rbrack\cdot1\left\lbrack m\right\rbrack\cdot1\left\lbrack K\right\rbrack=", "0,8", "W"),
    (r"5\left\lbrack m\:s\right\rbrack=", "5", "m*s"), (r"5\left\lbrack\mathrm{m s}\right\rbrack=", "5", "m*s"),
    (r"5\left\lbrack\mu F\right\rbrack=\left\lbrack\mu F\right\rbrack", "5", "μF"), (r"5\left\lbrack\mathrm{k} \Omega\right\rbrack=\left\lbrack k\Omega\right\rbrack", "5", "kΩ"),
    (r"1\left\lbrack\frac{W}{m}\:m\right\rbrack=", "1", "W")])
def test_como_a_tela_escreve(latex, valor, unidade):
    b, = calcular_regioes_latex([{"id": "r", "x": 20, "y": 20, "latex": latex}], None)["blocos"]
    assert (b["valor"], b["unidade"], b["aviso"], b["erro"]) == (valor, unidade, None, None)


def test_prefixo_solto_e_recusado():
    r, = calcular_formulas([("a", "4 [k Ω] =")])
    assert r.valor is None and "unidade desconhecida: k" in r.aviso
