# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O número acima de 1,8e308 ou menor que 5e-324 não cabe num float. O valor sai certo no texto, o campo do float fica vazio, e a resposta é JSON de verdade:
com Infinity, a janela recusava a folha inteira."""
import json
import math
import subprocess
import sys

import pytest

from mc_motor import em_json as E
from mc_motor.calculo import Resultado, calcular_formulas

CURVA = "variavel: x\nde: 0\nate: 1\npontos: 5\ncurva: "


def _recusar(nome):
    raise AssertionError(f"{nome} não existe em JSON")


def _servir(*regioes):
    pedido = {"id": 1, "regioes": [{"id": f"r{k}", "x": 10, "y": 10 + 8 * k, **({"grafico": r[1]} if isinstance(r, tuple) else {"latex": r})} for k, r in enumerate(regioes)]}
    p = subprocess.run([sys.executable, "-B", "-m", "mc_motor", "servir"], input=(json.dumps(pedido) + "\n").encode(), capture_output=True, timeout=120)
    return json.loads(p.stdout.decode(), parse_constant=_recusar)["resultado"]["blocos"]


def test_a_linha_enorme_nao_leva_as_outras():
    # 200! = 7,886578673647905...e374 (375 algarismos); e^800 = 10^(800·0,4342944819) = 10^347,4355855 = 2,7264e347
    b = _servir("2+3=", "200!=", "171!=", "10^{309}=", "-10^{400}=", "e^{800}=", "x:=10^{400}", "x/10^{399}=", "10^{400}+i=", "3\\cdot4=")
    assert [x["valor"] for x in b] == ["5", "7,886578674e374", "1,24101807e309", "1e309", "-1e400", "2,726374572e347", "1e400", "10", "1e400 + i", "12"]
    assert [x["numero"] for x in b] == [5.0, None, None, None, None, None, None, 10.0, None, 12.0]
    assert not any(x["erro"] for x in b) and b[8]["partes"] is None


def test_o_que_cabe_continua_com_o_float():
    b = _servir("170!=", "10^{308}=", "10^{-300}=", "0=", "10^{400}>1=")
    assert [x["numero"] for x in b] == [float(math.factorial(170)), 1e308, 1e-300, 0.0, 1.0]


def test_o_numero_minimo_nao_vira_zero():
    b = _servir("10^{-400}=", "y:=10^{-400}", "y\\cdot10^{400}=", "2{,}5\\cdot10^{-330}\\left\\lbrack m\\right\\rbrack=")
    assert [(x["valor"], x["numero"]) for x in b] == [("1e-400", None), ("1e-400", None), ("1", 1.0), ("2,5e-330", None)]


@pytest.mark.parametrize("opcoes", [{"notacao": "cientifica"}, {"notacao": "engenharia"}, {"notacao": "fixa", "casas": 2}, {"casas": 3}])
def test_nas_outras_notacoes(opcoes):
    r, = calcular_formulas([("a", "200! =", "formula", opcoes)])
    assert r.erro is None and r.numero is None and r.valor.startswith("7")


@pytest.mark.parametrize("curva, y", [("exp(1000*x)", [False, False, False, True, True]), ("x + 200!", [True] * 5), ("10^400*x", [False, True, True, True, True])])
def test_a_curva_deixa_o_ponto_de_fora_e_avisa(curva, y):
    """exp(1000·0,75) = 10^325,7 e exp(1000) = 10^434,3 passam do limite; exp(500) = 10^217,1 cabe."""
    g, conta = _servir(("g", CURVA + curva), "2+3=")
    assert [v is None for v in g["grafico"]["series"][0]["y"]] == y and "eixo y: há valor acima de" in g["aviso"]
    assert conta["valor"] == "5"


def test_a_curva_minuscula_avisa_e_a_cauda_nao():
    minima, cauda, raiz = _servir(("g", CURVA + "10^(-400)*x"), ("g", CURVA + "exp(-2000*x)"), ("g", CURVA + "sqrt(x - 4)"))
    assert "desenho os mostra em zero" in minima["aviso"]
    assert cauda["grafico"]["series"][0]["y"][4] == 0.0 and not cauda["aviso"]  # e^-2000 ao lado de e^0 = 1 é zero mesmo
    assert "acima de" not in (raiz["aviso"] or "")  # sem valor real não é valor enorme


def test_superficie_e_faixa_enormes():
    s, f = _servir(("g", "variavel: x\nvariavel_y: y\nde: 0\nate: 1\nde_y: 0\nate_y: 1\nsuperficie: 10^400*x*y"), ("g", "variavel: x\nde: 0\nate: 10^400\npontos: 5\ncurva: x"))
    assert "eixo z: há valor acima" in s["aviso"] and "eixo x: há valor acima" in f["aviso"]


def test_a_trava_so_tira_a_linha_culpada():
    boa, ruim = Resultado("a", "2+3 =", valor="5", numero=5.0).como_dict(), Resultado("b", "z =", valor="9", numero=math.inf).como_dict()
    nan = Resultado("c", None, grafico={"series": [{"y": [1.0, math.nan]}]}).como_dict()
    a, b, c = json.loads(E.em_json({"id": 1, "resultado": {"blocos": [boa, ruim, nan]}}), parse_constant=_recusar)["resultado"]["blocos"]
    assert a["valor"] == "5" and a["erro"] is None
    for x in (b, c):
        assert x["erro"] == E.NAO_COUBE and x["valor"] is None and x["numero"] is None and x["grafico"] is None and x["erro_partes"]


def test_em_float():
    assert [E.em_float(v) for v in (0, 2.5, 10**400, -(10**400), math.inf, math.nan)] == [0.0, 2.5, None, None, None, None]


@pytest.mark.parametrize("de, ate, diz", [("-10^308", "10^308", "larga demais"), ("0", "10^(-400)", "estreita demais"), ("10^20", "10^20+10", "estreita demais")])
def test_a_faixa_que_o_desenho_nao_mede(de, ate, diz):
    g, conta = _servir(("g", f"variavel: x\nde: {de}\nate: {ate}\npontos: 5\ncurva: x"), "2+3=")
    assert g["grafico"] is None and f"eixo x: a faixa é {diz}" in (g["aviso"] or g["erro"]) and conta["valor"] == "5"


def test_a_faixa_estreita_que_cabe_e_a_curva_constante():
    a, b, c = _servir(("g", "variavel: x\nde: 0\nate: 10^(-300)\npontos: 5\ncurva: x"), ("g", CURVA + "3"), ("g", "variavel: x\nde: 10^6\nate: 10^6+0,001\npontos: 5\ncurva: x"))
    assert all(x["grafico"] and not x["aviso"] for x in (a, b, c))


def test_o_campo_em_branco_diz_o_nome_com_o_codigo():
    from mc_motor.cli import calcular_regioes_latex
    b = calcular_regioes_latex([{"id": "a", "x": 1, "y": 1, "latex": 'm:=\\text{"falta preencher"}\\cdot 1', "campo": "livre"}, {"id": "b", "x": 1, "y": 9, "latex": "m\\cdot2="}], None)["blocos"]
    p, = [x for x in b[1]["aviso_partes"] if isinstance(x, dict)]
    assert b[1]["aviso"] == "m: falta preencher" and p["codigo"] == "calculo.nome_e_motivo" and p["campos"]["motivo"]["partes"][0]["codigo"] == "campos.falta_preencher"


@pytest.mark.parametrize("texto, certo", [("1,6×10-19*2 =", "1,6*10^-19"), ("3,0·108 =", "3,0*10^8"), ("9,8·10−2*2 =", "9,8*10^-2"), ("2,5 x 10^3 =", "2,5*10^3")])
def test_o_texto_recusado_gravado_com_as_chaves_da_virgula(texto, certo):
    from mc_motor.latex import cru
    b = _servir(cru(texto), cru(texto.replace(",", "{,}")))
    assert b[0]["erro"] == b[1]["erro"] and certo in b[0]["erro"]


def test_o_ponto_que_nao_cabe_leva_o_motivo():
    g, = _servir(("g", CURVA + "exp(1000*x)"))
    assert g["grafico"]["series"][0]["motivos"] == {"3": "o valor passa de 1,8·10^308", "4": "o valor passa de 1,8·10^308"}
