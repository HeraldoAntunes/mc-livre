# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Prova de que uma constante exata vale zero: ln(6) − ln(2) − ln(3), sqrt(2)·sqrt(3) − sqrt(6), sin(1)² + cos(1)² − 1.

A conta é reescrita com poucas peças, e só com regras que valem sempre para constantes reais:

- o logaritmo de um racional é a soma dos logaritmos dos seus primos; ln(a·b) = ln(a) + ln(b) para a e b positivos;
- a potência de um racional é o produto das potências dos seus primos, e p^(1/2)·p^(1/2) = p;
- exp(a + b) = exp(a)·exp(b), e exp(ln(p)) = p;
- seno e cosseno viram exp(i·t), e exp(i·π·q) é uma raiz da unidade;
- ln(x), atan(x)... que não se abrem ficam como uma peça só, igual para argumentos que se provam iguais.

O que sobra é uma fração de polinômios nessas peças. Se o numerador se anula por inteiro, a constante é zero. O número nunca
entra na prova: ele só diz se vale a pena procurar uma, e que nenhum denominador é zero. Quem não encontra a prova responde
False, que quer dizer "não sei", e não "são diferentes".

O trabalho é limitado por contagem, e não por relógio: a mesma conta dá a mesma resposta em qualquer computador."""
from __future__ import annotations

from fractions import Fraction as Q
from functools import lru_cache
from itertools import islice

import sympy as sp

MAX_NOS = 400  # nós da expressão
TRABALHO = 20_000  # produtos de termos por prova
MAX_TERMOS = 1500  # termos de um polinômio
MAX_POTENCIA = 64
MAX_BITS = 4096  # de um racional que entra ou sai de uma potência
MAX_ORDEM = 720  # das raízes da unidade
MAX_GAUSS = 60  # a raiz quadrada de um primo até aqui também se escreve com raízes da unidade
CASAS = 40

ZETA, PI = ("zeta",), ("pi",)  # exp(iπ) e π
UM: tuple = ()


class _Desisto(Exception):
    pass


# Um polinômio é {monômio: coeficiente}. O monômio é a tupla ordenada dos pares (peça, expoente racional diferente de zero).
# Peças: ("p", b) o inteiro b > 1; ("log", b) o logaritmo dele; ("exp", m) e ("cis", m) são exp(m) e exp(i·m), com m um
# monômio; ("f", k) a k-ésima função que ficou fechada; ("raiz", k) a k-ésima base de uma potência que não se abriu.

def _const(c) -> dict:
    return {UM: Q(c)} if c else {}


def _soma(a: dict, b: dict, sinal=1) -> dict:
    s = dict(a)
    for m, c in b.items():
        novo = s.get(m, 0) + sinal * c
        if novo:
            s[m] = novo
        else:
            s.pop(m, None)
    return s


class _Prova:
    def __init__(self):
        self.gasto = 0
        self.fechadas = []  # (nome da função, argumento, expressão do SymPy)
        self.ordem = {}  # as peças na ordem em que apareceram, para o monômio ter uma escrita só

    def gastar(self, n: int):
        self.gasto += n
        if self.gasto > TRABALHO:
            raise _Desisto

    # ---------- monômios ----------

    def monomio(self, pares) -> tuple:
        """(coeficiente, monômio): junta as peças repetidas e tira a parte inteira do que ela sabe tirar."""
        junto: dict = {}
        for g, e in pares:
            junto[g] = junto.get(g, 0) + e
        coef = Q(1)
        saida = []
        for g, e in junto.items():
            if g == ZETA:
                e %= 2
                if e >= 1:
                    coef, e = -coef, e - 1
            elif g[0] == "p":
                inteiro = e.numerator // e.denominator
                if abs(inteiro) * g[1].bit_length() > MAX_BITS:
                    raise _Desisto
                coef *= Q(g[1]) ** inteiro
                e -= inteiro
            if e:
                saida.append((g, Q(e)))
        for g, _e in saida:
            self.ordem.setdefault(g, len(self.ordem))
        return coef, tuple(sorted(saida, key=lambda t: self.ordem[t[0]]))

    def vezes(self, a: dict, b: dict) -> dict:
        self.gastar(len(a) * len(b))
        s: dict = {}
        for m, c in a.items():
            for n, d in b.items():
                k, mn = self.monomio(m + n) if m and n else (1, m or n)
                novo = s.get(mn, 0) + c * d * k
                if novo:
                    s[mn] = novo
                else:
                    s.pop(mn, None)
        if len(s) > MAX_TERMOS:
            raise _Desisto
        return s

    # ---------- frações (numerador, denominador) ----------

    def mais(self, a, b):
        if a[1] == b[1]:
            return _soma(a[0], b[0]), a[1]
        return _soma(self.vezes(a[0], b[1]), self.vezes(b[0], a[1])), self.vezes(a[1], b[1])

    def produto(self, a, b):
        return self.vezes(a[0], b[0]), self.vezes(a[1], b[1])

    def inverso(self, a):
        n, d = a
        if not n:
            raise _Desisto
        if len(n) == 1:
            (m, c), = n.items()
            k, im = self.monomio((g, -e) for g, e in m)
            return self.vezes(d, {im: k / c}), _const(1)
        return d, n

    def elevado(self, a, k: int):
        if k < 0:
            a, k = self.inverso(a), -k
        if k > MAX_POTENCIA and max(len(a[0]), len(a[1])) > 1:
            raise _Desisto
        r = _const(1), _const(1)
        while k:
            if k & 1:
                r = self.produto(r, a)
            k >>= 1
            if k:
                a = self.produto(a, a)
        return r

    def nulo(self, p: dict) -> bool:
        """O polinômio é zero? Entre as raízes da unidade há relações, como 1 + ω + ω² = 0: elas saem pelo resto da divisão
        pelo polinômio ciclotômico."""
        if any(g == ZETA for m in p for g, _e in m):
            p = self.raizes_em_giros(p)
        grupos: dict = {}
        for m, c in p.items():
            resto = tuple(t for t in m if t[0] != ZETA)
            grupos.setdefault(resto, {})[next((e for g, e in m if g == ZETA), Q(0))] = c
        return all(self.giros_nulos(g) for g in grupos.values())

    def giros_nulos(self, g: dict) -> bool:
        """Uma rotação comum não altera a anulação. Só as diferenças determinam a ordem."""
        if len(g) == 1:
            return False
        origem = min(g)
        n = 1
        for e in g:
            n = sp.ilcm(n, (e - origem).denominator)
            if 2 * n > MAX_ORDEM:
                # Ao separar os eixos aparecem também as fases conjugadas.
                # Só aceitar se cada classe, sozinha, se anular exatamente.
                classes = {}
                for fase, c in g.items():
                    classes.setdefault(fase * (MAX_ORDEM // 2) % 1, {})[fase] = c
                if len(classes) == 1:
                    raise _Desisto
                return all(self.giros_nulos(grupo) for grupo in classes.values())
        x = sp.Dummy()
        self.gastar(int(n))
        poli = sp.Poly({(int((e - origem) * n),): sp.Rational(c.numerator, c.denominator)
                        for e, c in g.items()}, x, domain="QQ")
        return poli.rem(sp.Poly(sp.cyclotomic_poly(2 * int(n), x), x, domain="QQ")).is_zero

    def raizes_em_giros(self, p: dict) -> dict:
        """sqrt(2) = ω + 1/ω, com ω a raiz oitava da unidade, e a soma de Gauss para os outros primos: assim cos(π/4) escrito com sqrt(2) e
        escrito com exp(iπ/4) se encontram."""
        s: dict = {}
        for m, c in p.items():
            t = {UM: c}
            for g, e in m:
                b = g[1] if g[0] == "p" else 0
                if e == Q(1, 2) and 2 < b < MAX_GAUSS and sp.isprime(b):
                    soma = {}
                    for a in range(1, b):
                        k, giro = self.monomio([(ZETA, Q(2 * a, b) - (Q(1, 2) if b % 4 == 3 else 0))])
                        soma = _soma(soma, {giro: Q(int(sp.jacobi_symbol(a, b))) * k})
                    t = self.vezes(t, soma)
                elif e == Q(1, 2) and b == 2:
                    k, giro = self.monomio([(ZETA, Q(-1, 4))])
                    t = self.vezes(t, {((ZETA, Q(1, 4)),): Q(1), giro: k})
                else:
                    t = self.vezes(t, {((g, e),): Q(1)})
            s = _soma(s, t)
        return s

    # ---------- as peças ----------

    def primos(self, n: int) -> list:
        if n.bit_length() > MAX_BITS:
            raise _Desisto
        saida = []
        for p, e in sp.factorint(n, limit=10_000, use_rho=False, use_pm1=False, use_ecm=False).items():
            raiz = None if p < 10**8 else sp.perfect_power(p)
            b, k = raiz if raiz else (p, 1)
            saida.append((int(b), int(e) * int(k)))
        return saida

    def potencia_de_racional(self, r: Q, e: Q) -> dict:
        pares = [(ZETA, e)] if r < 0 else []
        for n, sinal in ((abs(r.numerator), 1), (r.denominator, -1)):
            pares += [(("p", b), sinal * k * e) for b, k in self.primos(n)]
        c, m = self.monomio(pares)
        return {m: c}

    def fechada(self, nome: str, arg, v) -> dict:
        for k, (outro, seu, _v) in enumerate(self.fechadas):
            if outro == nome and self.nulo(self.mais(arg, (_soma({}, seu[0], -1), seu[1]))[0]):
                return {((("f", k), Q(1)),): Q(1)}
        self.fechadas.append((nome, arg, v))
        return {((("f", len(self.fechadas) - 1), Q(1)),): Q(1)}

    def positiva(self, g) -> bool:
        """A peça é um real positivo por construção."""
        return g[0] in ("p", "pi", "log", "raiz") or g[0] == "exp"

    def real(self, m) -> bool:
        return all(self.positiva(g) or g[0] == "f" for g, _e in m)

    def exponencial(self, t, imaginaria: bool, v):
        """exp(t), ou exp(i·t)."""
        n, d = t
        if d != _const(1):
            if len(d) > 1:
                return None
            n = self.vezes(n, self.inverso((d, _const(1)))[0])
        pares = []
        for m, c in n.items():
            i = next((e for g, e in m if g == ZETA), None)
            if i is not None:
                if i != Q(1, 2) or imaginaria:  # só i·(um real)
                    return None
                m = tuple(p for p in m if p[0] != ZETA)
            if not self.real(m):
                return None
            girar = imaginaria or i is not None
            if girar and m == ((PI, Q(1)),):
                pares.append((ZETA, c))
            elif not girar and len(m) == 1 and m[0][0][0] == "log" and m[0][1] == 1:
                pares.append((("p", m[0][0][1]), c))
            else:
                pares.append((("cis" if girar else "exp", m), c))
        c, m = self.monomio(pares)
        return {m: c}, _const(1)

    def logaritmo(self, x, v):
        n, d = x
        if not n or sp.N(v.args[0], 15).is_positive is not True:
            raise _Desisto
        if len(n) == len(d) == 1:
            (m, c), = n.items()
            (m2, c2), = d.items()
            pares = list(m) + [(g, -e) for g, e in m2]
            if c / c2 > 0 and all(self.positiva(g) for g, _e in pares):
                r = c / c2
                s: dict = {}
                for k, sinal in ((r.numerator, 1), (r.denominator, -1)):
                    for b, e in self.primos(k):
                        s = _soma(s, {((("log", b), Q(1)),): Q(sinal * e)})
                for g, e in pares:
                    if g[0] == "p":
                        s = _soma(s, {((("log", g[1]), Q(1)),): e})
                    elif g[0] == "exp":
                        s = _soma(s, {g[1]: e})
                    else:
                        raiz = self.fechada("log", ({((g, Q(1)),): Q(1)}, _const(1)), None)
                        s = _soma(s, {k: c * e for k, c in raiz.items()})
                return s, _const(1)
        return self.fechada("log", x, v), _const(1)

    def ler(self, v):
        """A fração de polinômios de uma expressão."""
        self.gastar(1)
        if v.is_Rational:
            if max(int(v.p).bit_length(), int(v.q).bit_length()) > MAX_BITS:
                raise _Desisto
            return _const(Q(int(v.p), int(v.q))), _const(1)
        if v is sp.pi:
            return {((PI, Q(1)),): Q(1)}, _const(1)
        if v is sp.E:
            return self.exponencial((_const(1), _const(1)), False, v)
        if v is sp.I:
            return {((ZETA, Q(1, 2)),): Q(1)}, _const(1)
        if v.is_Add or v.is_Mul:
            fazer = self.mais if v.is_Add else self.produto
            r = self.ler(v.args[0])
            for a in v.args[1:]:
                r = fazer(r, self.ler(a))
            return r
        if isinstance(v, (sp.Pow, sp.exp)):
            return self.potencia(v, *v.as_base_exp())
        if isinstance(v, (sp.asin, sp.acos)) and v.args[0].is_real and abs(sp.N(v.args[0], 15)) < 1:
            x = self.ler(v.args[0])
            f = self.fechada("asin", x, sp.asin(v.args[0])), _const(1)
            return f if isinstance(v, sp.asin) else self.mais(({((PI, Q(1)),): Q(1, 2)}, _const(1)), (_soma({}, f[0], -1), f[1]))
        if isinstance(v, (sp.asinh, sp.acosh, sp.atanh)) and v.is_real:
            return self.ler(v.rewrite(sp.log))
        if len(v.args) != 1 or not isinstance(v, sp.Function) or v.args[0].is_real is not True:
            raise _Desisto
        x = self.ler(v.args[0])
        if isinstance(v, sp.log):
            return self.logaritmo(x, v)
        if isinstance(v, (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc, sp.sinh, sp.cosh, sp.tanh)):
            r = self.trigonometrica(v, x)
            if r is not None:
                return r
        return self.fechada(type(v).__name__, x, v), _const(1)

    def trigonometrica(self, v, x):
        giro = not isinstance(v, (sp.sinh, sp.cosh, sp.tanh))
        divisor = sp.cos if isinstance(v, (sp.tan, sp.sec)) else sp.sin if isinstance(v, (sp.cot, sp.csc)) else None
        if divisor is not None and _numero(divisor(v.args[0])) is None:
            raise _Desisto
        mais = self.exponencial(x, giro, v)
        if mais is None:
            return None
        menos = self.inverso(mais)
        i = {((ZETA, Q(1, 2)),): Q(1)} if giro else _const(1)
        seno = _soma(mais[0], menos[0], -1), self.vezes(_const(2), i)
        cosseno = _soma(mais[0], menos[0]), _const(2)
        if isinstance(v, (sp.sin, sp.sinh, sp.csc)):
            return seno if not isinstance(v, sp.csc) else self.inverso(seno)
        if isinstance(v, (sp.cos, sp.cosh, sp.sec)):
            return cosseno if not isinstance(v, sp.sec) else self.inverso(cosseno)
        tangente = self.produto(seno, self.inverso(cosseno))
        return self.inverso(tangente) if isinstance(v, sp.cot) else tangente

    def potencia(self, v, base, expoente):
        if expoente.is_Integer:
            if expoente < 0 and _numero(base) is None:
                raise _Desisto  # o denominador não se separa de zero
            if abs(int(expoente)) > MAX_BITS:
                raise _Desisto
            return self.elevado(self.ler(base), int(expoente))
        if base is sp.E:
            r = self.exponencial(self.ler(expoente), False, v)
            return r if r is not None else (self.fechada("exp", self.ler(expoente), v), _const(1))
        if expoente.is_Rational:
            e = Q(int(expoente.p), int(expoente.q))
            if base.is_Rational:
                return self.potencia_de_racional(Q(int(base.p), int(base.q)), e), _const(1)
            if sp.N(base, 15).is_positive is not True or _numero(base) is None:
                raise _Desisto
            if e.denominator == 2 and base.is_Add:
                aberta = sp.sqrtdenest(sp.sqrt(base))
                if aberta.is_Add or aberta.is_Mul:
                    return self.elevado(self.ler(aberta), e.numerator)
            return self.raiz(self.ler(base), e, v)
        if sp.N(base, 15).is_positive is not True:
            raise _Desisto
        return self.potencia(v, sp.E, expoente * sp.log(base))

    def raiz(self, x, e: Q, v):
        """x^e, com x positivo e e racional."""
        n, d = x
        if len(n) == len(d) == 1:
            (m, c), = n.items()
            (m2, c2), = d.items()
            pares = [(g, k * e) for g, k in m] + [(g, -k * e) for g, k in m2]
            if c / c2 > 0 and all(self.positiva(g) for g, _k in pares):
                (m3, c3), = self.potencia_de_racional(c / c2, e).items()
                k, junto = self.monomio(list(m3) + pares)
                return {junto: k * c3}, _const(1)
        inteiro = e.numerator // e.denominator
        # a parte inteira sai pela própria base; a fracionária é uma peça, e o numerador dela conta as vezes
        (m, _c), = self.fechada("raiz", x, None).items()
        k = m[0][0][1]
        fora = self.elevado(x, inteiro)
        return self.produto(fora, ({((("raiz", (k, e.denominator)), Q((e - inteiro).numerator)),): Q(1)}, _const(1)))

    # ---------- a resposta ----------

    def reduzir_raizes(self, p: dict) -> tuple | None:
        """Troca r^q por x em cada raiz fechada r = x^(1/q) que passou do grau dela."""
        for m in p:
            for g, e in m:
                if g[0] == "raiz" and (e >= g[1][1] or e < 0):
                    k, q = g[1]
                    x = self.fechadas[k][1]
                    total = _const(0), _const(1)
                    for n, c in p.items():
                        grau = next((f for h, f in n if h == g), Q(0))
                        voltas = int(grau // q)
                        resto = [(h, f) for h, f in n if h != g] + ([(g, grau - voltas * q)] if grau - voltas * q else [])
                        s, n2 = self.monomio(resto)
                        total = self.mais(total, self.produto(({n2: c * s}, _const(1)), self.elevado(x, voltas)))
                    return total
        return None

    def zero(self, v) -> bool:
        n, _d = self.ler(v)
        for _ in range(12):
            novo = self.reduzir_raizes(n)
            if novo is None:
                break
            n = novo[0]
        return self.nulo(n) or self.por_exponencial(n) or self.por_potencia(n, v)

    def por_potencia(self, n: dict, v) -> bool:
        """a·r + b, com r = x^(1/q) uma raiz fechada: é zero se (−b/a)^q = x. Isso também vale para −b/a = −r, mas aí a constante seria
        2a·r, que os algarismos separam de zero."""
        for g in {g for m in n for g, _e in m if g[0] == "raiz"}:
            if any(e != 1 for m in n for h, e in m if h == g):
                continue
            a = {tuple(t for t in m if t[0] != g): c for m, c in n.items() if any(h == g for h, _e in m)}
            b = {m: -c for m, c in n.items() if all(h != g for h, _e in m)}
            k, q = g[1]
            x, y = self.fechadas[k][1], self.elevado((b, a), q)
            dif = self.mais(y, (_soma({}, x[0], -1), x[1]))[0]
            for _ in range(12):
                novo = self.reduzir_raizes(dif)
                if novo is None:
                    break
                dif = novo[0]
            if self.nulo(dif) and not self.nulo(a) and _numero(v) is None:
                return True
        return False

    def por_exponencial(self, n: dict) -> bool:
        """Uma soma de logaritmos é zero se a exponencial dela é 1. Uma soma de arcos t é um múltiplo de 2π se exp(i·t) = 1, e é zero se,
        além disso, é menor que 1."""
        if not n or len(n) > 12:
            return False
        for escala in self.escalas(n):
            nomes, soma = set(), []
            for m, c in n.items():
                k, m = self.monomio(list(m) + [(g, -e) for g, e in escala])
                c *= k
                if len(m) != 1 or m[0][1] != 1:
                    break
                g = m[0][0]
                nomes.add("log" if g[0] == "log" else "arco" if g == PI else self.fechadas[g[1]][0] if g[0] == "f" else "?")
                soma.append((g, c))
            else:
                if self.exponencial_e_um(nomes, soma):
                    return True
        return False

    def escalas(self, n: dict):
        """Os fatores comuns possíveis: o que sobra de cada termo depois de tirar dele uma peça."""
        yield UM
        m = max(n, key=len)
        for i in range(len(m)):
            resto = m[:i] + m[i + 1:]
            if resto:
                yield resto

    def exponencial_e_um(self, nomes: set, soma: list) -> bool:
        mmc = 1
        for _g, c in soma:
            mmc = sp.ilcm(mmc, c.denominator)
        soma = [(g, c * int(mmc)) for g, c in soma]
        if sum(abs(c) for _g, c in soma) > 4 * MAX_POTENCIA:
            return False
        r = _const(1), _const(1)
        if nomes <= {"log"}:
            for g, c in soma:
                x = (_const(g[1]), _const(1)) if g[0] == "log" else self.fechadas[g[1]][1]
                r = self.produto(r, self.elevado(x, int(c)))
        elif nomes <= {"arco", "atan", "asin"}:
            total = 0
            for g, c in soma:
                if g == PI:
                    x, valor = ({((ZETA, Q(1)),): Q(1)}, _const(1)), sp.pi
                else:
                    nome, t, valor = self.fechadas[g[1]]
                    it = self.produto(({((ZETA, Q(1, 2)),): Q(1)}, _const(1)), t)
                    if nome == "atan":  # exp(i·atan(t)) = (1 + i·t)/|1 + i·t|: o módulo se confere à parte, elevando ao quadrado
                        x = self.produto(self.mais((_const(1), _const(1)), it),
                                         self.inverso(self.mais((_const(1), _const(1)), (_soma({}, it[0], -1), it[1]))))
                    else:
                        t2 = self.produto(t, t)
                        cos = self.raiz(self.mais((_const(1), _const(1)), (_soma({}, t2[0], -1), t2[1])), Q(1, 2), None)
                        x = self.mais(cos, it)
                        x = self.produto(x, x)
                if g == PI:
                    x = self.produto(x, x)
                r = self.produto(r, self.elevado(x, int(c)))
                total += int(c) * sp.N(valor, CASAS)
            if not abs(2 * total) < 1:  # r = exp(2i·soma)
                return False
        else:
            return False
        dif = _soma(r[0], r[1], -1)
        for _ in range(12):
            novo = self.reduzir_raizes(dif)
            if novo is None:
                break
            dif = novo[0]
        return self.nulo(dif)


def _numero(v):
    from .dominio import separar
    return v if v.is_Rational and v else separar(v)


def cabe(v) -> bool:
    """A expressão é pequena o bastante para se procurar uma prova? Conta os nós só até o limite: numa conta em cadeia eles crescem
    depressa, e até avaliar a expressão com 15 algarismos custa segundos."""
    return next(islice(sp.preorder_traversal(v), MAX_NOS, None), None) is None


@lru_cache(maxsize=512)
def soma_de_fases_nula(v) -> bool:
    """Prova direta no numerador. Não usa as provas que exigem separação numérica prévia."""
    if not v.is_Add or not v.has(sp.I) or not v.has(sp.exp) or not cabe(v):
        return False
    if v.free_symbols or v.has(sp.Float, sp.nan, sp.zoo, sp.oo, -sp.oo):
        return False
    try:
        prova = _Prova()
        numerador, _ = prova.ler(v)
        return prova.nulo(numerador)
    except (_Desisto, ArithmeticError, ValueError, TypeError, NotImplementedError, RecursionError, sp.PolynomialError):
        return False


@lru_cache(maxsize=2048)
def zero(v) -> bool:
    """Há prova de que a constante exata `v` vale zero? False quer dizer que nenhuma foi encontrada."""
    if not isinstance(v, sp.Expr) or v.free_symbols or v.has(sp.Float, sp.nan, sp.zoo, sp.oo, -sp.oo):
        return False
    if not cabe(v):
        return False
    try:
        return _Prova().zero(v)
    except (_Desisto, ArithmeticError, ValueError, TypeError, NotImplementedError, RecursionError, sp.PolynomialError):
        return False
