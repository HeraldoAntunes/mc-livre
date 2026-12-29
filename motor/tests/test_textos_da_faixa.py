# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A coluna da faixa sai na unidade em que foi escrita, e o conselho de cada recusa funciona ao ser seguido."""
import pytest

from mc_motor import calculo as C
from mc_motor.calculo import calcular_formulas

H = "h := 40 [h]; 44 [h]..56 [h]"


def _ultima(*linhas):
    return calcular_formulas([(str(k), l) for k, l in enumerate(linhas)])[-1]


@pytest.mark.parametrize("linhas, unidade, valores", [
    ((H, "20*min(h; 44 [h]) + 30*max(0 [h]; h - 44 [h]) =[h]"), "h", ["40", "44", "48", "52", "56"]), (("d := (1..3)*1 [km]", "d^2 ="), "km", ["1", "2", "3"]),
    (("x := 1 [m]; 150 [cm]..2 [m]", "2*x ="), "m", ["1", "1,5", "2"]), (("x := (1..3)*2 [m]/(1 [m])", "x^2 ="), None, ["2", "4", "6"]), (("x := 1..3", "x^2 ="), None, ["1", "2", "3"]),
])
def test_a_coluna_da_faixa_na_unidade_escrita(linhas, unidade, valores):
    primeira = _ultima(*linhas).tabela["colunas"][0]
    assert (primeira["unidade"] or None, primeira["valores"]) == (unidade, valores)


def test_a_resposta_continua_no_si_ou_na_pedida():
    r = _ultima(H, "20*min(h; 44 [h]) + 30*max(0 [h]; h - 44 [h]) =[h]").tabela["colunas"][1]
    assert (r["unidade"], r["valores"]) == ("h", ["800", "880", "1000", "1120", "1240"])
    assert _ultima(H, "2*h =").tabela["colunas"][1]["unidade"] == "s"


@pytest.mark.parametrize("nome, certo", [("sum", "[1 | 3 | 6]"), ("prod", "[1 | 2 | 6]")])
def test_soma_com_faixa_na_seta(nome, certo):
    erro = _ultima("x := 1..3", f"{nome}(k; 1; x; k) →").erro
    conselho = erro[erro.index("se(x"):]
    assert _ultima("x := 1..3", conselho).valor == certo


def test_isolar_com_uma_equacao_no_colchete():
    assert "isolar(equação; x)" in _ultima("isolar([2*x = 6]; x) →").erro and _ultima("isolar(2*x = 6; x) →").valor == "3"


def test_lim_com_varias_respostas_e_com_uma():
    duas = ("s(a) := isolar(a*t^2 = 6; t) →", "lim(s(a); a; 2)")
    assert "mais de uma: use →" in _ultima(duas[0], duas[1] + " =").erro and _ultima(duas[0], duas[1] + " →").valor
    assert _ultima("r(a) := isolar(a*t = 6; t) →", "lim(r(a); a; 2) =").valor == "3"


def test_a_seta_nao_conferida_diz_uma_vez_so():
    r = _ultima("x := 1..3", "integral(t; t; 0; x) →")
    assert (r.valor, r.aviso, r.selo) == ("[1 / 2 | 2 | 9 / 2]", "valor não conferido pela conta do =", None)


def test_o_tempo_da_integral_dupla_ensina_a_saida(monkeypatch):
    monkeypatch.setattr(C, "ORCAMENTO_NUMERICO", 0.3)
    monkeypatch.setattr(C, "NA_PAREDE", 0.3)
    r = _ultima("q(x; y) := 5 [kN/m^4]*x*y", "integral(integral(q(x; y); y; 0 [m]; 2 [m]); x; 0 [m]; 3 [m]) =")
    assert r.valor is None and "no lugar de q(x; y)" in r.erro
