# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Vetores e matrizes.

Uma matriz é uma tabela de grandezas: cada elemento tem o valor (exato quando dá, como os números soltos) e a sua
unidade. Vetor é a matriz de uma coluna (ou de uma linha). Índices a partir de 1.

Unidades: as contas usam as regras de sempre, elemento a elemento (somar volt com ampère dá aviso). O zero sem
unidade combina com qualquer unidade dentro da matriz (`[1 [V]; 0]`). Determinante, inversa e autovalores pedem
unidades que se arrumem por linha e coluna (como numa matriz de impedâncias); senão, dão aviso claro. Nos autovalores
(falta 1.0), o elemento ij fica em L·u_i/u_j (a matriz de estado [0; 1 | −k/m; −c/m] dá autovalores em 1/s).

Limites: até 10 000 elementos por matriz. Determinante, inversa e posto ficam exatos com números racionais (e
complexos de partes racionais); com outros números, ou matriz maior que 4×4 que não seja racional, as contas vão a 30
algarismos pelo mpmath. Autovalores exatos só até 4×4; maior, pelo mpmath. O prazo de cada região vale aqui.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import mpmath
import sympy as sp

from .mensagens import diz, juntar, tem
from . import calculo as C
from . import unidades as U

MAX_ELEMENTOS = 10_000
MAX_VETOR = 100_000  # o vetor (uma coluna ou uma linha) vai até o limite de termos da faixa e do Σ
MAX_EXATO_IRRACIONAL = 4  # det, inversa e autovalores exatos com raízes e π só até 4×4
MAX_POTENCIA = 1000


@dataclass(frozen=True)
class Matriz:
    """Matriz de grandezas (unidade por elemento). `linhas` é uma tupla de tuplas de U.Grandeza.

    `lista` marca o vetor que é uma lista de valores, e não um vetor da álgebra: "faixa" (0..10) ou "±" (,
    os dois valores do ±). Com ele, as contas valem elemento a elemento (x^2 eleva cada valor). `origem` é o nome e o
    vetor da faixa de onde os valores vieram (a primeira coluna da tabela)."""
    linhas: tuple
    lista: str | None = field(default=None, compare=False)
    origem: tuple | None = field(default=None, compare=False, repr=False)

    @property
    def m(self) -> int:
        return len(self.linhas)

    @property
    def n(self) -> int:
        return len(self.linhas[0])

    @property
    def tamanho(self) -> str:
        return f"{self.m}×{self.n}"

    @property
    def vetor(self) -> bool:
        return self.m == 1 or self.n == 1

    def elementos(self):
        for linha in self.linhas:
            yield from linha

    @property
    def avisos(self) -> frozenset:
        return frozenset().union(*(e.avisos for e in self.elementos()))


def erro(texto: str):
    return C.ErroDeCalculo(texto)


def criar(linhas) -> Matriz:
    """Monta a matriz, conferindo o tamanho e que cada elemento é um número (com ou sem unidade)."""
    linhas = tuple(tuple(linha) for linha in linhas)
    if not linhas or not linhas[0]:
        raise erro(diz("matrizes.matriz_vazia", "matriz vazia"))
    if any(len(x) != len(linhas[0]) for x in linhas):
        raise erro(diz("matrizes.matriz_linhas_tamanhos_diferentes", "matriz com linhas de tamanhos diferentes"))
    total = len(linhas) * len(linhas[0])
    if total > MAX_ELEMENTOS and (min(len(linhas), len(linhas[0])) > 1 or total > MAX_VETOR):
        limite = MAX_VETOR if min(len(linhas), len(linhas[0])) == 1 else MAX_ELEMENTOS
        raise erro(diz("matrizes.grande_demais." + ("vetor" if limite == MAX_VETOR else "matriz"), f"{'vetor' if limite == MAX_VETOR else 'matriz'} grande demais (mais de {limite} elementos)", limite=limite))
    saida = []
    for linha in linhas:
        nova = []
        for e in linha:
            if isinstance(e, Matriz):
                raise erro(diz("matrizes.matriz_dentro_matriz_existe_juntar", "matriz dentro de matriz não existe: para juntar matrizes, use aumentar ou empilhar"))
            nova.append(C._num(e))
        saida.append(tuple(nova))
    return Matriz(tuple(saida))


def de_valores(valores, dims=U.SEM) -> Matriz:
    """Matriz a partir de uma sp.Matrix (ou lista de listas) de valores, todos com a mesma dimensão."""
    linhas = valores.tolist() if hasattr(valores, "tolist") else valores
    return criar([[U.Grandeza(C.compactar(sp.sympify(v)), dims) for v in linha] for linha in linhas])


def mapear(M: Matriz, f) -> Matriz:
    """f em cada elemento; a marca de lista (faixa ou ±) e a origem ficam."""
    return replace(criar([[f(e) for e in linha] for linha in M.linhas]), lista=M.lista, origem=M.origem)


def marcar(M: Matriz, tipo: str | None, origem: tuple | None = None) -> Matriz:
    return replace(M, lista=tipo, origem=origem)


def _zero(q: U.Grandeza) -> bool:
    return not isinstance(q.valor, sp.logic.boolalg.Boolean) and q.valor.is_zero is True


def somar(a: U.Grandeza, b: U.Grandeza, op: str = "+") -> U.Grandeza:
    """a + b (ou a − b) com o zero sem unidade combinando com qualquer unidade."""
    if a.dims != b.dims:
        if _zero(a) and a.sem_dimensao:
            a = U.Grandeza(a.valor, b.dims, avisos=a.avisos)
        elif _zero(b) and b.sem_dimensao:
            b = U.Grandeza(b.valor, a.dims, avisos=b.avisos)
    q = a + b if op == "+" else a - b
    return U.Grandeza(C.compactar(q.valor), q.dims, q.absoluta, q.escala, q.avisos)


def _dims_comuns(M: Matriz):
    """A dimensão de todos os elementos que não são zero, quando é uma só; None se misturam."""
    dims = {e.dims for e in M.elementos() if not _zero(e)}
    if len(dims) > 1 or any(e.absoluta for e in M.elementos()):
        return None
    return next(iter(dims)) if dims else U.SEM


def valores(M: Matriz) -> sp.Matrix:
    return sp.Matrix([[e.valor for e in linha] for linha in M.linhas])


def _compactar(q: U.Grandeza) -> U.Grandeza:
    return U.Grandeza(C.compactar(q.valor), q.dims, q.absoluta, q.escala, q.avisos)


# ---------- operações ----------

def operar(op: str, a, b):
    """+ − · / × com pelo menos uma matriz. Devolve Matriz, ou Grandeza (produto escalar de vetores)."""
    ma, mb = isinstance(a, Matriz), isinstance(b, Matriz)
    if op in ("+", "-"):
        if not (ma and mb):
            raise erro(diz("matrizes.com_numero." + ("soma" if op == "+" else "subtracao"), f"{'soma' if op == '+' else 'subtração'} de matriz com número não existe: use matrizes do "
                           "mesmo tamanho"))
        if (a.m, a.n) != (b.m, b.n):
            raise erro(diz("matrizes.tamanhos_diferentes", f"matrizes de tamanhos diferentes: {a.tamanho} {'+' if op == '+' else '−'} {b.tamanho}", tamanho=a.tamanho, sinal="+" if op == "+" else "−", tamanho2=b.tamanho))
        da, db = _dims_comuns(a), _dims_comuns(b)
        if da is not None and da == db:
            va, vb = valores(a), valores(b)
            return de_valores(va + vb if op == "+" else va - vb, da)
        return criar([[somar(x, y, op) for x, y in zip(la, lb)] for la, lb in zip(a.linhas, b.linhas)])
    if op in ("*", "×") and not (ma and mb):
        escalar, matriz = (a, b) if mb else (b, a)
        return mapear(matriz, lambda e: _compactar(escalar * e if mb else e * escalar))
    if op == "*":
        if a.vetor and b.vetor and (a.m, a.n) == (b.m, b.n) and a.m * a.n > 1:
            return _escalar(a, b)  # v·w de dois vetores iguais em forma: produto escalar
        if a.n != b.m:
            raise erro(diz("matrizes.produto_matrizes_numero_colunas_primeira", f"produto de matrizes {a.tamanho} · {b.tamanho}: o número de colunas da primeira ({a.n}) tem "
                       f"de ser igual ao de linhas da segunda ({b.m})", tamanho=a.tamanho, tamanho2=b.tamanho, n=a.n, m=b.m))
        produto = _produto(a, b)
        return produto.linhas[0][0] if produto.m == produto.n == 1 else produto
    if op == "/":
        if mb:
            raise erro(diz("matrizes.divisao_matriz_existe_use_inversa", "divisão por matriz não existe: use a inversa, A^-1"))
        if not isinstance(b, Matriz) and _zero(b):
            raise erro(diz("matrizes.divisao_zero", "divisão por zero"))
        return mapear(a, lambda e: _compactar(e / b))
    if op == "×":
        return _vetorial(a, b)
    raise erro(diz("matrizes.nao_conta_existe_matriz", "conta que não existe para matriz"))


def _escalar(a: Matriz, b: Matriz) -> U.Grandeza:
    total = None
    for x, y in zip(a.elementos(), b.elementos()):
        termo = x * y
        total = termo if total is None else somar(total, termo)
    return _compactar(total)


def _produto(a: Matriz, b: Matriz) -> Matriz:
    da, db = _dims_comuns(a), _dims_comuns(b)
    if da is not None and db is not None:
        return de_valores(valores(a) * valores(b), U._soma(da, db))
    linhas = []
    for i in range(a.m):
        linha = []
        for k in range(b.n):
            total = None
            for j in range(a.n):
                termo = a.linhas[i][j] * b.linhas[j][k]
                total = termo if total is None else somar(total, termo)
            linha.append(_compactar(total))
        linhas.append(linha)
    return criar(linhas)


def _vetorial(a: Matriz, b: Matriz) -> Matriz:
    if not (a.vetor and b.vetor and a.m * a.n == 3 and b.m * b.n == 3):
        raise erro(diz("matrizes.produto_vetorial_pede_dois_vetores", f"× é o produto vetorial e pede dois vetores de 3 elementos (aqui, {a.tamanho} × {b.tamanho}); "
                   "para o produto de matrizes, use ·", tamanho=a.tamanho, tamanho2=b.tamanho))
    u, v = list(a.elementos()), list(b.elementos())
    comp = [somar(u[1] * v[2], u[2] * v[1], "-"), somar(u[2] * v[0], u[0] * v[2], "-"),
            somar(u[0] * v[1], u[1] * v[0], "-")]
    return criar([[c] for c in comp] if a.n == 1 else [comp])


def oposto(M: Matriz) -> Matriz:
    return mapear(M, lambda e: -e)


def transposta(M: Matriz) -> Matriz:
    return criar([[M.linhas[i][j] for i in range(M.m)] for j in range(M.n)])


def identidade(n) -> Matriz:
    n = _inteiro(n, "identidade(n)")
    if n < 1 or n * n > MAX_ELEMENTOS:
        raise erro(diz("matrizes.identidade_1", f"identidade(n): n de 1 a {int(MAX_ELEMENTOS ** 0.5)}", MAX_ELEMENTOS=int(MAX_ELEMENTOS ** 0.5)))
    return de_valores(sp.eye(n))


def potencia(M: Matriz, expoente: U.Grandeza) -> Matriz:
    if isinstance(expoente, Matriz) or not expoente.sem_dimensao:
        raise erro(diz("matrizes.expoente_matriz_numero_inteiro_sem", "o expoente de uma matriz é um número inteiro sem unidade (ou T, para a transposta)"))
    k = C._como_inteiro(expoente.valor)
    if k is None:
        raise erro(diz("matrizes.matriz_so_eleva_numero_inteiro", "matriz só se eleva a número inteiro (ou ^T, para a transposta)"))
    if M.m != M.n:
        raise erro(diz("matrizes.potencia_matriz_pede_matriz_quadrada", f"potência de matriz pede matriz quadrada (esta é {M.tamanho})", tamanho=M.tamanho))
    k = int(k)
    if abs(k) > MAX_POTENCIA:
        raise erro(diz("matrizes.expoente_grande_demais_matriz_ate", f"expoente grande demais para matriz (até {MAX_POTENCIA})", MAX_POTENCIA=MAX_POTENCIA))
    if k == 0:
        return identidade(sp.Integer(M.n))
    base = inversa(M) if k < 0 else M
    k = abs(k)
    resultado = None
    while k:
        if k & 1:
            resultado = base if resultado is None else _produto(resultado, base)
        k >>= 1
        if k:
            base = _produto(base, base)
    return resultado


# ---------- determinante, inversa, posto, autovalores ----------

def _quadrada(M: Matriz, nome: str) -> None:
    if M.m != M.n:
        raise erro(diz("matrizes.pede_matriz_quadrada", f"{nome} pede matriz quadrada (esta é {M.tamanho})", nome=nome, tamanho=M.tamanho))


def _estrutura(M: Matriz, nome: str) -> tuple:
    """Dimensões por linha (r) e por coluna (c) com elemento ij na unidade r_i + c_j (o zero vale qualquer uma).
    É o que faz o determinante e a inversa terem unidade."""
    if any(e.absoluta for e in M.elementos()):
        raise U.ErroDeUnidade(diz("matrizes.temperatura_matriz_use", f"{nome}: temperatura em °C ou °F na matriz; use K", nome=nome))
    comum = _dims_comuns(M)
    if comum is not None:
        return [comum] * M.m, [U.SEM] * M.n
    r, c = [None] * M.m, [None] * M.n
    nao_zero = {(i, j): M.linhas[i][j].dims for i in range(M.m) for j in range(M.n) if not _zero(M.linhas[i][j])}
    menos = lambda d: tuple(-x for x in d)  # noqa: E731
    for inicio in range(M.m):
        if r[inicio] is not None:
            continue
        r[inicio] = U.SEM
        fila = [("l", inicio)]
        while fila:
            lado, k = fila.pop()
            for (i, j), d in nao_zero.items():
                if lado == "l" and i == k:
                    esperado = U._soma(d, menos(r[i]))
                    if c[j] is None:
                        c[j] = esperado
                        fila.append(("c", j))
                    elif c[j] != esperado:
                        raise U.ErroDeUnidade(diz("matrizes.unidades_matriz_arrumam_linha_coluna", f"{nome}: as unidades da matriz não se arrumam por linha e coluna", nome=nome))
                elif lado == "c" and j == k:
                    esperado = U._soma(d, menos(c[j]))
                    if r[i] is None:
                        r[i] = esperado
                        fila.append(("l", i))
                    elif r[i] != esperado:
                        raise U.ErroDeUnidade(diz("matrizes.unidades_matriz_arrumam_linha_coluna", f"{nome}: as unidades da matriz não se arrumam por linha e coluna", nome=nome))
    return r, [x if x is not None else U.SEM for x in c]


def _exato(v) -> bool:
    if v.is_Rational:
        return True
    if v.is_Float or not v.is_number:
        return False
    re_, im_ = v.as_real_imag()
    return re_.is_Rational and im_.is_Rational


def _caminho_exato(A: sp.Matrix) -> bool:
    if all(_exato(v) for v in A):
        return True
    return A.rows <= MAX_EXATO_IRRACIONAL and not any(v.has(sp.Float) for v in A)


def _numero_mp(v):
    casas = max(C.dps_numerico(), mpmath.mp.dps)
    re_, im_ = sp.N(v, casas).as_real_imag()
    real = mpmath.mpf(sp.Float(re_, casas)._mpf_)
    return real if im_ == 0 else mpmath.mpc(real, mpmath.mpf(sp.Float(im_, casas)._mpf_))


def _para_mp(A: sp.Matrix):
    with mpmath.workdps(max(C.dps_numerico(), mpmath.mp.dps)):
        return mpmath.matrix([[_numero_mp(A[i, j]) for j in range(A.cols)] for i in range(A.rows)])


def _de_mp(x) -> sp.Expr:
    if isinstance(x, mpmath.mpc):
        re_, im_ = C._de_mp(x.real), C._de_mp(x.imag)
        return re_ + sp.I * im_ if im_ != 0 else re_
    return C._de_mp(x)


def _com_algarismos(x) -> sp.Expr:
    """O resultado guarda os algarismos a mais que os dados trouxeram: o autovalor 1 + 7·10⁻⁹¹ não vira 1."""
    casas = mpmath.mp.dps - 10
    if casas <= C.dps_numerico() or isinstance(x, mpmath.mpc) and x.imag != 0:
        return _de_mp(x)
    return sp.Float(mpmath.nstr(x.real, casas, strip_zeros=False), casas)


def _casas(A) -> int:
    """Os algarismos da conta: os de sempre, ou mais se um dado traz mais. O s que passa de 1 por 10⁻⁹⁰ perdia a diferença, e o determinante saía 0."""
    return max(C.dps_numerico(), *(int(f._prec * 0.302) + 15 if f._prec > 2 * mpmath.libmp.dps_to_prec(C.PRECISAO) else 0 for v in A for f in v.atoms(sp.Float)), 0)


def det(M: Matriz) -> U.Grandeza:
    _quadrada(M, "det")
    r, c = _estrutura(M, "det")
    A = valores(M)
    if _caminho_exato(A):
        valor = A.det(method="bareiss")
    else:
        from . import escala
        with mpmath.workdps(_casas(A)):
            valor = _com_algarismos(escala.det(_para_mp(A)))
    dims = U.SEM
    for d in r + c:
        dims = U._soma(dims, d)
    if not _exato_todos(A):
        valor = sp.simplify(valor) if not valor.has(sp.Float) else valor
    return U.Grandeza(C.compactar(valor), dims, avisos=M.avisos)


def _exato_todos(A: sp.Matrix) -> bool:
    return all(_exato(v) for v in A)


SEM_SABER_INVERSA = diz("matrizes.nao_saber_matriz_inversa_determinante", "não dá para saber se a matriz tem inversa: o determinante não se distingue de zero")


def inversa(M: Matriz) -> Matriz:
    _quadrada(M, diz("matrizes.inversa", "a inversa"))
    r, c = _estrutura(M, diz("matrizes.inversa", "a inversa"))
    A = valores(M)
    if _caminho_exato(A):
        d = A.det(method="bareiss")
        if (d if _exato_todos(A) else sp.simplify(d)) == 0:
            raise erro(diz("matrizes.matriz_singular_det_0_inversa", "matriz singular (det = 0): não tem inversa"))
        if not _exato_todos(A):
            from . import escala
            if escala.posto(A)[0] < A.rows:
                raise erro(SEM_SABER_INVERSA)
        B = A.inv(method="LU")
        if not _exato_todos(A):
            B = B.applyfunc(sp.simplify)
    else:
        from . import escala
        cheia, provado = escala.posto(A)
        if cheia < A.rows:
            raise erro(diz("matrizes.matriz_singular_det_0_inversa", "matriz singular (det = 0): não tem inversa") if provado else SEM_SABER_INVERSA)
        with mpmath.workdps(C.dps_numerico()):
            Amp = _para_mp(A)
            Bmp = escala.inversa(Amp)
            B = sp.Matrix([[_de_mp(Bmp[i, j]) for j in range(A.rows)] for i in range(A.rows)])
    menos = lambda d: tuple(-x for x in d)  # noqa: E731
    return criar([[U.Grandeza(C.compactar(B[i, j]), menos(U._soma(r[j], c[i])), avisos=M.avisos)
                   for j in range(M.n)] for i in range(M.m)])


POSTO_SEM_PROVA = diz("matrizes.posto_valor_muito_pequeno_contou", "posto: um valor muito pequeno contou como zero, sem prova de que é zero.")


def posto(M: Matriz) -> U.Grandeza:
    A = valores(M)
    if _exato_todos(A):
        return U.pura(sp.Integer(A.rank()))
    from . import escala
    r, provado = escala.posto(A)
    if not provado:
        C.confirmar.ressalva(POSTO_SEM_PROVA)
    return U.pura(sp.Integer(r))


def _unidade_dos_autovalores(M: Matriz) -> tuple:
    """Falta 1.0: a unidade L dos autovalores quando a matriz tem unidades diferentes por linha e coluna. Os
    autovalores têm unidade definida quando o elemento ij está em L + u_i − u_j (a matriz é parecida, por uma troca de
    unidades, com uma matriz toda em L): a diagonal fica em L e, fora dela, cada par (i, j) e (j, i) soma 2L. Cada
    elemento fora da diagonal que não é zero dá u_i − u_j + L = d_ij; os u se acham andando pela matriz, e L sai da
    diagonal ou do primeiro caminho que fecha uma volta. Senão, erro claro."""
    if any(e.absoluta for e in M.elementos()):
        raise U.ErroDeUnidade(diz("matrizes.autovalores_temperatura_matriz_use", "autovalores: temperatura em °C ou °F na matriz; use K"))
    n = M.n
    menos = lambda a, b: tuple(x - y for x, y in zip(a, b))  # noqa: E731
    mais = lambda a, b: tuple(x + y for x, y in zip(a, b))  # noqa: E731
    vezes = lambda k, a: tuple(k * x for x in a)  # noqa: E731
    explicar = (diz("matrizes.autovalores_unidades_matriz_dao_autovalor", "autovalores: as unidades da matriz não dão autovalor com unidade definida (a diagonal precisa de uma "
                "unidade só, e cada elemento ij, da unidade da diagonal vezes u_i / u_j)"))
    L_ = None
    for i in range(n):
        e = M.linhas[i][i]
        if not _zero(e):
            if L_ is not None and e.dims != L_:
                raise U.ErroDeUnidade(explicar)
            L_ = e.dims
    arestas = [(i, j, M.linhas[i][j].dims) for i in range(n) for j in range(n) if i != j and not _zero(M.linhas[i][j])]
    # u_k = a_k + b_k·L, com L ainda sem valor (b inteiro); u_i − u_j + L = d_ij
    u: dict = {}
    for inicio in range(n):
        if inicio in u:
            continue
        u[inicio] = (U.SEM, 0)
        fila = [inicio]
        while fila:
            k = fila.pop()
            for i, j, d in arestas:
                if k not in (i, j):
                    continue
                if i in u and j not in u:    # u_j = u_i + L − d
                    u[j] = (menos(u[i][0], d), u[i][1] + 1)
                    fila.append(j)
                elif j in u and i not in u:  # u_i = u_j − L + d
                    u[i] = (mais(u[j][0], d), u[j][1] - 1)
                    fila.append(i)
    for i, j, d in arestas:  # cada elemento confere: a_i − a_j − d + (b_i − b_j + 1)·L = 0
        resto, coef = menos(menos(u[i][0], u[j][0]), d), u[i][1] - u[j][1] + 1
        if coef == 0:
            if any(x != 0 for x in resto):
                raise U.ErroDeUnidade(explicar)
            continue
        achado = vezes(sp.Rational(-1, coef), resto)
        if L_ is None:
            L_ = achado
        elif achado != L_:
            raise U.ErroDeUnidade(explicar)
    return L_ if L_ is not None else U.SEM  # sem volta nem diagonal: os autovalores são todos zero


def _autovalores_exatos(A) -> list | None:
    """Os que são racionais ou de raiz quadrada, exatos. Os da cúbica e da quártica saem do próprio polinômio, com algarismos de sobra: a fórmula exata delas passa por números
    complexos mesmo com três raízes reais, e a conta era recusada. None: quem responde é a conta numérica de sempre."""
    if all(v.is_Rational for v in A):
        lista, polinomio = [], A.charpoly()
        for p, vezes in sp.Poly(polinomio.as_expr(), *polinomio.gens).factor_list()[1]:
            try:
                raizes = sp.roots(p, multiple=True) if p.degree() <= 2 else p.nroots(n=C.dps_numerico() + 10, maxsteps=200)
            except mpmath.libmp.NoConvergence:  # raízes quase iguais: quem responde é a conta da matriz
                return None
            lista += [C.compactar(v) for v in raizes] * vezes
        return lista if len(lista) == A.rows else None
    lista = A.eigenvals(multiple=True)
    if len(lista) != A.rows or any(p.exp.is_Rational and p.exp.q > 2 for v in lista for p in v.atoms(sp.Pow)) or any(v.has(sp.CRootOf) for v in lista):
        return None
    return [C.compactar(v) for v in lista]


def autovalores(M: Matriz) -> Matriz:
    _quadrada(M, "autovalores")
    dims = _dims_comuns(M)
    if dims is None:
        dims = _unidade_dos_autovalores(M)
    A = valores(M)
    lista = _autovalores_exatos(A) if A.rows <= MAX_EXATO_IRRACIONAL and not any(v.has(sp.Float) for v in A) else None
    if lista is None:
        with mpmath.workdps(_casas(A)):
            E = mpmath.eig(_para_mp(A), left=False, right=False)
            lista = [C.compactar(_com_algarismos(x)) for x in E]
    # ordem: da menor parte real para a maior (empate: parte imaginária)
    lista.sort(key=lambda v: tuple(float(sp.N(p, 20)) for p in C.partes(v)))
    return criar([[U.Grandeza(v, dims, avisos=M.avisos)] for v in lista])


def traco(M: Matriz) -> U.Grandeza:
    _quadrada(M, "traço")
    total = M.linhas[0][0]
    for k in range(1, M.n):
        total = somar(total, M.linhas[k][k])
    return _compactar(total)


def norma(M: Matriz) -> U.Grandeza:
    """Norma euclidiana do vetor (e de Frobenius da matriz): raiz da soma dos quadrados dos módulos."""
    dims = _dims_comuns(M)
    if dims is None:
        raise U.ErroDeUnidade(diz("matrizes.norma_elementos_precisam_ter_mesma", "norma: os elementos precisam ter a mesma unidade"))
    return U.Grandeza(C.compactar(sp.sqrt(sum(sp.Abs(e.valor) ** 2 for e in M.elementos()))), dims, avisos=M.avisos)


# ---------- montar e recortar ----------

def _como_matriz(x) -> Matriz:
    return x if isinstance(x, Matriz) else criar([[x]])


def aumentar(*partes) -> Matriz:
    ms = [_como_matriz(p) for p in partes]
    if any(p.m != ms[0].m for p in ms):
        raise erro(diz("matrizes.aumentar_junta_lado_lado_matrizes", "aumentar junta lado a lado: as matrizes precisam ter o mesmo número de linhas ("
                   + ", ".join(p.tamanho for p in ms) + ")", ms=', '.join((p.tamanho for p in ms))))
    return criar([sum((p.linhas[i] for p in ms), ()) for i in range(ms[0].m)])


def empilhar(*partes) -> Matriz:
    ms = [_como_matriz(p) for p in partes]
    if any(p.n != ms[0].n for p in ms):
        raise erro(diz("matrizes.empilhar_junta_embaixo_outra_matrizes", "empilhar junta uma embaixo da outra: as matrizes precisam ter o mesmo número de colunas ("
                   + ", ".join(p.tamanho for p in ms) + ")", ms=', '.join((p.tamanho for p in ms))))
    return criar([linha for p in ms for linha in p.linhas])


def _inteiro(q, onde: str) -> int:
    if isinstance(q, Matriz):
        raise erro(diz("matrizes.pede_numero_inteiro_matriz", f"{onde}: pede um número inteiro, não uma matriz", onde=onde))
    valor = q.valor if isinstance(q, U.Grandeza) else q
    if isinstance(q, U.Grandeza) and not q.sem_dimensao:
        raise U.ErroDeUnidade(diz("matrizes.pede_numero_inteiro_sem_unidade", f"{onde}: pede um número inteiro sem unidade", onde=onde))
    k = C._como_inteiro(valor) if isinstance(valor, sp.Expr) else None
    if k is None:
        raise erro(diz("matrizes.pede_numero_inteiro", f"{onde}: pede um número inteiro", onde=onde))
    return int(k)


def submatriz(M, i1, i2, j1, j2) -> Matriz:
    if not isinstance(M, Matriz):
        raise erro(diz("matrizes.submatriz_linha1_linha2_coluna1_coluna2", "submatriz(M; linha1; linha2; coluna1; coluna2) pede uma matriz"))
    a, b = _inteiro(i1, "submatriz"), _inteiro(i2, "submatriz")
    c, d = _inteiro(j1, "submatriz"), _inteiro(j2, "submatriz")
    if not (1 <= a <= b <= M.m and 1 <= c <= d <= M.n):
        raise erro(diz("matrizes.submatriz_fora_faixa_matriz_linhas", f"submatriz fora da faixa: a matriz é {M.tamanho} (linhas de 1 a {M.m}, colunas de 1 a {M.n}, "
                   "com a primeira antes da última)", tamanho=M.tamanho, m=M.m, n=M.n))
    return criar([M.linhas[i][c - 1:d] for i in range(a - 1, b)])


def indice(base, args: list):
    """v[i] e M[i; j], a partir de 1."""
    if not isinstance(base, Matriz):
        raise erro(diz("matrizes.indice_so_vale_vetor_matriz", "o índice [ ] só vale para vetor ou matriz"))
    if len(args) == 1:
        if not base.vetor:
            raise erro(diz("matrizes.matriz_use_dois_indices_linha", f"esta matriz é {base.tamanho}: use dois índices, M[linha; coluna]", tamanho=base.tamanho))
        k = _inteiro(args[0], diz("matrizes.indice", "o índice"))
        tamanho = base.m * base.n
        if not 1 <= k <= tamanho:
            raise erro(diz("matrizes.indice_fora_faixa_vetor_elemento", f"índice fora da faixa: o vetor tem {tamanho} elemento(s) (de 1 a {tamanho})", tamanho=tamanho))
        return list(base.elementos())[k - 1]
    if len(args) == 2:
        i, j = _inteiro(args[0], diz("matrizes.indice", "o índice")), _inteiro(args[1], diz("matrizes.indice", "o índice"))
        if not (1 <= i <= base.m and 1 <= j <= base.n):
            raise erro(diz("matrizes.indice_fora_faixa_matriz_linha", f"índice fora da faixa: a matriz é {base.tamanho} (linha de 1 a {base.m}, coluna de 1 a "
                       f"{base.n})", tamanho=base.tamanho, m=base.m, n=base.n))
        return base.linhas[i - 1][j - 1]
    raise erro(diz("matrizes.indice_posicao_vetor_duas_linha", "o índice tem uma posição (vetor) ou duas (linha; coluna)"))


# ---------- funções prontas de matriz ----------

def resolver_linear(A, b) -> Matriz:
    """resolverlin(A; b), o x de A·x = b, exato com racionais (a inversa de A vezes b, com as unidades da
    inversa). Um b em linha vale como coluna."""
    if not isinstance(A, Matriz):
        raise erro(diz("matrizes.resolverlin_matriz_quadrada_sistema", "resolverlin(A; b): A é a matriz quadrada do sistema"))
    if not isinstance(b, Matriz):
        b = criar([[b]])
    if b.m == 1 and b.n == A.m and A.m > 1:
        b = transposta(b)
    _quadrada(A, "resolverlin")
    if b.m != A.m:
        raise erro(diz("matrizes.resolverlin_linhas_precisam_iguais", f"resolverlin: A tem {A.m} linhas e b tem {b.m}; precisam ser iguais", m=A.m, m2=b.m))
    try:
        inv = inversa(A)
    except C.ErroDeCalculo as e:
        if tem(e, "matrizes.matriz_singular_det_0_inversa"):
            raise erro(diz("matrizes.nao_resolverlin_sistema_solucao_unica", "resolverlin: o sistema não tem solução única (det(A) = 0)")) from None
        raise
    x = operar("*", inv, b)
    return x if isinstance(x, Matriz) else criar([[x]])


def _so_matriz(nome: str, x) -> Matriz:
    if not isinstance(x, Matriz):
        raise erro(diz("matrizes.pede_vetor_matriz", f"{nome} pede um vetor ou uma matriz", nome=nome))
    return x


FUNCOES = {
    # nome: (argumentos, função)
    "det": (1, lambda M: det(_so_matriz("det", M))),
    "traço": (1, lambda M: traco(_so_matriz("traço", M))),
    "posto": (1, lambda M: posto(_so_matriz("posto", M))),
    "norma": (1, lambda M: norma(_so_matriz("norma", M))),
    "linhas": (1, lambda M: U.pura(sp.Integer(_so_matriz("linhas", M).m))),
    "colunas": (1, lambda M: U.pura(sp.Integer(_so_matriz("colunas", M).n))),
    "identidade": (1, identidade),
    "aumentar": ("n", aumentar),
    "empilhar": ("n", empilhar),
    "submatriz": (5, submatriz),
    "autovalores": (1, lambda M: autovalores(_so_matriz("autovalores", M))),
    "transposta": (1, lambda M: transposta(_so_matriz("transposta", M))),
    "inversa": (1, lambda M: inversa(_so_matriz("inversa", M))),
    "resolverlin": (2, resolver_linear),
}


def chamar(nome: str, args: list):
    aridade, fn = FUNCOES[nome]
    if aridade == "n":
        if not args:
            raise erro(diz("matrizes.pede_menos_argumento", f"{nome} pede ao menos um argumento", nome=nome))
    elif len(args) != aridade:
        raise erro(diz("matrizes.pede_argumento", f"{nome} pede {aridade} argumento(s)", nome=nome, aridade=aridade))
    return fn(*args)


# ---------- resultado ----------

def finito(M: Matriz) -> Matriz:
    for e in M.elementos():
        if e.valor.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
            raise erro(diz("matrizes.matriz_elemento_numero_finito", "a matriz tem um elemento que não é um número finito"))
    return M


def mostrar_matriz(r, M: Matriz, pedida: str | None, opcoes: dict, letra: str) -> None:
    """Preenche o resultado da região: texto em linhas ([1; 2 | 3; 4]), LaTeX em bmatrix e a unidade. Quando todos
    os elementos (fora os zeros) têm a mesma unidade, ela vai uma vez só, depois da matriz."""
    from .escrita import unidade_latex
    from .linear import ler_unidade
    convertidos = []
    for e in M.elementos():
        if pedida is not None and _zero(e):
            convertidos.append((e.valor, pedida))
        else:
            valor, unidade = U.valor_na_unidade(e, pedida)
            convertidos.append((valor, unidade or None))
    unidades = {u for (v, u), e in zip(convertidos, M.elementos()) if not (v.is_zero and e.sem_dimensao)}
    comum = next(iter(unidades)) if len(unidades) == 1 else (None if not unidades else False)
    notacao = opcoes.get("notacao")
    textos, latexes, precisos = [], [], []
    for valor, unidade in convertidos:
        re_, im_ = C.partes(valor)
        if not im_.is_zero:
            texto, latex, preciso = C.formatar_complexo(re_, im_, opcoes, None, letra)
            envolver = " " in texto
        else:
            texto, _n = C.formatar(re_, opcoes.get("casas"), notacao)
            from .cli import valor_latex
            latex, preciso, envolver = valor_latex(texto), str(sp.N(re_, C.PRECISAO)), False
        if comum is False and unidade:
            texto += f" {unidade}"
            latex = C.latex_com_unidade(latex, unidade, envolver)
        textos.append(texto)
        latexes.append(latex)
        precisos.append(preciso)

    def em_linhas(itens, col: str) -> list:
        return [col.join(itens[i * M.n:(i + 1) * M.n]) for i in range(M.m)]

    r.tipo_valor = "matriz"
    r.dimensao = [M.m, M.n]
    fim = ";]" if M.m == M.n == 1 else "]"  # a de um elemento só se escreve [5;], como no texto linear
    r.valor = "[" + " | ".join(em_linhas(textos, "; ")) + fim
    r.preciso = "[" + " | ".join(em_linhas(precisos, "; ")) + fim
    r.unidade = comum or None
    corpo = "\\\\".join(em_linhas(latexes, "&"))
    r.valor_latex = f"\\begin{{bmatrix}}{corpo}\\end{{bmatrix}}"
    if comum:
        r.valor_latex += "\\," + unidade_latex(ler_unidade(comum))
    if M.avisos:
        r.aviso = juntar("; ", sorted(M.avisos))
    return textos, latexes
