# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Orçamento de tempo por derivada ou integral numérica. A serra
x − floor(7·x)/7 em [0; 1] levava cerca de 10 s (a conferência da 5ª auditoria exige a busca de quinas) e
segurava a folha. Cada derivada ou integral numérica tem ORCAMENTO_NUMERICO segundos (uma constante só; 3 s no
598a740, 10 s desde 1fd53e5, e 25 s de processador desde a rc.25, para os casos comuns terem folga em PC mais lento); passou disso,
"inconclusivo (tempo esgotado)", e as outras fórmulas da folha seguem. O prazo por região (prazo.py) fica acima do
orçamento com folga: a resposta é "inconclusivo (tempo esgotado)", nunca "cálculo demorou demais"."""
import time

import pytest

from mc_motor import calculo as C
from mc_motor import prazo as P
from mc_motor.calculo import calcular_formulas

SERRA = "integral(x - floor(7*x)/7; x; 0; 1) ="


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


SERRA_CERTA = "0,07142857143"  # 1/14


def test_orcamento_e_uma_constante_de_25_s():
    assert C.ORCAMENTO_NUMERICO == pytest.approx(25.0)


def test_prazo_da_regiao_e_da_folha_ficam_acima_do_orcamento_com_folga():
    # o prazo da região conta o tempo inteiro dela (a conta numérica e o resto); folga de pelo menos 3 s
    assert P.PRAZO_PADRAO >= C.ORCAMENTO_NUMERICO + 3 and P.PRAZO_PADRAO > C.NA_PAREDE
    assert 2 * P.PRAZO_PADRAO < P.PRAZO_FOLHA < 120  # duas regiões que não terminam não levam a folha junto, e a janela espera 120 s (janela/src/motor.rs)


def test_o_orcamento_e_de_processador_e_nao_de_relogio(monkeypatch):
    # com o computador ocupado, o relógio corre e o processador não: a conta tem de continuar
    monkeypatch.setattr(C, "ORCAMENTO_NUMERICO", 1.5)
    parado, original = [], C._FuncaoNumerica.grandeza

    def devagar(self, valor):
        if not parado:
            parado.append(1)
            time.sleep(2.5)
        return original(self, valor)
    monkeypatch.setattr(C._FuncaoNumerica, "grandeza", devagar)
    r = _uma("integral(x^2; x; 0; 1) =")
    assert parado and r.valor == "0,3333333333", (r.valor, r.erro)


def test_o_relogio_ainda_tem_teto(monkeypatch):
    monkeypatch.setattr(C, "NA_PAREDE", 0.5)
    monkeypatch.setattr(C, "ORCAMENTO_NUMERICO", 0.5)
    original = C._FuncaoNumerica.grandeza
    monkeypatch.setattr(C._FuncaoNumerica, "grandeza", lambda self, v: (time.sleep(0.6), original(self, v))[1])
    r = _uma("integral(x^2; x; 0; 1) =")
    assert r.valor is None and "tempo esgotado" in (r.erro or ""), (r.valor, r.erro)


def _serra_ok(r):
    return (r.valor == SERRA_CERTA and r.erro is None) or (
        r.valor is None and "inconclusivo (tempo esgotado)" in (r.erro or ""))


def test_serra_responde_inconclusivo_por_tempo_ou_o_numero_certo_dentro_do_orcamento():
    inicio = time.monotonic()
    r = _uma(SERRA)
    gasto = time.monotonic() - inicio
    assert _serra_ok(r), (r.valor, r.erro)
    assert gasto < C.ORCAMENTO_NUMERICO + 1.5, gasto


def test_orcamento_se_ajusta_na_constante(monkeypatch):
    monkeypatch.setattr(C, "ORCAMENTO_NUMERICO", 0.5)
    inicio = time.monotonic()
    r = _uma(SERRA)
    assert "inconclusivo (tempo esgotado)" in (r.erro or ""), (r.valor, r.erro)
    assert time.monotonic() - inicio < 1.5


def test_orcamento_vale_para_a_derivada(monkeypatch):
    # derivada de uma integral lenta: o orçamento é da conta de fora, e a de dentro não ganha outro
    monkeypatch.setattr(C, "ORCAMENTO_NUMERICO", 0.5)
    inicio = time.monotonic()
    r = _uma("derivada(integral(t - floor(7*t*x)/7; t; 0; 1); x; 1) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)
    assert time.monotonic() - inicio < 2.0


def test_folha_com_a_serra_calcula_as_outras_e_responde():
    """Pelo cálculo da folha com prazo, num processo trabalhador sem janela (CREATE_NO_WINDOW no prazo.py)."""
    formulas = [("a", "x := 2"), ("b", SERRA), ("c", "x + 1 ="), ("d", "integral(x^2; x; 0; 1) ="),
                ("e", "derivada(x^3; x; 2) =")]
    inicio = time.monotonic()
    rs = P.calcular_com_prazo(formulas)
    gasto = time.monotonic() - inicio
    por_id = {r.id: r for r in rs}
    assert _serra_ok(por_id["b"]) and por_id["b"].erro != P.DEMOROU, por_id["b"]
    assert por_id["c"].valor == "3" and por_id["d"].valor == "0,3333333333" and por_id["e"].valor == "12"
    # abrir o trabalhador (SymPy) mais o orçamento; sem volta do prazo da região (ela refaria as de cima)
    assert gasto < C.ORCAMENTO_NUMERICO + 6, gasto


def test_serra_pelo_prazo_da_regiao_e_inconclusiva_e_nao_demorou_demais():
    """Com o orçamento encostado no prazo da região, a região cairia em "cálculo demorou demais". Com a folga do
    PRAZO_PADRAO, a resposta é a do orçamento. Aqui o orçamento vem do trabalhador (processo à parte), por isso o
    teste usa o prazo de fábrica e confere só o tipo da resposta."""
    rs = P.calcular_com_prazo([("s", SERRA)])
    assert rs[0].erro != P.DEMOROU and _serra_ok(rs[0]), rs[0]


@pytest.mark.parametrize("formula, certo", [
    ("integral(x^2; x; 0; 1) =", "0,3333333333"),
    ("integral(sin(x); x; 0; pi) =", "2"),
    ("integral(abs(x - 1); x; 0; 3) =", "2,5"),
    ("integral(exp(-x); x; 0; ∞) =", "1"),
    ("integral(se(x < 0.8; exp(-((x - 1/3)/0.001)^2); 0); x; 0; 1) =", "0,001772453851"),
    ("integral(floor(x); x; 0; 3) =", "3"),
    ("derivada(x^3; x; 2) =", "12"),
    ("derivada(sin(x); x; 0) =", "1"),
    ("derivada(se(x < 5; x^2; 0); x; 1) =", "2"),
    ("derivada(exp(x) - x; x; 0) =", "0"),
])
def test_casos_comuns_nao_mudam(formula, certo):
    r = _uma(formula)
    assert r.erro is None and r.valor == certo, (formula, r.valor, r.erro)


def test_abs_sozinho_segue_nao_existe():
    r = _uma("derivada(abs(x); x; 0) =")
    assert r.valor is None and "não existe" in (r.erro or ""), r.erro
