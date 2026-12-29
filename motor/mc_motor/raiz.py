# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A raiz do resolver: achar é uma coisa, provar é outra.

**Achar.** O caminho de sempre roda primeiro. Se o que ele traz não passa na prova, a busca segue pelo erro relativo em x (e não pelo tamanho do
que sobra, que depende da escala da equação) e, por fim, olha pontos cada vez mais longe do chute até a função trocar de sinal.

**Provar.** A equação é avaliada com intervalos: o valor verdadeiro nunca sai de dentro. Se a função está definida e é contínua no trecho inteiro em
volta de r, e tem sinal certo e contrário nas duas pontas, há uma raiz ali dentro. Um salto ou um polo não passam, porque a continuidade se
verifica no trecho todo; um sinal que é só arredondamento também não, porque o intervalo dele contém o zero.

A raiz em que a curva só encosta não troca de sinal. Ela só vale se o zero se demonstra na expressão exata.

Num sistema, a prova é a do passo de Newton com intervalos: se a caixa em volta da resposta entra nela mesma, há uma raiz só dentro dela."""
from __future__ import annotations

import time
from fractions import Fraction as Q

import mpmath
import sympy as sp
from mpmath.ctx_iv import MPIntervalContext

from .mensagens import Molde, diz
from . import calculo as C
from . import escala as E
from . import identidade
from . import linear as L
from . import matrizes as M
from . import unidades as U

CASAS = 80
LARGURAS = ("1e-20", "1e-16", "1e-13")  # metade do trecho da prova, relativa à raiz; a tela mostra dez algarismos
PRAZO_DA_BUSCA = 3.0  # segundos da busca longe do chute; ela só acrescenta respostas
LONGE = 220  # dobras do chute para cada lado
MAX_SOMA = 500
SEM_PROVA = diz("raiz.resolver_raiz_achada_aproximacao_sem", "resolver: raiz achada por aproximação, sem prova de que existe. Confira à mão.")
OUTRO_SINAL = diz("raiz.resolver_raiz_sinal_contrario_chute", "resolver: a raiz tem o sinal contrário ao do chute.")
SISTEMA_SEM_PROVA = diz("raiz.resolver_resposta_achada_aproximacao_sem", "resolver: resposta achada por aproximação, sem prova de que resolve o sistema. Confira à mão.")
NAO_CONVERGIU = diz("raiz.nao_resolver_convergiu_partir_deste", "resolver não convergiu a partir deste chute; tente outro chute, mais perto da resposta")
SO_ENCOSTA = Molde("raiz.perto_curva_aproxima_zero_sem", "perto de {x} a curva se aproxima de zero sem trocar de sinal, e não dá para provar que ali há uma raiz. Num polinômio, use "
              "raizes(p; x)")


class Fora(Exception):
    """Os intervalos não sabem avaliar esta parte da equação."""


class Descontinua(Exception):
    """A função não está definida, ou pode saltar, em algum ponto do trecho."""


# ---------- a equação com intervalos ----------

class _Valor:
    """Um intervalo e, num sistema, as derivadas dele em cada incógnita (também intervalos)."""
    __slots__ = ("v", "d")

    def __init__(self, v, d=()):
        self.v, self.d = v, tuple(d)


class Avaliador:
    def __init__(self, amb, locais, derivadas: bool = False):
        self.iv = MPIntervalContext()
        self.iv.dps = CASAS
        self.amb, self.locais, self.derivadas = amb, locais, derivadas
        self.guardados: dict = {}  # as partes sem incógnita, já calculadas pelo motor
        self.indices: dict[int, U.Grandeza] = {}
        self.n = 0

    # ---------- entrada e constantes ----------

    def ponto(self, x):
        return self.iv.mpf(x)

    def numero(self, v):
        """Um valor do motor: racional exato; irracional ou arredondado, com a folga dos algarismos que tem."""
        v = sp.sympify(v)
        if v.is_Rational:
            return self.iv.mpf(int(v.p)) / int(v.q)
        folga = -28 if v.has(sp.Float) else 10 - CASAS
        with mpmath.workdps(CASAS + 10):
            n = sp.N(v, CASAS + 5)
            if not n.is_Float:
                raise Fora
            m = mpmath.mpf(n._mpf_)
            e = abs(m) * mpmath.mpf(10) ** folga
            return self.iv.mpf([m - e, m + e])

    def constante(self, no, amb, locais):
        chave = id(no), id(amb), tuple(sorted((k, id(q)) for k, q in locais.items()))
        if chave not in self.guardados:
            q = C._num(C.avaliar_grandeza(no, amb, locais))
            if isinstance(q, M.Matriz) or not isinstance(q, U.Grandeza) or q.absoluta:
                raise Fora
            # A chave usa identidade. Manter vivos todos os objetos da chave
            # impede que o Python reutilize o id de uma parcela anterior.
            if len(self.guardados) >= 8192:
                self.guardados.clear()
            self.guardados[chave] = self.numero(q.valor), no, amb, tuple(locais.values())
        return _Valor(self.guardados[chave][0], [self.iv.mpf(0)] * self.n)

    @staticmethod
    def _usa(no, dep) -> bool:
        return any(isinstance(n, L.Nome) and n.nome in dep for n in C._nos(no))

    # ---------- a árvore ----------

    def ver(self, no, dep: dict, amb=None, locais=None) -> _Valor:
        """O intervalo de `no`; `dep`: {nome: _Valor} das incógnitas e do que depende delas."""
        amb, locais = self.amb if amb is None else amb, self.locais if locais is None else locais
        if not self._usa(no, dep):
            return self.constante(no, amb, locais)
        if isinstance(no, L.Nome):
            return dep[no.nome]
        if isinstance(no, L.Parenteses):
            return self.ver(no.expr, dep, amb, locais)
        if isinstance(no, L.Oposto):
            a = self.ver(no.arg, dep, amb, locais)
            return _Valor(-a.v, [-t for t in a.d])
        if isinstance(no, L.Graus):
            return self.vezes(self.ver(no.arg, dep, amb, locais), self.fixo(+self.iv.pi / 180))
        if isinstance(no, L.Medida):
            q = C._num(C.avaliar_grandeza(L.Medida(L.Numero("1", Q(1)), no.unidade), amb, locais))
            if q.absoluta or q.escala:
                raise Fora
            return self.vezes(self.ver(no.arg, dep, amb, locais), self.fixo(self.numero(q.valor)))
        if isinstance(no, L.Operacao):
            return self.operacao(no, dep, amb, locais)
        if isinstance(no, L.Chamada):
            return self.chamada(no, dep, amb, locais)
        raise Fora

    def fixo(self, v) -> _Valor:
        return _Valor(v, [self.iv.mpf(0)] * self.n)

    def vezes(self, a, b):
        return _Valor(a.v * b.v, [p * b.v + a.v * q for p, q in zip(a.d, b.d)])

    def inverso(self, a):
        if 0 in a.v:
            raise Descontinua
        r = 1 / a.v
        return _Valor(r, [-p * r * r for p in a.d])

    def composta(self, a, valor, derivada):
        """f(a), com o intervalo de f e o de f' em a."""
        return _Valor(valor, [p * derivada() for p in a.d])

    def operacao(self, no, dep, amb, locais):
        if no.op not in ("+", "-", "*", "/", "^"):
            raise Fora
        if no.op == "^":
            return self.potencia(no, dep, amb, locais)
        a, b = self.ver(no.esq, dep, amb, locais), self.ver(no.dir, dep, amb, locais)
        if no.op == "+":
            return _Valor(a.v + b.v, [p + q for p, q in zip(a.d, b.d)])
        if no.op == "-":
            return _Valor(a.v - b.v, [p - q for p, q in zip(a.d, b.d)])
        return self.vezes(a, b if no.op == "*" else self.inverso(b))

    def potencia(self, no, dep, amb, locais):
        a = self.ver(no.esq, dep, amb, locais)
        if not self._usa(no.dir, dep):
            q = C._num(C.avaliar_grandeza(no.dir, amb, locais))
            p = q.valor if isinstance(q, U.Grandeza) else None
            if p is not None and p.is_Integer and abs(p) <= 1000:
                p = int(p)
                if p < 0:
                    a, p = self.inverso(a), -p
                return self.composta(a, a.v ** p, lambda: p * a.v ** (p - 1) if p else self.iv.mpf(0))
        b = self.ver(no.dir, dep, amb, locais)
        if not a.v.a > 0:
            raise Descontinua if a.v.b > 0 else Fora
        return self.exp(self.vezes(b, self.ln(a)))

    def exp(self, a):
        r = self.iv.exp(a.v)
        return self.composta(a, r, lambda: r)

    def ln(self, a):
        if not a.v.a > 0:
            raise Descontinua
        return self.composta(a, self.iv.log(a.v), lambda: 1 / a.v)

    def raiz(self, a, n: int):
        if n % 2 and a.v.b < 0:
            r = self.raiz(_Valor(-a.v, [-p for p in a.d]), n)
            return _Valor(-r.v, [-p for p in r.d])
        if a.v.a > 0:
            r = self.iv.exp(self.iv.log(a.v) / n)
            return self.composta(a, r, lambda: r / (n * a.v))
        if self.derivadas or (a.v.a < 0 and n % 2 == 0):
            raise Descontinua
        lados = [self.iv.mpf(0) if t == 0 else self.iv.exp(self.iv.log(abs(t)) / n) * (1 if t > 0 else -1) for t in (a.v.a, a.v.b)]
        return _Valor(self.iv.mpf([lados[0].a, lados[1].b]))

    def chamada(self, no, dep, amb, locais):
        definida = amb.nomes.get(no.nome)
        if definida is not None:
            f = definida[1]
            if not isinstance(f, C._Funcao) or len(f.params) != len(no.args):
                raise Fora
            novo_dep, novos = {}, {}
            for p, a in zip(f.params, no.args):
                if self._usa(a, dep):
                    novo_dep[p] = self.ver(a, dep, amb, locais)
                else:
                    novos[p] = C.avaliar_grandeza(a, amb, locais)
            return self.ver(f.expr, novo_dep, f.ambiente, novos)
        nome, args = C.nome_oficial(no.nome), no.args
        if nome in ("se", "if") and len(args) == 3:
            return self.ver(args[1] if self.verdade(args[0], dep, amb, locais) else args[2], dep, amb, locais)
        if nome in ("sum", "prod") and len(args) == 4 and isinstance(args[0], L.Nome) and not any(self._usa(a, dep) for a in args[1:3]):
            ini, fim = (C._num(C.avaliar_grandeza(a, amb, locais)).valor for a in args[1:3])
            if not (ini.is_Integer and fim.is_Integer and 0 <= fim - ini <= MAX_SOMA) or args[0].nome in dep:
                raise Fora
            r = self.fixo(self.iv.mpf(0 if nome == "sum" else 1))
            for k in range(int(ini), int(fim) + 1):
                # As mesmas parcelas voltam nas duas pontas e no intervalo.
                if k not in self.indices:
                    self.indices[k] = U.pura(sp.Integer(k))
                t = self.ver(args[3], dep, amb, {**locais, args[0].nome: self.indices[k]})
                r = self.vezes(r, t) if nome == "prod" else _Valor(r.v + t.v, [p + q for p, q in zip(r.d, t.d)])
            return r
        if nome in C.FUNCOES_ESPECIAIS or nome not in C.FUNCOES_PRONTAS:
            raise Fora
        return self.pronta(nome, [self.ver(a, dep, amb, locais) for a in args])

    def verdade(self, no, dep, amb, locais) -> bool:
        no = C._sem_parenteses(no)
        if isinstance(no, L.Nao):
            return not self.verdade(no.arg, dep, amb, locais)
        if isinstance(no, L.Operacao) and no.op in ("e", "ou"):
            a, b = self.verdade(no.esq, dep, amb, locais), self.verdade(no.dir, dep, amb, locais)
            return (a and b) if no.op == "e" else (a or b)
        if not (isinstance(no, L.Operacao) and no.op in ("<", ">", "<=", ">=", "≤", "≥")):
            raise Fora
        d = self.ver(no.esq, dep, amb, locais).v - self.ver(no.dir, dep, amb, locais).v
        if 0 in d:
            raise Descontinua
        return bool(d.a > 0) == (no.op[0] in ">≥")

    def pronta(self, nome, xs):
        iv, a = self.iv, xs[0]
        if nome in ("max", "min"):
            r = a
            for b in xs[1:]:
                fora = r.v.a > b.v.b if nome == "max" else r.v.b < b.v.a
                troca = b.v.a > r.v.b if nome == "max" else b.v.b < r.v.a
                if troca:
                    r = b
                elif not fora:
                    f = max if nome == "max" else min
                    if self.derivadas:
                        raise Descontinua
                    r = _Valor(iv.mpf([f(r.v.a, b.v.a), f(r.v.b, b.v.b)]))
            return r
        if nome == "log":
            r = self.ln(a)
            return self.vezes(r, self.inverso(self.ln(xs[1] if len(xs) > 1 else self.fixo(iv.mpf(10)))))
        if nome == "root" and len(xs) == 2:
            n = xs[1].v
            if n.a != n.b or n.a != int(n.a) or not 1 <= n.a <= 1000 or any(t != 0 for t in xs[1].d):
                raise Fora
            return self.raiz(a, int(n.a))
        if len(xs) != 1:
            raise Fora
        if nome == "sqrt":
            return self.raiz(a, 2)
        if nome == "exp":
            return self.exp(a)
        if nome == "ln":
            return self.ln(a)
        if nome in ("abs", "sign"):
            if 0 in a.v:
                if nome == "sign" or self.derivadas:
                    raise Descontinua
                return _Valor(abs(a.v))
            s = 1 if a.v.a > 0 else -1
            return self.fixo(iv.mpf(s)) if nome == "sign" else _Valor(a.v * s, [p * s for p in a.d])
        if nome in ("floor", "ceil", "trunc"):
            f = {"floor": mpmath.floor, "ceil": mpmath.ceil, "trunc": lambda t: mpmath.floor(t) if t > 0 else mpmath.ceil(t)}[nome]
            with mpmath.workdps(CASAS + 10):
                p, q = f(mpmath.mpf(a.v.a)), f(mpmath.mpf(a.v.b))
            if p != q:
                raise Descontinua
            return self.fixo(iv.mpf(p))
        if nome in ("sin", "cos", "tan", "cot", "sec", "csc"):
            s, c = _Valor(iv.sin(a.v), ()), _Valor(iv.cos(a.v), ())
            s.d, c.d = tuple(p * c.v for p in a.d), tuple(-p * s.v for p in a.d)
            if nome in ("sin", "cos"):
                return s if nome == "sin" else c
            if nome in ("tan", "cot"):
                return self.vezes(s, self.inverso(c)) if nome == "tan" else self.vezes(c, self.inverso(s))
            return self.inverso(c if nome == "sec" else s)
        if nome in ("sinh", "cosh", "tanh"):
            p = self.exp(a)
            n = self.inverso(p)
            s = _Valor((p.v - n.v) / 2, [(t - u) / 2 for t, u in zip(p.d, n.d)])
            c = _Valor((p.v + n.v) / 2, [(t + u) / 2 for t, u in zip(p.d, n.d)])
            return s if nome == "sinh" else c if nome == "cosh" else self.vezes(s, self.inverso(c))
        if nome in ("asin", "acos", "atan", "asinh", "acosh", "atanh"):
            return self.inversa(nome, a)
        raise Fora

    def inversa(self, nome, a):
        """As funções inversas são monótonas: as pontas do intervalo saem do mpmath, com mais algarismos e folga para fora."""
        lo, hi = a.v.a, a.v.b
        if (nome in ("asin", "acos") and not (lo >= -1 and hi <= 1)) or (nome == "atanh" and not (lo > -1 and hi < 1)) or (nome == "acosh" and lo < 1):
            raise Descontinua
        with mpmath.workdps(CASAS + 20):
            p, q = sorted(getattr(mpmath, nome)(mpmath.mpf(t)) for t in (lo, hi))
            f = mpmath.mpf(10) ** (5 - CASAS)
            v = self.iv.mpf([p - abs(p) * f - f ** 2, q + abs(q) * f + f ** 2])

        def derivada():
            um, x = self.iv.mpf(1), a.v
            dentro = {"asin": um - x * x, "acos": um - x * x, "atan": um + x * x, "asinh": um + x * x, "acosh": x * x - um, "atanh": um - x * x}[nome]
            if 0 in dentro:
                raise Descontinua
            r = 1 / dentro if nome in ("atan", "atanh") else 1 / self.iv.sqrt(dentro)
            return -r if nome == "acos" else r
        return self.composta(a, v, derivada)


# ---------- a prova ----------

def _confere_com_o_motor(av: Avaliador, no, variavel: str, f, r) -> None:
    """As duas avaliações falam da mesma função? Num ponto perto da raiz, a do motor tem de cair no intervalo."""
    for t in (r * mpmath.mpf("1.015625"), r * mpmath.mpf("0.984375"), r * mpmath.mpf("1.0009765625")):
        try:
            v = av.ver(no, {variavel: _Valor(av.ponto(t))}).v
            m = f(t)
        except (Descontinua, C.ErroDeCalculo, ArithmeticError, ValueError):
            continue
        folga = max(abs(v.a), abs(v.b)) * mpmath.mpf("1e-20")
        if v.a - folga <= m <= v.b + folga:
            return
        raise Fora
    raise Fora


def provar(no, variavel: str, f, r, amb, locais) -> bool:
    """Há uma raiz a menos de uma parte em 10¹³ de r? True, ou False se não se prova. Levanta Fora se os intervalos não sabem avaliar a equação."""
    if r == 0 or not mpmath.isfinite(r):
        return False
    av = Avaliador(amb, locais)
    _confere_com_o_motor(av, no, variavel, f, r)
    ver = lambda t: av.ver(no, {variavel: _Valor(t)}).v  # noqa: E731
    with mpmath.workdps(CASAS):
        for largura in LARGURAS:
            d = abs(r) * mpmath.mpf(largura)
            try:
                p, q = ver(av.ponto(r - d)), ver(av.ponto(r + d))
                if 0 in p or 0 in q or (p.a > 0) == (q.a > 0):
                    continue
                v = ver(av.iv.mpf([r - d, r + d]))  # definida e contínua no trecho todo
                if av.iv.inf in (v.b, -v.a):
                    continue
                return True
            except (Descontinua, ZeroDivisionError):
                continue
    return False


def _zero_exato(f, x) -> bool:
    try:
        v = sp.sympify(f.grandeza(x).valor)
    except (C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        return False
    return v == 0 or (not v.has(sp.Float) and identidade.cabe(v) and identidade.zero(v))


def exata(f, r, escala) -> sp.Expr | None:
    """Uma raiz que se demonstra: perto de r há um racional, ou a raiz quadrada de um, em que a expressão exata vale zero?"""
    candidatos = []
    if abs(r) <= escala * mpmath.mpf("1e-12"):
        candidatos.append(sp.Integer(0))
    if r != 0:
        for v, volta in ((r, lambda q: q), (r * r, lambda q: sp.sqrt(q) * (1 if r > 0 else -1))):
            n = int(mpmath.floor(mpmath.log10(abs(v)))) if v else 0
            m = Q(str(mpmath.nstr(v * mpmath.mpf(10) ** -n, 30)))
            curto = Q(str(mpmath.nstr(v * mpmath.mpf(10) ** -n, 16)))  # um decimal escrito com até 16 algarismos
            if abs(curto - m) <= Q(1, 10 ** 20):
                candidatos.append(volta(sp.Rational(curto.numerator, curto.denominator) * sp.Integer(10) ** n))
            for teto in (1000, 10 ** 6):
                q = m.limit_denominator(teto)
                if q and abs(q - m) <= Q(1, 10 ** 9):
                    candidatos.append(volta(sp.Rational(q.numerator, q.denominator) * sp.Integer(10) ** n))
    for c in dict.fromkeys(candidatos):
        if _zero_exato(f, c):
            return c
    return None


def _dominio_da_aproximacao(nos, nomes, r, amb, locais):
    """Sem prova de raiz, um resíduo pequeno não autoriza atravessar um furo.

    Consulte as equações escritas, sem cancelamentos, na menor caixa usada
    pela prova. Se um operador não admite intervalos, continua valendo a
    verificação numérica com aviso. Uma descontinuidade impede a resposta.
    """
    av = Avaliador(amb, locais)
    with mpmath.workdps(CASAS):
        dep = {}
        for nome, x in zip(nomes, r):
            d = abs(x) * mpmath.mpf(LARGURAS[0])
            dep[nome] = _Valor(av.iv.mpf([x - d, x + d]))
        for no in nos:
            try:
                av.ver(no, dep)
            except (Descontinua, ZeroDivisionError):
                return False
            except (Fora, C.Aviso, U.ErroDeUnidade, TypeError, AttributeError, *_ERROS):
                continue
    return True


def _parece_raiz(f, r) -> bool:
    """Sem intervalos: o sinal troca e o tamanho cai na proporção do trecho, por várias ordens de grandeza. É um indício, e o número sai com aviso."""
    try:
        with mpmath.workdps(2 * C.dps_numerico()):
            antes = None
            for largura in ("1e-6", "1e-9", "1e-12", "1e-15"):
                d = abs(r) * mpmath.mpf(largura)
                p, q = f(r - d), f(r + d)
                if not p * q < 0:
                    return False
                t = max(abs(p), abs(q))
                if antes is not None and not antes * mpmath.mpf("1e-4") < t < antes * mpmath.mpf("1e-2"):
                    return False
                antes = t
        return True
    except (C.ErroDeCalculo, ArithmeticError, ValueError):
        return False


# ---------- a busca ----------

_ERROS = (C.ErroDeCalculo, ValueError, ZeroDivisionError, ArithmeticError, OverflowError)


def _refinar(f, x0, x1):
    """Secante que para pelo erro relativo em x."""
    try:
        with mpmath.workdps(C.dps_numerico() + 20):
            f0, f1 = f(x0), f(x1)
            for _ in range(250):
                if f1 == 0:
                    return x1
                if f1 == f0:
                    return None
                x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
                if abs(x2 - x1) <= abs(x2) * mpmath.mpf(10) ** (-C.dps_numerico() - 2):
                    return x2
                x0, f0, x1, f1 = x1, f1, x2, f(x2)
            return x1
    except _ERROS:
        return None


def _entre(f, a, b, casas=None):
    """A raiz entre a e b, onde f troca de sinal: bissecção pela média geométrica enquanto o trecho é largo, e depois a secante.
    `casas`: os algarismos em que parar, quando não é preciso ir até o fim."""
    try:
        with mpmath.workdps(C.dps_numerico() + 20):
            fa, casas = f(a), C.dps_numerico() if casas is None else casas
            for _ in range(400):
                m = mpmath.sqrt(a * b) * (1 if a > 0 else -1) if a * b > 0 and not mpmath.mpf("0.5") < a / b < 2 else (a + b) / 2
                fm = f(m)
                if fm == 0 or abs(b - a) <= abs(m) * mpmath.mpf(10) ** -casas:
                    return m
                if (fm > 0) == (fa > 0):
                    a, fa = m, fm
                else:
                    b = m
            return m
    except _ERROS:
        return None


def _longe(f, chute, lados, ate=LONGE):
    """As raízes entre pontos vizinhos de uma malha, da mais perto do chute para a mais longe. A malha é fina até quatro vezes o chute para cada
    lado; dali em diante, dobra a cada passo. `ate`: quantas dobras olhar."""
    fim = time.monotonic() + PRAZO_DA_BUSCA
    escala = abs(chute) or mpmath.mpf(1)
    visto: dict = {}

    def sinal(k, lado):
        if (k, lado) not in visto:
            try:
                v = f(lado * escala * mpmath.mpf(2) ** k)
                visto[k, lado] = 0 if v == 0 else 1 if v > 0 else -1
            except _ERROS:
                visto[k, lado] = None
        return visto[k, lado]

    passos = [k / 8 for k in range(17)] + list(range(3, LONGE + 1))
    for de, para in zip(passos, passos[1:]):
        if de > ate:
            return
        for lado in lados:
            for a, b in ((de, para), (-para, -de)):
                if time.monotonic() > fim:
                    return
                p, q = sinal(a, lado), sinal(b, lado)
                if p == 0 or q == 0:
                    yield lado * escala * mpmath.mpf(2) ** (a if p == 0 else b)
                elif p and q and p != q:
                    r = _entre(f, *(lado * escala * mpmath.mpf(2) ** t for t in (a, b)))
                    if r is not None:
                        yield r


def _afinar(f, r):
    """A raiz r, com doze algarismos certos, levada até o fim pela secante; None se ela não para perto de r. A bissecção até o fim leva várias vezes mais."""
    try:
        with mpmath.workdps(C.dps_numerico() + 20):
            x0, x1 = r, r * (1 + mpmath.mpf("1e-12"))
            f0, f1 = f(x0), f(x1)
            for _ in range(12):
                if f1 == f0:
                    return None
                x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
                if abs(x2 - r) > abs(r) * mpmath.mpf("1e-10"):
                    return None
                if abs(x2 - x1) <= abs(x2) * mpmath.mpf(10) ** (5 - C.dps_numerico()):
                    return x2
                x0, f0, x1, f1 = x1, f1, x2, f(x2)
    except _ERROS:
        pass
    return None


def _divisores(no, variavel: str) -> list:
    """As partes de `no` que ficam embaixo de uma divisão e dependem da incógnita: no zero de cada uma pode haver um polo."""
    achados = []

    def abrir(d):
        while isinstance(d, (L.Parenteses, L.Oposto)):
            d = d.expr if isinstance(d, L.Parenteses) else d.arg
        if isinstance(d, L.Operacao) and d.op in ("*", "×"):
            abrir(d.esq)
            abrir(d.dir)
        elif isinstance(d, L.Operacao) and d.op == "^":
            abrir(d.esq)
        elif Avaliador._usa(d, (variavel,)) and d not in achados:
            achados.append(d)

    for n in C._nos(no):
        if isinstance(n, L.Operacao) and n.op == "/":
            abrir(n.dir)
        elif isinstance(n, L.Operacao) and n.op == "^" and (k := C._fracao(n.dir)) is not None and k < 0:
            abrir(n.esq)
    return achados


def _junto_do_polo(f, chute, lado):
    """As raízes que um polo esconde da malha: em 4x²/(1 − x) = 50, a raiz 0,93 e o polo 1 caem na mesma casa, a função troca de sinal duas vezes ali e as duas
    pontas ficam com o mesmo sinal. Aqui a malha é fina e cada polo separa os dois lados, e a troca de sinal volta a aparecer. Da mais perto do chute para a mais longe."""
    corpo, amb = C._abrir_funcoes(f.corpo, f.variavel, f.amb, f.locais, com_derivada=True)
    fim = time.monotonic() + PRAZO_DA_BUSCA
    escala = abs(chute) or mpmath.mpf(1)
    malha = [lado * escala * mpmath.mpf(2) ** (mpmath.mpf(k) / 8) for k in range(-32, 33)]
    polos = []

    def valor(g, x):
        try:
            v = g(x)
            return v if mpmath.isfinite(v) else None
        except _ERROS:
            return None

    for d in _divisores(corpo, f.variavel):
        g = C._FuncaoNumerica(d, f.variavel, f.dims_x, amb, f.locais, f.onde)
        try:
            pontas = [valor(g, x) for x in malha]
        except (C.Aviso, U.ErroDeUnidade, TypeError, AttributeError):
            continue
        for a, b, ga, gb in zip(malha, malha[1:], pontas, pontas[1:]):
            if time.monotonic() > fim:
                return
            if ga is not None and gb is not None and ga * gb <= 0 and (p := a if ga == 0 else b if gb == 0 else _entre(g, a, b)):
                polos.append(p)
    if not polos:
        return
    beira = mpmath.mpf("1e-15")
    pontos = sorted([(x, valor(f, x)) for x in malha] + [(x, valor(f, x)) for p in polos for x in (p * (1 - beira), p * (1 + beira))], key=lambda par: abs(par[0]))
    trocas = [(a, b) for (a, fa), (b, fb) in zip(pontos, pontos[1:]) if fa and fb and fa * fb < 0 and not any(abs(a) < abs(p) < abs(b) for p in polos)]
    for a, b in sorted(trocas, key=lambda par: min(abs(par[0] - chute), abs(par[1] - chute))):
        if time.monotonic() > fim:
            return
        if (r := _entre(f, a, b, 12)) is not None and (fina := _afinar(f, r) or _entre(f, a, b)) is not None:
            yield fina


def achar(no, variavel: str, f, chute, amb, locais) -> tuple:
    """(raiz, aviso ou None), ou ErroDeCalculo. `no`: a diferença dos dois lados; `f`: a mesma, como função do mpmath."""
    escala = abs(chute) or mpmath.mpf(1)
    sem_intervalo, encosta, indicio = False, None, None

    def julgar(r):
        nonlocal sem_intervalo, encosta, indicio
        if r is None or not isinstance(r, mpmath.mpf) or not mpmath.isfinite(r):
            return None
        if not sem_intervalo:
            try:
                if provar(no, variavel, f, r, amb, locais):
                    return r
            except (Fora, C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, TypeError, AttributeError, NotImplementedError):
                sem_intervalo = True
        e = exata(f, r, escala)
        if e is not None:
            return e
        if sem_intervalo and indicio is None and r != 0 and _parece_raiz(f, r):
            indicio = r
        if encosta is None and r != 0:
            try:
                perto, longe = abs(f(r)), min(abs(f(r * mpmath.mpf("1.001"))), abs(f(r * mpmath.mpf("0.999"))))
                if perto < longe * mpmath.mpf("1e-6"):
                    encosta = r
            except _ERROS:
                pass
        return None

    def candidatos():
        r = None
        try:
            r = mpmath.findroot(f, chute)
            yield r
        except _ERROS:
            pass
        if isinstance(r, mpmath.mpf) and r != 0:
            yield _refinar(f, r, r * (1 + mpmath.mpf("1e-6")))

    mesmo_lado = lambda r: not chute or (r > 0) == (chute > 0) or r == 0  # noqa: E731
    outro = None
    for r in candidatos():
        v = julgar(r)
        if v is not None and mesmo_lado(v):
            return v, None
        outro = v if outro is None else outro
    # o caminho de sempre não trouxe raiz do lado do chute: das outras, a mais perto dele
    lado = 1 if chute >= 0 else -1
    v = julgar(_refinar(f, chute, chute * mpmath.mpf("1.25"))) if chute else None
    if v is not None and v == 0:
        return v, None
    reserva = v if v is not None and mesmo_lado(v) else None
    ate = LONGE if reserva is None else abs(mpmath.log(C._para_mp(sp.sympify(reserva), "resolver") / chute, 2))
    for lados in ((lado,), (-lado,)) if outro is None and reserva is None else ((lado,),):
        for r in _longe(f, chute, lados, ate):
            v = julgar(r)
            if v is not None:
                return v, None if mesmo_lado(v) else OUTRO_SINAL
        if reserva is None and lados == (lado,):  # antes de procurar do outro lado do zero, ou de responder com a raiz de lá
            for r in _junto_do_polo(f, chute, lado):
                v = julgar(r)
                if v is not None and mesmo_lado(v):
                    return v, None
    if reserva is not None:
        return reserva, None
    if outro is not None:
        return outro, OUTRO_SINAL
    if indicio is not None and _dominio_da_aproximacao([no], [variavel], [indicio], amb, locais):
        return indicio, SEM_PROVA
    if encosta is not None:
        raise C.ErroDeCalculo("resolver: " + SO_ENCOSTA.format(x=f"{variavel} = {C.formatar(sp.Float(encosta, 6), 6)[0]}"))
    raise C.ErroDeCalculo(NAO_CONVERGIU)


# ---------- sistemas ----------

def _jacobiano(av: Avaliador, nos, nomes, pontos):
    zero, um = av.iv.mpf(0), av.iv.mpf(1)
    dep = {n: _Valor(p, [um if i == k else zero for i in range(len(nomes))]) for k, (n, p) in enumerate(zip(nomes, pontos))}
    return [av.ver(no, dep) for no in nos]


def provar_sistema(nos, nomes, F, r, escalas, amb, locais) -> bool:
    """Passo de Newton com intervalos (Krawczyk): a caixa em volta de r entra nela mesma?"""
    av = Avaliador(amb, locais, derivadas=True)
    av.n = n = len(nomes)
    iv = av.iv
    with mpmath.workdps(CASAS):
        meio = _jacobiano(av, nos, nomes, [av.ponto(x) for x in r])
        motor = F(*r)
        for v, m, no_ in zip(meio, motor, nos):  # a mesma função do motor?
            tamanho = max([abs(d.b) * abs(x) for d, x in zip(v.d, r)] + [abs(d.a) * abs(x) for d, x in zip(v.d, r)] + [abs(v.v.b)])
            if not v.v.a - tamanho * mpmath.mpf("1e-20") <= m <= v.v.b + tamanho * mpmath.mpf("1e-20"):
                raise Fora
        J = mpmath.matrix(n, n)
        for i in range(n):
            for j in range(n):
                J[i, j] = mpmath.mpf(meio[i].d[j].mid)
        try:
            Y = E.inversa(J)
        except (ZeroDivisionError, ValueError, C.ErroDeCalculo):
            return False
        for largura in LARGURAS:
            raios = [(abs(x) if abs(x) > e * mpmath.mpf("1e-12") else e) * mpmath.mpf(largura) for x, e in zip(r, escalas)]
            try:
                caixa = _jacobiano(av, nos, nomes, [iv.mpf([x - d, x + d]) for x, d in zip(r, raios)])
            except (Descontinua, ZeroDivisionError):
                continue
            entra = True
            for i in range(n):
                passo = -sum((iv.mpf(Y[i, k]) * meio[k].v for k in range(n)), iv.mpf(0))
                for j in range(n):
                    c = iv.mpf(1 if i == j else 0) - sum((iv.mpf(Y[i, k]) * caixa[k].d[j] for k in range(n)), iv.mpf(0))
                    passo += c * iv.mpf([-raios[j], raios[j]])
                entra &= bool(-raios[i] < passo.a and passo.b < raios[i])
            if entra:
                return True
    return False


def achar_sistema(nos, nomes, F, chutes, amb, locais) -> tuple:
    """(lista de raízes, aviso ou None), ou ErroDeCalculo."""
    escalas = [abs(c) or mpmath.mpf(1) for c in chutes]
    n, melhor = len(nomes), None

    def newton(x, passos=60):
        """Newton que para pelo erro relativo em cada incógnita, com as derivadas dos intervalos."""
        av = Avaliador(amb, locais, derivadas=True)
        av.n = n
        with mpmath.workdps(C.dps_numerico() + 20):
            for _ in range(passos):
                v = _jacobiano(av, nos, nomes, [av.ponto(t) for t in x])
                J, b = mpmath.matrix(n, n), mpmath.matrix(n, 1)
                for i in range(n):  # cada equação pelo tamanho dela, cada incógnita pelo da escala: a eliminação não perde as pequenas
                    linha = [mpmath.mpf(v[i].d[j].mid) * escalas[j] for j in range(n)]
                    tamanho = max(map(abs, linha)) or mpmath.mpf(1)
                    b[i] = -mpmath.mpf(v[i].v.mid) / tamanho
                    for j in range(n):
                        J[i, j] = linha[j] / tamanho
                d = mpmath.lu_solve(J, b)
                novo = [t + d[j] * escalas[j] for j, t in enumerate(x)]
                if all(abs(a - t) <= max(abs(a), escalas[j] * mpmath.mpf("1e-30")) * mpmath.mpf(10) ** (-C.dps_numerico()) for j, (a, t) in enumerate(zip(novo, x))):
                    return novo
                x = novo
        return None

    def do_motor():
        raiz = mpmath.findroot(F, tuple(chutes))
        r = list(raiz) if isinstance(raiz, mpmath.matrix) else [raiz]
        if any(isinstance(x, mpmath.mpc) for x in r):
            raise C.ErroDeCalculo(diz("raiz.resolver_achou_raiz_real_tente", "resolver achou uma raiz que não é real; tente outros chutes"))
        return r

    fontes = [do_motor, lambda: newton(melhor) if melhor else None, lambda: newton(list(chutes))]
    sem_intervalo = False
    for fonte in fontes:
        try:
            r = fonte()
        except (Fora, Descontinua, TypeError, AttributeError, *_ERROS):
            continue
        if not r:
            continue
        if melhor is None:
            melhor = r
        try:
            if provar_sistema(nos, nomes, F, r, escalas, amb, locais):
                return r, None
        except (Fora, Descontinua, C.Aviso, U.ErroDeUnidade, TypeError, AttributeError, *_ERROS):
            sem_intervalo = True
    if melhor is not None and _parece_sistema(F, melhor) and _dominio_da_aproximacao(nos, nomes, melhor, amb, locais):
        return melhor, SISTEMA_SEM_PROVA
    raise C.ErroDeCalculo(diz("raiz.nao_resolver_convergiu_partir_destes", "resolver não convergiu a partir destes chutes; tente outros, mais perto da resposta"))


def _parece_sistema(F, r) -> bool:
    """O que sobra em cada equação é desprezível diante do que ela muda quando as incógnitas mudam uma parte em mil?"""
    try:
        sobra = F(*r)
        muda = [max(abs(F(*[x * (1 + mpmath.mpf(s) / 1000) if i == j else x for j, x in enumerate(r)])[k]) for i in range(len(r)) for s in (1, -1))
                for k in range(len(r))]
        return all(abs(s) <= m * mpmath.mpf("1e-9") for s, m in zip(sobra, muda))
    except _ERROS:
        return False
