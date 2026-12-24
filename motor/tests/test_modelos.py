# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Os modelos prontos (web/modelos) calculam sem erro nem aviso, e os números batem com contas feitas aqui, sem o motor."""
import math
import statistics
from pathlib import Path

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial
from mc_motor.formato import canonico

PASTA = Path(__file__).resolve().parents[2] / "web" / "modelos"
q, L, E, b, h = 10e3, 5, 25e9, .15, .40
INERCIA, MOMENTO = b * h ** 3 / 12, q * L ** 2 / 8
m, x, F = [12.1, 11.9, 12.3, 12, 12.2, 11.8, 12.1, 12], [0, 1, 2, 3, 4, 5], [.1, 2.1, 3.9, 6.2, 7.9, 10.1]
RETA = statistics.linear_regression(x, F)
ESPERADO = {
    "circuito-rc": {"τ :=": 1, "V_f / R =": 1.2, "v(2 [s]) =": round(12 * (1 - math.exp(-2)), 2), "-τ * ln": round(math.log(10), 2)},
    "viga-biapoiada": {"(q * L) / 2 =": q * L / 2 / 1e3, "M(L / 2) =": MOMENTO / 1e3, "I =": INERCIA * 1e8, "σ =": round(MOMENTO * h / 2 / INERCIA / 1e6, 2),
                       "f =": round(5 * q * L ** 4 / (384 * E * INERCIA) * 1e3, 2), "se(f": "passa"},
    "medidas-e-reta": {"media(m) =": round(statistics.mean(m), 2), "desvio(m) =": round(statistics.stdev(m), 2), "desvio(m) / ": round(statistics.stdev(m) / math.sqrt(len(m)), 2),
                       "a_[1] =": round(RETA.slope, 2), "a_[3] =": round(statistics.correlation(x, F) ** 2, 4)},
}


def test_a_lista_e_a_pasta_sao_a_mesma():
    assert {p.stem for p in PASTA.glob("*.mcl")} == set(ESPERADO)


@pytest.mark.parametrize("nome", ESPERADO)
def test_modelo(nome):
    texto = (PASTA / f"{nome}.mcl").read_text(encoding="utf-8")
    assert canonico(texto) == texto and "criado_por: professor" in texto and "\nautor:" not in texto
    memorial = ler_texto(texto)
    formulas = {bl.id: bl.conteudo for bl in memorial.blocos}
    blocos = calcular_memorial(memorial)["blocos"]
    assert not [(bl["id"], bl["erro"] or bl["aviso"]) for bl in blocos if bl["erro"] or bl["aviso"]]
    for comeco, valor in ESPERADO[nome].items():
        achados = [bl["valor"] for bl in blocos if formulas[bl["id"]].startswith(comeco)]
        assert len(achados) == 1, (comeco, achados)
        assert achados[0] == valor if isinstance(valor, str) else float(achados[0].replace(",", ".")) == pytest.approx(valor, abs=1e-9), comeco
    for bl in blocos:
        for s in (bl.get("grafico") or {}).get("series", []):
            assert None not in s["y"] and not (s.get("tracado") or {}).get("incerto")
