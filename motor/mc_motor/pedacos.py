# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A integral de uma função por partes: se, abs, max, min, sign. Carga em degraus, PWM, onda triangular, curva de carga.

O trecho é partido onde um ramo troca, e em cada pedaço o ramo é um só. Quem decide a troca tem de ser polinômio de grau até 2 em x: as raízes saem exatas, e o sinal entre
duas raízes seguidas não muda. O pedaço polinomial se integra exato. O outro, como o seno de meia onda, vai para a quadratura já sem quina.
Fora disso (None), segue o caminho de sempre. Cada pedaço é conferido no meio contra a expressão que a pessoa escreveu, que também confere as unidades."""
from __future__ import annotations

from types import SimpleNamespace

import mpmath
import sympy as sp

from .mensagens import INTEGRAL_NAO_EXISTE, tem
from . import calculo as C
from . import linear as L
from . import unidades as U

MAX_PEDACOS = 64
PERTO = sp.Rational(1, 10**12)  # o vizinho que diz se a função existe dos dois lados
_RAMOS = ("se", "if", "abs", "max", "min", "sign")
_CONSTANTES = {"π": sp.pi, "pi": sp.pi, "e": sp.E}
_CASAS = 50


class _Fora(Exception):
    pass


class _Corte(Exception):
    """O ramo troca dentro do trecho: os pontos em que ele se parte."""


def _pol(n, x):
    """A árvore só com números como polinômio em x."""
    if isinstance(n, L.Numero):
        return sp.Rational(n.valor.numerator, n.valor.denominator)
    if isinstance(n, L.Nome):
        if n.nome == x.name:
            return x
        if n.nome in _CONSTANTES:
            return _CONSTANTES[n.nome]
        raise _Fora
    if isinstance(n, L.Parenteses):
        return _pol(n.expr, x)
    if isinstance(n, L.Oposto):
        return -_pol(n.arg, x)
    if isinstance(n, L.Chamada) and n.nome == "sqrt" and len(n.args) == 1:
        v = _pol(n.args[0], x)
        if v.has(x) or not v.is_nonnegative:
            raise _Fora
        return sp.sqrt(v)
    if not isinstance(n, L.Operacao):
        raise _Fora
    a, b = _pol(n.esq, x), _pol(n.dir, x)
    if n.op in ("+", "-"):
        return sp.expand(a + b if n.op == "+" else a - b)
    if n.op in ("*", "×"):
        return sp.expand(a * b)
    if n.op == "/" and not b.has(x) and b.is_zero is False:
        return sp.expand(a / b)
    if n.op == "^" and b.is_Integer and (0 <= b <= 12 or not a.has(x) and a.is_zero is False and abs(b) <= 200):
        return sp.expand(a**b)
    raise _Fora


def _sinal(v) -> int:
    n = sp.N(v, _CASAS)
    if v.is_zero or n == 0:
        if v.is_zero:
            return 0
        raise _Fora
    if not n.is_real or abs(n) < sp.Float("1e-30") * max([sp.S.One, *(abs(sp.N(t, 15)) for t in sp.Add.make_args(v))]):
        raise _Fora
    return 1 if n > 0 else -1


class _Trecho:
    """Um trecho de p a q (p < q): lê a árvore com o ramo do meio dele, ou levanta _Corte com as raízes que ficam lá dentro."""

    def __init__(self, x, p, q):
        self.x, self.p, self.q, self.meio = x, p, q, (p + q) / 2

    def lado(self, g) -> int:
        """O sinal de g no trecho todo; 0 só se g é zero nele todo."""
        g = sp.expand(g)
        if not g.has(self.x):
            return _sinal(g) if g != 0 else 0
        p = sp.Poly(g, self.x)
        if p.degree() > 2 or not all(c.is_real for c in p.all_coeffs()):
            raise _Fora
        if p.degree() == 1:
            raizes = [-p.nth(0) / p.nth(1)]
        else:
            d = sp.expand(p.discriminant())
            s = _sinal(d) if d != 0 else 0
            raizes = [] if s < 0 else [(-p.nth(1) + k * sp.sqrt(d)) / (2 * p.nth(2)) for k in ((-1, 1) if s else (1,))]
        dentro = [r for r in raizes if self.dentro(r)]
        if dentro:
            raise _Corte(dentro)
        return _sinal(g.subs(self.x, self.meio))

    def dentro(self, r) -> bool:
        largura = sp.N(self.q - self.p, _CASAS)
        a, b = sp.N(r - self.p, _CASAS), sp.N(self.q - r, _CASAS)
        if min(abs(a), abs(b)) < largura * sp.Float("1e-30"):  # é a própria ponta, ou não se distingue dela
            if sp.simplify(r - self.p) != 0 and sp.simplify(self.q - r) != 0:
                raise _Fora
            return False
        return a > 0 and b > 0

    def verdade(self, n) -> bool:
        if isinstance(n, L.Parenteses):
            return self.verdade(n.expr)
        if isinstance(n, L.Nao):
            return not self.verdade(n.arg)
        if isinstance(n, L.Operacao) and n.op in L.LOGICOS:
            a, b = self.verdade(n.esq), self.verdade(n.dir)
            return (a and b) if n.op == "e" else (a or b) if n.op == "ou" else a != b
        if isinstance(n, L.Operacao) and n.op in L.COMPARACOES:
            s = self.lado(_pol(self.ler(n.esq), self.x) - _pol(self.ler(n.dir), self.x))
            return {"<": s < 0, ">": s > 0, "<=": s <= 0, ">=": s >= 0, "==": s == 0, "<>": s != 0}[n.op]
        return self.lado(_pol(self.ler(n), self.x)) != 0

    def ler(self, n):
        """A mesma árvore, com cada ramo escolhido."""
        if isinstance(n, L.Parenteses):
            return L.Parenteses(self.ler(n.expr))
        if isinstance(n, L.Oposto):
            return L.Oposto(self.ler(n.arg))
        if isinstance(n, L.Nao) or isinstance(n, L.Operacao) and n.op in (*L.LOGICOS, *L.COMPARACOES):
            return _numero(int(self.verdade(n)))
        if isinstance(n, L.Operacao):
            return L.Operacao(n.op, self.ler(n.esq), self.ler(n.dir))
        if isinstance(n, L.Chamada):
            if n.nome in ("se", "if"):
                if len(n.args) != 3:
                    raise _Fora
                return L.Parenteses(self.ler(n.args[1] if self.verdade(n.args[0]) else n.args[2]))
            args = [self.ler(a) for a in n.args]
            if n.nome in ("abs", "sign") and len(args) == 1:
                s = self.lado(_pol(args[0], self.x))
                return _numero(s) if n.nome == "sign" else L.Parenteses(L.Oposto(L.Parenteses(args[0])) if s < 0 else args[0])
            if n.nome in ("max", "min") and args:
                melhor = args[0]
                for a in args[1:]:
                    s = self.lado(_pol(a, self.x) - _pol(melhor, self.x))
                    if (s > 0) == (n.nome == "max") and s:
                        melhor = a
                return L.Parenteses(melhor)
            return L.Chamada(n.nome, tuple(args))
        return n


def _numero(v):
    from fractions import Fraction
    q = sp.Rational(v)
    return L.Numero(str(q), Fraction(int(q.p), int(q.q)))


def _tem_ramo(no, amb, fundo=0) -> bool:
    for n in C._nos(no):
        if isinstance(n, L.Operacao) and n.op in L.COMPARACOES or isinstance(n, L.Chamada) and n.nome in _RAMOS and n.nome not in amb.nomes:
            return True
        if isinstance(n, L.Chamada) and n.nome in amb.nomes and fundo < 8 and isinstance(f := amb.nomes[n.nome][1], C._Funcao) and _tem_ramo(f.expr, f.ambiente, fundo + 1):
            return True
    return False


def integral(no, amb, locais) -> U.Grandeza | None:
    """A integral definida `no`, ou None se ela não é destas. Pode levantar o erro de unidade da expressão."""
    if not _tem_ramo(no.args[0], amb):
        return None
    try:
        return _integral(no, amb, locais)
    except (_Fora, sp.PolynomialError, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError, KeyError, C.Aviso):
        return None


def _integral(no, amb, locais):
    from . import selos
    a0, b0 = C._limite(no.args[2], amb, locais), C._limite(no.args[3], amb, locais)
    dims_x = b0.dims if a0.sem_dimensao and a0.valor.is_zero else a0.dims
    if b0.dims != dims_x and not (b0.sem_dimensao and b0.valor.is_zero) or a0.absoluta or b0.absoluta:
        return None
    aproximados = []
    nomes = {**amb.nomes, **{k: (k, v) for k, v in locais.items()}}
    op = selos._so_numeros(L.Chamada("integral", (no.args[0], no.args[1])), SimpleNamespace(unidade=None), nomes, frozenset(), aproximados)
    x = sp.Symbol(no.args[1].nome, real=True)
    pontas = []
    for q in (a0, b0):
        if q.valor.has(sp.Float):
            aproximados.append(q)
        # o valor como está: arredondar para uma fração curta punha 3 − h e 3 + h no mesmo 3, e a derivada da área dava 0
        pontas.append(sp.Rational(sp.N(q.valor, C._dps())) if q.valor.has(sp.Float) else q.valor)
    if not all(v.is_number and v.is_real and v.is_finite for v in pontas):
        return None
    sinal = _sinal(pontas[1] - pontas[0]) if pontas[1] != pontas[0] else 0
    if not sinal:
        return None
    fila, prontos = [tuple(pontas[::sinal])], []
    while fila:
        p, q = fila.pop()
        try:
            prontos.append((p, q, _Trecho(x, p, q).ler(op.args[0])))
        except _Corte as corte:
            raizes = sorted(set(corte.args[0]), key=lambda r: sp.N(r, _CASAS))
            fila += list(zip((p, *raizes), (*raizes, q)))
        if len(fila) + len(prontos) > MAX_PEDACOS:
            return None
    f = C._FuncaoNumerica(no.args[0], no.args[1].nome, dims_x, amb, locais, "integral")
    total, erro, exato = sp.S.Zero, mpmath.mpf(0), not aproximados
    for p, q, corpo in prontos:
        meio = p + (q - p) * sp.Rational(5, 13)
        escrita = f.grandeza(meio if exato else sp.N(meio, C._dps())).valor
        try:
            e = _pol(corpo, x)
        except _Fora:
            e = None
        if e is not None:
            valor, aqui = sp.expand(sp.integrate(e, (x, p, q))), e.subs(x, meio)
        else:
            exato = False
            try:
                parte = C._numerica_sem_relogio(L.Chamada("integral", (corpo, no.args[1], _arvore(p), _arvore(q))), C.Ambiente(), {})
            except C.ErroDeCalculo as motivo:
                if tem(motivo, *INTEGRAL_NAO_EXISTE):
                    raise
                return None  # um pico estreito no pedaço, por exemplo: o caminho de sempre sabe procurar
            valor, aqui = parte.valor, C._num(C.avaliar_grandeza(corpo, C.Ambiente(), {x.name: U.pura(sp.N(meio, C._dps()))})).valor
            erro += mpmath.mpf(getattr(C._erro_integral, "valor", None) or 0)
        if abs(sp.N(aqui - escrita, 30)) > sp.Float("1e-20") * max(abs(sp.N(aqui, 15)), abs(sp.N(escrita, 15)), sp.Float("1e-300")):
            return None
        total += valor
    if f.avisos:
        return None
    C._erro_integral.valor = mpmath.nstr(erro, 5) if erro else None
    total = sinal * total
    return U.Grandeza(total if exato else sp.N(total, C._dps()), tuple(i + j for i, j in zip(f.dims, dims_x)))


# Contínuas em todo ponto real em que têm valor. O que não está aqui (floor, mod, round, atan2 e a função que vier) segue o caminho de sempre, que recusa no salto.
_CONTINUAS = frozenset(("sin", "cos", "tan", "exp", "sinh", "cosh", "tanh", "asin", "acos", "atan", "asinh", "ln", "log10", "log2", "sqrt", "erf", "erfc"))


def _so_continuas(n) -> bool:
    if isinstance(n, (L.Numero, L.Nome)):
        return True
    if isinstance(n, L.Parenteses):
        return _so_continuas(n.expr)
    if isinstance(n, (L.Oposto, L.Graus)):
        return _so_continuas(n.arg)
    if isinstance(n, L.Operacao):
        return n.op in ("+", "-", "*", "×", "/", "^") and _so_continuas(n.esq) and _so_continuas(n.dir)
    if isinstance(n, L.Chamada) and C.nome_oficial(n.nome) == "root" and len(n.args) == 2 and isinstance(n.args[1], L.Numero) and n.args[1].valor.denominator == 1:
        return n.args[1].valor.numerator % 2 == 1 and _so_continuas(n.args[0])  # a raiz cúbica; a de índice par tem borda
    return isinstance(n, L.Chamada) and len(n.args) == 1 and (C.nome_oficial(n.nome) in _CONTINUAS or n.nome == "log") and _so_continuas(n.args[0])


def no_ponto(corpo, x, p):
    """O valor de `corpo`, só com números em letras, no ponto p, se ele é contínuo ali; None se salta. De cada lado o ramo é um só até o corte mais próximo."""
    lados = []
    for lado in (-1, 1):
        q = p + lado
        for _ in range(MAX_PEDACOS):
            try:
                trecho = _Trecho(x, *((p, q) if lado > 0 else (q, p))).ler(corpo)
                break
            except _Corte as corte:
                q = min(corte.args[0], key=lambda r: abs(sp.N(r - p, _CASAS)))
        else:
            return None
        if not _so_continuas(trecho):
            return None
        perto = C._num(C.avaliar_grandeza(trecho, C.Ambiente(), {x.name: U.pura(p + lado * PERTO * (1 + abs(sp.Rational(sp.N(p, 20)))))})).valor
        if not (sp.N(perto, 20).is_real and sp.N(perto, 20).is_finite):
            return None  # na borda do domínio: a área só existe de um lado
        lados.append(C._num(C.avaliar_grandeza(trecho, C.Ambiente(), {x.name: U.pura(p)})).valor)
    a, b = lados
    return a if a == b or C.D.nulo(a - b) else None


def _arvore(v):
    """O limite de um pedaço como número da árvore: a raiz irracional entra com algarismos de sobra."""
    return _numero(v if v.is_Rational else sp.Rational(sp.N(v, C._dps() + 20)))
