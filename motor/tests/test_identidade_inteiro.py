# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Uma chave por identidade não pode sobreviver ao objeto que identifica."""
import weakref

import pytest
import sympy as sp

from mc_motor import calculo as C, confirmar as K, dominio as D, linear as L, unidades as U


@pytest.mark.parametrize("locais", [{}, {"a": U.pura(sp.Integer(9))}])
def test_inteiro_provado_conserva_o_no_mesmo_sem_locais(monkeypatch, locais):
    f = K._Folha()
    monkeypatch.setattr(K, "folha", lambda: f)
    amb = C.Ambiente()
    no = L.ler_expressao("sin(1)^2+cos(1)^2")
    ref = weakref.ref(no)
    valor = sp.sin(1)**2 + sp.cos(1)**2
    assert K.inteiro(no, U.pura(valor), amb, locais).valor == 1
    assert f.inteiros
    del no
    # Não depende da ordem em que o Python reaproveita endereços.
    assert ref() is not None
    outro = L.ler_expressao("1+10^(-16)")
    vizinho = sp.Float("1.0000000000000001", 60)
    with D.durante(D.nivel, 60):
        assert K.inteiro(outro, U.pura(vizinho), amb, locais).valor == vizinho
        assert K.inteiro(ref(), U.pura(sp.Float(1, 60)), amb, locais).valor.is_Integer
