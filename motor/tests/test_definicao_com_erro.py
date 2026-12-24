# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Uma definição com erro invalida o nome dali para baixo: o valor de antes não passa calado, e quem usa o nome diz de que região veio o erro."""
import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial, calcular_regioes_latex

# (escrita no arquivo, LaTeX do editor, como a conta de baixo usa o nome)
QUEBRADAS = [("m := 2+", "m:=2+", "m"), ("m := ", "m:=", "m"), ("m := 2 kg", "m:=2\\cdot", "m"), ("m := (2", "m:=\\left(2", "m"), ("m := 3 $ 2", "m:=3\\$2", "m"),
             ("m := 2+ ->", "m:=2+\\to", "m"), ("f(x) := x+", "f\\left(x\\right):=x+", "f(1)"), ("v_[2] := 3+", "v_{\\left\\lbrack 2\\right\\rbrack}:=3+", "v_[2]")]
ANTES = [("m := 5", "m:=5"), ("f(x) := 5*x", "f\\left(x\\right):=5\\cdot x"), ("v := [5 | 5]", "v:=\\begin{bmatrix}5\\\\5\\end{bmatrix}")]
EM_LATEX = {"m": "m=", "f(1)": "f\\left(1\\right)=", "v_[2]": "v_{\\left\\lbrack 2\\right\\rbrack}="}


def conferir(valor, erro, aviso):
    assert valor is None and "ruim" in (erro or aviso or ""), (valor, erro, aviso)


@pytest.mark.parametrize("texto, _latex, uso", QUEBRADAS, ids=[q[0] for q in QUEBRADAS])
def test_no_motor(texto, _latex, uso):
    r = calcular_formulas([*((f"a{k}", t) for k, (t, _l) in enumerate(ANTES)), ("ruim", texto), ("usa", f"{uso} =")])
    assert r[3].erro
    conferir(r[4].valor, r[4].erro, r[4].aviso)


@pytest.mark.parametrize("_texto, latex, uso", QUEBRADAS, ids=[q[0] for q in QUEBRADAS])
def test_pela_janela(_texto, latex, uso):
    linhas = [*((f"a{k}", t) for k, (_t, t) in enumerate(ANTES)), ("ruim", latex), ("usa", EM_LATEX[uso])]
    r = calcular_regioes_latex([{"id": i, "x": 0, "y": 20 * k, "latex": t} for k, (i, t) in enumerate(linhas)], None)["blocos"]
    assert r[3]["erro"]
    conferir(r[4]["valor"], r[4]["erro"], r[4]["aviso"])


def test_no_arquivo():
    blocos = "".join(f"\n::: formula {{id={i} x=20 y={20 * k} w=40 h=10}}\n{t}\n:::\n" for k, (i, t) in enumerate([("a", "m := 5"), ("ruim", "m := 2+"), ("usa", "2*m =")], 1))
    r = calcular_memorial(ler_texto("mc-livre 1\n" + blocos))["blocos"]
    conferir(r[2]["valor"], r[2]["erro"], r[2]["aviso"])


def test_definir_de_novo_conserta():
    r = calcular_formulas([("a", "m := 5"), ("ruim", "m := 2+"), ("b", "m := 7"), ("usa", "m =")])
    assert r[3].valor == "7"


def test_a_conta_que_nao_define_nao_invalida_nada():
    """`m + =` e a escrita livre têm erro ou não calculam, mas não mexem no m."""
    r = calcular_formulas([("a", "m := 5"), ("x", "m + ="), ("usa", "m =")])
    assert r[2].valor == "5"


@pytest.mark.parametrize("texto, nome", [("m := 2+", "m"), ("f(x+ := 2", "f"), ("v_[2+ := 3", "v"), ("α := 2+", "α"), ("I_C := 2+", "I_C"),
                                         ("2*m := 5", None), ("m n := 5", None), ("∞ := 5", None), ("m + =", None), ("", None), (":= 2", None)])
def test_nome_no_linear(texto, nome):
    from mc_motor.linear import nome_definido
    assert nome_definido(texto) == nome


@pytest.mark.parametrize("texto, nome", [("m:=2+", "m"), ("\\alpha:=2+", "α"), ("I_{C}:=2+", "I_C"), ("\\mathrm{massa}:=2+", "massa"), ("f\\left(x+\\right):=2", "f"),
                                         ("v_{\\left\\lbrack2+\\right\\rbrack}:=3", "v"), ("2\\cdot m:=5", None), ("\\infty:=5", None), (":=2", None), ("m+=", None)])
def test_nome_no_latex(texto, nome):
    from mc_motor.latex import nome_definido
    assert nome_definido(texto) == nome


def test_no_arquivo_gravado_pela_janela():
    """A janela grava a fórmula que o motor não lê no atributo latex, com o bloco vazio: quem abre pelo arquivo (o agente) recebe o mesmo."""
    from mc_motor.formato import folha_para_texto
    regioes = [{"id": i, "tipo": "formula", "pagina": 1, "x": 20, "y": 20 * k, "conteudo": t}
               for k, (i, t) in enumerate([("a", "m:=5"), ("ruim", "m:=2+"), ("usa", "m=")], 1)]
    r = calcular_memorial(ler_texto(folha_para_texto({"regioes": regioes})))["blocos"]
    assert r[1]["erro"]
    conferir(r[2]["valor"], r[2]["erro"], r[2]["aviso"])


def test_no_meio_do_texto():
    m = "mc-livre 1\n\n::: formula {id=a x=20 y=20 w=40 h=10}\nm := 5\n:::\n\n::: texto {id=t x=20 y=40 w=80 h=10}\nseja [m:=2+]{formula}\n:::\n" \
        "\n::: formula {id=usa x=20 y=60 w=40 h=10}\nm =\n:::\n"
    r = {b["id"]: b for b in calcular_memorial(ler_texto(m))["blocos"]}
    assert r["t~f1"]["erro"] and r["usa"]["valor"] is None and "t~f1" in r["usa"]["aviso"]


def test_com_prazo_e_desligada():
    linhas = [("a", "m:=5"), ("ruim", "m:=2+"), ("usa", "m=")]
    regioes = [{"id": i, "x": 0, "y": 20 * k, "latex": t} for k, (i, t) in enumerate(linhas)]
    r = calcular_regioes_latex(regioes, 15.0)["blocos"]
    conferir(r[2]["valor"], r[2]["erro"], r[2]["aviso"])
    regioes[1]["desligada"] = True  # desligada não define nada, nem invalida
    assert calcular_regioes_latex(regioes, None)["blocos"][2]["valor"] == "5"


def test_seta_e_grafico_tambem_dizem():
    r = calcular_formulas([("a", "m := 5"), ("ruim", "m := 2+"), ("seta", "2*m ->"), ("g", "variavel: x\nde: 0\nate: 1\ncurva: m*x", "grafico")])
    assert r[2].valor is None and "ruim" in r[2].aviso
    assert "ruim" in (r[3].erro or r[3].aviso or ""), r[3]


def test_erro_interno_na_definicao(monkeypatch):
    from mc_motor import calculo
    original = calculo.confirmar.regiao

    def quebra(no, *a):
        if getattr(no, "op", "") == "^":
            raise ValueError("x")
        return original(no, *a)
    monkeypatch.setattr(calculo.confirmar, "regiao", quebra)
    r = calcular_formulas([("a", "m := 5"), ("ruim", "m := 2^3"), ("usa", "m =")])
    assert r[1].erro
    conferir(r[2].valor, r[2].erro, r[2].aviso)
