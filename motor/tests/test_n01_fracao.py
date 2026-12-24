# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""N01 (5ª auditoria, achado novo): resultado numérico perto de uma fração simples aparecia como a fração.
`_real_para_mostrar` e `formatar` passavam todo número de ponto flutuante pelo `nsimplify` sem tolerância, que trocava
0,3333333343 por 1/3. Regra: a forma simples só entra se for igual ao número em toda a precisão dele;
senão, fica o decimal.

Fonte dos valores: as contas exatas. ∫₀¹ (x² + 10⁻⁹) dx = 1/3 + 10⁻⁹ = 0,3333333343 (10 algarismos); a derivada de
x²/2 + 10⁻⁹·x em 1 é 1 + 10⁻⁹ = 1,000000001; ∫₀^∞ e^(−x)·(1 + 3·10⁻⁹) dx = 1 + 3·10⁻⁹ = 1,000000003."""
import pytest
import sympy as sp

from mc_motor.calculo import calcular_formulas, formatar, formatar_com_unidade


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


@pytest.mark.parametrize("formula, certo", [
    # integral
    ("integral(x^2 + 10^(-9); x; 0; 1) =", "0,3333333343"),
    ("integral(x^2 + 10^(-9); x; 0; 1) * 3 =", "1,000000003"),
    ("integral(se(x < 5; x^2 + 10^(-9); 0); x; 0; 1) =", "0,3333333343"),
    ("integral(floor(x) + x^2 + 10^(-9); x; 0; 1) =", "0,3333333343"),
    ("integral(exp(-x)*(1 + 3*10^(-9)); x; 0; ∞) =", "1,000000003"),
    # derivada
    ("derivada(x^2/2 + 10^(-9)*x; x; 1) =", "1,000000001"),
    ("derivada(sin(x) + 10^(-9)*x; x; 0) =", "1,000000001"),
    ("derivada(se(x < 5; x^2/2 + 10^(-9)*x; 0); x; 1) =", "1,000000001"),
    # resolver
    ("resolver(x = 1/3 + 10^(-9); x; 1) =", "0,3333333343"),
    ("resolver(3*x - 1 = 3*10^(-9); x; 0) =", "0,3333333343"),
    # somatório (já certo: guarda)
    ("sum(k; 1; ∞; 10^(-9)/2^k + 1/2^k) =", "1,000000001"),
    # a conta exata, para comparar
    ("1/3 + 10^(-9) =", "0,3333333343"),
    # número minúsculo de verdade: a tela trocava por 0 (o nsimplify zera o que está abaixo de 10^-30)
    ("integral(10^(-35); x; 0; 1) =", "1e-35"),
    ("derivada(10^(-35)*x; x; 1) =", "1e-35"),
    ("derivada(10^(-35)*x^2; x; 1) =", "2e-35"),
    ("resolver(10^35*x = 1; x; 1) =", "1e-35"),
    ("resolver(x = 10^(-35); x; 1) =", "1e-35"),
    ("10^(-35) =", "1e-35"),
])
def test_n01_numero_perto_de_fracao_nao_vira_fracao(formula, certo):
    r = _uma(formula)
    assert r.erro is None and r.valor == certo, (formula, r.valor, r.erro)


@pytest.mark.parametrize("formula, certo", [
    ("integral(x^2; x; 0; 1) =", "0,3333333333"),
    ("1/3 =", "0,3333333333"),
    ("integral(x; x; 0; 1) =", "0,5"),
    ("derivada(x^2; x; 3) =", "6"),
    ("resolver(x^2 = 4; x; 1) =", "2"),
    ("resolver(3*x = 1; x; 0) =", "0,3333333333"),
    ("integral(exp(-x); x; 0; ∞) =", "1"),
    ("0,1 + 0,2 =", "0,3"),
    # a derivada que é zero segue zero (a diferença central deixa um ruído de 10^-44, que não pode aparecer)
    ("derivada(x*abs(x); x; 0) =", "0"),
    ("derivada(se(x < 5; x^3; 0); x; 0) =", "0"),
    ("derivada(cos(x); x; 0) =", "0"),
])
def test_n01_fracao_exata_segue_como_antes(formula, certo):
    r = _uma(formula)
    assert r.erro is None and r.valor == certo, (formula, r.valor, r.erro)


QUASE_UM_TERCO = sp.Float("0.333333334333333333333333333333", 30)


@pytest.mark.parametrize("casas, notacao, certo", [
    (None, None, "0,3333333343"),
    (12, None, "0,333333334333"),
    (12, "fixa", "0,333333334333"),
    (None, "cientifica", "3,333333343e-1"),
])
def test_n01_formatar_nao_troca_o_numero_pela_fracao(casas, notacao, certo):
    assert formatar(QUASE_UM_TERCO, casas, notacao)[0] == certo


def test_n01_engenharia_nao_troca_o_numero_pela_fracao():
    assert formatar_com_unidade(QUASE_UM_TERCO, "m", None, "engenharia")[:3:2] == ("333,3333343", "mm")


@pytest.mark.parametrize("valor, casas, certo", [
    (sp.Float(2.675), 2, "2,68"),  # o float de 2,675 é 2,67499999...; a forma simples 107/40 é igual na precisão toda
    (sp.Float(0.1), None, "0,1"),
    (sp.Float("0.5", 30), None, "0,5"),
    (sp.Float(1 / 3), 16, "0,3333333333333333"),
    (sp.Float(0), None, "0"),
])
def test_n01_float_que_e_a_fracao_segue_como_antes(valor, casas, certo):
    assert formatar(valor, casas)[0] == certo
