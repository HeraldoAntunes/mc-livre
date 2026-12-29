# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Mensagens vistas na folha. O motor conserva a distinção entre erro e aviso."""
import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.calculo import calcular_formulas


def folha(*formulas):
    return calcular_regioes_latex([{"id": str(i), "x": 10, "y": 10+30*i, "latex": f}
                                   for i, f in enumerate(formulas)], None)["blocos"]


@pytest.mark.parametrize("formula,trecho", [
    (r"2\cdot\cdot3=", "2^3"),
    (r"sen\left(30\cdot\degree\right)=", "30°"),
    (r"30*°=", "30°"),
    (r"\~a=", "~"),
    (r"R\$5+1=", "$"),
    (r"M:=\left[\frac{1}{2+1;3}\right]", "fração"),
    (r"v:=\left[1\,2\,3\right]", "[1; 2; 3]"),
    ("v:=[4 5 6]", "[4; 5; 6]"),
    (r"2\cdot\times 3=", "sinais"),
    (r"\misterio{3}=", "sinal"),
    (r"2 [\frac{3}{4}]=", "5 [m/s]"),
    (r"\%5=", "8%"),
])
def test_mensagem_de_leitura_sem_comandos(formula, trecho):
    r, = folha(formula)
    assert r["erro"] and r["erro_partes"]
    assert trecho in r["erro"] and "\\" not in r["erro"] and "((" not in r["erro"]


@pytest.mark.parametrize("formula,campo,trecho", [
    ("x(3)=", "erro", "x*(3)"),
    ("a(b+1)=", "erro", "a*(b + 1)"),
    (r"20\degree C=", "aviso", "20 [°C]"),
    (r"v:=\frac{36km}{h}", "aviso", "36 [km/h]"),
    ("36 km/h=", "aviso", "36 [km/h]"),
    ("raiz(3;27)=", "erro", "root(27; 3)"),
    ("asen(0,5)=", "aviso", "arcsen(0,5)"),
    ("acosen(0,5)=", "aviso", "arccos(0,5)"),
    ("atg(0,5)=", "aviso", "arctg(0,5)"),
    ("100 [Kwh]=", "aviso", "[kWh]"),
    ("2x3=", "aviso", "2*3"),
    ("2 x 3=", "aviso", "2*3"),
    ("vazao=", "aviso", "vazão"),
    ("V1=", "aviso", "V_1"),
    ("Tensão=", "aviso", "tensão"),
])
def test_dica_sem_aceitar_a_conta(formula, campo, trecho):
    r = folha("x:=5", "a:=3", "b:=4", "vazão:=6", "V_{1}:=7", "tensão:=8", formula)[-1]
    assert r["valor"] is None and r[campo] and trecho in r[campo]
    assert r[campo+"_partes"] and "\\" not in r[campo]


@pytest.mark.parametrize("numero", ["30", "(15+15)", "3,5"])
def test_tecla_ordinal_so_como_grau(numero):
    for caminho in (lambda t: folha(t)[0],
                    lambda t: calcular_formulas([("x", t)])[0].como_dict()):
        a, b = [caminho(f"sen({numero}{sinal})=") for sinal in ("º", "°")]
        assert a["numero"] is not None
        for campo in ("numero", "preciso", "valor", "unidade", "erro", "aviso"):
            assert a[campo] == b[campo]


def test_preserva_nomes_unidades_e_texto():
    a, b, c = folha("aº:=7", "aº=", "5 [ºC]=")
    assert a["numero"] == b["numero"] == 7
    assert not c["valor"] and "[°C]" in c["aviso"]
    assert folha("º=")[0]["aviso"]
    assert "º" in folha("foo1º=")[0]["linear"]
    assert "º" in folha("V_{1}º=")[0]["linear"]


@pytest.mark.parametrize("nome,numero", [("e",5), (r"\pi",3), ("pi",3)])
def test_nota_local_sem_propagar(nome, numero):
    a, b = folha(f"{nome}:={numero}", f"{nome}^2=")
    assert a["aviso"] and "daqui para baixo" in a["aviso"] and str(numero) in a["aviso"]
    assert a["aviso_partes"] and not a.get("selo")
    assert b["numero"] == numero**2 and not b["aviso"]


def test_sem_confundir_nomes_ou_sugerir_nomes_futuros():
    a, b, c, d, e = folha("vazao=", "vazão:=4", "vazao:=8", "vazao+vazão=", "i:=5")
    assert "vazão" not in a["aviso"] and not b["aviso"] and not c["aviso"]
    assert d["numero"] == 12 and not e["aviso"]


@pytest.mark.parametrize("definicao", ["e:=derivada(x^2;x;1)", r"\pi:=integral(x;x;0;2)"])
def test_nota_nao_tira_selo_da_definicao(definicao):
    a, = folha(definicao)
    assert a["valor"] == "2" and a["selo"] == "conferido"
    assert "daqui para baixo" in a["aviso"]


def test_a_raiz_com_indice_nao_adivinha_qual_e_o_indice():
    # raiz(27; 3) sugeria root(3; 27), a raiz de índice 27 de 3
    from mc_motor.calculo import calcular_formulas
    for b in calcular_formulas([("a", "raiz(27; 3) ="), ("b", "raiz(3; 27) =")]):
        assert b.valor is None and "root(número; índice)" in b.erro and "root(27; 3)" in b.erro and "root(3; 27)" not in b.erro
