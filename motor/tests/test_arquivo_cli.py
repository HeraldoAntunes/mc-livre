# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Arquivo .mcl (o mínimo) e a linha de comando `mc-motor calcular`."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from mc_motor.arquivo import ArquivoInvalido, ler_texto

EXEMPLO = Path(__file__).resolve().parent.parent / "exemplos" / "divisor-sem-unidades.mcl"


def test_le_cabecalho_blocos_e_atributos():
    m = ler_texto('mc-livre 1\ntitulo: Teste\n\n::: formula {id=b2 x=20 y=40 legenda="tensão \\"de\\" saída"}\n'
                  'x := 1\n:::\n::: texto {id=t1}\n# Título\n:::\n::: novo_tipo\nguardado\n:::\n')
    assert m.versao == 1 and m.cabecalho == {"titulo": "Teste"}
    assert [b.tipo for b in m.blocos] == ["formula", "texto", "novo_tipo"]
    assert m.blocos[0].atributos == {"id": "b2", "x": "20", "y": "40", "legenda": 'tensão "de" saída'}
    assert m.blocos[2].conteudo == "guardado"


@pytest.mark.parametrize("texto", ["titulo: x\n", "mc-livre 1\n::: formula\nx := 1\n", "mc-livre 1\nsolto\n"])
def test_arquivo_invalido(texto):
    with pytest.raises(ArquivoInvalido):
        ler_texto(texto)


def _rodar(*args, entrada=None):
    return subprocess.run([sys.executable, "-m", "mc_motor", *args], input=entrada, capture_output=True)


def test_linha_de_comando_calcula_o_exemplo():
    p = _rodar("calcular", str(EXEMPLO))
    assert p.returncode == 0, p.stderr.decode()
    dados = json.loads(p.stdout.decode("utf-8"))
    assert dados["erros"] == 0 and dados["avisos"] == 0
    valores = {b["id"]: b["valor"] for b in dados["blocos"]}
    assert valores["b5"] == "3,836734694" and valores["b8"] == "4,307692308"


def test_linha_de_comando_pela_entrada_padrao():
    p = _rodar("calcular", "-", entrada="mc-livre 1\n::: formula {id=a x=10 y=10}\nx := 2\n:::\n"
               "::: formula {id=b x=10 y=20}\ny =\n:::\n".encode("utf-8"))
    dados = json.loads(p.stdout.decode("utf-8"))
    assert p.returncode == 0
    assert dados["blocos"][1]["aviso"] == "y ainda não foi definido acima"


def test_linha_de_comando_arquivo_ruim():
    p = _rodar("calcular", "-", entrada=b"nada disso")
    assert p.returncode == 1
    assert "mc-livre 1" in json.loads(p.stdout.decode("utf-8"))["erro_arquivo"]
    assert _rodar("calcular").returncode == 2


def test_ordem_vem_da_posicao_e_nao_do_arquivo():
    from mc_motor.cli import calcular_memorial
    m = ler_texto("mc-livre 1\n"
                  "::: formula {id=c x=20 y=30 h=5}\nz := x*3\n:::\n"
                  "::: formula {id=a x=20 y=10}\nx := 2\n:::\n"
                  "::: formula {id=d x=60 y=31,5}\nw := z + 1\n:::\n"   # topo a menos de 2,5 mm: mesma altura
                  "::: formula {id=b x=60 y=10}\nx := 5\n:::\n"
                  "::: formula {id=e}\nx := 9\n:::\n")
    r = {b["id"]: b for b in calcular_memorial(m)["blocos"]}
    assert r["c"]["valor"] == "15" and r["d"]["valor"] == "16"
    assert r["b"]["nome_interno"] == "x__2"
    assert r["e"]["erro"] == "região sem posição (x e y em mm)"


# ---------- prazo por cálculo ----------

def test_regiao_lenta_demora_demais_e_as_outras_calculam():
    import time
    from mc_motor.prazo import calcular_com_prazo
    inicio = time.monotonic()
    r = calcular_com_prazo([("a", "x := 2"), ("lenta", "y := 3^(10^8)"), ("b", "z := x + 1"), ("c", "w := y + 1"),
                            ("d", "z =")], prazo=2)
    gasto = time.monotonic() - inicio
    por_id = {q.id: q for q in r}
    assert por_id["lenta"].erro == "cálculo demorou demais"
    assert por_id["a"].valor == "2" and por_id["b"].valor == "3" and por_id["d"].valor == "3"
    assert por_id["c"].aviso == "y não pôde ser calculado (região lenta)"
    assert gasto < 30, f"levou {gasto:.0f} s"


def test_sem_regiao_lenta_o_prazo_da_o_mesmo_resultado():
    from mc_motor.calculo import calcular_formulas
    from mc_motor.prazo import calcular_com_prazo
    formulas = [("a", "x := 2"), ("b", "y := x/3"), ("c", "q + 1 ="), ("d", "y =")]
    assert [q.como_dict() for q in calcular_com_prazo(formulas, prazo=5)] == \
        [q.como_dict() for q in calcular_formulas(formulas)]


def test_linha_de_comando_com_prazo():
    entrada = ("mc-livre 1\n::: formula {id=a x=10 y=10}\nx := 3^(10^8)\n:::\n"
               "::: formula {id=b x=10 y=20}\n2 + 2 =\n:::\n").encode("utf-8")
    p = _rodar("calcular", "-", "--prazo", "2", entrada=entrada)
    dados = json.loads(p.stdout.decode("utf-8"))
    assert p.returncode == 0
    assert dados["blocos"][0]["erro"] == "cálculo demorou demais"
    assert dados["blocos"][1]["valor"] == "4"


def test_servir_fica_aberto_e_responde_cada_pedido():
    import time
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir", "--prazo", "5"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    try:
        def pedir(obj):
            p.stdin.write(json.dumps(obj).encode("utf-8") + b"\n")
            p.stdin.flush()
            return json.loads(p.stdout.readline().decode("utf-8"))

        memorial = "mc-livre 1\n::: formula {id=a x=10 y=10}\nx := 2\n:::\n::: formula {id=b x=10 y=20}\nx*3 =\n:::\n"
        r1 = pedir({"id": 1, "memorial": memorial})
        assert r1["id"] == 1 and r1["resultado"]["blocos"][1]["valor"] == "6"
        inicio = time.monotonic()
        r2 = pedir({"id": 2, "memorial": memorial.replace("x := 2", "x := 5")})
        assert r2["resultado"]["blocos"][1]["valor"] == "15"
        assert time.monotonic() - inicio < 1.5, "o segundo cálculo deve usar o trabalhador já aberto"
        assert pedir({"id": 3, "memorial": "nada"})["erro_arquivo"].startswith('a primeira linha')
        p.stdin.write(b"isto nao e json\n"); p.stdin.flush()
        assert json.loads(p.stdout.readline())["id"] is None
        assert pedir({"id": 4})["erro_arquivo"].startswith("o pedido")
    finally:
        p.stdin.close()
        assert p.wait(15) == 0


def test_regioes_em_latex_calculam_pela_posicao():
    from mc_motor.cli import calcular_regioes_latex
    r = calcular_regioes_latex([
        {"id": "c", "x": 10, "y": 30, "latex": r"V_s:=V_e\cdot\frac{R_2}{R_1+R_2}"},
        {"id": "a", "x": 10, "y": 10, "latex": r"V_e:=12"},
        {"id": "b", "x": 60, "y": 10, "latex": r"R_1:=10000"},
        {"id": "b2", "x": 110, "y": 10, "latex": r"R_2:=4700"},
        {"id": "d", "x": 10, "y": 40, "latex": r"V_s="},
        {"id": "e", "x": 10, "y": 50, "latex": r"\frac{\placeholder{}}{2}="},
        {"id": "f", "x": 10, "y": 60, "latex": r"10^{20}="},
    ], prazo=None)
    por_id = {b["id"]: b for b in r["blocos"]}
    assert [b["id"] for b in r["blocos"]] == ["a", "b", "b2", "c", "d", "e", "f"]
    assert por_id["c"]["linear"] == "V_s := V_e * R_2 / (R_1 + R_2)"
    assert por_id["d"]["valor"] == "3,836734694" and por_id["d"]["valor_latex"] == "3{,}836734694"
    assert por_id["e"]["erro"] == "há um lugar vazio na fórmula"
    assert por_id["f"]["valor_latex"] == r"1\cdot10^{20}"


def test_servir_recebe_regioes_em_latex():
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir", "--prazo", "5"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    try:
        pedido = {"id": 7, "regioes": [{"id": "a", "x": 0, "y": 0, "latex": "x:=2"},
                                       {"id": "b", "x": 0, "y": 10, "latex": r"\sum_{i=1}^{x}i^2="}]}
        p.stdin.write(json.dumps(pedido).encode("utf-8") + b"\n")
        p.stdin.flush()
        r = json.loads(p.stdout.readline().decode("utf-8"))
        assert r["id"] == 7 and r["resultado"]["blocos"][1]["valor"] == "5"
        p.stdin.write(b'{"id": 8, "regioes": [{"x": 1}]}\n')
        p.stdin.flush()
        assert json.loads(p.stdout.readline())["erro_arquivo"].startswith("cada região")
    finally:
        p.stdin.close()
        assert p.wait(15) == 0


def test_servir_lista_as_constantes():
    p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        p.stdin.write(b'{"id": 4, "constantes": true}\n')
        p.stdin.flush()
        lista = json.loads(p.stdout.readline())["constantes"]
        nomes = [c["nome"] for c in lista]
        assert nomes[:5] == ["π", "e", "i", "j", "c_0"] and len(nomes) == len(set(nomes)) == 58  # 4 matemáticas + 54 físicas
        assert {"g_n", "k_B", "q_e", "h_P", "ε_0", "μ_0", "G_N", "R_u", "F_a", "σ_SB", "p_atm"} <= set(nomes)
        # área, fonte e valor formatado (fração e expoente, não "kg*m^2/s")
        k = next(c for c in lista if c["nome"] == "k_B")
        assert (k["area"], k["fonte"]) == ("Físico-químicas", "exata")
        assert k["valor_latex"] == "1{,}380649\\cdot10^{-23}\\,\\frac{\\mathrm{J}}{\\mathrm{K}}"
    finally:
        p.stdin.close()
        assert p.wait(15) == 0
