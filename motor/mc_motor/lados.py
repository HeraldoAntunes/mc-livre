# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""De que lado do zero está uma constante exata, por intervalos.

O valor verdadeiro nunca sai de dentro do intervalo: todo arredondamento abre para fora. Se o zero ficou de fora, o sinal está provado. Se o zero fica
dentro com 520 algarismos, não há resposta: `sinal` devolve None, e quem chamou avisa. Que a constante *é* zero, só `identidade` prova."""
from __future__ import annotations

import mpmath
import sympy as sp
from mpmath.ctx_iv import MPIntervalContext

CASAS = (60, 150, 300, 520)
MAX_NOS = 400
_MONOTONAS = {sp.atan: ("atan", None), sp.asin: ("asin", 1), sp.acos: ("acos", 1), sp.asinh: ("asinh", None), sp.atanh: ("atanh", 1)}


class Fora(Exception):
    """A constante tem uma parte que os intervalos não sabem avaliar."""


class _Largo(Exception):
    """Com estes algarismos o intervalo ainda não decide uma parte de dentro (o sinal de um divisor, de um logaritmo): tentar com mais."""


def sinal(v, longos: int = 0) -> int | None:
    """1 ou −1 com prova; None sem ela. `longos`: algarismos a mais, quando a constante é a diferença de dois números desse tamanho."""
    if not isinstance(v, sp.Expr) or v.free_symbols or v.has(sp.Float) or sp.count_ops(v) > MAX_NOS:
        return None
    if v.is_Rational:
        return int(sp.sign(v)) or None
    for casas in CASAS:
        iv = MPIntervalContext()
        iv.dps = casas + longos
        try:
            t = _ver(v, iv, {})
        except _Largo:
            continue
        except (Fora, ArithmeticError, ValueError, TypeError, NotImplementedError, RecursionError):
            return None
        if t.a > 0:
            return 1
        if t.b < 0:
            return -1
    return None


def sem_zeros_na_faixa(expressoes, t, a, b) -> bool:
    """Excluir zero de cada restrição na faixa fechada inteira, sem amostragem."""
    if not expressoes or len(expressoes) > 16:
        return False
    partes = [a, b, *expressoes]
    if any(not isinstance(v, sp.Expr) or v.has(sp.Float) for v in partes):
        return False
    if a.free_symbols or b.free_symbols or sum(sp.count_ops(v) for v in partes) > MAX_NOS:
        return False
    iv = MPIntervalContext()
    iv.dps = CASAS[0]
    try:
        feitos = {}
        lo, hi = _ver(a, iv, feitos).a, _ver(b, iv, feitos).b
        if not -iv.inf < lo < hi < iv.inf:
            return False
        feitos[t] = iv.mpf([lo, hi])
        for expr in expressoes:
            faixa = _ver(expr, iv, feitos)
            if not (-iv.inf < faixa.a and faixa.b < iv.inf and (faixa.a > 0 or faixa.b < 0)):
                return False
        return True
    except (Fora, _Largo, ArithmeticError, ValueError, TypeError, NotImplementedError, RecursionError):
        return False


def _aberto(t, iv):
    """As funções da biblioteca contam com casas de guarda. Este alargamento, bem maior que o último algarismo delas, tira essa confiança da prova."""
    f = iv.mpf(10) ** (5 - iv.dps)
    return t * iv.mpf([(1 - f).a, (1 + f).b])


def _ver(v, iv, feitos):
    if v not in feitos:
        feitos[v] = _parte(v, iv, feitos)
    return feitos[v]


def _parte(v, iv, feitos):
    if v.is_Rational:
        return iv.mpf(int(v.p)) / int(v.q)
    if v is sp.pi:
        return _aberto(+iv.pi, iv)
    if v is sp.E:
        return _aberto(iv.exp(iv.mpf(1)), iv)
    xs = [_ver(a, iv, feitos) for a in v.args]
    if isinstance(v, sp.Add):
        r = iv.mpf(0)
        for x in xs:
            r += x
        return r
    if isinstance(v, sp.Mul):
        r = iv.mpf(1)
        for x in xs:
            r *= x
        return r
    if isinstance(v, sp.exp):
        return _aberto(iv.exp(xs[0]), iv)
    if isinstance(v, sp.Pow):
        return _potencia(v, xs, iv)
    if isinstance(v, sp.log):
        return _ln(xs[0], iv) if len(xs) == 1 else _ln(xs[0], iv) / _nao_zero(_ln(xs[1], iv))
    if isinstance(v, (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc)):
        # o alargamento do seno é sobre 1, e não sobre ele: perto de π ele é pequeno
        f = iv.mpf(10) ** (5 - iv.dps)
        folga = iv.mpf([(-f).a, f.b])
        s, c = iv.sin(xs[0]) + folga, iv.cos(xs[0]) + folga
        return {sp.sin: lambda: s, sp.cos: lambda: c, sp.tan: lambda: s / _nao_zero(c), sp.cot: lambda: c / _nao_zero(s), sp.sec: lambda: 1 / _nao_zero(c),
                sp.csc: lambda: 1 / _nao_zero(s)}[v.func]()
    if isinstance(v, (sp.sinh, sp.cosh, sp.tanh)):
        p = _aberto(iv.exp(xs[0]), iv)
        s, c = p - 1 / p, p + 1 / p
        return s / c if isinstance(v, sp.tanh) else (s if isinstance(v, sp.sinh) else c) / 2
    if isinstance(v, sp.Abs):
        return abs(xs[0])
    if v.func in _MONOTONAS:
        return _monotona(*_MONOTONAS[v.func], xs[0], iv)
    raise Fora


def _nao_zero(t):
    if t.a <= 0 <= t.b:
        raise _Largo
    return t


def _ln(x, iv):
    if x.b <= 0:
        raise Fora  # complexo
    if x.a <= 0:
        raise _Largo
    f = iv.mpf(10) ** (5 - iv.dps)
    return _aberto(iv.log(x), iv) + iv.mpf([(-f).a, f.b])


def _potencia(v, xs, iv):
    base, e = xs
    if v.exp.is_Integer:
        n = int(v.exp)
        if abs(n) > 10_000:
            raise Fora
        return base ** n if n >= 0 else 1 / _nao_zero(base) ** -n
    if base.b < 0:
        raise Fora  # complexo
    if base.a <= 0:
        raise _Largo
    if v.exp == sp.S.Half:
        return _aberto(iv.sqrt(base), iv)
    return _aberto(iv.exp(e * _ln(base, iv)), iv)


def _monotona(nome, limite, x, iv):
    if limite is not None and (x.a < -limite or x.b > limite):
        raise _Largo
    with mpmath.workdps(iv.dps + 15):
        p, q = sorted(getattr(mpmath, nome)(mpmath.mpf(t)) for t in (x.a, x.b))
        f = mpmath.mpf(10) ** (5 - iv.dps)
        return iv.mpf([p - abs(p) * f - f * f, q + abs(q) * f + f * f])
