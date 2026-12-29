# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O atributo latex sem corpo guarda um campo de letras da janela."""
import io
import json
import sys

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial, calcular_regioes_latex, principal
from mc_motor.formato import _valor_atributo, folha_para_texto, texto_para_folha
from mc_motor.latex import cru
from mc_motor.mcp import servidor


def _vias(letras, colado, monkeypatch, capsysbinary):
    """Mesma folha em memória. O MCP usa o cálculo no processo do teste."""
    texto = (
        "mc-livre 1\n\n::: formula {id=a x=20 y=10 w=50 h=10}\nx := 4\n:::\n\n"
        '::: formula {id=z x=20 y=30 w=50 h=10 latex=' + _valor_atributo(cru(letras)) + '}\n\n:::\n\n'
        "::: formula {id=u x=20 y=50 w=50 h=10}\nx =\n:::\n"
    )
    folha = texto_para_folha(texto)
    assert folha["regioes"][1]["conteudo"] == cru(letras)
    pedido = [{**r, "latex": r["conteudo"]} for r in folha["regioes"]]
    pedido[1]["colado"] = colado
    folha["regioes"][1]["ao_sair"] = colado
    gravado = folha_para_texto(folha)
    volta = texto_para_folha(gravado)
    reaberta = [{**r, "latex": r["conteudo"]} for r in volta["regioes"]]

    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(texto.encode("utf-8"))))
    assert principal(["calcular", "-", "--prazo", "0"]) == 0
    cli = json.loads(capsysbinary.readouterr().out)
    monkeypatch.setattr(servidor, "PRAZO_PADRAO", None)
    return {
        "janela": calcular_regioes_latex(pedido, None),
        "reaberta": calcular_regioes_latex(reaberta, None),
        "gravado": calcular_memorial(ler_texto(gravado)),
        "CLI": cli,
        "agente": servidor._resultados(ler_texto(texto)),
    }


# Saídas de comoColado(cru(letras)) de web/src/colagem.ts. Valores por aritmética
# direta, com 1 in = 0,0254 m exato e 1 Pa = 1 N/m².
@pytest.mark.parametrize("letras, colado, valor, unidade", [
    ("3/4 [in] =", r"\frac{3}{4}\left\lbrack in\right\rbrack =", "0,01905", "m"),
    ("3/4 [in] = [cm]", r"\frac{3}{4}\left\lbrack in\right\rbrack =\left\lbrack cm\right\rbrack", "1,905", "cm"),
    ("x := 3/4 [in]", r"x:=\frac{3}{4}\left\lbrack in\right\rbrack", "0,01905", "m"),
    ("-3/4 [m] =", r"-\frac{3}{4}\left\lbrack m\right\rbrack =", "-0,75", "m"),
    ("3/-4 [m] =", r"\frac{3}{-4}\left\lbrack m\right\rbrack =", "-0,75", "m"),
    ("3/+4 [m] =", r"\frac{3}{+4}\left\lbrack m\right\rbrack =", "0,75", "m"),
    ("1,5/2,5 [km] =", r"\frac{1{,}5}{2{,}5}\left\lbrack km\right\rbrack =", "600", "m"),
    ("2e3/4 [mm] =", r"\frac{2e3}{4}\left\lbrack mm\right\rbrack =", "0,5", "m"),
    ("1 000/2 500 [m] =", r"\frac{1000}{2500}\left\lbrack m\right\rbrack =", "0,4", "m"),
    ("3/4/2 [m] =", r"\frac{\frac{3}{4}}{2}\left\lbrack m\right\rbrack =", "0,375", "m"),
    ("3^2/4 [m] =", r"\frac{3^{2}}{4}\left\lbrack m\right\rbrack =", "2,25", "m"),
    ("3/4 [m/s] =", r"\frac{3}{4}\left\lbrack m/s\right\rbrack =", "0,75", "m/s"),
    ("3/4 [m]+1/2 [m] =", r"\frac{3}{4}\left\lbrack m\right\rbrack +\frac{1}{2}\left\lbrack m\right\rbrack =", "1,25", "m"),
    ("(3/4) [m] =", r"\left(\frac{3}{4}\right)\left\lbrack m\right\rbrack =", "0,75", "m"),
    ("(3)/4 [m] =", r"\frac{3}{4\left\lbrack m\right\rbrack }=", "0,75", "1/m"),
    ("3/(4 [m]) =", r"\frac{3}{4\left\lbrack m\right\rbrack }=", "0,75", "1/m"),
    ("3/(4) [m] =", r"\frac{3}{\left(4\right)\left\lbrack m\right\rbrack }=", "0,75", "1/m"),
    ("x/4 [m] =", r"\frac{x}{4\left\lbrack m\right\rbrack }=", "1", "1/m"),
    ("3/x [m] =", r"\frac{3}{x\left\lbrack m\right\rbrack }=", "0,75", "1/m"),
    ("10 [kN]/2 [m²] =", r"\frac{10\left\lbrack kN\right\rbrack }{2\left\lbrack m^{2}\right\rbrack }=", "5000", "Pa"),
])
def test_o_arquivo_da_a_mesma_grandeza_que_a_janela(letras, colado, valor, unidade, monkeypatch, capsysbinary):
    for via, dados in _vias(letras, colado, monkeypatch, capsysbinary).items():
        _, z, u = dados["blocos"]
        assert (z["id"], z.get("valor"), z.get("unidade")) == ("z", valor, unidade), via
        assert (u.get("valor"), u.get("unidade")) == ((valor, unidade) if letras.startswith("x :=") else ("4", None)), via
        assert dados["avisos"] == dados["erros"] == 0, via


@pytest.mark.parametrize("letras, colado", [
    ("1/2 500 [m] =", None), ("25/12/2031 =", None), ("3,0·108 =", None),
    ("3/2^2 [m] =", r"\frac{3}{2^{2}}\left\lbrack m\right\rbrack ="),
    ("x := 3/4 [", None),
])
def test_a_colagem_nao_libera_conta_recusada_nem_reutiliza_nome_quebrado(letras, colado, monkeypatch, capsysbinary):
    for via, dados in _vias(letras, colado, monkeypatch, capsysbinary).items():
        _, z, u = dados["blocos"]
        assert z.get("erro") and z.get("valor") is None, via
        if letras.startswith("x :="):
            assert u.get("valor") is None and "região z" in u["aviso"], via
        else:
            assert u["valor"] == "4", via


def test_corpo_linear_antigo_preserva_a_unidade_no_divisor():
    texto = "mc-livre 1\n\n::: formula {id=z x=10 y=10 w=50 h=10}\n3/4 [in] =\n:::\n"
    z, = calcular_memorial(ler_texto(texto))["blocos"]
    assert (z["valor"], z["unidade"]) == ("29,52755906", "1/m")

def test_texto_embutido_nao_e_campo_editavel_da_regiao():
    texto = (r"mc-livre 1" + "\n\n" + r"::: texto {id=t x=20 y=20}" + "\n"
             + r"Valor [\\texttt{3/4 \[in\] =}]{formula}" + "\n:::\n")
    for arq in (texto, folha_para_texto(texto_para_folha(texto))):
        b, = calcular_memorial(ler_texto(arq))["blocos"]
        assert (b["valor"], b["unidade"]) == ("29,52755906", "1/m")


@pytest.mark.parametrize("conta,valor,unidade", [
    ("3/4 [in] * 1/2 500 =", "0,01181102362", "1/m"),
    ("3/4\t[in] =", "29,52755906", "1/m"),
    ("v.max := 3/4 [in]", "29,52755906", "1/m"),
    ("3/4 [m] / 2 [s] =", "0,375", "m/s"),
    ("3/4 [m/s*kg] =", "0,75", "m/(kg*s)"),
    ("x² =", "16", None),
])
def test_campo_nao_muda_a_leitura_historica_da_janela(conta, valor, unidade, monkeypatch, capsysbinary):
    for via, dados in _vias(conta, None, monkeypatch, capsysbinary).items():
        z = dados["blocos"][1]
        assert (z.get("valor"), z.get("unidade")) == (valor, unidade), via


def test_indice_unicode_no_campo_redefine_o_mesmo_nome():
    r = [{"id": i, "tipo": "formula", "pagina": 1, "x": 20, "y": y, "conteudo": latex}
         for i, y, latex in [("a", 10, "k_{1}:=7"), ("b", 30, cru("k₁ := 9")), ("c", 50, "k_{1}=")]]
    t = folha_para_texto({"regioes": r})
    for arquivo in (t, folha_para_texto(texto_para_folha(t))):
        assert calcular_memorial(ler_texto(arquivo))["blocos"][-1]["valor"] == "9"
