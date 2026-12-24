# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Reuso das partes repetidas de uma conta exata.

Numa folha em cadeia (`d_2 := d_1*sin(1)+d_1*sin(2)`), a expressão exata repete a mesma parte muitas vezes, e o SymPy
avalia cada repetição de novo: seis linhas viram 1,6 milhão de avaliações. Aqui a avaliação numérica de uma parte, com
os mesmos algarismos e as mesmas opções, é feita uma vez por folha e reaproveitada. O valor é o que o SymPy daria,
bit a bit: a chave leva tudo de que o resultado depende, e o que tem substituição, quadratura escolhida, corte de resto ou saída de
depuração não passa por aqui. Erro (precisão esgotada, forma que ele não sabe avaliar) não é guardado.
"""
from __future__ import annotations

import sympy.core.evalf as _E

MAXIMO = 60_000  # partes guardadas; passou disso, recomeça vazio
_original = _E.evalf
_guardados: dict | None = None


def _evalf(x, prec, options):
    if _guardados is None or not getattr(x, "args", None) or "subs" in options or "quad" in options or options.get("chop") or options.get("verbose"):
        return _original(x, prec, options)
    chave = (x, prec, options.get("maxprec"), options.get("strict"))
    feito = _guardados.get(chave)
    if feito is None:
        r = _original(x, prec, options)
        if _guardados is not None:
            if len(_guardados) >= MAXIMO:
                _guardados.clear()
            # o SymPy às vezes sai da soma sem devolver o maxprec: o reuso repete também isso
            _guardados[chave] = r, options.get("maxprec")
        return r
    r, maxprec = feito
    if maxprec != options.get("maxprec"):
        options["maxprec"] = maxprec
    return r


_E.evalf = _evalf


def comecar() -> None:
    """No começo de cada folha."""
    global _guardados
    _guardados = {}


def parar() -> None:
    global _guardados
    _guardados = None
