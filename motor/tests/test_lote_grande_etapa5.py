# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" (tela): o que o editor 2D (MathLive) escreve e o motor precisa ler."""
from mc_motor.cli import calcular_regioes_latex


def _calc(*latex):
    r = calcular_regioes_latex([{"id": f"r{k}", "x": 20, "y": 20 + 10 * k, "latex": t} for k, t in enumerate(latex)], None)
    return r["blocos"]


def test_aspas_do_tex_que_o_mathlive_grava_valem_como_aspas():
    # a tecla " abre \text{""}, e o MathLive grava as aspas como as do TeX: \text{''aço 1020''}
    b = _calc(r"t:=\text{''aço 1020''}", "t=", r"\operatorname{comprimento}\left(t\right)=")
    assert b[1]["valor"] == "aço 1020" and b[1]["tipo_valor"] == "texto"
    assert b[1]["valor_latex"] == '\\text{"aço 1020"}'
    assert b[2]["valor"] == "8"


def test_aspas_comuns_continuam_valendo_e_texto_sem_aspas_e_nome():
    b = _calc(r'\text{"b"}=', r"\text{''a''}=")
    assert [x["valor"] for x in b] == ["b", "a"]


def test_teclas_da_tela_dao_o_latex_que_o_motor_le():
    # Ctrl+M (bmatrix com as células preenchidas), [ (índice com colchetes), .. (faixa com \ldots), Ctrl+. (\to)
    b = _calc(r"A:=\begin{bmatrix}1&2\\3&4\end{bmatrix}", r"A_{\left\lbrack 2;1\right\rbrack}=",
              r"x:=0;0{,}5\ldots 2", r"\left(a+b\right)^{2}\to ", r"f\left(x\right):=x^2\to ")
    assert all(not x.get("erro") for x in b), [x.get("erro") for x in b]
    assert b[1]["valor"] == "3"
    assert b[2]["dimensao"] == [5, 1]
    assert b[3]["tipo_valor"] == "simbolico" and b[4]["tipo_valor"] == "simbolico"


def test_ajuda_funcoes_prontas_tem_os_grupos_novos():
    # Ajuda → Funções prontas lê a mesma lista do agente (listar_funcoes): os grupos novos aparecem lá sozinhos
    from mc_motor.mcp.servidor import dados_funcoes
    grupos = dados_funcoes()["grupos"]
    for g in ("números complexos", "vetores e matrizes", "faixas e iteração", "mais ou menos e infinito",
              "sistemas e raízes", "estatística", "simbólico", "texto"):
        assert grupos.get(g), g
        assert all(f.get("exemplo") for f in grupos[g] if f["nome"] not in ("matriz",)), g


def _grafico(texto):
    r = calcular_regioes_latex([{"id": "g", "x": 20, "y": 20, "grafico": texto}], None)
    return r["blocos"][0]


def test_mesma_escala_no_grafico():
    circulo = "variavel: t\nde: 0\nate: 6,2832\ncurva: (2 * cos(t); 2 * sin(t))"
    assert _grafico(circulo)["grafico"]["mesma_escala"] is True, "de fábrica, no polar e na curva paramétrica"
    assert "mesma_escala" not in _grafico(circulo + "\nmesma_escala: nao")["grafico"]
    reta = "variavel: x\nde: 0\nate: 2\ncurva: 3 * x"
    assert "mesma_escala" not in _grafico(reta)["grafico"]
    g = _grafico(reta + "\nmesma_escala: sim")
    assert g["grafico"]["mesma_escala"] is True and not g.get("erro")
    polar = "polar: 1"
    assert _grafico(polar)["grafico"]["mesma_escala"] is True
    assert "mesma_escala" not in _grafico(polar + "\nmesma_escala: nao")["grafico"]
    assert "mesma_escala" in (_grafico(circulo + "\nmesma_escala: talvez").get("erro") or "")
