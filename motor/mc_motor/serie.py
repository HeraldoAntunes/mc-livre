# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Σ e Π até ∞: a soma direta dos primeiros termos, mais um limite provado para tudo o que falta.

O limite vem de um majorante do termo, da forma c·k^p·r^k·(k!)^m, que vale para todo k a partir de N. Ele se monta sobre a expressão do termo, com
desigualdades (|sen| ≤ 1, a soma de positivos é maior que cada um), e não olhando termos. A soma do majorante depois de N se limita pela razão, quando a razão
de um termo para o seguinte é menor que 1 dali em diante, ou pela integral, quando é só uma potência. Uma série que cresce antes de cair não engana: sem
razão menor que 1 a partir de N, não há limite, e N aumenta.

Toda soma provada volta com o erro que ainda pode ter, e esse erro diminui com os algarismos pedidos: 30 no motor, e 60, 120 e 240 na conferência
(confirmar.py). Com uma folga fixa, todos os níveis paravam no mesmo termo e confirmavam o mesmo 2,9999999999999999 no lugar de 3."""
from __future__ import annotations

import time
from dataclasses import dataclass
from functools import lru_cache

import mpmath
import sympy as sp
from .mensagens import diz

N_MAXIMOS = (40, 120, 400, 1200)
PRAZO = 3.0  # segundos da soma direta; sem ela, vale o cálculo de sempre, com aviso
FOLGA = "1e-14"  # o maior erro que se aceita, relativo à soma
SEM_PROVA = diz("serie.serie_valor_achado_aproximacao_sem", "série: valor achado por aproximação, sem limite provado para o resto. Confira à mão.")


class SemMajorante(Exception):
    pass


@dataclass(frozen=True)
class Forma:
    """c·k^p·r^k·(k!)^m, para k ≥ N."""
    c: object
    p: object = mpmath.mpf(0)
    r: object = mpmath.mpf(1)
    m: int = 0

    def vezes(self, o):
        return Forma(self.c * o.c, self.p + o.p, self.r * o.r, self.m + o.m)

    def elevada(self, e):
        m = self.m * e
        if m != int(m):
            raise SemMajorante
        return Forma(self.c ** e, self.p * e, self.r ** e, int(m))

    def em(self, k):
        return self.c * mpmath.mpf(k) ** self.p * self.r ** k * mpmath.factorial(k) ** self.m

    def ordem(self):
        return self.m, self.r, self.p


class Majorante:
    def __init__(self, k, n: int):
        self.k, self.n = k, mpmath.mpf(n)

    @staticmethod
    def num(e):
        v = mpmath.mpf(sp.Float(sp.N(sp.Abs(e), 40), 40)._mpf_)
        return v

    def razao(self, menor: Forma, maior: Forma):
        """O maior valor de menor/maior para k ≥ N; a fração tem de ser decrescente dali em diante."""
        p, r, m = menor.p - maior.p, menor.r / maior.r, menor.m - maior.m
        if m > 0 or p / self.n + mpmath.log(r) + m * mpmath.log(self.n + 1) > 0 or (m == 0 and r == 1 and p > 0):
            raise SemMajorante
        return Forma(menor.c / maior.c, p, r, m).em(self.n)

    def linear(self, e):
        """(a, d) de a·k + d."""
        if not e.is_polynomial(self.k) or sp.degree(e, self.k) > 1:
            raise SemMajorante
        e = sp.expand(e)
        return e.coeff(self.k, 1), e.coeff(self.k, 0)

    def exponencial(self, base, expoente):
        a, d = self.linear(sp.expand(expoente))
        if base.is_negative and a.is_Integer and d.is_Integer:  # (−1)^k: o módulo
            base = -base
        if not (base.is_positive and a.is_real and d.is_real):
            raise SemMajorante
        return Forma(self.num(base ** d), r=self.num(base ** a))

    def junta(self, formas: list) -> Forma:
        """Uma forma maior que a soma delas."""
        *outras, topo = sorted(formas, key=Forma.ordem)
        return Forma(topo.c * (1 + sum(self.razao(f, topo) for f in outras)), topo.p, topo.r, topo.m)

    def alto(self, e) -> Forma:
        """Uma forma maior que |e| para todo k ≥ N."""
        k = self.k
        if not e.has(k):
            return Forma(self.num(e))
        if e == k:
            return Forma(mpmath.mpf(1), mpmath.mpf(1))
        if e.is_Mul:
            r = Forma(mpmath.mpf(1))
            for t in e.args:
                r = r.vezes(self.alto(t))
            return r
        if e.is_Add:
            return self.junta([self.alto(t) for t in e.args])
        if isinstance(e, (sp.Max, sp.Min)):  # o módulo de um deles não passa da soma dos módulos
            return self.junta([self.alto(t) for t in e.args])
        if isinstance(e, (sp.Pow, sp.exp)):
            base, x = e.as_base_exp()
            if base == k and x == -k:
                return self.baixo(k ** k).elevada(-1)
            if base == k and x == k:  # k^k ≤ e^k·k!
                return Forma(mpmath.mpf(1), r=mpmath.e, m=1)
            if x.has(k):
                p = sp.Poly(x, k) if x.is_polynomial(k) else None
                if p is not None and p.degree() > 1 and base.is_number and base > 1 and all(c <= 0 for c in p.all_coeffs()):
                    return Forma(mpmath.mpf(1), r=self.num(base) ** (-self.num(p.LC()) * self.n ** (p.degree() - 1)))  # k² ≥ N·k
                return self.exponencial(base, x)
            if not x.is_Rational:
                raise SemMajorante
            return self.alto(base).elevada(self._exp(x)) if x > 0 else self.baixo(base).elevada(self._exp(x))
        if isinstance(e, sp.factorial):
            a, d = self.linear(e.args[0])
            if a != 1 or not d.is_Integer:
                raise SemMajorante
            return Forma((1 + abs(int(d)) / self.n) ** max(int(d), 0), mpmath.mpf(max(int(d), 0)), m=1)
        if isinstance(e, (sp.sin, sp.cos, sp.tanh, sp.sign)):
            return Forma(mpmath.mpf(1))
        if isinstance(e, sp.atan):
            return Forma(mpmath.pi / 2)
        if isinstance(e, sp.Mod) and e.args[1].is_number and e.args[1].is_positive:  # o resto não passa do divisor
            return Forma(self.num(e.args[1]))
        if isinstance(e, sp.Abs):
            return self.alto(e.args[0])
        if isinstance(e, sp.log):  # para x ≥ 1, ln x ≤ 10·x^(1/10)
            if self.baixo(e.args[0]).em(self.n) < 1:
                raise SemMajorante
            return self.alto(e.args[0]).elevada(mpmath.mpf("0.1")).vezes(Forma(mpmath.mpf(10)))
        raise SemMajorante

    @staticmethod
    def _exp(x):
        return mpmath.mpf(int(x.p)) / int(x.q)

    def baixo(self, e) -> Forma:
        """Uma forma menor que |e|, e maior que zero, para todo k ≥ N."""
        k = self.k
        if not e.has(k):
            v = self.num(e)
            if not v > 0:
                raise SemMajorante
            return Forma(v)
        if e == k:
            return Forma(mpmath.mpf(1), mpmath.mpf(1))
        if e.is_Mul:
            r = Forma(mpmath.mpf(1))
            for t in e.args:
                r = r.vezes(self.baixo(t))
            return r
        if e.is_Add:
            positivos = [t for t in e.args if t.is_positive]
            resto = [t for t in e.args if not t.is_positive]
            formas = []
            for t in positivos or e.args:
                try:
                    formas.append((self.baixo(t), t))
                except SemMajorante:
                    pass
            if not formas:
                raise SemMajorante
            topo, dono = max(formas, key=lambda f: f[0].ordem())
            fora = resto if positivos else [t for t in e.args if t is not dono]
            sobra = 1 - sum((self.razao(self.alto(t), topo) for t in fora if t != 0), mpmath.mpf(0))
            if not sobra > 0:
                raise SemMajorante
            return Forma(topo.c * sobra, topo.p, topo.r, topo.m)
        if isinstance(e, (sp.Pow, sp.exp)):
            base, x = e.as_base_exp()
            if base == k and x == k:  # k^k ≥ k!
                return Forma(mpmath.mpf(1), m=1)
            if x.has(k):
                return self.exponencial(base, x)
            if not x.is_Rational:
                raise SemMajorante
            return self.baixo(base).elevada(self._exp(x)) if x > 0 else self.alto(base).elevada(self._exp(x))
        if isinstance(e, sp.factorial):
            a, d = self.linear(e.args[0])
            if not (a.is_Integer and a >= 1 and d.is_Integer and d >= 0):
                raise SemMajorante
            return Forma(mpmath.mpf(1), m=int(a))  # (a·k + d)! ≥ (k!)^a
        if isinstance(e, sp.Abs):
            return self.baixo(e.args[0])
        raise SemMajorante


def resto(termo, k, n: int):
    """Um número maior que Σ |termo| para k > n, ou SemMajorante."""
    f = Majorante(k, n).alto(termo)
    n = mpmath.mpf(n)
    if f.m > 0:
        raise SemMajorante
    q = ((n + 2) / (n + 1)) ** max(f.p, mpmath.mpf(0)) * f.r * (n + 2) ** f.m
    if q < 1:
        return f.em(n + 1) / (1 - q)
    if f.r == 1 and f.m == 0 and f.p < -1:
        return f.c * n ** (f.p + 1) / -(f.p + 1)
    raise SemMajorante


def _polos(q, algarismos, vezes: bool = False) -> list:
    """As raízes de um polinômio racional; com `vezes`, [(raiz, quantas vezes ela se repete)]."""
    from . import escala
    if not vezes:
        return escala.raizes(q, algarismos)[0]
    return [(r, m) for f, m in q.sqf_list()[1] for r in escala.raizes(f, algarismos)[0]]


def _taylor(coeficientes: list, r, n: int) -> list:
    """Os n primeiros coeficientes do polinômio em volta de r."""
    resto_, saida = list(coeficientes), []
    for _ in range(n):
        for i in range(1, len(resto_)):
            resto_[i] += resto_[i - 1] * r
        saida.append(resto_.pop() if resto_ else mpmath.mpf(0))
    return saida


def _parcela(cp: list, cq: list, r, m: int, inicio: int):
    """O que o polo r, repetido m vezes, põe na soma: cada c/(k − r)^j vale c·(−1)^j·ψ^(j−1)(inicio − r)/(j − 1)!."""
    cima, baixo, g = _taylor(cp, r, m), _taylor(cq, r, 2 * m)[m:], []
    for i in range(m):
        g.append((cima[i] - sum(g[j] * baixo[i - j] for j in range(i))) / baixo[0])
    return sum(c * (-1) ** (m - i) * mpmath.psi(m - i - 1, inicio - r) / mpmath.factorial(m - i - 1) for i, c in enumerate(g))


def potencia(termo, x, inicio: int):
    """(valor, erro) de Σ c·(a·x + b)^(−s), s > 1 racional: a função zeta de Hurwitz. A soma direta de 1/k^1,1 não chegaria nunca."""
    c, resto_ = termo.as_independent(x, as_Add=False)
    base, s = resto_.as_base_exp()
    if not base.is_polynomial(x) or sp.degree(base, x) != 1:
        return None
    base = sp.expand(base)
    a = base.coeff(x, 1)
    d = base.coeff(x, 0) / a
    c *= a ** s
    if not (a.is_positive and c.is_real and c.is_number and s.is_Rational and s < -1 and d.is_Rational and inicio + d > 0):
        return None
    with mpmath.workdps(mpmath.mp.dps + 10):
        num = lambda e: mpmath.mpf(sp.Float(sp.N(e, mpmath.mp.dps), mpmath.mp.dps)._mpf_)  # noqa: E731
        v = num(c) * mpmath.zeta(num(-s), inicio + num(d))
        return v, abs(v) * mpmath.mpf(10) ** (10 - mpmath.mp.dps)


def fracao(termo, x, inicio: int, produto: bool):
    """(valor, erro) de uma fração de polinômios, pela função digama nas raízes do denominador (Σ), ou pela gama nas raízes de cima e de baixo (Π).
    Σ 1/(k³+k+1) não se soma termo a termo: faltaria um milhão de termos para dez algarismos."""
    p, q = sp.fraction(sp.cancel(sp.together(termo)))
    if not (p.is_polynomial(x) and q.is_polynomial(x) and q.has(x)):
        return None
    p, q = sp.Poly(p, x), sp.Poly(q, x)
    if q.degree() > 12 or p.degree() > 12:
        return None
    casas = mpmath.mp.dps + 10
    if not all(c.is_Rational for c in p.all_coeffs() + q.all_coeffs()):
        return None
    com = lambda c: mpmath.mpf(int(c.p)) / int(c.q)  # noqa: E731
    with mpmath.workdps(casas + 10):
        inteiro = lambda r: mpmath.im(r) == 0 and mpmath.re(r) >= inicio - mpmath.mpf("0.5") and q.eval(sp.Integer(int(mpmath.nint(mpmath.re(r))))) == 0  # noqa: E731
        baixo = _polos(q, casas)
        if any(inteiro(r) for r in baixo):
            return None
        if not produto:
            if q.degree() - p.degree() < 2:
                return None
            cp, cq = [com(c) for c in p.all_coeffs()], [com(c) for c in q.all_coeffs()]
            parcelas = [_parcela(cp, cq, r, m, inicio) for r, m in _polos(q, casas, True)]
            soma, maior = mpmath.re(sum(parcelas)), max(map(abs, parcelas))
            return (soma, maior * mpmath.mpf(10) ** (20 - mpmath.mp.dps)) if abs(soma) >= maior * mpmath.mpf("1e-25") else None  # menos que isso já é arredondamento
        if p.degree() != q.degree() or p.LC() != q.LC() or p.degree() < 2 or p.nth(p.degree() - 1) != q.nth(q.degree() - 1):
            return None
        alto = _polos(p, casas)
        r = mpmath.mpf(1)
        for t in baixo:
            r *= mpmath.gamma(inicio - t)
        for t in alto:
            r *= mpmath.rgamma(inicio - t)
        return mpmath.re(r), abs(r) * mpmath.mpf(10) ** (20 - mpmath.mp.dps)


MAX_ONDAS = 64
MAX_DIRETOS = 20_000  # termos somados um a um antes da cauda de uma onda


def _ondas(a, x):
    """{ângulo por passo: amplitude} de uma função periódica do índice: sen, cos, (−1)^k e mod(k; m); None se não é uma delas."""
    num = lambda e: mpmath.mpf(sp.Float(sp.N(e, mpmath.mp.dps + 5), mpmath.mp.dps + 5)._mpf_)  # noqa: E731
    if isinstance(a, (sp.Mod, *_COMPOSTAS)):
        m = _periodo(a, x)
        if m is None:
            return None
        valores = [num(a.subs(x, r)) for r in range(m)]
        return {2 * mpmath.pi * q / m: sum(v * mpmath.expjpi(mpmath.mpf(-2 * q * r) / m) for r, v in enumerate(valores)) / m for q in range(m)}
    arg = a.args[0] if isinstance(a, (sp.sin, sp.cos)) else a.exp * sp.pi if isinstance(a, sp.Pow) and a.base == -1 else None
    if arg is None or not arg.is_polynomial(x) or sp.degree(arg, x) != 1 or not all(c.is_real and c.is_number for c in sp.Poly(arg, x).all_coeffs()):
        return None
    p = sp.Poly(sp.expand(arg), x)  # o coeff do SymPy não abre π·(k + 1), e o passo sairia zero
    passo, fase = num(p.nth(1)), num(p.nth(0))
    if not passo or isinstance(a, sp.Pow) and not sp.simplify(p.nth(1) / sp.pi).is_Integer:
        return None
    meia = mpmath.mpf(1) / 2
    if isinstance(a, sp.sin):
        return {passo: mpmath.expj(fase) * -0.5j, -passo: mpmath.expj(-fase) * 0.5j}
    return {passo: mpmath.expj(fase) * meia, -passo: mpmath.expj(-fase) * meia}


_COMPOSTAS = (sp.Abs, sp.sign, sp.Max, sp.Min, sp.floor, sp.ceiling)


def _periodo(a, x) -> int | None:
    """De quantos em quantos índices `a` se repete, se é uma conta só com mod, (−1)^k e seno ou cosseno de fração de π: |sen(k·π/2)| repete de 4 em 4."""
    simples = [t for t in a.atoms(sp.sin, sp.cos, sp.Mod, sp.Pow) if t.has(x) and (not isinstance(t, sp.Pow) or t.base == -1)]
    if not simples or a.xreplace({t: sp.Dummy() for t in simples}).has(x):
        return None
    total = 1
    for t in simples:
        if isinstance(t, sp.Mod):
            dentro, m = t.args
            if not (m.is_Integer and m > 0 and dentro.is_polynomial(x) and all(c.is_Integer for c in sp.Poly(dentro, x).all_coeffs())):
                return None
        else:
            dentro = t.exp if isinstance(t, sp.Pow) else t.args[0] / sp.pi
            if not dentro.is_polynomial(x) or sp.degree(dentro, x) != 1:
                return None
            passo = sp.Poly(sp.expand(dentro), x).nth(1)
            if not passo.is_Rational:
                return None
            m = 2 * passo.q
        total = sp.ilcm(total, m)
    return int(total) if total <= MAX_ONDAS else None


def sem_ruido(termo, x, algarismos: int):
    """O termo com o π exato nos ângulos. Nos níveis da conferência o π chega arredondado, e k·π/2 deixa de se repetir de 4 em 4."""
    def exato(c):
        fracao_ = sp.Rational(sp.N(c / sp.pi, algarismos)).limit_denominator(MAX_ONDAS)
        return fracao_ * sp.pi if abs(sp.N(c / sp.pi - fracao_, 15)) < sp.Float(10) ** (8 - algarismos) else c
    trocas = {}
    for a in termo.atoms(sp.sin, sp.cos):
        arg = a.args[0]
        if arg.has(x) and arg.has(sp.Float) and arg.is_polynomial(x) and sp.degree(arg, x) == 1:
            p = sp.Poly(sp.expand(arg), x)
            if all(c.is_number and c.is_real for c in p.all_coeffs()):
                trocas[a] = a.func(exato(p.nth(1)) * x + exato(p.nth(0)))
    return termo.xreplace(trocas)


def tem_onda(termo, x) -> list:
    """As partes do termo que oscilam com o índice, as maiores primeiro: em |sen(k·π/2)|, o módulo inteiro."""
    achadas, pilha = [], [sp.sympify(termo)]
    while pilha:
        a = pilha.pop()
        if not a.has(x):
            continue
        if isinstance(a, (sp.sin, sp.cos, sp.Mod)) or isinstance(a, sp.Pow) and a.base == -1 or isinstance(a, _COMPOSTAS) and _periodo(a, x):
            if a not in achadas:
                achadas.append(a)
        else:
            pilha += a.args
    return achadas


def oscila_sempre(termo, x) -> bool:
    """O termo tem seno, cosseno ou mod de um ângulo que cresce com o índice? Aí a extrapolação do mpmath responde qualquer coisa. (−1)^k ela sabe tratar."""
    return any(isinstance(a, _COMPOSTAS) or not isinstance(a, sp.Pow) and a.args[0].is_polynomial(x) for a in tem_onda(termo, x))


def some_logo(f, inicio: int, sentido: int) -> bool:
    """Em 1/2^(2^k) e 1/2^(k!), o termo 40 nem cabe na memória. Olha um a um os primeiros, e para no que já é menor que 10^-5000."""
    antes = None
    for n in range(17):
        v = abs(f(inicio + sentido * n))
        if 0 < v < mpmath.mpf(10) ** -5000:
            return True
        if antes and v > mpmath.mpf(10) ** 1000 and v > antes ** mpmath.mpf("1.5"):  # 2^(2^k) explode
            from .calculo import ErroDeCalculo
            raise ErroDeCalculo(NAO_CONVERGE)
        antes = v
    return False


def regular(f, inicio: int, sentido: int) -> bool:
    """Lá longe, cada termo é o anterior vezes quase a mesma razão? É o caso de 1/k², de r^k e de (−1)^k/√k. Só nesses a extrapolação merece confiança."""
    try:
        if some_logo(f, inicio, sentido):
            return True
    except Exception:  # noqa: BLE001 - um termo grande demais: a soma direta decide
        return True
    for n in (200, 1000):
        try:
            t = [f(inicio + sentido * (n + i)) for i in range(12)]
        except Exception:  # noqa: BLE001 - um termo grande demais: a soma direta decide
            return True
        if max(map(abs, t)) < mpmath.mpf(10) ** -mpmath.mp.dps:
            return True  # já não contam
        if not all(t):
            return False
        razoes = [b / a for a, b in zip(t, t[1:])]
        if max(razoes) - min(razoes) > mpmath.mpf("0.02") * max(map(abs, razoes)):
            return False
    return True


NAO_CONVERGE = diz("serie.nao_serie_converge_vai_infinito", "a série não converge (vai ao infinito ou não tem valor)")


def nao_vai_a_zero(f, inicio: int, sentido: int) -> bool:
    """Σ (−1)^k não existe, e a extrapolação dá −1/2: lá longe, o maior termo continua do tamanho de antes."""
    try:
        if some_logo(f, inicio, sentido):
            return False
        longe = [max(abs(f(inicio + sentido * (n + i))) for i in range(24)) for n in (1200, 2500, 5000)]
    except Exception:  # noqa: BLE001 - um fatorial grande demais: outra regra decide
        return False
    return 0 < longe[0] <= 1.1 * longe[1] and longe[1] <= 1.1 * longe[2]


def harmonica(termo, x, inicio: int):
    """Σ de uma fração vezes funções periódicas do índice, como as séries de Fourier: Σ sen(k·π/2)/k = π/4. Os termos nulos no meio não querem dizer
    que a soma acabou. O termo vira uma soma de ondas z^k·g(k), |z| = 1. A onda parada (z = 1) é uma fração, somada pela função ψ. As outras
    somam os primeiros termos um a um, e a cauda sai por partes (Abel): Σ de N em diante = z^N/(1 − z)·Σ (z/(1 − z))^m·Δ^m g(N).
    Volta (valor, erro). Quantos termos vão um a um, e quantas parcelas a cauda leva, sai dos algarismos pedidos."""
    periodicas, pedidos = tem_onda(termo, x), mpmath.mp.dps
    if not periodicas or len(periodicas) > 6:
        return None
    with mpmath.workdps(mpmath.mp.dps + 70):
        folga = mpmath.mpf(10) ** (40 - mpmath.mp.dps)
        ondas = [_ondas(a, x) for a in periodicas]
        if None in ondas:
            return None
        trocas = {a: sp.Dummy() for a in periodicas}
        cima, baixo = sp.fraction(sp.cancel(sp.together(termo.xreplace(trocas))))
        if not baixo.is_polynomial(x) or baixo.free_symbols - {x} or not cima.is_polynomial(x, *trocas.values()):
            return None
        q = sp.Poly(baixo, x)
        cabeca = q.LC()
        q = sp.Poly(sp.expand(baixo / cabeca), x)
        if not all(c.is_Rational for c in q.all_coeffs()) or q.degree() < 1 or q.degree() > 12:
            return None
        num = lambda e: mpmath.mpf(sp.Float(sp.N(e, mpmath.mp.dps + 5), mpmath.mp.dps + 5)._mpf_)  # noqa: E731
        partes: list = []  # [ângulo, coeficientes do numerador em potências de k, da menor para a maior]
        for potencias, c in sp.Poly(cima, x, *trocas.values()).terms():
            soma = {mpmath.mpf(0): num(c / cabeca)}
            for onda, e in zip(ondas, potencias[1:]):
                for _ in range(e):
                    nova: dict = {}
                    for a, v in soma.items():
                        for b, w in onda.items():
                            nova[a + b] = nova.get(a + b, 0) + v * w
                    soma = nova
                    if len(soma) > 40 * MAX_ONDAS:
                        return None
            for a, v in soma.items():
                a -= 2 * mpmath.pi * mpmath.nint(a / (2 * mpmath.pi))
                dona = next((p for p in partes if min(abs(p[0] - a), abs(abs(p[0] - a) - 2 * mpmath.pi)) < folga), None)
                if dona is None:
                    dona = [a, [mpmath.mpc(0)] * (q.degree() + 2)]
                    partes.append(dona)
                if potencias[0] > q.degree() + 1:
                    return None
                dona[1][potencias[0]] += v
        cq = [num(c) for c in q.all_coeffs()]
        polos, total, erro = _polos(q, mpmath.mp.dps, True), mpmath.mpc(0), mpmath.mpf(0)
        if any(abs(mpmath.im(r)) < folga and mpmath.re(r) > inicio - 0.5 and abs(r - mpmath.nint(mpmath.re(r))) < folga for r, _m in polos):
            return None
        maior = max((abs(c) for _a, cs in partes for c in cs), default=0)
        if not maior:
            return None
        for a, cs in partes:
            cp = [0 if abs(c) < maior * folga else c for c in cs]
            while cp and not cp[-1]:
                cp.pop()
            if not cp:
                continue
            cp = cp[::-1]
            falta = q.degree() - (len(cp) - 1)
            if abs(a) < folga:  # a onda parada
                if falta < 2:  # sobra c/k, ou mais: Σ (1 + (−1)^k)/k cresce como o logaritmo
                    from .calculo import ErroDeCalculo
                    raise ErroDeCalculo(NAO_CONVERGE)
                total += sum(_parcela(cp, cq, r, m, inicio) for r, m in polos)
                continue
            if falta < 1:
                return None
            z = mpmath.expj(a)
            g = lambda n, cp=cp: mpmath.polyval(cp, n) / mpmath.polyval(cq, n)  # noqa: E731
            longe = max(inicio, 0, *(int(abs(r)) + 1 for r, _m in polos))
            for passos, parcelas in ((2 * pedidos, 8 * pedidos // 5), (100, 80)):  # a segunda chega a 35 algarismos ou mais, e o que falta vai no erro
                n = longe + int(passos / abs(1 - z)) + 1
                if n - inicio <= MAX_DIRETOS:
                    break
            else:
                return None
            anda = z ** inicio
            for j in range(inicio, n):
                total += anda * g(j)
                anda *= z
            with mpmath.workdps(mpmath.mp.dps + int(parcelas * mpmath.log10(2 / abs(1 - z))) + 10):  # as diferenças perdem algarismos, e o peso aumenta a perda
                z = mpmath.expj(a)
                linha, peso = [g(n + i) for i in range(parcelas + 1)], z ** n / (1 - z)
                for _ in range(parcelas):
                    parcela = peso * linha[0]
                    total += parcela
                    linha, peso = [v - u for u, v in zip(linha, linha[1:])], peso * z / (1 - z)
            if abs(parcela) > mpmath.mpf("1e-35") * max(1, abs(total)):
                return None
            erro += 10 * abs(parcela)
        if abs(mpmath.im(total)) > mpmath.mpf("1e-30") * max(maior, abs(total)):
            return None
        total = mpmath.re(total)
        erro += maior * mpmath.mpf(10) ** (60 - mpmath.mp.dps)
    return (+total, erro) if abs(total) > mpmath.mpf("1e-30") * maior else None  # soma que se anula pede outra prova


def ainda_cresce(f, inicio: int, sentido: int) -> bool:
    """Longe dos primeiros termos, aparece um maior que todos eles? A aproximação só olha os primeiros."""
    from .calculo import ErroDeCalculo
    if some_logo(f, inicio, sentido):
        return False
    perto = max(abs(f(inicio + sentido * t)) for t in (0, 1, 2, 3, 5, 8, 12, 20))
    for t in (40, 80, 150, 300, 600, 1200, 5000):
        try:
            if abs(f(inicio + sentido * t)) > perto:
                return True
        except (ErroDeCalculo, ArithmeticError, ValueError):  # um fatorial grande demais: até aqui, nenhum passou
            return False
    return False


def sem_modulo(expr, k):
    """O termo lido de 1 em diante e de −1 para trás: |k|, sign(k) e max(k; 0) saem resolvidos, e a forma fechada fica ao alcance."""
    return sp.Tuple(expr.subs(k, _K_DEPOIS), expr.subs(k, -_K_DEPOIS))


MAX_COMECO = 300  # termos de índice negativo que a forma fechada soma um a um


def fechada(expr, k, de, ate, produto: bool):
    """Σ ou Π em forma fechada, pelo SymPy, só de k = 0 em diante; None se o começo é longo demais. Os termos de índice negativo vão um a
    um: com um termo nulo em k = 0, o SymPy pára a soma ali, e Σ k²/2^k de −2 a ∞ dava 18, só o começo (o certo é 24)."""
    if de == -sp.oo:
        espelho = expr.subs(k, -k)
        if ate == sp.oo:
            lados = fechada(espelho, k, sp.Integer(1), sp.oo, produto), fechada(expr, k, sp.Integer(0), sp.oo, produto)
            return None if None in lados else lados[0] * lados[1] if produto else lados[0] + lados[1]
        return fechada(espelho, k, -ate, sp.oo, produto)
    comeco = sp.Integer(1 if produto else 0)
    if de.is_Integer and de < 0:
        ultimo = min(int(ate), -1) if ate.is_Integer else -1
        if ultimo - int(de) > MAX_COMECO:
            return None
        termos = [expr.subs(k, i) for i in range(int(de), ultimo + 1)]
        comeco = sp.Mul(*termos) if produto else sp.Add(*termos)
        de = sp.Integer(0)
        if ate.is_Integer and ate < 0:
            return comeco
    if expr.has(sp.Abs, sp.sign, sp.Max, sp.Min) and de.is_Integer:  # o termo zero vai à parte, e de 1 em diante o índice é positivo
        if de == 0:
            primeiro = expr.subs(k, 0)
            comeco, de = comeco * primeiro if produto else comeco + primeiro, sp.Integer(1)
        expr, k = expr.subs(k, _K_DEPOIS), _K_DEPOIS
    r = (sp.product if produto else sp.summation)(expr, (k, de, ate))
    return comeco * r if produto else comeco + r


def bate(exato, valor) -> bool:
    """A forma fechada do SymPy e a soma direta contam a mesma história?"""
    v = mpmath.mpf(sp.Float(sp.N(exato, mpmath.mp.dps), mpmath.mp.dps)._mpf_)
    return abs(v - valor) <= mpmath.mpf("1e-12") * max(abs(v), abs(valor))


def aproximar(g, de, ate, produto: bool, extrapola: bool = True, logo: bool = False):
    """Σ (ou Π) de g pela extrapolação do mpmath, sem prova; `de` e `ate`: inteiros, ou None no lado sem fim. Os primeiros termos, e todos os
    de índice negativo ou zero, vão pela conta direta: a extrapolação para cedo demais se passa por termos nulos ou se a regra muda ali.
    Σ sign(k)/|k|! a partir de −5 dava −1,72, só a parte negativa. Sem `extrapola`, só responde a soma direta que parou de mudar.
    `logo`: o que `some_logo` disse; a soma para no primeiro termo desprezível, ainda que haja termos nulos no meio, como em mod(k; 2)/2^(2^k)."""
    if de is None:
        baixo = aproximar(lambda k: g(-k), 1 if ate is None else -ate, None, produto, extrapola, logo)
        if ate is not None:
            return baixo
        cima = aproximar(g, 0, None, produto, extrapola, logo)
        return baixo * cima if produto else baixo + cima
    corte, fim = max(de, 0) + 20, time.monotonic() + PRAZO
    total, maior, ultimos = mpmath.mpf(1 if produto else 0), mpmath.mpf(0), []
    parado = None  # (a soma, o índice) no corte, de onde a extrapolação parte se os termos caem devagar
    for k in range(de, corte + 400):
        if k == corte:
            parado = total, k
        if k >= corte + 40 and max(ultimos) > maior * mpmath.mpf("1e-8"):
            break
        if time.monotonic() > fim:
            raise ValueError(diz("serie.nao_soma_direta_terminou_prazo", "a soma direta não terminou no prazo"))
        t = g(k)
        total = total * t if produto else total + t
        t = abs(t - 1) if produto else abs(t)
        if logo and 0 < t < mpmath.mpf(10) ** -4900:  # os termos aqui vêm divididos pelo maior dos primeiros
            return total
        maior, ultimos = max(maior, t), [*ultimos[-19:], t]
        if (t or produto) and len(ultimos) > 3 and 0 < ultimos[-2] < ultimos[-3] ** 1.5 and ultimos[-3] < 1 and t < ultimos[-2] ** 1.5 and (
                t < mpmath.mpf(10) ** -mpmath.mp.dps):  # 1/2^(2^k): cada termo é o quadrado do anterior, e logo nem cabe na memória
            return total
        if k > corte and maior and max(ultimos) < maior * mpmath.mpf(10) ** -mpmath.mp.dps:  # vinte seguidos que já não mudam nada
            return total
    else:
        parado = total, corte + 400  # caem depressa: aqui o resto já não conta
    if not extrapola:
        raise ValueError(diz("serie.termo_oscila_extrapolacao_serve", "o termo oscila, e a extrapolação não serve"))
    total, corte = parado
    resto_ = (mpmath.nprod if produto else mpmath.nsum)(g, [corte, mpmath.inf])
    return total * resto_ if produto else total + resto_


# Os dois símbolos da série. O índice é sempre inteiro. Positivo, só o que se usa de 1 em diante.
_K = sp.Symbol("k_da_serie", integer=True)
_K_DEPOIS = sp.Symbol("k_da_serie", integer=True, positive=True)


def _fracao_ou_nada(termo, x, inicio: int, produto: bool):
    return _com_algarismos(termo, x, inicio, produto, mpmath.mp.dps)


@lru_cache(maxsize=256)
def _com_algarismos(termo, x, inicio: int, produto: bool, _algarismos: int):
    """Cada linha que usa a série refaz a mesma conta, nos mesmos níveis."""
    try:
        v = fracao(termo, x, inicio, produto)
        if v is None and not produto:
            v = potencia(termo, x, inicio)
            v = harmonica(termo, x, inicio) if v is None else v
        return v
    except (TypeError, ValueError, ArithmeticError, AttributeError, sp.PolynomialError, NotImplementedError):
        return None


def _zeros_inteiros(e, k) -> tuple[set, bool]:
    """(os inteiros onde e = 0, se faltou resolver algum fator)."""
    achados, faltou = set(), False
    for fator in sp.Mul.make_args(sp.factor(sp.fraction(sp.together(e))[0])):
        fator = fator.as_base_exp()[0]
        if isinstance(fator, sp.Abs):
            fator = fator.args[0]
        if not fator.has(k):
            continue
        p = sp.Poly(fator, k) if fator.is_polynomial(k) else None
        if p is None or not all(c.is_Rational for c in p.all_coeffs()):
            faltou = True
            continue
        achados |= {int(r) for r in p.ground_roots() if r.is_Integer}
    return achados, faltou


def conferir_termos(corpo, k, ler, f, de, ate, mostra: str) -> None:
    """Recusa a série em que um termo não existe. (k − 3)/((k − 3)·k²) em k = 3 é 0/0, mas o SymPy corta o fator antes de somar e
    responderia como se o termo existisse. `ler(no)`: a parte da conta em SymPy, com o índice k; `f(n)`: o termo n, pelo motor, que é
    quem decide; `de` e `ate`: inteiros, ou None no lado sem fim; `mostra`: o nome do índice."""
    from . import linear as L
    from .calculo import ErroDeCalculo, _nos
    onde, olhar = set(), False
    for no in _nos(corpo):
        if isinstance(no, L.Operacao) and no.op in ("/", "^"):
            partes = [no.dir if no.op == "/" else no.esq]
        elif isinstance(no, L.Chamada):
            partes = no.args
        else:
            continue
        for parte in partes:
            try:
                e = sp.sympify(ler(parte))
                if e.has(k):
                    zeros, faltou = _zeros_inteiros(e, k)
                    onde |= zeros
                    olhar |= faltou
            except Exception:  # noqa: BLE001 - a parte que não se lê sozinha (Σ de dentro, se) fica com os termos conferidos um a um
                olhar = True
    perto = de if de is not None else ate if ate is not None else 0
    primeiros = set(range(perto - 40, perto + 41)) - onde if olhar else set()  # 2^k − 8: sem raiz de polinômio, vão os primeiros termos
    fim = time.monotonic() + 1
    for n in [*sorted(onde), *sorted(primeiros, key=lambda n: (abs(n - perto), n))]:
        if (de is not None and n < de) or (ate is not None and n > ate):
            continue
        if n in primeiros and time.monotonic() > fim:
            return
        try:
            v = getattr(f(n), "valor", None)
            if n in primeiros and isinstance(v, sp.Rational) and max(int(v.p).bit_length(), int(v.q).bit_length()) > 50_000:  # 1/2^(2^k)
                return
        except ErroDeCalculo as e:
            raise ErroDeCalculo(diz("serie.nao_serie_valor_termo", f"a série não tem valor: no termo {mostra} = {str(n).replace('-', '−')}, {e}", mostra=mostra, replace=str(n).replace('-', '−'), e=e)) from None


NAO_SE_DISTINGUE = (diz("serie.inconclusivo_dois_lados_soma_anulam", "inconclusivo: os dois lados da soma se anulam até onde a conta alcança, e não foi possível confirmar se o resultado é zero. "
                    "Some cada lado em separado"))


def provar(expr, k, lados: list, f, produto: bool, nula=None, algarismos: int = 30):
    """(valor, erro) da soma ou do produto, provado de um lado ou dos dois; None se não se prova. Cada lado carrega o erro dele, que não diminui
    quando os dois se anulam: Σ k³/3^|k| de −∞ a ∞ dava −1,9·10⁻¹⁵. Se sobra pouco perto dos lados, a conta se refaz com mais algarismos. Zero, só
    com prova."""
    melhor = None
    for mais in (0, 25, 60):
        with mpmath.workdps(mpmath.mp.dps + mais):
            partes = [somar(expr, k, de, sentido, f, produto, nula, algarismos + mais) for de, sentido in lados]
            if None in partes:
                return melhor
            valores = [v for v, _e in partes]
            if produto:
                total = mpmath.fprod(valores)
                return total, abs(total) * mpmath.fsum(e / abs(v) for v, e in partes if v)
            if len(partes) == 1:
                return partes[0]
            total, erro, maior = mpmath.fsum(valores), mpmath.fsum(e for _v, e in partes), max(map(abs, valores))
            if not mais and abs(total) <= maior * mpmath.mpf("1e-10") and _impar(expr, k):
                return mpmath.mpf(0), mpmath.mpf(0)
            if abs(total) >= maior * mpmath.mpf(10) ** -(25 + mais) and erro * mpmath.mpf("1e12") <= abs(total):
                if melhor is not None and erro >= melhor[1] / 2:  # refazer não ajuda: a série desce devagar
                    return melhor
                melhor = total, erro
                if erro <= abs(total) * mpmath.mpf(10) ** -algarismos:
                    return melhor
    if melhor is not None:
        return melhor
    from .calculo import ErroDeCalculo
    raise ErroDeCalculo(NAO_SE_DISTINGUE)


def _impar(expr, k) -> bool:
    """O termo de k e o de −k se anulam, por álgebra, e o de zero é nulo."""
    e = sp.sympify(expr)
    try:
        return e.subs(k, 0) == 0 and sp.simplify(e + e.subs(k, -k)) == 0
    except (TypeError, ValueError, ArithmeticError, NotImplementedError):
        return False


def somar(expr, k, inicio: int, sentido: int, f, produto: bool, esperado=None, algarismos: int = 30):
    """(valor, erro) provado de Σ (ou Π) de `inicio` até ∞ (sentido 1) ou até −∞ (sentido −1); None se não se prova. `f(k)`: o termo, do motor.
    `esperado`: a forma fechada; só ela distingue a soma que se anula (Σ k/2^k de −1 é zero) da que é só pequena.
    `algarismos`: quantos se querem. A série que desce devagar demais para isso sai com menos, até a FOLGA, e com o erro que ficou."""
    de = sentido * inicio
    exato = _fracao_ou_nada(sp.sympify(expr).subs(k, sentido * _K), _K, de, produto)
    if exato is not None:
        return exato
    x = _K_DEPOIS  # daqui em diante, |k|, sign e max já saem resolvidos, e isso só vale de 1 em diante
    termo = sp.sympify(expr).subs(k, sentido * x)
    from . import confirmar
    fim = time.monotonic() + confirmar.tempo_que_resta(PRAZO)
    total, feito, maior = mpmath.mpf(1 if produto else 0), de, mpmath.mpf(0)

    def ate(n) -> bool:
        """Os termos que faltam até n, pela conta direta; falso se o prazo acabou."""
        nonlocal total, feito, maior
        while feito <= n:
            if time.monotonic() > fim:
                return False
            t = f(sentido * feito)
            total = total * t if produto else total + t
            maior = max(maior, abs(t))
            feito += 1
        return True
    cauda = _fracao_ou_nada(termo, x, max(de, 1), produto)
    ruido = mpmath.mpf(10) ** (10 - mpmath.mp.dps)  # o arredondamento das somas, relativo ao maior termo
    if cauda is not None:
        if not ate(0):
            return None
        cauda, erro = cauda
        if produto:
            return total * cauda, abs(total) * (erro + abs(cauda) * ruido)
        soma, maior = total + cauda, max(maior, abs(cauda))
        return (soma, erro + maior * ruido) if maior * mpmath.mpf("1e-25") <= abs(soma) else None
    if produto:
        termo = sp.expand(termo - 1)
    alvo, melhor = mpmath.mpf(10) ** -algarismos, None

    def falta_em(n):
        try:
            return resto(termo, x, n)
        except (SemMajorante, TypeError, ValueError, ZeroDivisionError, OverflowError, AttributeError, sp.PolynomialError):
            return None
    for teto in N_MAXIMOS:
        n = max(de, 0) + teto
        falta = falta_em(n)
        if falta is None:
            continue
        if melhor is not None:  # já há resposta: só segue se o último passo traz bem mais algarismos
            ultimo = falta_em(max(de, 0) + N_MAXIMOS[-1])
            if ultimo is None or ultimo > melhor[1] * mpmath.mpf("1e-10"):
                break
        if not ate(n):
            break
        if produto:
            if falta < mpmath.mpf("0.1") and 3 * falta <= mpmath.mpf(FOLGA):
                melhor = total, abs(total) * (3 * falta + ruido)
        elif esperado is not None and falta <= maior * mpmath.mpf(FOLGA) and abs(total - esperado) <= 2 * maior * mpmath.mpf(FOLGA):
            return esperado, mpmath.mpf(0)
        elif falta <= abs(total) * mpmath.mpf(FOLGA) and maior * mpmath.mpf("1e-25") <= abs(total):
            melhor = total, falta + maior * ruido
        if melhor is not None and melhor[1] <= alvo * abs(total):
            break
    return melhor
