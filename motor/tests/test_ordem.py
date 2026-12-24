# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" de cima para baixo, com redefinição; aviso só na região do problema."""
from mc_motor.calculo import calcular_formulas, ordem_de_calculo


def _calc(*linhas):
    return calcular_formulas([(f"b{i}", t) for i, t in enumerate(linhas, 1)])


def test_a02_redefinicao():
    r = _calc("x := 2", "y := x*3", "x := 5", "z := x*3", "y =", "z =")
    assert [b.valor for b in r] == ["2", "6", "5", "15", "6", "15"]
    assert [b.nome_interno for b in r[:4]] == ["x", "y", "x__2", "z"]
    assert all(b.erro is None and b.aviso is None for b in r)


def test_a02_uso_antes_da_definicao_avisa_so_naquela_regiao():
    r = _calc("a := 1", "b := q + 1", "c := a + 1", "q := 3", "d := q + a", "c =")
    assert r[1].aviso == "q ainda não foi definido acima"
    assert r[1].valor is None
    assert [b.aviso for b in (r[0], r[2], r[3], r[4], r[5])] == [None] * 5
    assert r[4].valor == "4"
    assert r[5].valor == "2"


def test_definicao_que_falhou_avisa_quem_usa():
    r = _calc("b := q + 1", "c := b * 2")
    assert r[1].aviso == "b não pôde ser calculado (região b1)"


def test_o_que_vem_depois_nao_muda_o_de_cima():
    r = _calc("k := 2", "m := k^2", "m =", "k := 10", "m =")
    assert r[2].valor == "4" and r[4].valor == "4"


def test_funcao_do_usuario_e_redefinicao():
    r = _calc("a := 2", "f(x) := a*x + 1", "f(3) =", "a := 100", "f(3) =",
              "g(x; y) := x^2 + y", "g(3; 1) =", "f(x) := x - 1", "f(3) =")
    assert r[2].valor == "7"
    assert r[4].valor == "7", "a função guarda os nomes de onde foi definida"
    assert r[6].valor == "10"
    assert r[8].valor == "2"
    assert r[7].nome_interno == "f__2"


def test_divisor_de_tensao_do_roteiro_do_spec():
    # passos 2 a 5 (sem unidades até a): ~3,84 e, com R_2 = 5,6 k, ~4,31
    r = _calc("V_e := 12", "R_1 := 10000", "R_2 := 4700", "V_s := V_e*R_2/(R_1 + R_2)", "V_s =",
              "R_2 := 5600", "V_s := V_e*R_2/(R_1 + R_2)", "V_s =")
    assert r[4].valor == "3,836734694"
    assert r[7].valor == "4,307692308"


def test_erros_ficam_na_regiao():
    r = _calc("a := 1/0", "b := 2", "c := 2.5", "d := (1 + 2", "e :=", "b =")
    assert r[0].erro == "divisão por zero"
    assert r[2].valor == "2,5", "o ponto decimal também é aceito na leitura"
    assert r[3].erro and r[4].erro
    assert r[5].valor == "2" and r[5].erro is None


def test_ordem_por_posicao():
    regioes = [
        {"id": "baixo", "x": 10, "y": 50},
        {"id": "dir", "x": 80, "y": 20.0},
        {"id": "esq", "x": 10, "y": 21.5},   # mesma altura que "dir" (meia linha de tolerância)
        {"id": "topo", "x": 50, "y": 5},
        {"id": "pag2", "x": 0, "y": 1, "pagina": 2},
    ]
    assert [r["id"] for r in ordem_de_calculo(regioes)] == ["topo", "esq", "dir", "baixo", "pag2"]


def test_mesma_altura_e_menos_de_2_5_mm():
    junto = [{"id": "b", "x": 50, "y": 10}, {"id": "a", "x": 10, "y": 12.4}]
    separado = [{"id": "b", "x": 50, "y": 10}, {"id": "a", "x": 10, "y": 12.5}]
    assert [r["id"] for r in ordem_de_calculo(junto)] == ["a", "b"]
    assert [r["id"] for r in ordem_de_calculo(separado)] == ["b", "a"]
