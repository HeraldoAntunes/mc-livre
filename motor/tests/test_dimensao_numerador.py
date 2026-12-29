# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""D27. A tela identifica a digitação. O motor informa a dimensão que já encontrou na conta."""
import json
from pathlib import Path

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial, calcular_regioes_latex


def _folha(*textos):
    return [r.como_dict() for r in calcular_formulas([(str(i), t) for i, t in enumerate(textos)])]


def test_numerador_pelo_valor_da_regiao_inclusive_nomes_e_funcoes():
    dados = _folha("a := 10", "F := 10 [N]", "f(x) := x/2", "d := a/2 [m]", "F/2 [m^2] =",
                   "f(a)/2 [m] =", "f(F)/2 [m] =", "(F/F)/2 [m] =", "a := F", "d := a/2 [m]")
    assert not any(r["erro"] or r["aviso"] for r in dados)
    assert [(r["valor"], r["unidade"]) for r in dados[3:5]] == [("5", "1/m"), ("5", "Pa")]
    assert [r.get("unidades_sob_fracao") for r in dados] == [
        None, None, None, [0], None, [0], None, [0], None, None]


@pytest.mark.parametrize("texto, indices", [
    ("(6 [m/s]/2 [m/s])/(8 [m]/2) =", None),  # m/s não ocupa posição, (m/s)/(m/s) é adimensional
    ("8 [m]/(6/2) =", None),
    ("sin(π/2)/2 [m] =", [0]),
    ("v:=36/-3,6 [m/s]", [0]),
    ("v:=-36/3,6 [m/s]", [0]),
    ("[1/2; 3 [N]/4; 5/6] =", None),
    ("[1/2 [s]; 3 [N]/4 [s]; 5/6 [s]] =", [0, 3]),
    ("x_[2/2] := 5/2 [m]", [0]),
    ("se(0; 1/0; 4/2 [m]) =", [0]),  # o ramo inativo conta na posição, sem avaliação
    ("se(0; 4/2 [m]; 4/2 [m]) =", [1]),  # nós iguais em lugares diferentes
])
def test_ordem_de_leitura_das_medidas(texto, indices):
    r, = _folha(texto)
    assert not r["erro"] and not r["aviso"]
    assert r.get("unidades_sob_fracao") == indices


def test_nao_vaza_para_erros_escrita_livre_ou_fracoes_com_dimensao():
    inicial, *outras = _folha("1/2 [m] =", "1/2 =", "1/0 =", "3/4", "6 [m]/2 =", "100 [km]/2 [h] =", "1/2 + x =", "7 =")
    assert inicial.get("unidades_sob_fracao") == [0]
    assert all("unidades_sob_fracao" not in r for r in outras)


def test_incognita_simbolica_nao_prova_a_dimensao_do_numerador():
    dados = _folha("y/2 [m] →", "g := y/2 [m] →", "f(y) := y/2 [m] →")
    assert all("unidades_sob_fracao" not in r for r in dados)


def test_editor_com_trabalhador_e_corpo_linear_antigo_preservam_a_conta():
    texto = "mc-livre 1\n\n::: formula {id=v x=10 y=10 w=50 h=10}\nv := 36/3,6 [m/s]\n:::\n"
    latex = r"v:=\frac{36}{3,6\left\lbrack m/s\right\rbrack}"
    for dados in (calcular_memorial(ler_texto(texto)),
                  calcular_regioes_latex([dict(id="v", x=10, y=10, latex=latex)], prazo=15)):
        r, = dados["blocos"]
        assert (r["valor"], r["unidade"], dados["erros"], dados["avisos"]) == ("10", "s/m", 0, 0)
        assert r.get("unidades_sob_fracao") == [0]


def test_expoente_com_unidade_ensina_a_seta_nos_cinco_idiomas():
    r, = _folha("2*10^(5 [MPa]) =")
    assert r["valor"] is None and "→" in r["aviso"]
    codigo = r["aviso_partes"][0]["codigo"]
    assert codigo == "unidades.nao_expoente_pode_ter_unidade"
    for idioma in ("pt-BR", "en", "es", "ru", "zh"):
        arquivo = Path(__file__).resolve().parents[2] / "idiomas" / idioma / "motor.json"
        assert "→" in json.loads(arquivo.read_text(encoding="utf-8"))[codigo]


def test_faixa_avalia_o_mesmo_ramo_com_agregacao():
    for condicao in ("x < 3", "x < max(x)"):
        _, r = _folha("x := 1..3", f"v := se({condicao}; 1 [Hz]; 4/2 [s])")
        assert r["valor"] == "[1 | 1 | 2]"
        assert r.get("unidades_sob_fracao") == [1]


def test_derivada_desenhada_nao_desloca_a_posicao_da_unidade():
    latex = r"v:=\frac{\left(\frac{\mathrm{d}}{\mathrm{d}x}x^2\right)}{2\left[m\right]}"
    itens = [dict(id=str(i), x=10, y=10*i, latex=t) for i, t in enumerate(("x:=2", latex))]
    r = calcular_regioes_latex(itens, prazo=None)["blocos"][-1]
    assert (r["valor"], r["unidade"], r.get("unidades_sob_fracao")) == ("2", "1/m", [0])


@pytest.mark.parametrize("escrita", ["2e3", "2E3", "2e-3", "(10^3)", "2 * (10^3)", "2 × (10^(-3))"])
def test_medida_em_notacao_cientifica(escrita):
    _, q, v = _folha("F := 12 [N]", f"q := 12 / ({escrita} [s])", f"v := F / ({escrita} [s])")
    assert (q["unidade"], q.get("unidades_sob_fracao")) == ("1/s", [0])
    assert v["valor"] == q["valor"] and v.get("unidades_sob_fracao") is None


@pytest.mark.parametrize("anterior", ["x2", "x", "2", "(2)", "((2))", "(2+1)", "(1/2)", "(10^3)"])
def test_ordinal_independe_da_forma_da_medida_anterior(anterior):
    r, = _folha(f"v := se(0; {anterior} [Hz]; 4/2 [s])")
    assert r["valor"] == "2" and r["unidade"] == "1/s"
    assert r.get("unidades_sob_fracao") == [1]
