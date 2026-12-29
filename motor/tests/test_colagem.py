# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O texto colado numa fórmula (web/src/colagem.ts) tem de ser a mesma conta que o motor lê no texto. web/testes/apoio/colagem.json guarda [texto, LaTeX da tela];
web/testes/colagem.test.mjs confere que a tela ainda produz esse LaTeX, e aqui o motor confere que as duas escritas dão a mesma árvore."""
import dataclasses
import json
from pathlib import Path

import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.latex import ler_latex
from mc_motor.linear import Numero, Parenteses, ler_formula

CASOS = json.loads((Path(__file__).resolve().parents[2] / "web" / "testes" / "apoio" / "colagem.json").read_text("utf-8"))


def _arvore(no):
    while isinstance(no, Parenteses):  # a fração e o expoente agrupam sozinhos
        no = no.expr
    if isinstance(no, tuple):
        return tuple(map(_arvore, no))
    if isinstance(no, Numero):
        return "número", no.valor
    if dataclasses.is_dataclass(no):
        return (type(no).__name__, *(_arvore(getattr(no, c.name)) for c in dataclasses.fields(no)))
    return "sqrt" if no == "raiz" else no


def test_a_conta_colada_e_a_conta_do_texto():
    assert len(CASOS) > 240
    erradas = []
    for texto, latex in CASOS:
        fim = "" if ":=" in texto or "=" in texto.split("]")[-1] or "= [" in texto or "->" in texto or "→" in texto else " ="
        if _arvore(ler_formula(texto + fim)) != _arvore(ler_latex(latex + fim)):
            erradas.append((texto, latex))
    assert not erradas


@pytest.mark.parametrize("latex, valor", [(r"200\cdot 10\%+5=", "25"), (r"6{,}02\cdot 10^{23}=", "6,02e23"), (r"12\:50=", None), (r"6\:3/2=", None)])
def test_o_que_o_ataque_colou(latex, valor):
    b, = calcular_regioes_latex([{"id": "r", "x": 1, "y": 1, "latex": latex}], None)["blocos"]
    assert b["valor"] == valor and (valor or b["erro"])


# [texto colado, LaTeX da tela, o que tem de sair]: o valor calculado à mão, o código da recusa, ou "!" (recusa qualquer). Achados da D3
VALORES = json.loads((Path(__file__).resolve().parents[2] / "web" / "testes" / "apoio" / "colagem-valores.json").read_text("utf-8"))
DEFINICOES = ["x:=2", "x1:=2", "x2:=5", "x10:=7", "V_{out}:=5"]


def _linha(latex):
    if "=\\left\\lbrack" not in latex:
        latex = latex[:-1] + " =}" if latex.startswith("\\texttt{") else latex + "="
    return calcular_regioes_latex([{"id": str(k), "x": 1, "y": k + 1, "latex": d} for k, d in enumerate([*DEFINICOES, latex])], None)["blocos"][-1]


@pytest.mark.parametrize("texto, latex, certo", VALORES)
def test_o_que_se_cola_da_o_valor_certo_ou_recusa(texto, latex, certo):
    b = _linha(latex)
    if certo == "!" or certo.startswith(("linear.", "latex.")):
        assert b["valor"] is None and b["erro"], texto
        assert certo == "!" or certo in {p["codigo"] for p in b["erro_partes"] if isinstance(p, dict)}, b["erro"]
    else:
        assert " ".join(x for x in (b["valor"], b.get("unidade")) if x) == certo, texto


@pytest.mark.parametrize("latex, codigo", [
    (r"2\mathord{,}10^{3}", "linear.ponto_vezes"), (r"3\mathord{,}10^8", "linear.ponto_vezes"), (r"2\mathord{,}10^{-7}+1", "linear.ponto_vezes"),
    (r"1\:\left\lbrack h\right\rbrack\:30\:\left\lbrack min\right\rbrack", "latex.medidas_lado_a_lado"),
    # no meio da fórmula, o editor parte a caixa do texto colado
    (r"3+\texttt{25/12/2031=}", "linear.parece_data"), (r"2\cdot\texttt{10 ⇥ 200=}", "linear.celulas_lado_a_lado"),
    (r"1+\texttt{6,02 x 10\textasciicircum}{}\texttt{23=}", "linear.x_vezes"), (r"2\cdot\texttt{6,02 x 10\textasciicircum}{}\texttt{23=}", "linear.x_vezes"), (r"2\cdot\texttt{25/12/2031=}", "linear.parece_data"), (r"1+\texttt{2.10\textasciicircum}{}\texttt{3=}", "linear.ponto_vezes"),
])
def test_digitado_ou_no_meio_da_formula_tambem_recusa(latex, codigo):
    b = _linha(latex)
    assert b["valor"] is None and b["erro_partes"][0]["codigo"] == codigo


@pytest.mark.parametrize("latex, valor", [
    (r"1\mathord{,234\times10^{+05}=}", "123400"), (r"2\cdot1\mathord{,5\times10^{-03}=}", "0,003"), (r"3\mathord{,14\times10^2=}", "314"),  # 1.234E+05 e o = digitados
    (r"2{,}10^{3}=", "9,261"), (r"2{,}5^{2}=", "6,25"), (r"5\mathord{,}10=", "5,1"), (r"\frac{\frac{25}{12}}{2026}=", "0,001028298782"),
])
def test_o_que_nao_deixa_duvida_segue_igual(latex, valor):
    b, = calcular_regioes_latex([{"id": "r", "x": 1, "y": 1, "latex": latex}], None)["blocos"]
    assert b["valor"] == valor


def test_folha_gravada_nao_muda_de_resultado():
    from mc_motor.linear import do_arquivo
    assert do_arquivo("2.10^3 + 1 =") == "2,10^3 + 1 ="
    assert do_arquivo("2.5 * 5.10 =") == "2.5 * 5.10 ="
    ler_formula("25/12/2031 =")  # num arquivo é uma divisão


@pytest.mark.parametrize("latex", [r"\texttt{3,0·108=}", r"\texttt{(120,00) + 20=}", r"\texttt{25/12/2031=}", r"\texttt{2.10^3=}", r"x:=\texttt{(120,00)}"])
def test_o_texto_recusado_nao_vira_conta_ao_salvar_e_reabrir(latex):
    from mc_motor.formato import folha_para_texto, texto_para_folha
    folha = texto_para_folha("mc-livre 1\ntitulo: p\npapel: A4 retrato\n\n::: formula {id=r1 x=20 y=20 w=60 h=10}\n2 =\n:::\n")
    folha["regioes"][0]["conteudo"] = latex
    texto = folha_para_texto(folha)
    voltou = texto_para_folha(texto)["regioes"][0]["conteudo"]
    assert voltou == latex and folha_para_texto(texto_para_folha(texto)) == texto
    b, = calcular_regioes_latex([{"id": "r1", "x": 1, "y": 1, "latex": voltou}], None)["blocos"]
    assert b["valor"] is None and b["erro"]


def test_a_mensagem_do_expoente_perdido_diz_escritas_que_valem():
    for colado, uma, outra in ((r"\texttt{3,0·108=}", "3,0*10^8", "3,0*(108)"), (r"\texttt{1,6×10-19=}", "1,6*10^-19", "1,6*10 - 19")):
        b, = calcular_regioes_latex([{"id": "r", "x": 1, "y": 1, "latex": colado}], None)["blocos"]
        assert b["erro"].endswith(f"Escreva {uma} ou {outra}")
        for escrita in (uma, outra):
            ler_formula(escrita + " =")


@pytest.mark.parametrize("letras, codigo", [("10² 500", "linear.numero_depois_do_expoente"), ("3²2", "linear.numero_depois_do_expoente"), ("10^-3 500", "linear.numero_depois_do_expoente"), ("x₂5", "linear.numero_depois_do_expoente"),
                                             ("√16 500", "linear.milhar_com_duvida"), ("1/2 500", "linear.milhar_com_duvida")])
def test_o_texto_com_o_expoente_colado_num_numero_volta_recusado(letras, codigo):
    from mc_motor.formato import folha_para_texto, texto_para_folha
    from mc_motor.latex import cru
    folha = texto_para_folha("mc-livre 1\ntitulo: p\npapel: A4 retrato\n\n::: formula {id=r1 x=20 y=20 w=60 h=10}\n2 =\n:::\n")
    folha["regioes"][0]["conteudo"] = cru(letras + " =")
    voltou = texto_para_folha(folha_para_texto(folha))["regioes"][0]["conteudo"]
    b, = calcular_regioes_latex([{"id": "r1", "x": 1, "y": 1, "latex": voltou}], None)["blocos"]
    assert b["valor"] is None and b["erro_partes"][0]["codigo"] == codigo


def test_as_escritas_que_a_mensagem_do_milhar_ensina_valem():
    for escrita, valor in (("raiz(16500)", "128,4523258"), ("raiz(16)*500", "2000"), ("1/2500", "0,0004"), ("(1/2)*500", "250"), ("10^2*500", "50000")):
        b, = calcular_regioes_latex([{"id": "r", "x": 1, "y": 1, "latex": "\\texttt{" + escrita.replace("^", "\\textasciicircum{}") + " =}"}], None)["blocos"]
        assert b["valor"] == valor


def _gravada_no_campo(conteudo, ao_sair=None):
    from mc_motor.formato import folha_para_texto
    r = {"id": "r1", "tipo": "formula", "pagina": 1, "x": 20, "y": 20, "w": 40, "h": 10, "conteudo": conteudo}
    return folha_para_texto({"titulo": "p", "papel": "A4", "orientacao": "retrato", "regioes": [{**r, "ao_sair": ao_sair} if ao_sair else r]})


def test_salvar_com_o_cursor_no_campo_de_letras_guarda_a_leitura_de_sair_dele():
    from mc_motor.formato import texto_para_folha
    texto = _gravada_no_campo(r"\texttt{3/4 [in] =}", r"\frac{3}{4}\left\lbrack\mathrm{in}\right\rbrack=")
    volta, = texto_para_folha(texto)["regioes"]
    b, = calcular_regioes_latex([{"id": "r1", "x": 1, "y": 1, "latex": volta["conteudo"]}], None)["blocos"]
    assert (b["valor"], b["unidade"], b.get("erro")) == ("0,01905", "m", None)  # 0,75 × 0,0254 m
    # o texto que o motor ainda não lê vai letra por letra, mesmo que a colagem o lesse
    recusado = _gravada_no_campo(r"\texttt{3*x\textasciicircum{}2 + 2x =}", r"3x^2+2x=")
    assert "3*x^2 + 2x =" in recusado and recusado == _gravada_no_campo(r"\texttt{3*x\textasciicircum{}2 + 2x =}")


def _no_campo(letras, **mais):
    b, = calcular_regioes_latex([{"id": "r", "x": 1, "y": 1, "latex": "\\texttt{" + letras + "}", **mais}], None)["blocos"]
    return b


@pytest.mark.parametrize("colado, uma, outra, vale_uma, vale_outra", [
    ("12·10-6*2*50 =", "12*10^-6", "12*10 - 6", "0,000012", "114"), ("0,5·10-3 =", "0,5*10^-3", "0,5*10 - 3", "0,0005", "2"),
    ("200·109 =", "200*10^9", "200*(109)", "200000000000", "21800"), ("96,5·103 =", "96,5*10^3", "96,5*(103)", "96500", "9939,5"),
    ("4π·10-7 =", "4*π*10^-7", "4*π*10 - 7", "0,000001256637061", "118,6637061"), ("4·π·10-7 =", "4*π*10^-7", "4*π*10 - 7", "0,000001256637061", "118,6637061"),
    ("9,8·10−2*2 =", "9,8*10^-2", "9,8*10 - 2", "0,098", "96"), ("5·10−3 =", "5*10^-3", "5*10 - 3", "0,005", "47")])
def test_o_expoente_perdido_com_qualquer_coeficiente(colado, uma, outra, vale_uma, vale_outra):
    b = _no_campo(colado)
    assert b["valor"] is None and b["erro"].endswith(f"Escreva {uma} ou {outra}"), b["erro"]
    if vale_uma:  # à mão: 12·10⁻⁶ = 0,000012 e 12·10 − 6 = 114; 4π·10⁻⁷ = 1,2566·10⁻⁶ e 40π − 7 = 118,66
        assert [_no_campo(x.replace("^", "\\textasciicircum{}") + " =")["valor"] for x in (uma, outra)] == [vale_uma, vale_outra]


@pytest.mark.parametrize("conta, valor", [("12*10-6 =", "114"), ("200*109 =", "21800"), ("12·100 =", "1200"), ("9,8·10 - 5 =", "93")])
def test_a_conta_comum_no_campo_de_letras_continua(conta, valor):
    assert _no_campo(conta)["valor"] == valor


def test_a_folha_gravada_com_o_ponto_no_meio_nao_muda():
    from mc_motor.calculo import calcular_formulas
    assert [calcular_formulas([("a", x)])[0].valor for x in ("12·10-6*2*50 =", "200·109 =")] == ["-480", "21800"]


def test_o_valor_no_campo_de_letras_e_o_que_se_grava():
    """3/4 [in]: com a leitura da tela, (3/4)·0,0254 = 0,01905 m; sem ela, 3/(4·0,0254) = 29,53 1/m."""
    tela = r"\frac{3}{4}\left\lbrack in\right\rbrack ="
    b = _no_campo("3/4 [in] =", colado=tela)
    assert (b["valor"], b["unidade"]) == ("0,01905", "m") and b["lido"]["de"] == r"\texttt{3/4 [in] =}"
    # O literal da rc.6 sem a leitura auxiliar era 29,52755906 1/m.
    # Esse é o contrato do corpo linear, preservado em test_campo_de_letras_arquivo.
    # Um campo de letras deve valer 3/4 de polegada em todas as vias.
    sem_sugestao = _no_campo("3/4 [in] =")
    assert (sem_sugestao["valor"], sem_sugestao["unidade"]) == (b["valor"], b["unidade"])
    recusado = _no_campo("3*x^2 + 2x =".replace("^", "\\textasciicircum{}"), colado="3\\cdot x^{2}+2x=")  # o que o motor não lê continua recusado
    assert recusado["valor"] is None and recusado["erro"] and "lido" not in recusado
