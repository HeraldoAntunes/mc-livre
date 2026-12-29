# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O número que sai em JSON. O float vai de 5e-324 a 1,8e308; fora disso ele vira infinito, que não existe em JSON (o leitor da janela recusa a resposta
inteira), ou zero, que é outro número. O valor certo continua no texto (`valor` e `preciso`), e o campo do float fica vazio."""
from __future__ import annotations

import json
import math

from .mensagens import diz

NAO_COUBE = diz("em_json.resultado_nao_coube", "o resultado desta linha tem um número que não cabe na resposta do motor")


def cabe(v: float) -> bool:
    return math.isfinite(v)


def em_float(v) -> float | None:
    """O float mais próximo de `v`, ou None se ele não cabe num float: nem infinito, nem um zero no lugar de um número pequeno."""
    try:
        f = float(v)
    except OverflowError:
        return None
    return f if cabe(f) and (f != 0 or v == 0) else None


def em_json(dados, **opcoes) -> str:
    """json.dumps sem Infinity nem NaN. Se algum passou, só a linha dele perde o resultado, com o motivo; as outras saem como estão."""
    try:
        return json.dumps(dados, ensure_ascii=False, allow_nan=False, **opcoes)
    except ValueError:
        return json.dumps(_sem_infinito(dados), ensure_ascii=False, allow_nan=False, **opcoes)


def _tem_infinito(d) -> bool:
    if isinstance(d, float):
        return not cabe(d)
    if isinstance(d, dict):
        return any(map(_tem_infinito, d.values()))
    return isinstance(d, (list, tuple)) and any(map(_tem_infinito, d))


def _sem_infinito(d):
    if isinstance(d, dict):
        if {"id", "valor", "erro"} <= d.keys() and _tem_infinito(d):  # o resultado de uma região (calculo.Resultado)
            from .calculo import Resultado
            fica = {k: d[k] for k in ("id", "formula", "tipo", "nome") if k in d}
            return {**Resultado(**{"formula": None, **fica}, erro=NAO_COUBE).como_dict(), "linear": d.get("linear")}
        return {k: _sem_infinito(v) for k, v in d.items()}
    if isinstance(d, (list, tuple)):
        return [_sem_infinito(v) for v in d]
    return None if isinstance(d, float) and not cabe(d) else d


__all__ = ["cabe", "em_float", "em_json", "NAO_COUBE"]
