# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""texto(2,5; 2) sai "2.50" na tela em inglês e em chinês. Só a vírgula decimal que texto() escreveu muda; a da pessoa fica, e o valor que se compara é sempre o mesmo."""
import pytest

from mc_motor.calculo import calcular_formulas


def _um(folha):
    linhas = folha.split(" // ")
    d = calcular_formulas([(str(k), l) for k, l in enumerate(linhas[:-1] + [linhas[-1] + " ="])])[-1].como_dict()
    return d["valor"], (d.get("texto_com_ponto") or [None])[0]


@pytest.mark.parametrize("folha, valor, com_ponto", [
    ("texto(2,5 [m]; 2)", "2,50 m", "2.50 m"), ("t := texto(-2,5; 1) // t", "-2,5", "-2.5"), ("texto(3+4,5i; 1)", "3 + 4,5i", "3 + 4.5i"), ("texto(12; 0)", "12", None),
    ('juntar("L = "; texto(2,5 [m]; 2); ", ok")', "L = 2,50 m, ok", "L = 2.50 m, ok"), ('trocar(juntar("a, b "; texto(1,5; 1)); "b"; texto(3,25; 2))', "a, 3,25 1,5", "a, 3.25 1.5"),
    ('maiusculas(juntar("ß, "; texto(1,5; 1); " m"))', "SS, 1,5 M", "SS, 1.5 M"), ('minusculas(juntar("A, "; texto(1,5; 1)))', "a, 1,5", "a, 1.5"),
    ('trocar(texto(2,5; 1); ","; ".")', "2.5", None), ('"2,5"', "2,5", None), ("se(1 > 0; texto(2,5; 1); \"\")", "2,5", "2.5"),
    ('texto(2,5; 1) == texto(5/2; 1)', "1", None), ('texto(2,5; 1) == "2,5"', "1", None), ('texto(2,5; 1) == "2.5"', "0", None), ("numero(texto(2,5; 1))", "2,5", None), ("comprimento(texto(2,5; 2))", "4", None),
])
def test_so_a_virgula_que_o_texto_escreveu(folha, valor, com_ponto):
    assert _um(folha) == (valor, com_ponto)
