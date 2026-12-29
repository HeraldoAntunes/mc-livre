# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""`1 1/2 [in]`, com a fração montada, chega da tela como `1\\:\\frac12` e dava 0,5 polegada, sem aviso. São duas leituras, 1 + 1/2 e 1 vezes 1/2: a linha recusa e mostra as duas."""
import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.escrita import latex as escrever_latex
from mc_motor.latex import ler_latex
from mc_motor.linear import ErroDeLeitura, ler_formula


def _conta(texto):
    return calcular_regioes_latex([{"id": "x", "x": 20, "y": 10, "latex": "x:=2"}, {"id": "r", "x": 20, "y": 20, "latex": texto}], None)["blocos"][-1]


@pytest.mark.parametrize("texto", [r"1\:\frac12\left\lbrack in\right\rbrack=\left\lbrack mm\right\rbrack", r"2\frac{3}{4}=", r"-1\frac12=", r"3+1\frac12=", r"2^{1\frac12}=", r"\sqrt{2\frac14}=",
                                   r"\frac{1\frac12}{2}=", r"2\cdot3\frac12=", r"1\frac12x=", r"\sin\left(1\frac12\right)=", r"a:=1\dfrac{1}{2}"])
def test_inteiro_colado_na_fracao_tem_duas_leituras(texto):
    b = _conta(texto)
    assert b["valor"] is None and " pode ser " in b["erro"] and "+" in b["erro"] and "vezes" in b["erro"]


@pytest.mark.parametrize("texto, valor", [(r"2\cdot\frac34=", "1,5"), (r"\left(1+\frac12\right)\left\lbrack in\right\rbrack=\left\lbrack mm\right\rbrack", "38,1"), (r"2\frac{x}{4}=", "1"), (r"x\frac12=", "1"),
    (r"2\frac{\pi}{4}=", "1,570796327"), (r"10^3\frac12=", "500"), (r"\frac12\frac34=", "0,375"), (r"1\left(\frac12\right)=", "0,5"), (r"3\left\lbrack m\right\rbrack\frac12=", "1,5"), (r"\frac{11}{2}=", "5,5"), (r"6\frac{3}{2}=", "9"), (r"2\frac{4}{4}=", "2")])
def test_o_que_nao_tem_duvida_continua(texto, valor):
    b = _conta(texto)
    assert (b["valor"], b["erro"]) == (valor, None)


@pytest.mark.parametrize("gravada", ["1 * 1 / 2 =", "2 * 3 / 4 [in] =", "1 * (1 / 2) [in] = [mm]", "-2 * 1 / 2 ="])
def test_a_folha_ja_gravada_abre_com_o_sinal_e_a_mesma_conta(gravada):
    try:
        ler_latex(escrever_latex(ler_formula(gravada)))
    except ErroDeLeitura as e:  # pragma: no cover
        pytest.fail(str(e))
