# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""K01. Definição da mudança de base do guia e parecer 13, seção 2."""

import pytest

from mc_motor.calculo import calcular_formulas


def conta(*linhas):
    return calcular_formulas([(str(i), f) for i,f in enumerate(linhas)])


@pytest.mark.parametrize("base", ["0", "1", "3-3", "4/4", "sin(0)", "1-1/2-1/2"])
def test_base_invalida_nao_entra_na_soma_nem_na_regiao_seguinte(base):
    r, s, u, v = conta(f"log(2;{base})+7 =", f"a := log(1;{base})", "a + 3 =", "2+2 =")
    for b in (r, s):
        assert b.valor is b.numero is b.preciso is b.valor_latex is None
        assert "base" in b.erro and "0" in b.erro and "1" in b.erro
    assert u.valor is None and (u.erro or u.aviso)
    assert v.valor == "4"


def test_base_em_funcao_e_vetores():
    linhas = conta("b := 0", "f(t) := log(8;t)", "f(b) =", "log(2;[2;0;4]) =", "log([2;8];b) =")
    for r in linhas[2:]:
        assert r.erro and "base" in r.erro and r.valor is None


def test_controles_validos_sem_tolerancia_na_base():
    for linha, valor in [("log(8;2) =",3), ("log(2;1/2) =",-1), ("log(100) =",2),
                         ("log(1;1+10^(-60)) =",0), ("log(1;10^(-60)) =",0)]:
        b, = conta(linha)
        assert not b.erro and not b.aviso and b.numero == valor
    for linha in ["log(2;-1) =", "log(2;i) =", "log(2;x) ->"]:
        b, = conta(linha)
        assert not b.erro and b.valor_latex, (linha,b)


def test_base_zero_no_simbolico_nao_simplifica_para_numero():
    b, = conta("log(2;0) ->")
    assert b.erro and b.valor is None
