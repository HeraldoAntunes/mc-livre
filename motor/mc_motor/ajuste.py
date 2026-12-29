# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Ajuste de curva aos dados de uma tabela, pelos mínimos quadrados. A reta é a `regressao` (estatistica.py); aqui ficam:

- `ajusteparabola(x; y)`: y = a·x² + b·x + c, no vetor [a | b | c | R²];
- `ajusteexp(x; y)`: y = A·e^(k·x), no vetor [A | k | R²]. A reta que se ajusta é a de ln(y) contra x, como fazem as planilhas:
  por isso o R² é o dessa reta, e todo y tem de ser maior que zero. Não é o mesmo que minimizar o erro em y.

R² = 1 − (soma dos quadrados dos resíduos)/(soma dos quadrados dos desvios de y). Com y constante é 0/0: sai 1, com aviso, como na `regressao`.

Precisão. Dados racionais dão a parábola exata, com frações. No resto, a conta é feita com vinte algarismos além dos pedidos (calculo.precisao) e com x
contado a partir da média, e quem confirma o valor é a conferência da região (confirmar.py), que refaz tudo com mais algarismos. O ajuste não decide por
"quase igual": pontos insuficientes e y sem sinal provado são recusados com o motivo."""
from __future__ import annotations

from fractions import Fraction

import mpmath
import sympy as sp

from .mensagens import diz
from . import calculo as C
from . import matrizes as M
from . import unidades as U

GUARDA = 20  # algarismos a mais na conta


def _dps(c) -> int:
    return max(C.precisao(), 60 if c.exata else 0) + GUARDA


def _numeros(v: list, dps: int) -> list:
    """Os dados em mpmath. O contexto é próprio: a precisão global do motor não muda."""
    ctx = mpmath.mp.clone()
    ctx.dps = dps
    return [ctx.mpf(int(q.p)) / int(q.q) if q.is_Rational else ctx.mpf(sp.N(q, dps)._mpf_) for q in v]


def _todos_racionais(*listas) -> bool:
    return all(q.is_Rational for v in listas for q in v)


def _diferentes(v: list, dps: int) -> int:
    """Quantos valores diferentes há em x. Os que coincidem em metade dos algarismos contam como um só: nenhum ajuste se apoia numa diferença assim."""
    if _todos_racionais(v):
        return len(set(v))
    n = sorted(_numeros(v, dps))
    folga = max(map(abs, n)) * mpmath.mpf(10) ** (-(dps - GUARDA) // 2)
    return 1 + sum(1 for a, b in zip(n, n[1:]) if b - a > folga)


def _constante(nome: str, y: list, dps: int) -> bool:
    """Todos os y são o mesmo número? Quase iguais, sem ser iguais, não se ajusta: o R² seria só ruído."""
    if _todos_racionais(y):
        return len(set(y)) == 1
    if len(set(_numeros(y, dps))) == 1:
        return True
    if _diferentes(y, dps) == 1:
        raise C.DominioIncerto(diz("ajuste.valores_quase_iguais_ajuste_confirma", f"{nome}: os valores de y são quase iguais, e o ajuste não se confirma. Simplifique os dados.", nome=nome))
    return False


def sem_r2(nome: str) -> frozenset:
    """Com todos os y iguais, o R² é 0/0. O vetor não tem lugar para um elemento sem valor: o 1 fica, com um aviso que é só dele; a inclinação 0 está certa."""
    return frozenset((diz("ajuste.r2_sem_valor", f"{nome}: todos os valores de y são iguais, e o R² não tem valor (0/0). O 1 no lugar dele não quer dizer ajuste perfeito", nome=nome),))


def _exigir_pontos(nome: str, x: list, minimo: int, dps: int) -> None:
    k = _diferentes(x, dps)
    if k < minimo:
        raise C.ErroDeCalculo(diz("ajuste.pede_menos_valores_diferentes_aqui", f"{nome} pede ao menos {minimo} valores diferentes de x; aqui há {k}", nome=nome, minimo=minimo, k=k))


def _parabola(x: list, y: list) -> tuple:
    """(a, b, c, R²) com números que somam, multiplicam e dividem (Fraction ou mpf). Com t = x − média e os polinômios ortogonais 1, t e t² − p·t − q,
    cada coeficiente sai de uma divisão só, sem resolver sistema."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    t, z = [v - mx for v in x], [v - my for v in y]
    s2 = sum(v * v for v in t)
    p, q = sum(v ** 3 for v in t) / s2, s2 / n
    w = [v * v - p * v - q for v in t]
    a = sum(u * v for u, v in zip(w, z)) / sum(u * u for u in w)
    d = sum(u * v for u, v in zip(t, z)) / s2  # a inclinação em t
    b1, c1 = d - a * p, my - a * q  # y = a·t² + b1·t + c1
    residuo = sum((v - a * u - d * r) ** 2 for u, r, v in zip(w, t, z))
    total = sum(v * v for v in z)
    return a, b1 - 2 * a * mx, a * mx * mx - b1 * mx + c1, 1 - residuo / total


def _reta(x: list, y: list) -> tuple:
    """(inclinação, intercepto, R²)."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    t, z = [v - mx for v in x], [v - my for v in y]
    k = sum(u * v for u, v in zip(t, z)) / sum(u * u for u in t)
    residuo, total = sum((v - k * u) ** 2 for u, v in zip(t, z)), sum(v * v for v in z)
    return k, my - k * mx, 1 - residuo / total


def _simpy(v, dps: int):
    if isinstance(v, (int, Fraction)):
        f = Fraction(v)
        return sp.Rational(f.numerator, f.denominator)
    return sp.Float(v._mpf_ if hasattr(v, "_mpf_") else v, dps - GUARDA)


def _vetor(valores: list, dims: list, avisos, dps: int):
    return _com_dims([_simpy(v, dps) for v in valores], dims, avisos)


def _com_dims(valores: list, dims: list, avisos, do_r2: frozenset = frozenset()):
    from .estatistica import _g
    fim = len(valores) - 1
    return M.criar([[_g(sp.sympify(v), d, frozenset(avisos) | do_r2 if i == fim else avisos)] for i, (v, d) in enumerate(zip(valores, dims))])


def _menos(a, b, vezes=1) -> tuple:
    return tuple(p - vezes * q for p, q in zip(a, b))


def ajusteparabola(args, c):
    from .estatistica import _pares
    x, y, (dx, dy), avisos = _pares(args, "ajusteparabola", c)
    dps = _dps(c)
    _exigir_pontos("ajusteparabola", x, 3, dps)
    dims = [_menos(dy, dx, 2), _menos(dy, dx), dy, U.SEM]
    if _constante("ajusteparabola", y, dps):
        return _com_dims([0, 0, y[0], 1], dims, avisos, sem_r2("ajusteparabola"))
    if _todos_racionais(x, y):
        ex, ey = ([Fraction(int(q.p), int(q.q)) for q in v] for v in (x, y))
    else:
        ex, ey = _numeros(x, dps), _numeros(y, dps)
    return _vetor(list(_parabola(ex, ey)), dims, avisos, dps)


def ajusteexp(args, c):
    from .estatistica import _pares
    x, y, (dx, dy), avisos = _pares(args, "ajusteexp", c)
    dps = _dps(c)
    _exigir_pontos("ajusteexp", x, 2, dps)
    sinais = [_sinal(v, y) for v in y]
    if any(s <= 0 for s in sinais):
        if all(s < 0 for s in sinais):
            raise C.ErroDeCalculo(diz("ajuste.ajusteexp_todos_valores_negativos_exponencial", "ajusteexp: todos os valores de y são negativos, e a exponencial A·e^(k·x) pede y maior que zero. Ajuste com −y e troque o sinal de A"))
        k = next(i for i, s in enumerate(sinais) if s <= 0)
        raise C.ErroDeCalculo(diz("ajuste.exp_y_zero" if sinais[k] == 0 else "ajuste.exp_y_negativo",
                                  f"ajusteexp: a exponencial A·e^(k·x) pede y maior que zero, e o {k + 1}º valor de y é {'zero' if sinais[k] == 0 else 'negativo'}", k=k + 1))
    dims = [dy, _menos(U.SEM, dx), U.SEM]
    if _constante("ajusteexp", y, dps):
        return _com_dims([y[0], 0, 1], dims, avisos, sem_r2("ajusteexp"))
    ex, ey = _numeros(x, dps), _numeros(y, dps)
    ctx = ex[0].context
    k, ln_a, r2 = _reta(ex, [ctx.ln(ctx.mpf(v)) for v in ey])
    return _vetor([ctx.exp(ln_a), k, r2], dims, avisos, dps)


def _sinal(v, todos: list) -> int:
    """O sinal de um dado. Perto demais do zero, só com prova."""
    if v.is_Rational:
        return int(sp.sign(v))
    n = sp.N(v, C.precisao())
    if abs(n) > sp.Float("1e-15") * max(abs(sp.N(q, 15)) for q in todos):
        return 1 if n > 0 else -1
    return C._decidir_sinal(v)
