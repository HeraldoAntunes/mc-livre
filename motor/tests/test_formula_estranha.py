# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Uma fórmula que o leitor não entende não derruba o motor nem leva a folha junto. `3 [m] =`, com um espaço antes do igual, derrubava: nada mais calculava nem salvava."""
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

from mc_motor import linear as L
from mc_motor.cli import calcular_regioes_latex
from mc_motor.formato import folha_para_texto
from mc_motor.latex import ler_latex, nome_definido

MOTOR = Path(__file__).resolve().parents[1]


def folha(*latex):
    return calcular_regioes_latex([{"id": str(i), "latex": t, "x": 10, "y": 10 + 10 * i} for i, t in enumerate(latex)], None)["blocos"]


@pytest.mark.parametrize("latex, valor", [(r"3\:\left\lbrack m\right\rbrack\:=", "3"), (r"2+3\:=", "5"), (r"2^3\:=", "8"), (r"x\:=", None), (r"x\::=5", "5"), (r"x\:\::=\:5", "5")])
def test_espaco_antes_do_igual(latex, valor):
    r = folha("F:=7", latex, "F=")
    assert r[2]["valor"] == "7" and r[1]["valor"] == valor, r[1]


def test_o_nome_antes_de_definir():
    assert nome_definido(r"x\:=") is None and nome_definido("x:=5") == "x" and nome_definido(r"x\::=5") == "x"


def test_a_folha_com_espaco_antes_do_igual_salva():
    texto = folha_para_texto({"cabecalho": {}, "regioes": [{"tipo": "formula", "id": "a", "x": 10, "y": 10, "conteudo": r"3\:\left\lbrack m\right\rbrack\:="}]})
    assert "3 [m] =" in texto


def test_o_nome_escrito_por_extenso_no_arquivo_continua_como_esta():
    """Quem troca theta por θ é a tela, ao digitar. Trocar na leitura mudaria a fórmula de um arquivo escrito à mão, e ele abriria só para leitura."""
    r = folha(r"mu:=60", r"mu=", r"\mu:=3", r"\mu=", r"mu=")
    assert [r[k]["valor"] for k in (1, 3, 4)] == ["60", "3", "60"]


@pytest.mark.parametrize("semente", range(8))
def test_nada_que_se_escreva_sai_com_erro_de_programa(semente):
    """Pedaços de fórmula em qualquer ordem: ou lê, ou recusa com ErroDeLeitura."""
    g = random.Random(semente)
    partes = [r"\:", "=", ":=", "\\", "{", "}", "[", "]", r"\left\lbrack", r"\right\rbrack", r"\left(", r"\right)", r"\frac", r"\frac12", "x", "3", "^", "_", r"\sqrt", r"\int_{0}^{1}", r"\mathrm{d}x", r"\theta", ",", ";", r"\cdot",
              r"\sum_{k=1}^{n}", "|", r"\text{a}", r"\placeholder{}", r"\begin{bmatrix}1&2\end{bmatrix}", r"\to", "!", r"\pm", "\"", ".", "%", r"\degree"]
    for _ in range(400):
        t = "".join(g.choice(partes) for _ in range(g.randint(1, 9)))
        nome_definido(t)
        try:
            ler_latex(t)
        except L.ErroDeLeitura:
            pass


def test_o_motor_continua_aberto_depois_de_um_pedido_ruim():
    pedidos = [{"id": 1, "regioes": [{"id": "a", "latex": r"3\:\left\lbrack m\right\rbrack\:=", "x": 1, "y": 1}]}, {"id": 2, "regioes": [{"id": "a", "latex": "1+1=", "x": {}, "y": []}]}, {"id": 3, "salvar": {"regioes": 5}},
               {"id": 4, "regioes": [{"id": "a", "latex": "2+3=", "x": 1, "y": 1}]}]
    p = subprocess.run([sys.executable, "-B", "-m", "mc_motor", "servir"], cwd=MOTOR, input="".join(json.dumps(q) + "\n" for q in pedidos).encode(), capture_output=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    linhas = [json.loads(x) for x in p.stdout.splitlines()]
    assert [q["id"] for q in linhas] == [1, 2, 3, 4] and linhas[0]["resultado"]["blocos"][0]["valor"] == "3" and linhas[3]["resultado"]["blocos"][0]["valor"] == "5"
