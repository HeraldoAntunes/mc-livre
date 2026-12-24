# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" números complexos contra o mpmath; det, inversa, produto, transposta
e autovalores contra o SymPy exato; unidades por elemento; bordas (dimensão errada, matriz singular, índice fora da
faixa, complexo no se); ida e volta do .mcl e do LaTeX. Dados sintéticos."""
import mpmath
import pytest
import sympy as sp

from mc_motor import calculo as C
from mc_motor import linear as L
from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.arquivo import ler_texto
from mc_motor.escrita import latex, linear
from mc_motor.formato import canonico, folha_para_texto, texto_para_folha
from mc_motor.latex import ler_latex
from mc_motor.matrizes import Matriz


def _valor(texto: str, antes: tuple = ()):
    amb = C.Ambiente()
    for t in antes:
        f = L.ler_formula(t)
        amb.definir(f.nome, C.avaliar_grandeza(f.expr, amb))
    return C.avaliar_grandeza(L.ler_expressao(texto), amb)


def _r(*formulas, opcoes=None):
    itens = [(f"r{k}", t, "formula", opcoes or {}) for k, t in enumerate(formulas)]
    return calcular_formulas(itens)


def _perto(calculado, referencia) -> bool:
    z = complex(sp.N(calculado, 40))
    ref = complex(referencia)
    return abs(z - ref) <= 1e-25 * max(1.0, abs(ref))


# ---------- complexos contra o mpmath ----------

COMPLEXOS = [
    ("sqrt(-4)", lambda: mpmath.sqrt(-4)),
    ("ln(-1)", lambda: mpmath.log(-1)),
    ("asin(2)", lambda: mpmath.asin(2)),
    ("acosh(0,5)", lambda: mpmath.acosh(mpmath.mpf("0.5"))),
    ("(-8)^(1/3)", lambda: mpmath.power(-8, mpmath.mpf(1) / 3)),
    ("exp(1 + 2i)", lambda: mpmath.exp(mpmath.mpc(1, 2))),
    ("(3 + 4i) * (1 - 2i)", lambda: mpmath.mpc(3, 4) * mpmath.mpc(1, -2)),
    ("(1 + 2i) / (3 - 4i)", lambda: mpmath.mpc(1, 2) / mpmath.mpc(3, -4)),
    ("sin(1 + i)", lambda: mpmath.sin(mpmath.mpc(1, 1))),
    ("cos(2 - 3j)", lambda: mpmath.cos(mpmath.mpc(2, -3))),
    ("sinh(1 + i)", lambda: mpmath.sinh(mpmath.mpc(1, 1))),
    ("(1 + i)^(1/2)", lambda: mpmath.sqrt(mpmath.mpc(1, 1))),
    ("i^i", lambda: mpmath.power(mpmath.j, mpmath.j)),
    ("abs(3 + 4i)", lambda: 5),
    ("abs(-2 + 7i)", lambda: abs(mpmath.mpc(-2, 7))),
    ("arg(-1 - i)", lambda: mpmath.arg(mpmath.mpc(-1, -1))),
    ("âng(2i)", lambda: mpmath.pi / 2),
    ("Re(exp(2i))", lambda: mpmath.cos(2)),
    ("Im(exp(2i))", lambda: mpmath.sin(2)),
    ("conj(3 + 4i)", lambda: mpmath.mpc(3, -4)),
    ("polar(2; 1)", lambda: mpmath.rect(2, 1)),
    ("polar(5; 30°)", lambda: mpmath.rect(5, mpmath.pi / 6)),
    ("5 ∠ 30°", lambda: mpmath.rect(5, mpmath.pi / 6)),
    ("2 * 5 ∠ -45°", lambda: mpmath.rect(10, -mpmath.pi / 4)),
    ("ret(polar(3; 2))", lambda: mpmath.rect(3, 2)),
    ("j^2", lambda: -1),
]


@pytest.mark.parametrize("texto, referencia", COMPLEXOS, ids=[c[0] for c in COMPLEXOS])
def test_complexos_contra_o_mpmath(texto, referencia):
    q = _valor(texto)
    with mpmath.workdps(50):  # a referência com folga; a conta do motor, na precisão do programa
        ref = referencia()
    assert _perto(q.valor, ref), (texto, sp.N(q.valor, 30))


def test_modulo_argumento_e_polar_batem_entre_si():
    for re_, im_ in [(3, 4), (-1, 2), (-5, -5), (0, -7), (1.5, -0.25)]:
        z = mpmath.mpc(re_, im_)
        texto = f"({str(re_).replace('.', ',')} + {str(im_).replace('.', ',')}i)"
        assert _perto(_valor(f"abs{texto}").valor, abs(z))
        assert _perto(_valor(f"arg{texto}").valor, mpmath.arg(z))
        assert _perto(_valor(f"polar(abs{texto}; arg{texto})").valor, z)


def test_fasor_com_unidade():
    # fasor de tensão em V sobre uma impedância em Ω: a corrente sai em A, complexa
    r = _r("V_s := 230 [V] ∠ 30°", "Z := (10 + 5i) [Ω]", "I := V_s / Z", "I =", "I = [mA]", "abs(I) =", "Re(V_s) =")
    i = r[3]
    assert (i.erro, i.aviso, i.tipo_valor, i.unidade) == (None, None, "complexo", "A")
    esperado = mpmath.rect(230, mpmath.pi / 6) / mpmath.mpc(10, 5)
    re_, im_ = i.partes
    assert abs(complex(re_, im_) - complex(esperado)) < 1e-12
    assert r[4].unidade == "mA" and abs(r[4].partes[0] - 1000 * float(esperado.real)) < 1e-9
    assert r[5].tipo_valor == "real" and r[5].unidade == "A" and abs(r[5].numero - float(abs(esperado))) < 1e-12
    assert r[6].unidade == "V" and abs(r[6].numero - 230 * 3 ** 0.5 / 2) < 1e-12


def test_complexo_com_unidades_que_nao_combinam_da_aviso():
    r = _r("(1 + i) [V] + 1 [A] =")[0]
    assert r.aviso == "unidades que não combinam: V + A"


# ---------- exibição ----------

def test_forma_retangular_de_fabrica():
    r = _r("3 + 4i =", "3 - 4i =", "2i =", "-i =", "2 + 3j =", "(1 + i) [V] =")
    assert [x.valor for x in r] == ["3 + 4i", "3 - 4i", "2i", "-i", "2 + 3j", "1 + i"]
    assert [x.tipo_valor for x in r] == ["complexo"] * 6
    assert r[0].valor_latex == "3+4\\mathrm{i}" and r[0].partes == [3.0, 4.0]
    assert r[4].valor_latex == "2+3\\mathrm{j}"
    assert r[5].valor_latex == "\\left(1+\\mathrm{i}\\right)\\,\\mathrm{V}"


def test_forma_polar_por_opcao_em_grau_e_radiano():
    grau = _r("3 + 4i =", opcoes={"complexo": "polar", "casas": 2})[0]
    assert (grau.valor, grau.valor_latex) == ("5∠53,13°", "5\\angle 53{,}13\\degree")
    rad = _r("3 + 4i =", opcoes={"complexo": "polar", "angulo": "radiano", "casas": 4})[0]
    assert rad.valor == "5∠0,9273"
    # polar(z) e ret(z) por fora pedem a forma, e vencem a opção
    r = calcular_formulas([("a", "polar(3 + 4i) =", "formula", {"casas": 2}),
                           ("b", "ret(5 ∠ 90°) =", "formula", {"complexo": "polar"})])
    assert r[0].valor == "5∠53,13°" and r[1].valor == "5i"
    # real continua real, mesmo com a opção polar
    assert _r("2 [V] =", opcoes={"complexo": "polar"})[0].valor == "2"


def test_opcoes_do_complexo_no_mcl_e_na_folha():
    texto = ("mc-livre 1\ncomplexo: polar\n\n::: formula {id=a x=20 y=20}\nz := 3 + 4i\n:::\n"
             "::: formula {id=b x=20 y=40}\nz =\nangulo: radiano\ncasas: 3\n:::\n")
    c = canonico(texto)
    assert "z =\ncasas: 3\nangulo: radiano" in c and canonico(c) == c
    folha = texto_para_folha(c)
    b = [r for r in folha["regioes"] if r["id"] == "b"][0]
    assert b["angulo"] == "radiano" and b["casas"] == 3
    assert canonico(folha_para_texto(folha)) == c
    blocos = {x["id"]: x for x in calcular_memorial(ler_texto(c))["blocos"]}
    assert blocos["a"]["valor"].startswith("5∠53,13") and blocos["b"]["valor"] == "5∠0,927"


def test_i_e_j_definidos_pelo_usuario_valem_mais():
    r = _r("i := 5", "i * 2 =", "j := 3", "j + 1 =", "sum(j; 1; 3; j) =")
    assert [x.valor for x in r[1:]] == ["10", "3", "4", "6"]
    assert r[1].tipo_valor == "real"


def test_substituicao_com_complexo():
    r = calcular_formulas([("a", "z := 3 + 4i"), ("b", "w := z * 2", "formula", {"substituir": True})])
    assert r[1].valor == "6 + 8i"
    assert "\\left(3+4\\mathrm{i}\\right)" in r[1].latex_substituida


# ---------- bordas (erro claro) ----------

@pytest.mark.parametrize("texto, trecho", [
    ("se(1 + i; 1; 2) =", "complexo"),
    ("se(i > 0; 1; 2) =", "número complexo não se compara"),
    ("(1 + i) > 1 =", "número complexo não se compara"),
    ("round(1,5 + i) =", C.SEM_COMPLEXO_ARREDONDAR),
    ("floor(i) =", C.SEM_COMPLEXO_ARREDONDAR),
    ("ceil(2 - i) =", C.SEM_COMPLEXO_ARREDONDAR),
    ("trunc(i) =", C.SEM_COMPLEXO_ARREDONDAR),
    ("round(i; 2) =", C.SEM_COMPLEXO_ARREDONDAR),
    ("max(i; 1) =", "max não aceita número complexo"),
    ("mod(i; 2) =", "mod não aceita número complexo"),
    ("polar(i; 1) =", "módulo e o ângulo são números reais"),
    ("arg(0) =", "o ângulo de zero não existe"),
])
def test_complexo_onde_nao_cabe_da_erro_claro(texto, trecho):
    r = _r(texto)[0]
    assert r.erro and trecho in r.erro, (texto, r.erro)


# ---------- matrizes contra o SymPy exato ----------

A3 = "[2; -1; 0 | -1; 2; -1 | 0; -1; 2]"
B3 = "[1; 2; 3 | 0; 1; 4 | 5; 6; 0]"
A4 = "[4; 1; 2; 0 | 1; 3; 0; 1 | 2; 0; 5; 2 | 0; 1; 2; 6]"
SA3 = sp.Matrix([[2, -1, 0], [-1, 2, -1], [0, -1, 2]])
SB3 = sp.Matrix([[1, 2, 3], [0, 1, 4], [5, 6, 0]])
SA4 = sp.Matrix([[4, 1, 2, 0], [1, 3, 0, 1], [2, 0, 5, 2], [0, 1, 2, 6]])


def _sympy(q: Matriz) -> sp.Matrix:
    assert isinstance(q, Matriz)
    return sp.Matrix([[e.valor for e in linha] for linha in q.linhas])


@pytest.mark.parametrize("texto, esperado", [
    (f"det({A3})", SA3.det()), (f"det({B3})", SB3.det()), (f"det({A4})", SA4.det()),
    (f"traço({A4})", SA4.trace()), (f"posto({A3})", 3), ("posto([1; 2; 3 | 2; 4; 6 | 1; 0; 1])", 2),
])
def test_escalares_de_matriz_exatos(texto, esperado):
    assert _valor(texto).valor == esperado


@pytest.mark.parametrize("texto, esperado", [
    (f"{A3}^-1", SA3.inv()), (f"{B3}^-1", SB3.inv()), (f"{A4}^-1", SA4.inv()),
    (f"{A3} * {B3}", SA3 * SB3), (f"{B3} * {A3}", SB3 * SA3), (f"{A4}^3", SA4 ** 3),
    (f"{B3}^T", SB3.T), (f"transposta({B3})", SB3.T), ("[1; 2; 3]^T", sp.Matrix([[1], [2], [3]])),
    (f"inversa({A4})", SA4.inv()), (f"{A3}^-2", SA3.inv() ** 2), (f"{A3}^0", sp.eye(3)),
    (f"2 * {A3} - {B3}", 2 * SA3 - SB3), (f"{A3} / 2", SA3 / 2), (f"-{A3}", -SA3),
])
def test_matrizes_exatas(texto, esperado):
    assert _sympy(_valor(texto)) == esperado


@pytest.mark.parametrize("texto, matriz", [(f"autovalores({A3})", SA3), (f"autovalores({A4})", SA4),
                                            (f"autovalores({B3})", SB3)])
def test_autovalores_contra_o_sympy(texto, matriz):
    calculados = list(_sympy(_valor(texto)))
    esperados = sorted((complex(sp.N(v, 40)) for v in matriz.eigenvals(multiple=True)),
                       key=lambda z: (round(z.real, 20), round(z.imag, 20)))
    assert len(calculados) == len(esperados)
    for c, e in zip(calculados, esperados):
        assert abs(complex(sp.N(c, 40)) - e) < 1e-20 * max(1, abs(e))


def test_matriz_grande_e_irracional_vai_pelo_mpmath():
    # 6×6 com raízes: det e inversa a 30 algarismos (mpmath), conferidos contra o SymPy exato
    S = sp.Matrix(6, 6, lambda i, j: sp.sqrt(i + 2 * j + 1) if i != j else 10 + i)
    texto = "[" + " | ".join("; ".join(f"sqrt({i + 2 * j + 1})" if i != j else str(10 + i) for j in range(6))
                             for i in range(6)) + "]"
    assert _perto(_valor(f"det({texto})").valor, sp.N(S.det(), 40))
    inv = _sympy(_valor(f"{texto}^-1"))
    ref = S.inv()
    assert all(_perto(inv[k], sp.N(ref[k], 40)) for k in range(36))
    autov = [complex(sp.N(v, 40)) for v in _sympy(_valor(f"autovalores({texto})"))]
    with mpmath.workdps(50):
        ref_aut = sorted((complex(v) for v in mpmath.eig(mpmath.matrix([[mpmath.mpf(str(sp.N(x, 45))) for x in S.row(i)]
                                                                        for i in range(6)]), left=False, right=False)),
                         key=lambda z: (z.real, z.imag))
    assert len(autov) == 6 and all(abs(a - b) < 1e-20 * max(1, abs(b)) for a, b in zip(autov, ref_aut))


def test_produto_vetorial_e_escalar():
    assert _sympy(_valor("[1 | 0 | 0] × [0 | 1 | 0]")) == sp.Matrix([0, 0, 1])
    assert _sympy(_valor("[1; 2; 3] × [4; 5; 6]")) == sp.Matrix([[1, 2, 3]]).cross(sp.Matrix([[4, 5, 6]]))
    assert _valor("[1; 2; 3] * [4; 5; 6]").valor == 32  # dois vetores iguais em forma: produto escalar
    assert _valor("[1; 2; 3] * [4 | 5 | 6]").valor == 32  # linha · coluna = 1×1, vira número
    assert _valor("2 × 3").valor == 6  # entre números, × é o produto de sempre


def test_funcoes_de_montar_e_recortar():
    r = _r("f(i; j) := i + 10 * j", "matriz(2; 3; f) =", "identidade(2) =", "aumentar([1 | 2]; [3 | 4]) =",
           "empilhar([1; 2]; [3; 4]) =", "submatriz([1; 2; 3 | 4; 5; 6]; 1; 2; 2; 3) =", "linhas([1; 2; 3]) =",
           "colunas([1; 2; 3]) =", "norma([3; 4]) =", "[1; 2 | 3; 4]_[2; 1] =", "[7 | 8 | 9]_[3] =", "[5;] =")
    assert [x.valor for x in r[1:]] == ["[11; 21; 31 | 12; 22; 32]", "[1; 0 | 0; 1]", "[1; 3 | 2; 4]",
                                        "[1; 2 | 3; 4]", "[2; 3 | 5; 6]", "1", "3", "5", "3", "9", "[5;]"]
    assert r[1].tipo_valor == "matriz" and r[1].dimensao == [2, 3]
    assert r[1].valor_latex == "\\begin{bmatrix}11&21&31\\\\12&22&32\\end{bmatrix}"


# ---------- unidades por elemento ----------

def test_unidades_por_elemento():
    r = _r("Z := [10 [Ω]; 0 | 0; 20 [Ω]]", "I := [1 [A] | 2 [A]]", "Z * I =", "Z^-1 =", "det(Z) = [Ω^2]",
           "[1 [V]; 2 [A]] =", "[1; 2] [kV] = [kV]", "[1 [V]; 2 [V]] + [1 [V]; 1 [V]] =", "norma([3 [m]; 4 [m]]) =",
           "[1 [V]; 2 [V]] + [1 [A]; 1 [A]] =", "norma([1 [m]; 2 [s]]) =", "[1 [V]; 0] * 2 =")
    assert (r[2].valor, r[2].unidade) == ("[10 | 40]", "V")
    assert r[2].valor_latex == "\\begin{bmatrix}10\\\\40\\end{bmatrix}\\,\\mathrm{V}"
    assert (r[3].valor, r[3].unidade) == ("[0,1; 0 | 0; 0,05]", "S")
    assert (r[4].valor, r[4].unidade) == ("200", "Ω^2")
    assert (r[5].valor, r[5].unidade) == ("[1 V; 2 A]", None)
    assert (r[6].valor, r[6].unidade) == ("[1; 2]", "kV")
    assert (r[7].valor, r[7].unidade) == ("[2; 3]", "V")
    assert (r[8].valor, r[8].unidade) == ("5", "m")
    assert r[9].aviso == "unidades que não combinam: V + A"
    assert r[10].aviso == "norma: os elementos precisam ter a mesma unidade"
    assert (r[11].valor, r[11].unidade) == ("[2; 0]", "V")


def test_real_com_unidade_nao_muda():
    r = _r("V := 12 [V]", "I := 2 [A]", "P := V * I", "P =", "P = [kW]", "1 [V] + 1 [A] =")
    assert [(x.valor, x.unidade, x.tipo_valor) for x in r[3:5]] == [("24", "W", "real"), ("0,024", "kW", "real")]
    assert r[5].aviso == "unidades que não combinam: V + A"


# ---------- bordas ----------

@pytest.mark.parametrize("texto, mensagem", [
    ("[1; 2; 3 | 4; 5; 6] * [1; 2; 3 | 4; 5; 6] =",
     "produto de matrizes 2×3 · 2×3: o número de colunas da primeira (3) tem de ser igual ao de linhas da segunda (2)"),
    ("[1; 2] + [1; 2; 3] =", "matrizes de tamanhos diferentes: 1×2 + 1×3"),
    ("[1; 2 | 3; 4] + 1 =", "soma de matriz com número não existe: use matrizes do mesmo tamanho"),
    ("[1; 2 | 2; 4]^-1 =", "matriz singular (det = 0): não tem inversa"),
    ("[sqrt(2); 2 | 1; sqrt(2)]^-1 =", "matriz singular (det = 0): não tem inversa"),
    ("det([1; 2; 3 | 4; 5; 6]) =", "det pede matriz quadrada (esta é 2×3)"),
    ("[1; 2] × [3; 4] =", "× é o produto vetorial e pede dois vetores de 3 elementos (aqui, 1×2 × 1×2); para o produto "
                          "de matrizes, use ·"),
    ("[7 | 8 | 9]_[4] =", "índice fora da faixa: o vetor tem 3 elemento(s) (de 1 a 3)"),
    ("[7 | 8 | 9]_[0] =", "índice fora da faixa: o vetor tem 3 elemento(s) (de 1 a 3)"),
    ("[1; 2 | 3; 4]_[3; 1] =", "índice fora da faixa: a matriz é 2×2 (linha de 1 a 2, coluna de 1 a 2)"),
    ("[1; 2 | 3; 4]_[2] =", "esta matriz é 2×2: use dois índices, M[linha; coluna]"),
    ("[7 | 8]_[1,5] =", "o índice: pede um número inteiro"),
    ("[1; 2 | 3; 4]^(1/2) =", "matriz só se eleva a número inteiro (ou ^T, para a transposta)"),
    ("[1; 2]^2 =", "vetor não se eleva a potência"),  # etapa 2: a dica da faixa
    ("[1; 2 | 3; 4] / [1; 2 | 3; 4] =", "divisão por matriz não existe: use a inversa, A^-1"),
    ("se([1; 2]; 1; 2) =", "a condição do se pede uma comparação ou um número, não um vetor nem uma matriz"),
    ("[1; 2] > 1 =", "vetor e matriz não se comparam com < > ≤ ≥ = ≠ (compare os elementos)"),
    ("sin([1; 2]; 3) =", "sin pede 1 argumento(s)"),  # etapa 2: sin(v) vale elemento a elemento
    ("abs([1; 2]) =", "abs não aceita vetor nem matriz: use norma(v) ou det(M)"),
    ("det(5) =", "det pede um vetor ou uma matriz"),
    ("identidade(101) =", "identidade(n): n de 1 a 100"),
    ("[[1; 2]; 3] =", "matriz dentro de matriz não existe: para juntar matrizes, use aumentar ou empilhar"),
    ("aumentar([1; 2]; [1 | 2]) =", "aumentar junta lado a lado: as matrizes precisam ter o mesmo número de linhas "
                                    "(1×2, 2×1)"),
    ("submatriz([1; 2 | 3; 4]; 2; 1; 1; 1) =", "submatriz fora da faixa"),
    ("5_[1] =", "o índice [ ] só vale para vetor ou matriz"),
])
def test_bordas_de_matriz(texto, mensagem):
    r = _r(texto)[0]
    assert r.erro and r.erro.startswith(mensagem), (texto, r.erro)


def test_matriz_com_linhas_de_tamanhos_diferentes_nao_se_le():
    with pytest.raises(L.ErroDeLeitura, match="linhas de tamanhos diferentes"):
        L.ler_formula("A := [1; 2 | 3]")


def test_limite_de_tamanho():
    r = _r("f(i; j) := i * j", "matriz(101; 100; f) =", "matriz(100; 100; f) =")
    assert r[1].erro == "matriz(m; n; f): m e n de 1 em diante, até 10000 elementos"
    assert r[2].erro is None and r[2].dimensao == [100, 100]


def test_transposta_mesmo_com_T_definido():
    r = _r("T := 300 [K]", "[1; 2]^T =", "2^T =")
    assert r[1].valor == "[1 | 2]"
    assert r[2].aviso is not None  # 2 elevado a 300 K: o expoente não pode ter unidade


def test_matriz_no_somatorio_e_na_funcao_do_usuario():
    r = _r("A := [1; 1 | 0; 1]", "sum(k; 1; 3; A^k) =", "g(M) := M^T * M", "g([1; 2]) =")
    assert r[1].valor == "[3; 6 | 0; 3]"
    assert r[3].valor == "[1; 2 | 2; 4]"


def test_grafico_com_matriz_da_erro_e_nao_derruba():
    r = calcular_formulas([("a", "A := [1; 2]"), ("g", "variavel: x\nde: 0\nate: 1\ncurva: A", "grafico")])
    assert r[1].tipo == "grafico"


# ---------- ida e volta: texto linear, LaTeX e .mcl ----------

FORMULAS = [
    "A := [1; 2 | 3; 4]", "v := [1 [V] | 2 [V] | 3 [V]]", "x := v_[2]", "y := A_[1; 2]^2", "B := A^T",
    "C := A^(-1)", "c := u × w", "z := 5 ∠ 30°", "z := 3 + 4 * i", "q := [5;]", "a := [x + 1; sqrt(2) | -3; 4 / 5]_[2; 1]",
    "R_2_[1] =", "k := 2 * 5 ∠ -30° + 1", "p := (A * B)_[1; 1]", "d := det([1; 2 | 3; 4])", "M := matriz(2; 2; f)",
    "w := (v_[1] + v_[2]) / 2", "m := M_[1; 1] * [1; 0]", "s := sum(k; 1; 3; A_[k; 1])",
]


@pytest.mark.parametrize("texto", FORMULAS)
def test_ida_e_volta_linear_e_latex(texto):
    f = L.ler_formula(texto)
    assert linear(f) == texto  # já é o texto canônico
    assert ler_latex(latex(f)) == f
    assert linear(ler_latex(latex(f))) == texto


@pytest.mark.parametrize("lat, texto", [
    ("A:=\\begin{pmatrix}1&2\\\\3&4\\end{pmatrix}", "A := [1; 2 | 3; 4]"),
    ("d:=\\begin{vmatrix}1&2\\\\3&4\\end{vmatrix}", "d := det([1; 2 | 3; 4])"),
    ("x:=v_{[2]}", "x := v_[2]"), ("x:=v_{\\lbrack 2\\rbrack}", "x := v_[2]"),
    ("x:=M_{\\left[1;2\\right]}", "x := M_[1; 2]"), ("B:=A^{\\top}", "B := A^T"), ("B:=A^\\intercal", "B := A^T"),
    ("B:=A^{\\mathsf{T}}", "B := A^T"), ("c:=u\\times w", "c := u × w"), ("z:=5\\angle30\\degree", "z := 5 ∠ 30°"),
    ("z:=5\\angle 30^{\\circ}", "z := 5 ∠ 30°"), ("z:=3+4\\mathrm{i}", "z := 3 + 4 * i"), ("z:=3+4i", "z := 3 + 4 * i"),
    ("v:=\\begin{bmatrix}1\\left\\lbrack \\mathrm{V}\\right\\rbrack \\\\2\\left\\lbrack \\mathrm{V}\\right\\rbrack "
     "\\\\\\end{bmatrix}", "v := [1 [V] | 2 [V]]"),
    ("x:=2\\begin{bmatrix}1&2\\end{bmatrix}", "x := 2 * [1; 2]"),
])
def test_latex_do_editor(lat, texto):
    assert linear(ler_latex(lat)) == texto


def test_mcl_ida_e_volta_com_matriz_e_complexo():
    texto = ("mc-livre 1\ntitulo: Exemplo sintético\n\n"
             "::: formula {id=a x=20 y=20}\nA := [2; -1 | -1; 2]\n:::\n"
             "::: formula {id=b x=20 y=30}\nb := [1 | 0]\n:::\n"
             "::: formula {id=c x=20 y=40}\nx := A^(-1) * b\n:::\n"
             "::: formula {id=d x=20 y=50}\nx_[2] =\n:::\n"
             "::: formula {id=e x=20 y=60}\nZ := (3 + 4 * i) [Ω]\ncomplexo: polar\ncasas: 2\n:::\n")
    c = canonico(texto)
    assert canonico(c) == c
    for linha in ("A := [2; -1 | -1; 2]\n", "b := [1 | 0]\n", "x := A^(-1) * b\n", "x_[2] =\n",
                  "Z := (3 + 4 * i) [Ω]\ncasas: 2\ncomplexo: polar\n"):
        assert linha in c
    folha = texto_para_folha(c)
    assert canonico(folha_para_texto(folha)) == c
    blocos = {x["id"]: x for x in calcular_memorial(ler_texto(c))["blocos"]}
    assert blocos["c"]["valor"] == "[0,6666666667 | 0,3333333333]"
    assert blocos["d"]["valor"] == "0,3333333333"
    assert blocos["e"]["valor"] == "5∠53,13°" and blocos["e"]["unidade"] == "Ω"


def test_pedido_da_janela_devolve_tipo_e_latex():
    regioes = [{"id": "a", "x": 20, "y": 20, "latex": "A:=\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}"},
               {"id": "b", "x": 20, "y": 30, "latex": "A^{-1}="},
               {"id": "c", "x": 20, "y": 40, "latex": "\\left(3+4\\mathrm{i}\\right)\\left\\lbrack \\mathrm{V}\\right\\rbrack ="},
               {"id": "d", "x": 20, "y": 50, "latex": "\\left(3+4\\mathrm{i}\\right)=", "complexo": "polar", "casas": 2},
               {"id": "e", "x": 20, "y": 60, "latex": "2{,}5\\left\\lbrack \\mathrm{kV}\\right\\rbrack ="}]
    blocos = {b["id"]: b for b in calcular_regioes_latex(regioes, None)["blocos"]}
    assert blocos["b"]["tipo_valor"] == "matriz" and blocos["b"]["dimensao"] == [2, 2]
    assert blocos["b"]["valor_latex"] == "\\begin{bmatrix}-2&1\\\\1{,}5&-0{,}5\\end{bmatrix}"
    assert blocos["c"]["tipo_valor"] == "complexo"
    assert blocos["c"]["valor_latex"] == "\\left(3+4\\mathrm{i}\\right)\\,\\mathrm{V}"
    assert blocos["d"]["valor_latex"] == "5\\angle 53{,}13\\degree"
    assert (blocos["e"]["tipo_valor"], blocos["e"]["valor_latex"]) == ("real", "2500\\,\\mathrm{V}")
