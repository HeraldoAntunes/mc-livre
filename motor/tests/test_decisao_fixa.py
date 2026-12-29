# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A conversão para letras não pode arredondar os dois lados de um salto para o mesmo inteiro."""
import pytest

from mc_motor import calculo as C, confirmar, linear as L, simbolico as S


@pytest.mark.parametrize("conta,esperado", [
    ("floor(ln(8)/ln(2)-10^(-35))", "2"),
    ("floor(ln(8)/ln(2)+10^(-35))", "3"),
    ("ceil(ln(8)/ln(2)+10^(-35))", "4"),
    ("trunc(ln(8)/ln(2)-10^(-35))", "2"),
    ("round(ln(8)/ln(2)-1/2-10^(-35))", "2"),
    ("mod(ln(8)/ln(2);3)", "0"),
])
def test_conversao_antes_da_trava(conta, esperado):
    # A trava é independente do conversor: confira a forma entregue a ela.
    forma = S.calcular_simbolico_completo(L.ler_expressao(conta), C.Ambiente())[0]
    assert forma == esperado


def test_conta_fixa_nao_altera_a_folha_que_a_chamou():
    confirmar.abrir()
    anterior = confirmar.folha()
    anterior.sondando = 1
    try:
        for conta in ("floor(ln(8)/ln(2)-10^(-35))", "1/0"):
            if conta == "1/0":
                with pytest.raises(C.ErroDeCalculo):
                    confirmar.fixa(L.ler_expressao(conta), C.Ambiente())
            else:
                assert confirmar.fixa(L.ler_expressao(conta), C.Ambiente()).valor == 2
            assert confirmar.folha() is anterior and anterior.sondando == 1 and not anterior.saltos
    finally:
        anterior.sondando = 0
