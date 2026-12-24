# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A derivada de uma derivada, ou de uma integral com x no limite, com o =: aceleração a partir da posição, momento a partir da flecha. A diferença de duas derivadas numéricas perde os algarismos, e a conta dizia
que a derivada não existe. Aqui as derivadas saem em letras, com os números da folha no lugar dos nomes, e o valor é conferido pela diferença central da função original.
A integral ∫ de a(x) a b(x) entra pela regra de Leibniz: V(x) é a derivada de M(x). Só para função lisa; None para o resto, que segue o caminho de sempre."""
from __future__ import annotations

import dataclasses
from functools import lru_cache
from types import SimpleNamespace

import mpmath
import sympy as sp

from . import calculo as C
from . import linear as L
from . import unidades as U

_LISAS = (sp.sin, sp.cos, sp.tan, sp.exp, sp.log, sp.sinh, sp.cosh, sp.tanh, sp.asin, sp.acos, sp.atan)


def _aninhada(no, amb, fundo=0) -> bool:
    for n in C._nos(no):
        if isinstance(n, L.Chamada):
            if n.nome in ("derivada", "integral") and n.nome not in amb.nomes:
                return True
            if n.nome in amb.nomes and fundo < 8 and isinstance(f := amb.nomes[n.nome][1], C._Funcao) and _aninhada(f.expr, f.ambiente, fundo + 1):
                return True
    return False


class _PorPartes:
    """O integrando com ramos, que não vira uma expressão só."""

    def __init__(self, corpo, s):
        self.corpo, self.s = corpo, sp.Symbol(s.name, real=True)

    def em(self, p):
        from . import pedacos
        try:
            v = pedacos.no_ponto(self.corpo, self.s, sp.Rational(sp.N(p, C._dps())) if p.has(sp.Float) else p)
        except (pedacos._Fora, pedacos._Corte):
            v = None
        if v is None:
            raise ValueError
        return v

    def area(self, a, b):
        from . import pedacos
        if a == b:
            return sp.S.Zero
        return C._numerica_sem_relogio(L.Chamada("integral", (self.corpo, L.Nome(self.s.name), pedacos._arvore(a), pedacos._arvore(b))), C.Ambiente(), {}).valor


class _Leitura:
    """A árvore só com números em letras; cada integral vira um símbolo, com a regra de Leibniz guardada ao lado."""

    def __init__(self, x):
        from .simbolico import _Conversor
        self.x, self.converter, self.integrais = x, _Conversor("simbolico"), {}

    def expr(self, n, presa=None):
        nomes = {s.name: s for s in (self.x, presa, *self.integrais) if s is not None}
        e = self.converter.expr(self.sem_integral(n), C.Ambiente(), {**nomes, **{s.name: s for s in self.integrais}})
        if not isinstance(e, sp.Expr) or any(not isinstance(f, _LISAS) for f in e.atoms(sp.Function)):
            raise ValueError
        return e

    def sem_integral(self, n):
        if isinstance(n, L.Chamada) and n.nome == "integral":
            s = sp.Symbol(n.args[1].nome)
            antes = len(self.integrais)
            a, b = self.expr(n.args[2]), self.expr(n.args[3])
            try:
                f = self.expr(n.args[0], s)
            except (ValueError, C.ErroDeCalculo):  # com se, abs, max: a derivada é o próprio integrando no limite, onde ele é contínuo
                if self.x.name != s.name and any(isinstance(k, L.Nome) and k.nome == self.x.name for k in C._nos(n.args[0])):
                    raise
                f = _PorPartes(n.args[0], s)
            if len(self.integrais) != antes or isinstance(f, sp.Expr) and f.free_symbols - {s, self.x}:
                raise ValueError  # integral dupla
            nova = sp.Symbol(f"ι{antes}")
            self.integrais[nova] = f, s, a, b
            return L.Nome(nova.name)
        if isinstance(n, tuple):
            return tuple(map(self.sem_integral, n))
        if isinstance(n, L.Chamada) and n.nome == "derivada" and any(isinstance(k, L.Chamada) and k.nome == "integral" for k in C._nos(n)):
            raise ValueError  # segunda derivada de integral
        if dataclasses.is_dataclass(n) and not isinstance(n, L.Numero):
            return dataclasses.replace(n, **{c.name: self.sem_integral(getattr(n, c.name)) for c in dataclasses.fields(n)})
        return n

    def area(self, f, s, a, b, x0) -> sp.Float:
        """A integral no ponto x0, por quadratura: f é lisa, e duas divisões têm de concordar."""
        if isinstance(f, _PorPartes):
            return f.area(a.subs(self.x, x0), b.subs(self.x, x0))
        with mpmath.workdps(C.dps_numerico() + 10):
            g = sp.lambdify(s, sp.N(f.subs(self.x, x0), C.dps_numerico() + 10), "mpmath")
            p, q = (mpmath.mpf(str(sp.N(v.subs(self.x, x0), C.dps_numerico() + 10))) for v in (a, b))
            uma, outra = mpmath.quad(g, [p, q]), mpmath.quad(g, [p, p + (q - p) * mpmath.mpf("0.38"), q])
            if not isinstance(uma, mpmath.mpf) or not mpmath.isfinite(uma) or abs(uma - outra) > mpmath.mpf("1e-22") * max(abs(uma), abs(q - p) * abs(g((p + q) / 2)), mpmath.mpf("1e-300")):
                raise ValueError
            return sp.Float(uma, C._dps())


@lru_cache(maxsize=256)
def _em_letras(arvore, x) -> tuple:
    """(a leitura, a expressão, a derivada dela). Guardada: numa quadratura, a mesma árvore volta em cada ponto."""
    lida = _Leitura(x)
    e = lida.expr(arvore)
    return lida, e, sp.diff(e, x)


def _num_ponto(no, locais) -> bool:
    return bool(locais) and getattr(C._relogio, "fim", None) is not None and any(isinstance(n, L.Nome) and isinstance(v := locais.get(n.nome), U.Grandeza) and v.valor.is_Float for n in C._nos(no.args[2]))


def _dos_dois_lados(g, s, ponta, x, x0) -> bool:
    """O integrando tem valor real no limite, um pouco antes e um pouco depois de x0? Em sqrt(4 − t²) até x, no 2, a área só existe de um lado. Em sqrt(x² − t²) o domínio anda junto."""
    from .pedacos import PERTO
    p = sp.Rational(sp.N(x0, C._dps()))
    vizinhos = (sp.N(g.subs(s, ponta).subs(x, p + lado * PERTO * (1 + abs(p))), 20) for lado in (-1, 1))
    return all(v.is_real or v.is_infinite for v in vizinhos)


def _finito(v):
    n = sp.N(v, C._dps())
    if not n.is_real or not n.is_finite:
        raise ValueError
    return n


def derivada(no, amb, locais) -> U.Grandeza | None:
    # num ponto de uma quadratura, a derivada numérica também não se confirma: integral(derivada(x^3; x; x); x; 0; 2)
    if not (_num_ponto(no, locais) or _aninhada(no.args[0], amb)):
        return None
    from . import selos
    try:
        q0 = C._limite(no.args[2], amb, locais)
        if q0.absoluta:
            return None
        aproximados = [q0] if q0.valor.has(sp.Float) else []
        op = selos._so_numeros(L.Chamada("derivada", (no.args[0], no.args[1])), SimpleNamespace(unidade=None), {**amb.nomes, **{k: (k, v) for k, v in locais.items()}}, frozenset(), aproximados, True)
        x, x0, areas = sp.Symbol(no.args[1].nome), q0.valor, {}
        lida, e, valor = _em_letras(op.args[0], x)
        if e.free_symbols - {x, *lida.integrais}:
            return None
        for k, (g, s, a, b) in lida.integrais.items():
            peso = sp.diff(e, k)
            if peso == 0:
                continue
            if isinstance(g, _PorPartes):
                for ponta, sinal in ((b, 1), (a, -1)):
                    if (ritmo := sp.diff(ponta, x)) != 0:
                        em = g.em(ponta.subs(x, x0))
                        valor += sinal * peso * em * ritmo
                        aproximados += [em] if em.has(sp.Float) else []
                continue
            if any((sp.diff(ponta, x) != 0 or g.has(x)) and not _dos_dois_lados(g, s, ponta, x, x0) for ponta in (b, a)):
                return None
            passa = sum(sinal * g.subs(s, ponta) * sp.diff(ponta, x) for ponta, sinal in ((b, 1), (a, -1)) if sp.diff(ponta, x) != 0)  # em 1/sqrt(t) desde 0, o limite que não anda não entra
            if (parcial := sp.diff(g, x)) != 0:
                passa += lida.area(parcial, s, a, b, x0)
                aproximados.append(parcial)
            valor += peso * passa
        for k, (g, s, a, b) in lida.integrais.items():
            areas[k] = lida.area(g, s, a, b, x0)
            if valor.has(k):
                aproximados.append(k)
        valor = valor.subs({**areas, x: x0})
        n = _finito(valor)
        if not lida.integrais:
            # a função existe dos dois lados, e a diferença central dela dá o mesmo?
            h = sp.Float(10, 60) ** -12 * max(sp.S.One, abs(sp.N(x0, 60)))
            lados = [sp.N(e.subs(x, sp.N(x0, 60) + k * h), 60) for k in (-1, 1)]
            if not all(v.is_real and v.is_finite for v in lados) or abs((lados[1] - lados[0]) / (2 * h) - n) > sp.Float("1e-9") * max(abs(n), abs(lados[1])) + sp.Float("1e-18"):
                return None
        f = C._FuncaoNumerica(no.args[0], no.args[1].nome, q0.dims, amb, locais, "derivada")
        dentro = f.grandeza(x0)  # a unidade, e a expressão que a pessoa escreveu no próprio ponto
        daqui = _finito(e.subs({**areas, x: x0}))
        if f.avisos or abs(daqui - sp.N(dentro.valor, 25)) > sp.Float("1e-12") * max(abs(sp.N(dentro.valor, 15)), abs(daqui), sp.Float("1e-30")):
            return None
        return U.Grandeza(n if aproximados else valor, tuple(i - j for i, j in zip(f.dims, q0.dims)))
    except (ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError, C.ErroDeCalculo, C.Aviso):
        return None
