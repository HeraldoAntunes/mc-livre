# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""catálogo do autocompletar (mc_motor/catalogo.py). A definição de cada unidade sai da conversão do
próprio motor; aqui ela é conferida contra fatores conhecidos (SI 9ª edição; NIST SP 811 apêndice B)."""
import json
import subprocess
import sys

import pytest

from mc_motor.catalogo import FUNCOES, catalogo
from mc_motor.cli import calcular_regioes_latex
from mc_motor.prazo import PRAZO_PADRAO, Trabalhadores

ITENS = {(i["tipo"], i["nome"]): i for i in catalogo()}


@pytest.mark.parametrize("nome, titulo, definicao", [
    ("T", "tesla", "1\\,\\mathrm{T}=1\\,\\frac{\\mathrm{kg}}{\\mathrm{s}^{2}\\cdot \\mathrm{A}}"),
    ("N", "newton", "1\\,\\mathrm{N}=1\\,\\frac{\\mathrm{kg}\\cdot \\mathrm{m}}{\\mathrm{s}^{2}}"),
    ("cal", "caloria", "1\\,\\mathrm{cal}=4{,}184\\,\\frac{\\mathrm{kg}\\cdot \\mathrm{m}^{2}}{\\mathrm{s}^{2}}"),
    ("kWh", "quilowatt-hora", "1\\,\\mathrm{kWh}=3600000\\,\\frac{\\mathrm{kg}\\cdot \\mathrm{m}^{2}}{\\mathrm{s}^{2}}"),
    ("mA", "miliampère", "1\\,\\mathrm{mA}=0{,}001\\,\\mathrm{A}"),
    ("in", "polegada", "1\\,\\mathrm{in}=0{,}0254\\,\\mathrm{m}"),
    ("bar", "bar", "1\\,\\mathrm{bar}=100000\\,\\frac{\\mathrm{kg}}{\\mathrm{m}\\cdot \\mathrm{s}^{2}}"),
])
def test_definicao_da_unidade_em_si(nome, titulo, definicao):
    i = ITENS[("unidade", nome)]
    assert (i["titulo"], i["definicao"]) == (titulo, definicao)


def test_nomes_em_portugues_e_sem_definicao_circular():
    assert ITENS[("unidade", "kΩ")]["titulo"] == "quilo-ohm"
    assert ITENS[("unidade", "m")]["definicao"] is None  # unidade de base
    assert ITENS[("unidade", "°")]["definicao"] == "1\\,\\mathrm{\\degree}=0{,}01745329252"
    unidades = [i for i in catalogo() if i["tipo"] == "unidade"]
    assert all(i["titulo"] and i["titulo"] != i["nome"] or i["nome"] in ("bar", "mol", "kmol") for i in unidades), \
        [i["nome"] for i in unidades if i["titulo"] == i["nome"]]
    assert all(i["descricao"] for i in catalogo() if i["tipo"] != "constante")


def test_apelidos_em_portugues_encontram_a_funcao():
    assert "sen" in ITENS[("funcao", "sin")]["busca"] and ITENS[("funcao", "sin")]["inserir"] == "\\sin\\left(#0\\right)"
    assert ITENS[("funcao", "asin")]["inserir"].startswith("\\arcsin")


_M = "\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}"
MATRIZ_ARGS = {"det": _M, "traço": _M, "posto": _M, "norma": _M, "linhas": _M, "colunas": _M, "autovalores": _M,
               "transposta": _M, "inversa": _M, "identidade": "2", "aumentar": f"{_M};{_M}", "empilhar": f"{_M};{_M}",
               "submatriz": f"{_M};1;1;1;2", "polar": "2;1"}
# sistemas, raízes e estatística recebem vetores
_V = "\\begin{bmatrix}1\\\\2\\\\2\\\\4\\end{bmatrix}"
_W = "\\begin{bmatrix}2\\\\3\\\\5\\\\9\\end{bmatrix}"
MATRIZ_ARGS.update({"resolverlin": f"{_M};\\begin{{bmatrix}}1\\\\2\\end{{bmatrix}}", "raizes": "x^2-1;x", "isolar": "4=2\\cdot x;x",
                    "quartil": f"{_V};1", "percentil": f"{_V};0{{,}}5", "correlacao": f"{_V};{_W}",
                    "regressao": f"{_V};{_W}", "ajusteparabola": f"{_V};{_W}", "ajusteexp": f"{_V};{_W}", **{n: _V for n in ("media", "mediana", "moda", "soma", "desvio",
                                                                 "desviop", "variancia", "variancap")}})


_T = '\\text{"Viga"}'
TEXTO_ARGS = {"juntar": f"{_T};{_T}", "comprimento": _T, "maiusculas": _T, "minusculas": _T,
              "trocar": f'{_T};\\text{{"V"}};\\text{{"v"}}', "texto": "2{,}5;1", "numero": '\\text{"4,7"}'}


def test_tudo_que_o_catalogo_insere_o_motor_calcula():
    # o que entra na fórmula pelo autocompletar tem de ser aceito (os espaços #0/#? viram números)
    casos = []
    for i in catalogo():
        x = i["inserir"]
        if i["tipo"] == "unidade":
            casos.append("2" + x + "=")
        elif i["tipo"] == "funcao":
            if i["nome"] in ("sum", "prod"):
                casos.append(x.replace("#?=#?", "k=1").replace("^{#?}#?", "^{3}k") + "=")
            elif i["nome"] in ("se", "derivada", "integral", "resolver", "matriz"):
                continue  # a condição pede comparação; coberta pela paleta (test_paleta.py); matriz pede f(i; j)
            elif i["nome"] == "lim":  # o lim pede o nome da variável embaixo
                casos.append(x.replace("#?\\to #?", "x\\to 2").replace("#?", "x^{2}") + "=")
            elif i["nome"] in TEXTO_ARGS:  # as de texto recebem texto
                casos.append(x.replace("#0", TEXTO_ARGS[i["nome"]]) + "=")
            elif i["nome"] in MATRIZ_ARGS:  # as de matriz recebem uma matriz
                casos.append(x.replace("#0", MATRIZ_ARGS[i["nome"]]) + "=")
            else:
                dois = i["nome"] in ("root", "mod", "atan2", "round", "max", "min", "gcd", "lcm", "div", "hypot",
                                     "mround", "nCr", "nPr", "Jn", "Yn")
                arg = {"atanh": "0{,}5", "asech": "0{,}5", "acoth": "2", "acosh": "2", "asec": "2", "acsc": "2"}.get(i["nome"], "1")
                par = "2;1" if i["nome"] in ("nCr", "nPr") else "1;2"  # k não passa de n
                casos.append(x.replace("#0", par if dois and "#?" not in x else arg).replace("#?", "2") + "=")
        else:  # desde o, i e j sozinhos dão resultado complexo
            casos.append(x + "=")
    trab = Trabalhadores()
    try:
        r = calcular_regioes_latex([{"id": f"r{k}", "x": 20, "y": 20 + 10 * k, "latex": c} for k, c in enumerate(casos)],
                                   PRAZO_PADRAO, trab)
    finally:
        trab.fechar()
    ruins = [(c, b.get("erro")) for c, b in zip(casos, r["blocos"]) if b.get("erro")]
    assert ruins == []


def test_pelo_modo_servir():
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120,
                       input=b'{"id": 3, "catalogo": true}\n')
    r = json.loads(p.stdout.decode("utf-8").splitlines()[0])
    assert r["id"] == 3 and len(r["catalogo"]) > 150


def test_ajuda_pelo_modo_servir():
    # a Ajuda da janela recebe a mesma lista do agente (listar_funcoes e listar_unidades), sem pedir nível de IA
    from mc_motor.mcp.servidor import dados_funcoes, dados_unidades
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120,
                       input=b'{"id": 4, "ajuda": true}\n')
    r = json.loads(p.stdout.decode("utf-8").splitlines()[0])
    assert r["id"] == 4
    assert r["funcoes"] == json.loads(json.dumps(dados_funcoes(), ensure_ascii=False))
    assert r["unidades"] == json.loads(json.dumps(dados_unidades(), ensure_ascii=False))
    assert any(f["nome"] == "gcd" and f.get("exemplo") for f in r["funcoes"]["grupos"]["inteiros e combinatória"])
    assert any(u["nome"] == "m" for u in r["unidades"]["unidades"])


def test_a_ajuda_do_atan2_diz_a_ordem_do_motor():
    """O y vem primeiro: o ponto x = 0, y = 1 está a 90 graus."""
    from mc_motor.calculo import calcular_formulas
    assert FUNCOES["atan2"][1] == "atan2(y; x)"
    r = calcular_formulas([("a", "x := 0"), ("b", "y := 1"), ("c", "atan2(y; x) = [°]"), ("d", "atan2(-1; -1) = [°]")])
    assert [q.valor for q in r[2:]] == ["90", "-135"]
