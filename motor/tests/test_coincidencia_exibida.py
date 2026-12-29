# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A coincidência de aproximações não estabelece um zero algébrico."""
from mc_motor.calculo import calcular_formulas

D = "resolver(x^3=2;x;1)-root(2;3)"


def folha(*seq):
    return calcular_formulas([(str(i), q) for i,q in enumerate(seq)])


def test_apenas_na_pergunta():
    r, a, b, d, f, h = folha(D+" =", "a := "+D, "a =", "1/a =", "se(a==0;1;2) =", "7+1 =")
    assert r.valor == "0" and r.preciso is None and r.numero is None
    assert r.aviso and "algarismos" in r.aviso and "não foi demonstrada" in r.aviso
    assert all(x.valor is None for x in [a,b,d,f])
    assert h.valor == "8"


def test_diferenca_que_para_de_encolher_e_erro_de_dominio():
    a, b, c = folha(D+" =", "resolver(x^3=2;x;1)-(root(2;3)+10^(-75)) =", "1/0 =")
    assert a.valor == "0"
    assert b.valor != "0" and c.valor is None
