# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Decisões que não dependem do tamanho dos números: um valor é zero porque se prova, e não porque é pequeno perto de outro.

`sinal_certo` responde com intervalos. A eliminação do posto escolhe só pivôs provados diferentes de zero; quando não dá para decidir, quem chamou avisa.
As raízes do polinômio são achadas com a variável dividida pelo tamanho delas."""
from __future__ import annotations

import mpmath
import sympy as sp

from .mensagens import diz
from . import calculo as C
from . import identidade

CASAS = 90
FOLGA_ARREDONDADO = -28  # um número de 30 algarismos vale com esta folga relativa


class Indecisa(Exception):
    """Não se prova que o valor é zero, nem que não é."""


# ---------- posto ----------

class _Entrada:
    """Um valor em intervalo (para provar que não é zero) e, quando se tem, a expressão exata (para provar que é)."""
    __slots__ = ("i", "x")

    def __init__(self, i, x):
        self.i, self.x = i, x


def _entrada(iv, v):
    v = sp.sympify(v)
    if v.is_Rational:
        return _Entrada(iv.mpc(iv.mpf(int(v.p)) / int(v.q), 0), v)
    partes = []
    with mpmath.workdps(CASAS + 10):
        for p in v.as_real_imag():
            m = mpmath.mpf(sp.N(p, CASAS + 5)._to_mpmath(mpmath.mp.prec)) if p != 0 else mpmath.mpf(0)
            e = abs(m) * mpmath.mpf(10) ** (FOLGA_ARREDONDADO if p.has(sp.Float) else 10 - CASAS)
            partes.append(iv.mpf([m - e, m + e]))
    return _Entrada(iv.mpc(*partes), None if v.has(sp.Float) else v)


def _nao_zero(e) -> bool:
    return not (0 in e.i.real and 0 in e.i.imag)


def _zero(e) -> bool:
    if e.x is None:
        return e.i.real.a == e.i.real.b == e.i.imag.a == e.i.imag.b == 0
    x = e.x
    if x == 0:
        return True
    if not identidade.cabe(x):
        return False
    return all(p == 0 or identidade.zero(p) for p in x.as_real_imag())


def _incerteza(e):
    com = lambda t: mpmath.mpf(t.mid)  # noqa: E731
    return (com(e.i.real.delta) + com(e.i.imag.delta)) / (abs(com(e.i.real)) + abs(com(e.i.imag)))


def posto(A: sp.Matrix) -> tuple:
    """(posto, tudo provado?). A eliminação de Gauss com pivôs provados. A entrada que não se decide conta como zero, e o segundo valor vira False."""
    from mpmath.ctx_iv import MPIntervalContext
    iv = MPIntervalContext()
    iv.dps = CASAS
    linhas = [[_entrada(iv, A[i, j]) for j in range(A.cols)] for i in range(A.rows)]
    r, provado = 0, True
    for j in range(A.cols):
        if r == A.rows:
            break
        candidatos = [k for k in range(r, A.rows) if _nao_zero(linhas[k][j])]
        if not candidatos:
            provado = provado and all(_zero(linhas[k][j]) for k in range(r, A.rows))
            continue
        # o pivô mais bem conhecido: o de menor incerteza relativa
        k = min(candidatos, key=lambda k: _incerteza(linhas[k][j]))
        linhas[r], linhas[k] = linhas[k], linhas[r]
        p = linhas[r][j]
        for m in range(r + 1, A.rows):
            alvo = linhas[m][j]
            if alvo.x == 0:
                continue
            for c in range(j + 1, A.cols):
                a, b = linhas[m][c], linhas[r][c]
                x = None if None in (a.x, b.x, alvo.x, p.x) else a.x - alvo.x * b.x / p.x
                if x is not None and not x.is_Rational and not identidade.cabe(x):
                    x = None
                novo = a.i - alvo.i * b.i / p.i
                if x is not None and x.is_Rational:
                    novo = _entrada(iv, x).i
                linhas[m][c] = _Entrada(novo, x)
            linhas[m][j] = _entrada(iv, 0)
        r += 1
    return r, provado


def equilibrar(A) -> tuple:
    """(B, linhas, colunas), com A[i, j] = linhas[i]·B[i, j]·colunas[j] e o maior de cada linha e coluna perto de 1. O mpmath chama de singular a matriz com um
    pivô pequeno perto do maior; depois disto, uma linha em 10⁻⁷⁰ não é pequena."""
    m, n = A.rows, A.cols
    linhas, colunas, B = [mpmath.mpf(1)] * m, [mpmath.mpf(1)] * n, A.copy()
    for _ in range(3):
        for i in range(m):
            t = max(abs(B[i, j]) for j in range(n))
            if t:
                t = mpmath.ldexp(1, mpmath.frexp(t)[1])  # potência de 2: a divisão é exata
                linhas[i] *= t
                for j in range(n):
                    B[i, j] /= t
        for j in range(n):
            t = max(abs(B[i, j]) for i in range(m))
            if t:
                t = mpmath.ldexp(1, mpmath.frexp(t)[1])
                colunas[j] *= t
                for i in range(m):
                    B[i, j] /= t
    return B, linhas, colunas


def inversa(A):
    B, linhas, colunas = equilibrar(A)
    try:
        R = mpmath.inverse(B)
    except ZeroDivisionError:
        raise C.ErroDeCalculo(diz("escala.matriz_perto_demais_ter_inversa", "a matriz está perto demais de não ter inversa para calcular com segurança")) from None
    return mpmath.matrix([[R[i, j] / colunas[i] / linhas[j] for j in range(A.rows)] for i in range(A.cols)])


def det(A):
    """O determinante por eliminação com o maior pivô, sem tolerância: um pivô só conta como zero se for zero."""
    B, linhas, colunas = equilibrar(A)
    n, d = A.rows, mpmath.mpf(1)
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(B[i, k]))
        if B[p, k] == 0:
            return mpmath.mpf(0)
        if p != k:
            d = -d
            for j in range(n):
                B[p, j], B[k, j] = B[k, j], B[p, j]
        d *= B[k, k]
        for i in range(k + 1, n):
            f = B[i, k] / B[k, k]
            for j in range(k, n):
                B[i, j] -= f * B[k, j]
    for t in (*linhas, *colunas):
        d *= t
    return d


# ---------- raízes de um polinômio ----------

def _tamanho_das_raizes(cs) -> mpmath.mpf:
    """O limite de Fujiwara: nenhuma raiz passa do dobro disto em módulo, e a maior não é muito menor."""
    n = len(cs) - 1
    return max((abs(c / cs[0]) ** (mpmath.mpf(1) / k) for k, c in enumerate(cs[1:], 1) if c), default=mpmath.mpf(1)) if n else mpmath.mpf(1)


def _numericas(cs, algarismos: int) -> list:
    """As raízes de um polinômio (coeficientes do mpmath, do maior grau para o menor), cada uma com a precisão relativa dela."""
    with mpmath.workdps(algarismos + 25):
        while cs and cs[-1] == 0:  # x = 0 exato sai antes
            return [mpmath.mpf(0)] + _numericas(cs[:-1], algarismos)
        if len(cs) < 2:
            return []
        t = _tamanho_das_raizes(cs)
        n = len(cs) - 1
        u = [c * t ** (n - k) / (cs[0] * t ** n) for k, c in enumerate(cs)]
        for extra in (10, 30, 80):
            try:
                rs = mpmath.polyroots(u, maxsteps=300, extraprec=n * extra, cleanup=False)
                break
            except mpmath.libmp.NoConvergence:
                rs = None
        if rs is None:
            raise C.ErroDeCalculo(diz("escala.raizes_calculo_numerico_convergiu", "raizes: o cálculo numérico não convergiu"))
        d = [c * (n - k) for k, c in enumerate(u[:-1])]
        saida = []
        for r in rs:  # Newton: a raiz pequena, ao lado de uma grande, chega à precisão relativa dela
            for _ in range(60):
                inclinacao = mpmath.polyval(d, r)
                if inclinacao == 0:
                    break
                passo = mpmath.polyval(u, r) / inclinacao
                r -= passo
                if abs(passo) <= abs(r) * mpmath.mpf(10) ** (-algarismos - 5):
                    break
            saida.append(r * t)
        return saida


def _para_mp(c, algarismos):
    re_, im_ = sp.N(c, algarismos + 25).as_real_imag()
    com = lambda p: mpmath.mpf(sp.Float(p, algarismos + 25)._mpf_) if p != 0 else mpmath.mpf(0)  # noqa: E731
    return com(re_) if im_ == 0 else mpmath.mpc(com(re_), com(im_))


def raizes(poli: sp.Poly, algarismos: int) -> tuple:
    """([raízes, com as repetidas], tudo decidido?). Quantas são reais se conta de forma exata (Sturm) quando os coeficientes são racionais; senão, a raiz é
    real se o polinômio troca de sinal em volta dela, provado com intervalos."""
    fatores = [(poli, 1)]
    racional = all(c.is_Rational for c in poli.all_coeffs())
    if racional:
        fatores = [(sp.Poly(f, *poli.gens, domain="QQ"), m) for f, m in sp.Poly(poli, *poli.gens, domain="QQ").sqf_list()[1]]
    saida, decidido = [], True
    for f, vezes in fatores:
        cs = f.all_coeffs()
        with mpmath.workdps(algarismos + 25):
            rs = _numericas([_para_mp(c, algarismos) for c in cs], algarismos)
            if any(c.has(sp.I) for c in cs):
                pass
            elif racional:
                rs.sort(key=lambda r: abs(mpmath.im(r)) / abs(r) if r else mpmath.mpf(0))
                k = int(f.count_roots())
                rs = [mpmath.re(r) if i < k else r for i, r in enumerate(rs)]
            else:
                rs, certo = _reais_por_sinal(cs, rs)
                decidido &= certo
            rs = [_limpa(r, algarismos) for r in rs]
        saida += [r for r in rs for _ in range(vezes)]
    return saida, decidido


def _limpa(r, algarismos):
    """Num complexo, a parte que fica além dos algarismos da conta é resto de arredondamento: ±1,39i não tem parte real."""
    if not isinstance(r, mpmath.mpc):
        return r
    piso = abs(r) * mpmath.mpf(10) ** -algarismos
    return mpmath.mpc(0 if abs(r.real) < piso else r.real, r.imag)


def _reais_por_sinal(cs, rs) -> tuple:
    from mpmath.ctx_iv import MPIntervalContext
    iv = MPIntervalContext()
    iv.dps = CASAS
    coefs = [_entrada(iv, c).i.real for c in cs]

    def sinal(t):
        v = iv.mpf(0)
        for c in coefs:
            v = v * iv.mpf(t) + c
        return 0 if 0 in v else 1 if v.a > 0 else -1

    saida, certo = [], True
    for r in rs:
        x, y = mpmath.re(r), mpmath.im(r)
        if y == 0 or abs(y) > abs(r) * mpmath.mpf("1e-9"):
            saida.append(r)
            continue
        d = max(abs(r) * mpmath.mpf("1e-12"), 2 * abs(y))
        if sinal(x - d) * sinal(x + d) == -1:
            saida.append(x)
        else:  # um par que quase se toca, ou coeficientes sem algarismos para separar
            saida.append(r if abs(y) > abs(r) * mpmath.mpf("1e-20") else x)
            certo = False
    return saida, certo
