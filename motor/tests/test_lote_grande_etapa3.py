# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" o → simbólico, o lim e o texto como valor. O simbólico é conferido por equivalência no SymPy (simplificar, expandir,
fatorar) e derivando de volta (derivada e integral indefinida). Dados sintéticos."""
import time

import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import simbolico as S
from mc_motor.calculo import calcular_formulas, sem_pedido
from mc_motor.escrita import latex, linear
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.latex import ler_latex
from mc_motor.linear import ErroDeLeitura, Simbolica, Texto, ler_expressao, ler_formula
from mc_motor.textos import FUNCOES as TEXTO_FUNCOES


def _r(*formulas):
    return calcular_formulas([(f"r{k}", t, "formula", {}) for k, t in enumerate(formulas)])


def _ultimo(*formulas):
    return _r(*formulas)[-1]


def _sympy(texto: str):
    """O resultado do → (texto linear) de volta para o SymPy, com os nomes como símbolos."""
    return S._Conversor("simbolico").expr(ler_expressao(texto), C.Ambiente(), {})


def _simb(*formulas):
    r = _ultimo(*formulas)
    assert r.erro is None and r.aviso is None, (r.erro, r.aviso)
    assert r.tipo_valor == "simbolico" and r.valor_latex
    return r


x, y, a, b, n, t = sp.symbols("x y a b n t")


# ---------- leitura e escrita ----------

@pytest.mark.parametrize("texto", [
    "(a + b)^2 ->", "simplificar(sin(x)^2 + cos(x)^2) ->", "derivada(x^3; x; x) ->", "derivada(x^3; x) ->",
    "integral(x^2; x) ->", "integral(x^2; x; 0; 1) ->", "lim(sin(x) / x; x; 0) =", "lim((1 + 1 / n)^n; n; ∞) ->",
    "(lim(sin(x) / x; x; 0)) * 2 =", 't := "aço 1020"', 's := "aspa \\" e barra \\\\ no meio"',
    'se(t == "sim"; 1; 0) =', 'juntar("a"; "b; c") =', 'x := "·≤ fica como está"',
])
def test_ida_e_volta_linear_e_latex(texto):
    f = ler_formula(texto)
    assert linear(f) == texto
    assert ler_latex(latex(f)) == f
    assert ler_formula(linear(ler_latex(latex(f)))) == f


@pytest.mark.parametrize("lat, texto", [
    (r"x^{2}\to", "x^2 ->"), (r"x^{2}\rightarrow", "x^2 ->"), ("x^{2}→", "x^2 ->"),
    (r"\lim_{x\to 0}\frac{\sin x}{x}=", "lim(sin(x) / x; x; 0) ="),
    (r"\lim_{n\rightarrow\infty}\left(1+\frac{1}{n}\right)^{n}\to", "lim((1 + 1 / n)^n; n; ∞) ->"),
    (r"\lim_{x\to -\infty}e^{x}=", "lim(e^x; x; -∞) ="),
    (r"\int x^{2}\,\mathrm{d}x\to", "integral(x^2; x) ->"),
    (r"\int\cos\left(t\right)\,dt\to", "integral(cos(t); t) ->"),
    (r"\frac{\mathrm{d}}{\mathrm{d}x}x^{3}\to", "derivada(x^3; x; x) ->"),
    (r't:=\text{"aço"}', 't := "aço"'), (r't:=\text{“aço”}', 't := "aço"'),
    (r'\text{"50\% \{a\} \textbackslash{} \textquotedbl{}"}=', '"50% {a} \\\\ \\"" ='),
    (r'\text{e}', None),
])
def test_latex_de_fora(lat, texto):
    if texto is None:  # \text sem aspas continua sendo um nome (ou o "e" lógico), não um texto
        with pytest.raises(ErroDeLeitura):
            ler_latex(lat)
        return
    assert linear(ler_latex(lat)) == texto


def test_texto_no_latex_escapa_os_sinais():
    f = ler_formula('t := "a_b ^ c ~ d & e # f $ g"')
    assert latex(f) == (r't:=\text{"a\_b \textasciicircum{} c \textasciitilde{} d \& e \# f \$ g"}')
    assert ler_latex(latex(f)) == f


def test_erros_de_leitura():
    with pytest.raises(ErroDeLeitura, match="aspa do fim"):
        ler_formula('t := "sem fim')
    with pytest.raises(ErroDeLeitura, match="linha só"):
        ler_formula('t := "duas\nlinhas"')
    with pytest.raises(ErroDeLeitura, match="longo demais"):
        ler_formula('t := "' + "a" * 1001 + '"')
    with pytest.raises(ErroDeLeitura, match="→"):
        ler_formula("x + 1")  # sem :=, = nem →


def test_seta_e_texto_sao_pedidos():
    assert not sem_pedido("x^2 ->") and not sem_pedido("x^{2}\\to") and not sem_pedido("x→")
    assert sem_pedido("palavras soltas") and sem_pedido('"só um texto"')  # escrita livre continua livre
    assert _ultimo('"só um texto"').tipo == "livre"


def test_mcl_ida_e_volta_com_seta_e_texto():
    texto = ("mc-livre 1\ntitulo: Simbólico\n\n::: formula {id=b1 x=20 y=20 w=60 h=10}\nexpandir((a + b)^2) ->\n"
             ":::\n\n::: formula {id=b2 x=20 y=35 w=60 h=10}\nt := \"aço \\\"A\\\" 1020\"\n:::\n")
    assert canonico(canonico(texto)) == canonico(texto)
    folha = texto_para_folha(texto)
    lats = [r["conteudo"] for r in folha["regioes"]]
    assert lats[0].endswith("\\to ") and '\\text{"aço \\textquotedbl{}A\\textquotedbl{} 1020"}' in lats[1]
    assert "expandir((a + b)^2) ->" in folha_para_texto(folha)
    assert 't := "aço \\"A\\" 1020"' in folha_para_texto(folha)


# ---------- simplificar, expandir e fatorar, conferidos por equivalência ----------

@pytest.mark.parametrize("entrada, original", [
    ("sin(x)^2 + cos(x)^2", sp.Integer(1)),
    ("(x^2 - 1) / (x - 1)", x + 1),
    ("2 * sin(x) * cos(x)", sp.sin(2 * x)),
    ("(a + b)^2 - a^2 - b^2", 2 * a * b),
    ("e^(ln(x))", x),
])
def test_simplificar(entrada, original):
    r = _simb(f"simplificar({entrada}) ->")
    assert sp.simplify(_sympy(r.valor) - original) == 0
    assert sp.count_ops(_sympy(r.valor)) <= sp.count_ops(_sympy(entrada))


@pytest.mark.parametrize("entrada", ["(a + b)^2", "(x - 1) * (x + 2) * (x - 3)", "(2 * x + y)^3", "x * (x + 1)^2"])
def test_expandir(entrada):
    r = _simb(f"expandir({entrada}) ->")
    e = _sympy(r.valor)
    assert sp.simplify(e - _sympy(entrada)) == 0
    assert e == sp.expand(e)  # já está aberto: sem parênteses de soma vezes soma
    assert e.is_Add


@pytest.mark.parametrize("entrada", ["x^2 - 1", "x^3 - 6 * x^2 + 11 * x - 6", "a^2 + 2 * a * b + b^2", "2 * x^2 + 4 * x"])
def test_fatorar(entrada):
    r = _simb(f"fatorar({entrada}) ->")
    e = _sympy(r.valor)
    assert sp.simplify(e - _sympy(entrada)) == 0
    assert e.is_Mul or e.is_Pow


def test_seta_sem_funcao_mostra_a_expressao():
    # o → sem função mostra a expressão com os valores (aqui não há nenhum); expandir abre a conta
    assert _simb("(a + b)^2 - a^2 ->").valor == "-a^2 + (a + b)^2"
    assert _simb("expandir((a + b)^2 - a^2) ->").valor == "2 * a * b + b^2"
    assert _simb("π * x ->").valor_latex == "\\pi\\cdot x"
    assert _simb("e^x ->").valor == "e^x"


# ---------- derivada e integral, conferidas derivando de volta ----------

@pytest.mark.parametrize("corpo", ["x^3 + 2 * x", "sin(x) * e^x", "ln(x^2 + 1)", "x * cos(a * x)", "sqrt(x) / (1 + x)"])
def test_derivada_simbolica(corpo):
    r = _simb(f"derivada({corpo}; x) ->")
    f = _sympy(corpo)
    assert sp.simplify(_sympy(r.valor) - sp.diff(f, x)) == 0
    # a primitiva da derivada volta à função (a menos de uma constante)
    assert sp.simplify(sp.diff(sp.integrate(_sympy(r.valor), x, conds="none") - f, x)) == 0
    assert _simb(f"derivada({corpo}; x; x) ->").valor == r.valor  # o d/dx do 2D


@pytest.mark.parametrize("corpo", ["x^2", "x^2 * sin(x)", "e^(2 * x)", "1 / x", "1 / (1 + x^2)", "x * e^(-x)",
                                   "cos(a * x)", "x^n"])
def test_integral_indefinida(corpo):
    r = _simb(f"integral({corpo}; x) ->")
    assert sp.simplify(sp.diff(_sympy(r.valor), x) - _sympy(corpo)) == 0
    assert "\\int" not in r.valor_latex


def test_integral_indefinida_no_latex():
    from mc_motor.cli import calcular_regioes_latex
    saida = calcular_regioes_latex([{"id": "a", "x": 20, "y": 20, "latex": r"\int x^{2}\,\mathrm{d}x\to"}], None)
    b = saida["blocos"][0]
    assert b["tipo_valor"] == "simbolico" and b["valor_latex"] == "\\frac{x^{3}}{3}"


def test_derivada_com_x_definido_acima():
    # o → deriva em relação ao símbolo x; o = dá o número no valor de x
    r = _r("x := 2", "derivada(x^3; x; x) ->", "derivada(x^3; x; x) =")
    assert r[1].tipo_valor == "simbolico" and _sympy(r[1].valor) == 3 * x ** 2
    assert r[2].tipo_valor == "real" and r[2].valor == "12"


def test_definidos_entram_com_o_valor_e_livres_ficam_simbolos():
    r = _r("a := 3", "a * x^2 + b ->", "b =")
    assert _sympy(r[1].valor) == 3 * x ** 2 + b
    assert r[2].aviso == "b ainda não foi definido acima"  # o = continua dando o aviso de sempre


def test_definicao_sem_valor_vale_no_simbolico():
    r = _r("f := t^2 + 1", "derivada(f; t) ->", "f =")
    assert r[0].aviso and _sympy(r[1].valor) == 2 * t
    assert "não pôde ser calculado" in r[2].aviso


def test_funcao_do_usuario_no_simbolico():
    r = _r("g(u) := u^2 + c", "expandir(g(x + 1)) ->")
    assert sp.expand(_sympy(r[1].valor) - (x ** 2 + 2 * x + 1 + sp.Symbol("c"))) == 0


def test_unidades_entram_como_simbolos():
    r = _r("a := 2 [m]", "a * x + 3 [m] ->", "derivada(5 [m/s] * t^2; t) ->")
    assert r[1].valor == "(2 * x + 3) [m]" and r[1].valor_latex.endswith("\\,\\mathrm{m}")
    assert "\\mathrm{m}" in r[2].valor_latex and "\\mathrm{s}" in r[2].valor_latex


def test_derivada_e_integral_sem_ponto_no_igual_dao_erro_claro():
    assert "use →" in _ultimo("integral(x; x) =").erro
    assert "use →" in _ultimo("derivada(x^2; x) =").erro


def test_o_igual_de_simplificar_e_o_valor():
    assert _ultimo("x := 3", "expandir((x + 1)^2) =").valor == "16"


# ---------- lim ----------

def test_lim_sin_x_sobre_x():
    assert _ultimo("lim(sin(x) / x; x; 0) =").valor == "1"
    assert _simb("lim(sin(x) / x; x; 0) ->").valor == "1"


def test_lim_e_pelo_infinito():
    r = _ultimo("lim((1 + 1 / n)^n; n; ∞) =")
    assert abs(sp.Float(r.preciso, 30) - sp.N(sp.E, 30)) < sp.Float("1e-28")
    assert _simb("lim((1 + 1 / n)^n; n; ∞) ->").valor == "e"


def test_lim_no_latex():
    from mc_motor.cli import calcular_regioes_latex
    saida = calcular_regioes_latex([
        {"id": "a", "x": 20, "y": 20, "latex": r"\lim_{x\to 0}\frac{\sin\left(x\right)}{x}="},
        {"id": "b", "x": 20, "y": 30, "latex": r"\lim_{n\to\infty}\left(1+\frac{1}{n}\right)^{n}\to"}], None)
    assert saida["blocos"][0]["valor"] == "1" and saida["blocos"][1]["valor_latex"] == "e"


@pytest.mark.parametrize("formulas, valor", [
    (("lim(exp(-x); x; ∞) =",), "0"),
    (("lim((x^2 - 4) / (x - 2); x; 2) =",), "4"),
    (("lim(x * sin(1 / x); x; 0) =",), "0"),
    (("k := 3", "lim((1 + k / n)^n; n; ∞) =",), "20,08553692"),
    (("lim(3 [m/s] * t; t; 2 [s]) =",), "6"),
    (("lim(e^x; x; -∞) =",), "0"),
])
def test_lim_valores(formulas, valor):
    assert _ultimo(*formulas).valor == valor


def test_lim_com_unidade():
    r = _ultimo("lim(3 [m/s] * t; t; 2 [s]) =")
    assert r.unidade == "m"


@pytest.mark.parametrize("texto, trecho", [
    ("lim(1 / x; x; 0) =", "não existe"), ("lim(sin(1 / x); x; 0) =", "não existe"),
    ("lim(x^2; x; ∞) =", "infinito"), ("lim(x; x) =", "lim(expressão; x; a)"),
    ("lim(y * x; x; 0) =", "y ainda não foi definido"),
])
def test_lim_erros(texto, trecho):
    r = _ultimo(texto)
    assert r.valor is None and trecho in (r.erro or r.aviso)


def test_lim_infinito_no_simbolico():
    assert _simb("lim(x^2; x; ∞) ->").valor == "∞"


def test_lim_pelo_mpmath_quando_o_sympy_nao_sabe():
    # Y0 só calcula com número: o SymPy não entra, e o mpmath (Richardson) dá o limite
    r = _ultimo("lim(Y0(x) * x; x; 1) =")
    assert r.erro is None and abs(sp.Float(r.preciso, 30) - sp.N(sp.bessely(0, 1), 30)) < sp.Float("1e-18")
    assert "esquerda e pela direita" in _ultimo("lim(sign(x - 1) * Y0(x); x; 1) =").erro


def test_infinito_fora_de_limite_cita_o_lim():
    assert "do lim" in _ultimo("x := ∞").erro


# ---------- prazo e tamanho ----------

def test_com_prazo_devolve_o_valor_e_o_erro():
    assert S.com_prazo(lambda: 7, 1) == 7
    with pytest.raises(ZeroDivisionError):
        S.com_prazo(lambda: 1 / 0, 1)


def test_com_prazo_estourado_da_o_aviso_certo():
    inicio = time.monotonic()
    with pytest.raises(C.ErroDeCalculo, match="^cálculo demorou demais$"):
        S.com_prazo(lambda: time.sleep(5), 0.2)
    assert time.monotonic() - inicio < 2  # não travou esperando a conta


def test_prazo_estourado_na_regiao(monkeypatch):
    monkeypatch.setattr(S, "PRAZO", 0.05)
    lento = sp.simplify

    def devagar(e):
        time.sleep(1)
        return lento(e)

    monkeypatch.setattr(S.sp, "simplify", devagar)
    r = _r("simplificar(x^2 + 2 * x + 1) ->", "y := 2", "y + 1 =")
    assert r[0].erro == C.DEMOROU and r[0].valor is None
    assert r[2].valor == "3"  # a região de baixo calcula


def test_expressao_grande_demais():
    grande = " + ".join(f"x^{k}" for k in range(1, 300))
    assert "grande demais" in _ultimo(f"expandir({grande}) ->").erro


def test_seta_recusa_o_que_nao_e_dela():
    # o vetor e a matriz passaram a valer no → na etapa 4 (test_lote_grande_etapa4.py); a faixa e o ±, na falta da
    # 1.0 (test_falta_10_motor.py): uma forma por valor
    assert _ultimo("x := 0..3", "x ->").valor == "[0 | 1 | 2 | 3]"
    assert "texto" in _ultimo('"a" ->').erro
    assert "comparações" in _ultimo("x > 2 ->").erro
    assert "se" in _ultimo("se(x > 1; 1; 0) ->").erro


def test_funcao_so_numerica_vale_no_simbolico_com_tudo_definido():
    r = _r("v := [1 | 2 | 3]", "media(v) * x ->")
    assert _sympy(r[1].valor) == 2 * x


# ---------- texto ----------

@pytest.mark.parametrize("formulas, valor", [
    (('juntar("aço "; "1020") =',), "aço 1020"),
    (('t := "Viga V1"', "maiusculas(t) ="), "VIGA V1"),
    (('minusculas("VIGA") =',), "viga"),
    (('trocar("V1 e V1"; "1"; "2") =',), "V2 e V2"),
    (("texto(2,5 [m]; 2) =",), "2,50 m"),
    (("texto(1 / 3; 3) =",), "0,333"),
    (("texto(1500) =",), "1500"),
    (('texto("já é texto") =',), "já é texto"),
    (('juntar("L = "; texto(4,5 [m]; 1)) =',), "L = 4,5 m"),
    (('maiúsculas("ação") =',), "AÇÃO"),
])
def test_funcoes_de_texto(formulas, valor):
    r = _ultimo(*formulas)
    assert r.erro is None and r.tipo_valor == "texto" and r.valor == valor


@pytest.mark.parametrize("formulas, valor, unidade", [
    (('comprimento("viga") =',), "4", None),
    (('comprimento("") =',), "0", None),
    (('numero("4,7") =',), "4,7", None),
    (('numero("2.5e3") =',), "2500", None),
    (('numero(" -12 ") =',), "-12", None),
    (('numero("4,7 [kΩ]") = [kΩ]',), "4,7", "kΩ"),
])
def test_funcoes_de_texto_que_dao_numero(formulas, valor, unidade):
    r = _ultimo(*formulas)
    assert r.erro is None and r.tipo_valor == "real" and r.valor == valor and r.unidade == unidade


def test_texto_valor_e_latex():
    r = _ultimo('t := "50% de \\"aço\\""')
    assert r.tipo_valor == "texto" and r.valor == '50% de "aço"'
    assert r.valor_latex == '\\text{"50\\% de \\textquotedbl{}aço\\textquotedbl{}"}'


@pytest.mark.parametrize("formulas, valor", [
    (('t := "sim"', 'se(t == "sim"; 1; 0) ='), "1"),
    (('t := "sim"', 'se(t ≡ "não"; 1; 0) ='), "0"),
    (('t := "sim"', 'se(t <> "não"; 10; 20) ='), "10"),
    (('t := "A"', 'se(minusculas(t) == "a"; 1; 0) ='), "1"),
    (('t := "x"', 'se(t == "x" e 2 > 1; 1; 0) ='), "1"),
    (('se(1 > 0; "passa"; "não passa") =',), "passa"),
    (('"a" == "a" =',), "1"),
])
def test_comparar_textos(formulas, valor):
    assert _ultimo(*formulas).valor == valor


@pytest.mark.parametrize("formulas, trecho", [
    (('t := "a"', "t + 1 ="), "texto não entra em conta"),
    (('t := "a"', "-t ="), "não aceita texto"),
    (('"a" < "b" =',), "não com < > ≤ ≥"),
    (('"a" == 1 =',), "texto só se compara com texto"),
    (('sin("a") =',), "sin não aceita texto"),
    (('media("a"; "b") =',), "não aceita texto"),
    (('["a"; "b"] =',), "não aceita texto"),
    (('se("a"; 1; 0) =',), "não um texto"),
    (('juntar("a"; 2) =',), "texto(x; casas)"),
    (('numero("2 + 3") =',), "não é um número"),
    (('numero("abc") =',), "não é um número"),
    (('texto(2; 1,5) =',), "casas"),
    (('trocar("abc"; ""; "x") =',), "vazio"),
    (('comprimento("a"; "b") =',), "1 argumento"),
    (('"a" = [m]',), "texto não tem unidade"),
])
def test_erros_de_texto(formulas, trecho):
    r = _ultimo(*formulas)
    assert r.valor is None and trecho in (r.erro or r.aviso), (r.erro, r.aviso)


def test_texto_em_funcao_do_usuario_e_redefinicao():
    r = _r('rotulo(n) := juntar("Viga V"; texto(n))', "rotulo(3) =", 't := "a"', 't := juntar(t; "b")', "t =")
    assert r[1].valor == "Viga V3" and r[4].valor == "ab"


def test_regiao_de_texto_e_texto_como_valor_sao_coisas_diferentes():
    # a região sem := nem = é escrita livre, mesmo com aspas; o texto como valor está dentro de uma fórmula
    r = _r('O "aço" desta viga é bom', 'm := "aço"')
    assert r[0].tipo == "livre" and r[0].valor is None
    assert r[1].tipo == "definicao" and r[1].tipo_valor == "texto"
    folha = texto_para_folha("mc-livre 1\n\n::: texto {id=t1 x=20 y=20}\nTexto com \"aspas\" livre\n:::\n")
    assert folha["regioes"][0]["conteudo"] == 'Texto com "aspas" livre'


def test_catalogo_e_listar_funcoes_tem_simbolico_e_texto(monkeypatch):
    from mc_motor.catalogo import FUNCOES, catalogo
    from mc_motor.mcp import servidor
    from mc_motor.textos import FUNCOES as TEXTO
    por_nome = {i["nome"]: i for i in catalogo() if i["tipo"] == "funcao"}
    for nome in ["simplificar", "expandir", "fatorar", "lim", *TEXTO]:
        assert nome in FUNCOES and nome in por_nome, nome
    assert por_nome["lim"]["inserir"] == "\\lim_{#?\\to #?}#?"
    assert "maiúsculas" in por_nome["maiusculas"]["busca"]
    monkeypatch.setattr(servidor, "_cfg_nivel", lambda *a: None)
    grupos = servidor.listar_funcoes({})["grupos"]
    simb = {f["nome"]: f for f in grupos["simbólico"]}
    assert {"→", "simplificar", "expandir", "fatorar", "derivada", "integral", "lim"} <= set(simb)
    texto = {f["nome"]: f for f in grupos["texto"]}
    assert set(TEXTO) <= set(texto) and all(f.get("exemplo") for f in grupos["texto"] + grupos["simbólico"])


@pytest.mark.parametrize("exemplo", [ex for (_a, _d, ex) in TEXTO_FUNCOES.values()])
def test_exemplos_das_funcoes_de_texto_calculam(exemplo):
    pedido, _, esperado = exemplo.partition(" = ")
    r = _ultimo(pedido + " =")
    mostrado = f'"{r.valor}"' if r.tipo_valor == "texto" else (r.valor + (f" {r.unidade}" if r.unidade else ""))
    if pedido.startswith("numero"):
        r = _ultimo(pedido + " = [kΩ]")
        mostrado = f"{r.valor} {r.unidade}"
    assert mostrado == esperado, (exemplo, r.erro)


def test_texto_e_simbolica_sao_nos_da_arvore():
    assert ler_formula('t := "a"').expr == Texto("a")
    assert isinstance(ler_formula("x ->"), Simbolica)
