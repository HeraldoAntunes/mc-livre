# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Falta para a 1.0, frente da tela: o que a tela escreve e o motor tem de ler.

- `[` depois de um nome com subscrito (`R_2[`): a tela escreve um segundo subscrito só com o colchete
  (`R_2_{\\left\\lbrack i\\right\\rbrack}`, web/src/teclasFormula.ts) e o motor lê como índice de `R_2`.
"""
import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.prazo import PRAZO_PADRAO, Trabalhadores


def _calcular(latex: list[str]) -> list[dict]:
    regioes = [{"id": f"r{k}", "pagina": 1, "x": 20, "y": 20 + 10 * k, "latex": t} for k, t in enumerate(latex)]
    trab = Trabalhadores()
    try:
        return calcular_regioes_latex(regioes, PRAZO_PADRAO, trab)["blocos"]
    finally:
        trab.fechar()


@pytest.mark.parametrize("nome, pergunta", [
    ("R_{2}", "R_2_{\\left\\lbrack 2\\right\\rbrack}="),          # como o MathLive escreve depois da tecla
    ("R_{2}", "R_{2}_{\\left\\lbrack 2\\right\\rbrack}="),
    ("V_{max}", "V_{max}_{\\left\\lbrack 2\\right\\rbrack}="),
])
def test_indice_depois_de_nome_com_subscrito(nome, pergunta):
    blocos = _calcular([f"{nome}:=\\begin{{bmatrix}}3\\\\5\\end{{bmatrix}}", pergunta])
    assert blocos[1]["erro"] is None
    assert blocos[1]["valor_latex"] == "5"


# "mostrar tudo" da tabela da faixa gravado no .mcl (docs/FORMATO.md 3.1): a tela manda `opcoes_extra: {tabela: toda}`
def test_mostrar_tudo_da_tabela_vai_e_volta_no_arquivo():
    from mc_motor.formato import folha_para_texto, texto_para_folha
    folha = {"titulo": "t", "regioes": [
        {"id": "r1", "tipo": "formula", "pagina": 1, "x": 20, "y": 20, "w": 40, "h": 10,
         "latex": "x:=0..100"},
        {"id": "r2", "tipo": "formula", "pagina": 1, "x": 20, "y": 40, "w": 40, "h": 10,
         "latex": "x=", "opcoes_extra": {"tabela": "toda"}},
    ]}
    texto = folha_para_texto(folha)
    assert "\ntabela: toda\n" in texto
    volta = texto_para_folha(texto)
    r2 = next(r for r in volta["regioes"] if r["id"] == "r2")
    assert r2.get("opcoes_extra") == {"tabela": "toda"}
    assert folha_para_texto(volta) == texto, "canônico"
    # o cálculo não muda com a chave
    blocos = _calcular(["x:=0..100", "x="])
    assert blocos[1]["erro"] is None and blocos[1]["tabela"]["linhas"] == 101


# ---- fórmula em linha dentro do texto (motor/mc_motor/texto_formulas.py, cli.calcular_memorial) ----

MEMORIAL_EM_LINHA = r"""mc-livre 1
titulo: Fórmula no texto (exemplo sintético)
papel: A4 retrato

::: formula {id=b1 x=20 y=20 w=40 h=10}
a := 3
:::

::: texto {id=t1 x=20 y=40 w=150 h=10}
Com [b:=2\\cdot a]{formula} o dobro dá [b=]{formula}, e **R$ 10** fica texto.
:::

::: formula {id=b2 x=20 y=60 w=40 h=10}
c := b + 1
:::

::: formula {id=b3 x=20 y=70 w=40 h=10}
c =
:::
"""


def test_formulas_do_texto_le_a_marcacao():
    from mc_motor.texto_formulas import formulas_do_texto, id_da_formula
    assert formulas_do_texto(r"Com [b:=2\\cdot a]{formula} e [b=]{formula}.") == [r"b:=2\cdot a", "b="]
    assert formulas_do_texto(r"[sublinhado]{sublinhado} \[x\]{formula} R$ 10") == [], "escapado e outro atributo: não"
    assert formulas_do_texto(r"[x_\{1\}=]{formula}") == ["x_{1}="]
    assert id_da_formula("t1", 2) == "t1~f2"


def test_o_motor_calcula_a_formula_do_texto_na_ordem_da_posicao():
    from mc_motor.arquivo import ler_texto
    from mc_motor.cli import calcular_memorial
    r = calcular_memorial(ler_texto(MEMORIAL_EM_LINHA))
    por_id = {b["id"]: b for b in r["blocos"]}
    assert [b["id"] for b in r["blocos"]] == ["b1", "t1~f1", "t1~f2", "b2", "b3"], "na posição do texto, em ordem"
    assert por_id["t1~f2"]["erro"] is None and por_id["t1~f2"]["valor"] == "6"
    assert por_id["b3"]["valor"] == "7", "o que o texto define vale para baixo"
    assert r["erros"] == 0


def test_formula_do_texto_que_nao_se_le_da_erro_so_nela():
    from mc_motor.arquivo import ler_texto
    from mc_motor.cli import calcular_memorial
    texto = MEMORIAL_EM_LINHA.replace(r"[b=]{formula}", r"[b=\\frac\{]{formula}")
    r = calcular_memorial(ler_texto(texto))
    por_id = {b["id"]: b for b in r["blocos"]}
    assert por_id["t1~f2"]["erro"]
    assert por_id["b3"]["valor"] == "7"


def test_formula_do_texto_vai_e_volta_no_arquivo_da_janela():
    from mc_motor.formato import folha_para_texto, texto_para_folha
    folha = texto_para_folha(MEMORIAL_EM_LINHA)
    t1 = next(r for r in folha["regioes"] if r["id"] == "t1")
    assert "[b:=2\\\\cdot a]{formula}" in (t1.get("texto") or t1.get("conteudo") or "")
    assert texto_para_folha(folha_para_texto(folha))["regioes"] == folha["regioes"]


# ---- recado da frente do motor: `v_[2] := expr \to` digitado no editor 2D, e o botão ÷ da paleta ----

def test_seta_na_atribuicao_a_elemento_pelo_editor():
    from mc_motor import linear as L
    from mc_motor.latex import ler_latex
    arvore = ler_latex(r"v_{\left\lbrack 2\right\rbrack}:=a+b\to ")
    assert isinstance(arvore, L.DefinicaoDeElemento) and arvore.simbolica is True
    assert ler_latex(r"v_{\left\lbrack 2\right\rbrack}:=5").simbolica is False
    blocos = _calcular([r"v:=\begin{bmatrix}1\\2\end{bmatrix}", r"v_{\left\lbrack 2\right\rbrack}:=a+b\to ", r"v="])
    assert blocos[1]["erro"] is None


def test_botao_divisao_da_paleta():
    import json
    from pathlib import Path
    paleta = json.loads((Path(__file__).resolve().parents[2] / "web" / "src" / "paleta.json").read_text(encoding="utf-8"))
    b = next(b for g in paleta["grupos"] for b in g["botoes"] if b["id"] == "divisao")
    assert b["rotulo"] == "÷" and not b.get("emBreve") and b["latex"] == "\\frac{#@}{#?}"  # fração em pé
    assert _calcular([b["exemplo"]])[0]["valor"] == "2"
