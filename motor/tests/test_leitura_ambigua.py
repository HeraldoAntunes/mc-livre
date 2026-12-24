# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A tela lê a conta que está escrita. O que tem duas leituras é recusado com a explicação, e nunca escolhido em silêncio (22ª auditoria)."""
import random

import pytest

from mc_motor import escrita, latex, linear
from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import folha_para_texto, texto_para_folha

FISICA = ["d:=100", "dt:=4", "t:=2", "v_0:=10", "de:=3", "x:=0{,}5"]


def tela(*formulas):
    return calcular_regioes_latex([{"id": str(i), "x": 0, "y": 9 * i, "latex": t} for i, t in enumerate(formulas)], None)["blocos"][-1]


@pytest.mark.parametrize("tex, valor", [
    (r"\frac{d}{dt}-v_0=", "15"), (r"\frac{d}{dt}+5\cdot t=", "35"), (r"\frac{\frac{d}{dt}-v_0}{t}=", "7,5"), (r"v:=\frac{d}{dt}", "25"), (r"\frac{\mathit{d}}{dt}=", "25"), (r"\frac{\mathrm{d}}{\mathrm{d}t}t^2=", "4"),
    (r"\frac{\mathrm{d}}{\mathrm{dt}}t^2=", "4"), (r"\int_0^1de+x\,\mathrm{d}x=", "3,5"), (r"\int_0^1x\,dx+de=", "3,5"), (r"\cos x=", "0,8775825619"), (r"\cos2=", "-0,4161468365"),
    (r"\cos\frac{x}{2}=", "0,9689124217"), (r"2\cos x+1=", "2,755165124")])
def test_le_o_que_esta_escrito(tex, valor):
    assert tela(*FISICA, tex)["valor"] == valor


@pytest.mark.parametrize("tex, ensina", [
    (r"\int_0^1de+x\,dx=", "de pode ser o seu nome"), (r"\frac{\mathrm{d}}{\mathrm{d}t}-t^2=", "use parênteses"), (r"\cos2x=", "cos(2x) ou cos(2)·x"), (r"\cos 2\cdot x=", "cos(2x) ou cos(2)·x"), (r"\cos2\pi=", "cos(2π) ou cos(2)·π"), (r"\ln2x=", "ln(2x) ou ln(2)·x"),
    (r"\cos x/2L=", "cos(x)/2·L"),(r"\cos x/2=", "cos(x/2) ou cos(x)/2"), (r"\cos\pi\cdot x=", "cos(π·x) ou cos(π)·x"), (r"\cos2x\cdot t=", "cos(2x·t) ou cos(2)·x·t"), (r"sen2\cdot x=", "sen(2·x) ou sen(2)·x"), (r"\cos\frac{x}{2}\cdot t=", "cos(x/2·t) ou cos(x/2)·t"),
    (r"4\left\lbrack s\right\rbrack^3=", "4 [s^3] ou (4 [s])^3"), (r"4\left\lbrack\frac{m}{s}\right\rbrack^{-1}=", "4 [(m/s)^(-1)] ou (4 [m/s])^(-1)"), (r"5\%^3=", "(5%)^3"),
    (r"\sin x\cos x=", "sen(x)·cos(x) ou sen(x·cos(x))"), ("sen2x=", "sen(2x) ou sen(2)·x"), (r"sen30\degree=", "sen(30°)"), ("senx=", "sen(x)"), (r"5\left\lbrack m\right\rbrack^2=", "5 [m^2] ou (5 [m])^2"), (r"5\%^2=", "(5%)^2"), (r"5\degree^2=", "(5°)^2"), ("2^{3=}", "saia com a seta"),
    ("10:=2=", "use /")])
def test_recusa_e_ensina(tex, ensina):
    r = tela(*FISICA, tex)
    assert r["valor"] is None and ensina in (r["erro"] or r["aviso"]), r


DE_LIVRO = [  # a fórmula como está no livro, os valores e o resultado, com o ângulo em radiano; o texto é o que ela quer dizer
    (r"F\cdot\cos\theta\cdot d", "F*cos(θ)*d"), (r"m\cdot g\cdot\sin\theta\cdot d", "m*g*sin(θ)*d"), (r"N\cdot B\cdot A\cdot\omega\cdot\sin\omega\cdot t", "N*B*A*ω*sin(ω)*t"), (r"P\cdot L\cdot\cos\theta\cdot\frac{d}{2}", "P*L*cos(θ)*d/2"),
    (r"n\cdot R\cdot T\cdot\ln V\cdot2", "n*R*T*ln(V)*2"), (r"\frac{1}{2}\cdot a\cdot b\cdot\sin\theta\cdot h", "1/2*a*b*sin(θ)*h"), (r"F\cdot\cos30\degree\cdot d", "F*cos(30°)*d"),
    (r"\frac{v^2\cdot\sin\theta\cdot\cos\theta}{g}", "(v^2*sin(θ)*cos(θ))/g"), (r"T\cdot\sin\theta-m\cdot g", "T*sin(θ)-m*g"), (r"V\cdot I\cdot\cos\varphi\cdot\sqrt{3}", "V*I*cos(φ)*sqrt(3)"), (r"A\cdot\exp t\cdot\cos\omega", "A*exp(t)*cos(ω)"),
    (r"\tan\theta\cdot b+h", "tan(θ)*b+h"), (r"b\cdot\ln x^2\cdot h", "b*ln(x^2)*h"), (r"F\cdot\cos\theta\times d", "F*cos(θ)×d"), (r"\sin v_1\cdot d", "sin(v_1)*d")]
VALORES = ["F := 10", "θ := 0,5", "d := 3", "m := 2", "g := 9,81", "N := 50", "B := 0,2", "A := 0,1", "ω := 4", "t := 1,5", "P := 7", "L := 6", "n := 2", "R := 8,314", "T := 300", "V := 5", "a := 3", "b := 4", "h := 2", "I := 8", "φ := 0,3", "v := 20",
           "x := 2", "v_1 := 0,7"]


@pytest.mark.parametrize("tex, texto", DE_LIVRO)
def test_formula_de_livro_com_a_funcao_no_meio_do_produto(tex, texto):
    from mc_motor import linear as L
    folha = [escrita.latex(L.ler_formula(v)) for v in VALORES]
    r, certo = tela(*folha, tex + "="), calcular_formulas([(str(i), v) for i, v in enumerate([*VALORES, texto + " ="])])[-1]
    assert r["valor"] and r["valor"] == certo.valor and escrita.linear(L.ler_formula(r["linear"])) == escrita.linear(L.ler_formula(texto + " =")), (r, certo)


@pytest.mark.parametrize("tex, texto", [(r"x\cdot sen\:t\cdot d=", "x*sin(t)*d ="), (r"sen\:t=", "sin(t) ="), (r"tg\:t\cdot x=", "tan(t)*x ="), (r"raiz\:x\cdot t=", "sqrt(x)*t ="), (r"sen\:t\cdot sen\:x=", "sin(t)*sin(x) =")])
def test_a_funcao_em_portugues_com_espaco_vale_como_cos(tex, texto):
    from mc_motor import linear as L
    assert escrita.linear(latex.ler_latex(tex)) == escrita.linear(L.ler_formula(texto))
    assert "sen(2x) ou sen(2)·x" in tela(*FISICA, r"sen\:2x=")["erro"]


def test_o_nome_da_folha_ganha_da_funcao():
    assert escrita.linear(latex.ler_latex(r"sen\:t=", {"sent", "sen", "t"})) == "sent ="


def test_d_com_dt_sem_valor():
    """Só um dos dois tem valor: a tela não escolhe. Nenhum tem: só a derivada faz sentido."""
    assert "pode ser a derivada" in tela("d:=100", "t:=2", r"\frac{d}{dt}t^2=")["erro"]
    assert tela("t:=2", r"\frac{d}{dt}t^2=")["valor"] == "4"
    assert tela(r"f\left(d;dt\right):=\frac{d}{dt}", r"f\left(6;3\right)=")["valor"] == "2"  # os parâmetros também são nomes


def test_a_integral_de_dentro_acha_o_seu_dx():
    no = latex.ler_latex(r"\int_0^1\int_0^1de\cdot x\,\mathrm{d}x\,\mathrm{d}y=", {"de"})  # calcular leva 7 s, perto do prazo com o computador ocupado
    assert escrita.linear(no) == "integral(integral(de * x; x; 0; 1); y; 0; 1) ="


def test_com_unidade():
    r = tela(r"d:=100\left\lbrack km\right\rbrack", r"dt:=2\left\lbrack h\right\rbrack", r"v_0:=40\left\lbrack\frac{km}{h}\right\rbrack", r"\frac{d}{dt}-v_0=")
    assert (r["valor"], r["unidade"]) == ("2,777777778", "m/s")


@pytest.mark.parametrize("texto", ["5 [m]^2 =", "5%^2 =", "30°^2 =", "5%^3 =", "4 [s]^(1/2) ="])
def test_no_texto_a_mesma_recusa(texto):
    assert "deixa dúvida" in calcular_formulas([("a", texto)])[0].erro


def test_o_nome_guardado_com_unidade_nao_muda():
    assert [(r.valor, r.unidade) for r in calcular_formulas([("a", "x := 5 [m]"), ("b", "x^2 ="), ("c", "(5 [m])^2 ="), ("d", "5 [m^2] ="), ("e", "sen2 := 3"), ("f", "2*sen2 =")])[1:]] == [
        ("25", "m^2"), ("25", "m^2"), ("5", "m^2"), ("3", None), ("6", None)]


GRUPOS = [["d", "dt", "t", "v_0"], ["d", "dx", "x", "de"], ["de", "d", "e", "x"], ["dx", "dy", "x", "y"], ["i", "in", "l", "lim"], ["d", "ddx", "dx", "x"], ["min", "mu", "m", "sen"], ["pi", "pi2", "d", "dpi"], ["ln", "cos", "sum", "int"]]


def _conta(r, fundo, vs):
    if fundo <= 0:
        return r.choice([*vs, "2", "0,5"])
    def a():
        return _conta(r, fundo - 1 - r.randint(0, 1), vs)
    v, w = r.choice(vs), r.choice(vs)
    return r.choice([lambda: f"({a()})/({a()})", lambda: f"{v}/{w}", lambda: f"{v}/{w}-{a()}", lambda: f"{a()}+{a()}", lambda: f"({a()})*({a()})", lambda: f"({a()})^2", lambda: f"-{v}", lambda: f"({a()})%", lambda: f"({a()})/2 [m]/(1 [m])",
                     lambda: f"integral({_conta(r, 0, vs)}+{w}/{v}; {w}; 0; 1)", lambda: f"derivada({a()}; {v}; {v})", lambda: f"sum({v}; 1; 3; {a()})", lambda: f"raiz(({a()})^2)"])()


@pytest.mark.parametrize("semente", range(18))
def test_nomes_dificeis_a_janela_da_o_numero_do_agente(semente):
    """Do texto para a tela e de volta, a mesma fórmula; e o agente, que lê o texto, e a janela, que lê a tela, dão o mesmo. Metade dos nomes fica sem valor de propósito."""
    r = random.Random(semente)
    vs = GRUPOS[semente % len(GRUPOS)]
    linhas = [f"{v} := {r.choice(['3', '4', '2,5'])}" for v in vs if semente % 2 or r.random() < 0.5]
    linhas += [escrita.linear(linear.ler_formula(f"{_conta(r, 2, vs)} =")) for _ in range(12)]
    texto = "mc-livre 1\n" + "".join(f"\n::: formula {{id=r{k} x=20 y={20 * k + 10} w=40 h=10}}\n{t}\n:::\n" for k, t in enumerate(linhas))
    folha = texto_para_folha(texto)
    assert [b.conteudo for b in ler_texto(folha_para_texto(folha)).blocos if b.tipo == "formula"] == linhas
    agente = calcular_memorial(ler_texto(texto))["blocos"]
    janela = calcular_regioes_latex([{"id": q["id"], "x": q["x"], "y": q["y"], "latex": q["conteudo"]} for q in folha["regioes"]], None)["blocos"]
    def tempo(b):  # a conta que passa do prazo com o computador ocupado não diz nada sobre a leitura
        return "tempo" in (b["erro"] or "") or b.get("selo") == "inconclusivo"
    pares = [(a, j) for a, j in zip(agente, janela, strict=True) if not tempo(a) and not tempo(j)]
    assert len(pares) >= len(linhas) - 3
    assert [(a["valor"], a["unidade"], a.get("selo")) for a, _j in pares] == [(j["valor"], j["unidade"], j.get("selo")) for _a, j in pares]


def test_a_escrita_marca_a_divisao_e_a_derivada():
    divisao, derivada = (escrita.expr_latex(linear.ler_expressao(t)) for t in ("d/dt", "derivada(t; t; t)"))
    assert divisao == r"\frac{\mathit{d}}{dt}" and derivada == r"\frac{\mathrm{d}}{\mathrm{d}t}t"
    assert latex.ler_expressao_latex(divisao) == linear.ler_expressao("d/dt")


def test_formula_que_voltaria_diferente_nao_e_gravada_calada(monkeypatch):
    texto = "mc-livre 1\n\n::: formula {id=a x=20 y=20 w=40 h=10}\nd / dt =\n:::\n"
    assert "somente_leitura" not in texto_para_folha(texto)
    original = escrita.latex
    monkeypatch.setattr(escrita, "latex", lambda no: original(no).replace("mathit", "mathrm"))  # como a rc.22 escrevia
    folha = texto_para_folha(texto)
    assert folha["somente_leitura"] is True and "d / dt" in folha["motivo_somente_leitura"]
    with pytest.raises(ValueError):
        folha_para_texto(folha)


def test_folha_antiga_com_unidade_ao_quadrado_abre_e_guarda_o_texto():
    texto = "mc-livre 1\n\n::: formula {id=a x=20 y=20 w=40 h=10}\n5 [m]^2 =\n:::\n"
    folha = texto_para_folha(texto)
    assert latex.texto_cru(folha["regioes"][0]["conteudo"]) == "5 [m]^2 =" and "somente_leitura" not in folha
    assert "5 [m]^2 =" in folha_para_texto(folha)
    assert "deixa dúvida" in calcular_memorial(ler_texto(texto))["blocos"][0]["erro"]
