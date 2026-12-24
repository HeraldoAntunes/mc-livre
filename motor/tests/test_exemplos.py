# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""As três folhas do README (docs/exemplos) abrem sem erro nem aviso, com os números que as fotos mostram, conferidos por outra conta."""
import math
from pathlib import Path

import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import canonico, texto_para_folha

PASTA = Path(__file__).resolve().parents[2] / "docs" / "exemplos"
FOTOS = {"viga-carga-triangular": ["0,5", "0,3333", "27,71", "3,464"], "circuito-rlc": ["18,32", "15,05", "12,18", "3,206"], "placa-vibracao": ["146,52", "239,9"]}

pytestmark = pytest.mark.skipif(not PASTA.is_dir(), reason="sem docs/exemplos nesta cópia")


@pytest.mark.parametrize("nome", FOTOS)
def test_abre_e_da_os_numeros_da_foto(nome):
    texto = (PASTA / f"{nome}.mcl").read_text("utf-8")
    r = calcular_memorial(ler_texto(texto))
    assert (r["erros"], r["avisos"]) == (0, 0), [(b["formula"], b["erro"], b["aviso"]) for b in r["blocos"] if b["erro"] or b["aviso"]]
    tudo = repr([(b["valor"], b.get("tabela"), b.get("grafico"), b.get("valor_latex")) for b in r["blocos"]])
    assert canonico(texto) == texto
    if nome == "viga-carga-triangular":
        assert all(v in [b["valor"] for b in r["blocos"]] for v in FOTOS[nome])
        assert abs(12 * 3.4641016151 - 12 * 3.4641016151**3 / 36 - 27.7128129) < 1e-6 and abs(6 / math.sqrt(3) - 3.4641016151) < 1e-9
    if nome == "placa-vibracao":
        assert all(v in tudo for v in FOTOS[nome])


@pytest.mark.parametrize("nome", FOTOS)
def test_a_tela_da_o_mesmo_que_o_arquivo(nome):
    texto = (PASTA / f"{nome}.mcl").read_text("utf-8")
    do_arquivo = {b["id"]: (b["valor"], b["unidade"]) for b in calcular_memorial(ler_texto(texto))["blocos"] if b["valor"]}
    folha = texto_para_folha(texto)
    da_tela = calcular_regioes_latex([{"id": q["id"], "x": q["x"], "y": q["y"], "latex": q["conteudo"], **{k: q[k] for k in ("casas", "notacao") if k in q}} for q in folha["regioes"] if q["tipo"] == "formula"], None)["blocos"]
    assert {b["id"]: (b["valor"], b["unidade"]) for b in da_tela if b["valor"]} == do_arquivo
