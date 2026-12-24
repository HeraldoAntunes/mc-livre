# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""arquivo .mcl, gravação canônica, ida e volta, bloco
desconhecido guardado, gravação atômica (inclusive com o processo morto no meio)."""
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

from mc_motor.formato import canonico, folha_para_texto, gravar_atomico, texto_para_folha

EXEMPLOS = sorted((Path(__file__).resolve().parents[1] / "exemplos").glob("*.mcl"))
MOTOR = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("arquivo", EXEMPLOS, ids=[a.name for a in EXEMPLOS])
def test_exemplos_ida_e_volta(arquivo):
    texto = arquivo.read_text(encoding="utf-8")
    c = canonico(texto)
    assert canonico(c) == c, "gravar duas vezes a mesma folha dá o mesmo texto"
    assert texto_para_folha(c) == texto_para_folha(texto)


def test_a_ordem_do_arquivo_vira_a_ordem_da_posicao():
    texto = ("mc-livre 1\n::: formula {id=b x=20 y=40}\ny := x*2\n:::\n::: formula {id=a x=20 y=20}\nx := 1\n:::\n")
    c = canonico(texto)
    assert c.index("{id=a") < c.index("{id=b")


def test_chave_e_bloco_desconhecidos_sao_guardados():
    texto = ("mc-livre 1\ntitulo: T\ncor_de_fundo: creme\n\n"
             "::: formula {id=a x=20 y=20 estilo=negrito}\nx := 1\n:::\n"
             "::: grafico_3d {id=g9}\nqualquer coisa\n:::\n::: lixeira\n::: formula {id=z}\n:::\n")
    c = canonico(texto)
    assert "cor_de_fundo: creme" in c and "estilo=negrito" in c and "::: grafico_3d {id=g9}" in c
    assert "qualquer coisa" in c
    assert canonico(c) == c


def test_resultados_sao_ignorados_na_leitura():
    texto = "mc-livre 1\n::: formula {id=a x=20 y=20}\nx := 1\n:::\n::: resultados\nx = 999\n:::\n"
    assert "resultados" not in canonico(texto)


def test_formula_que_o_motor_nao_entende_nao_se_perde():
    folha = {"titulo": "", "papel": "A4", "orientacao": "retrato",
             "regioes": [{"id": "r1", "tipo": "formula", "pagina": 1, "x": 20, "y": 20, "w": 40, "h": 10,
                          "conteudo": r"\frac{\placeholder{}}{2}"}]}
    texto = folha_para_texto(folha)
    assert 'latex="\\\\frac{\\\\placeholder{}}{2}"' in texto
    assert texto_para_folha(texto)["regioes"][0]["conteudo"] == r"\frac{\placeholder{}}{2}"


def test_texto_com_linha_que_parece_fim_de_bloco():
    folha = {"regioes": [{"id": "t1", "tipo": "texto", "pagina": 2, "x": 20, "y": 30, "w": 60, "h": 10,
                          "conteudo": "linha 1\n:::\n::: formula {id=x}\nfim"}]}
    texto = folha_para_texto(folha)
    volta = texto_para_folha(texto)
    assert volta["regioes"][0]["conteudo"] == "linha 1\n:::\n::: formula {id=x}\nfim"
    assert volta["regioes"][0]["pagina"] == 2


def test_formula_vai_como_linear_e_volta_como_latex():
    folha = {"regioes": [{"id": "r1", "tipo": "formula", "pagina": 1, "x": 20, "y": 20, "w": 40, "h": 10,
                          "conteudo": r"R_1:=4{,}7\left\lbrack k\Omega\right\rbrack ", "legenda": "resistor de cima"}]}
    texto = folha_para_texto(folha)
    assert "R_1 := 4,7 [kΩ]" in texto and 'legenda="resistor de cima"' in texto
    assert texto_para_folha(texto)["regioes"][0]["conteudo"] == r"R_1:=4{,}7\left\lbrack \mathrm{k\Omega}\right\rbrack "


_LATEX = [r"x:=2", r"y:=\frac{x}{4}", r"V_s=\left\lbrack mV\right\rbrack ", r"\sin\left(30\degree\right)=",
          r"a:=\sqrt{b}+c^{2}", r"f\left(t\right):=t!", r"z:=\left(1+2\right)\cdot3", r"\frac{\placeholder{}}{3}"]


@pytest.mark.parametrize("semente", range(40))
def test_folhas_sorteadas(semente):
    r = random.Random(semente)
    regioes = []
    for i in range(r.randint(0, 12)):
        tipo = r.choice(["formula", "formula", "texto"])
        regioes.append({"id": f"r{i}", "tipo": tipo, "pagina": r.randint(1, 3), "x": r.randint(3, 38) * 5,
                        "y": r.randint(3, 55) * 5 + r.choice([0, 0.5, 1.2]), "w": r.choice([40, 52.3]),
                        "h": r.choice([10, 12.5]),
                        "conteudo": r.choice(_LATEX) if tipo == "formula" else r.choice(["", "Título", "a \"b\" {c}"])})
    folha = {"titulo": r.choice(["", "Memorial sintético"]), "papel": r.choice(["A4", "Carta"]),
             "orientacao": r.choice(["retrato", "paisagem"]), "regioes": regioes}
    texto = folha_para_texto(folha)
    assert folha_para_texto(texto_para_folha(texto)) == texto


def test_gravacao_atomica(tmp_path):
    alvo = tmp_path / "m.mcl"
    gravar_atomico(alvo, "mc-livre 1\n")
    gravar_atomico(alvo, "mc-livre 1\ntitulo: novo\n")
    assert alvo.read_text(encoding="utf-8") == "mc-livre 1\ntitulo: novo\n"
    assert [p.name for p in tmp_path.iterdir()] == ["m.mcl"], "nada de temporário sobrando"


def test_a09_processo_morto_no_meio_da_gravacao_nao_corrompe(tmp_path):
    alvo = tmp_path / "m.mcl"
    antigo = "mc-livre 1\ntitulo: antigo\n"
    alvo.write_text(antigo, encoding="utf-8")
    novo = "mc-livre 1\ntitulo: novo\n" + "::: texto {id=t x=20 y=20}\n" + ("x" * 1000 + "\n") * 40000 + ":::\n"
    codigo = ("import sys; from mc_motor.formato import gravar_atomico; "
              "gravar_atomico(sys.argv[1], sys.stdin.read())")
    for espera in (0.05, 0.2, 0.5):
        p = subprocess.Popen([sys.executable, "-c", codigo, str(alvo)], stdin=subprocess.PIPE, cwd=MOTOR)
        try:
            p.stdin.write(novo.encode("utf-8"))
            p.stdin.close()
        except OSError:
            pass
        try:
            p.wait(espera)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        conteudo = alvo.read_text(encoding="utf-8")
        assert conteudo in (antigo, novo), "o arquivo é o antigo inteiro ou o novo inteiro, nunca meio"
        alvo.write_text(antigo, encoding="utf-8")


def test_servir_abre_e_salva():
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         cwd=MOTOR)
    try:
        texto = (MOTOR / "exemplos" / "divisor.mcl").read_text(encoding="utf-8")
        p.stdin.write(json.dumps({"id": 1, "abrir": texto}).encode("utf-8") + b"\n")
        p.stdin.flush()
        folha = json.loads(p.stdout.readline())["folha"]
        p.stdin.write(json.dumps({"id": 2, "salvar": folha}).encode("utf-8") + b"\n")
        p.stdin.flush()
        assert json.loads(p.stdout.readline())["texto"] == canonico(texto)
        p.stdin.write(json.dumps({"id": 3, "abrir": "nada"}).encode("utf-8") + b"\n")
        p.stdin.flush()
        assert "mc-livre 1" in json.loads(p.stdout.readline())["erro_arquivo"]
    finally:
        p.stdin.close()
        assert p.wait(15) == 0


# ---------- imagem ----------
import base64

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 200


def _folha_com_imagem(url, legenda="Figura 1"):
    return {"regioes": [{"id": "r1", "tipo": "formula", "pagina": 1, "x": 20, "y": 20, "w": 40, "h": 10, "conteudo": "x:=1"},
                        {"id": "r2", "tipo": "imagem", "pagina": 1, "x": 20, "y": 40, "w": 60, "h": 40, "conteudo": url,
                         "legenda": legenda}]}


def test_imagem_vai_para_anexo_no_fim_e_volta():
    url = "data:image/png;base64," + base64.b64encode(PNG).decode()
    texto = folha_para_texto(_folha_com_imagem(url))
    assert '::: imagem {id=r2 x=20 y=40 w=60 h=40 legenda="Figura 1" anexo=a_r2}' in texto
    assert texto.rstrip().endswith(":::") and texto.index("::: anexo {id=a_r2 tipo=png}") > texto.index("::: imagem")
    assert all(len(l) <= 76 for l in texto.split("::: anexo")[1].split("\n")[1:-2])
    volta = texto_para_folha(texto)
    assert volta["regioes"][1]["conteudo"] == url and volta["regioes"][1]["legenda"] == "Figura 1"
    assert volta["outros_blocos"] == []
    assert folha_para_texto(volta) == texto


@pytest.mark.parametrize("dados", [b"GIF89a....", b"<svg onload='alert(1)'/>", b"<svg><script>x</script></svg>",
                                   b"\x89PNG\r\n\x1a\n" + b"\x00" * (5 * 1024 * 1024 + 1)],
                         ids=["gif", "svg-onload", "svg-script", "png-grande"])
def test_imagem_recusada_nao_entra_no_arquivo(dados):
    url = "data:image/png;base64," + base64.b64encode(dados).decode()
    texto = folha_para_texto(_folha_com_imagem(url))
    assert "::: anexo" not in texto and "anexo=" not in texto


def test_endereco_de_fora_nao_vira_imagem():
    texto = folha_para_texto(_folha_com_imagem("https://exemplo.com/x.png"))
    assert "exemplo.com" not in texto and "::: anexo" not in texto


def test_svg_limpo_e_aceito():
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>'
    url = "data:image/svg+xml;base64," + base64.b64encode(svg).decode()
    assert "tipo=svg" in folha_para_texto(_folha_com_imagem(url))
