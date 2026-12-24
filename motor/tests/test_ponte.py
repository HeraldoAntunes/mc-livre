# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O que se digita na tela chega ao motor como a mesma conta. O LaTeX de web/testes/apoio/digitado.json saiu do programa montado, tecla por tecla (tests/ponte.py)."""
import importlib.util
import json

import pytest
from ponte import APOIO, RAIZ, le_igual, pedidos

DIGITADO = json.loads(APOIO.joinpath("digitado.json").read_text(encoding="utf-8"))


SEM_TECLA = {t for t, latex in DIGITADO.items() if latex == "SEM TECLA"}  # ħ, ∠ e Γ entram pela paleta


@pytest.mark.parametrize("texto", [t for t in DIGITADO if t not in SEM_TECLA])
def test_a_conta_digitada_e_a_conta_escrita(texto):
    assert DIGITADO[texto] is not None
    assert le_igual(texto, DIGITADO[texto]) is None, DIGITADO[texto]


def test_quase_tudo_tem_tecla():
    assert len(SEM_TECLA) <= 5 and len(DIGITADO) > 550


def test_a_lista_do_que_digitar_esta_em_dia():
    """Função, unidade ou exemplo novo do guia: `python tests/ponte.py pedir` e `node web/testes/apoio/ponte.mjs`."""
    assert {t for _f, t, _k in pedidos()} <= set(DIGITADO)


def test_os_nomes_da_digitacao_sao_os_do_motor():
    spec = importlib.util.spec_from_file_location("gerar_nomes", RAIZ / "web" / "gerar-nomes.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    assert json.loads((RAIZ / "web" / "src" / "nomes.json").read_text(encoding="utf-8")) == modulo.nomes()
