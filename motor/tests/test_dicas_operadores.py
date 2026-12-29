# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""B7: a comparação e a junção de condições escritas como na planilha ou em outra linguagem. A recusa continua, e a mensagem mostra a conta da pessoa já certa, que o motor lê."""
import pytest

from mc_motor.cli import calcular_regioes_latex
from mc_motor.linear import ErroDeLeitura, ler_formula

SE = r"\operatorname{se}\left(%s;1;0\right)="


CERTAS = [
    (SE % "x=5", "para_comparar", "se(x==5;1;0)", "1"),
    (SE % r"x=2{,}5", "para_comparar", "se(x==2,5;1;0)", "0"),
    (SE % r"x=\frac{1}{2}", "para_comparar", "se(x==1/2;1;0)", "0"),
    (SE % r"x=5\:\operatorname{e}\:a=3", "para_comparar", "se(x==5 e a==3;1;0)", "1"),
    (SE % "x=<5", "menor_ou_igual", "se(x<=5;1;0)", "1"),
    (SE % "x=>9", "menor_ou_igual", "se(x>=9;1;0)", "0"),
    (SE % r"x>2\&\&x<9", "junte_condicoes", "se(x>2 e x<9;1;0)", "1"),
    (SE % r"x>2\&x<9", "junte_condicoes", "se(x>2 e x<9;1;0)", "1"),
    (SE % "x<2||x>9", "junte_condicoes", "se(x<2 ou x>9;1;0)", "0"),
    (SE % r"x<2\vert\vert x>9", "junte_condicoes", "se(x<2 ou x>9;1;0)", "0"),
    (SE % "x>2,x<9", "junte_condicoes", "se(x>2 e x<9;1;0)", "1"),
    ("1<x<9=", "comparacao_partida", "1 < x e x < 9", "1"),
    (r"1<x\le 4=", "comparacao_partida", "1 < x e x <= 4", "0"),
    (SE % r"\left(x+1\right)<a<9", "comparacao_partida", "se((x+1) < a e a < 9;1;0)", "0"),
    (r"2\cdot\operatorname{se}\left(0\le x<10;x^{2};0\right)=", "comparacao_partida", "2*se(0 <= x e x < 10;x^2;0)", "50"),
    (r"\texttt{x > 2 \&\& x < 9 =}", "junte_condicoes", "x > 2 e x < 9", "1"),
]
OUTRAS = [("5!=", None), ("x=5=", "use :="), (SE % "x!=5", "<>"), (r"\operatorname{se}\left(x==5;1;0=", "parêntese"), (r"\operatorname{resolver}\left(x^{2}=4;x\right)=", "resolver pede")]
VAZIO = "2^{^{a}b}="


def escrita(certo):
    return r"\texttt{%s =}" % certo


@pytest.fixture(scope="module")
def blocos():
    """Todas numa folha só: cada chamada abre os processos do motor outra vez."""
    todas = list(dict.fromkeys([*(c[0] for c in CERTAS), *(escrita(c[2]) for c in CERTAS), *(c[0] for c in OUTRAS), VAZIO]))
    folha = [{"id": "x", "x": 20, "y": 10, "latex": "x:=5"}, {"id": "a", "x": 20, "y": 20, "latex": "a:=3"}, *({"id": f"c{k}", "x": 20, "y": 40 + 10 * k, "latex": t} for k, t in enumerate(todas))]
    return dict(zip(todas, calcular_regioes_latex(folha, 60)["blocos"][2:]))


@pytest.mark.parametrize("latex, codigo, certo, valor", CERTAS)
def test_a_mensagem_traz_a_conta_certa(blocos, latex, codigo, certo, valor):
    b = blocos[latex]
    assert b.get("valor") is None  # continua recusada
    parte = next(p for p in b["erro_partes"] if isinstance(p, dict))
    assert parte["codigo"] == f"dicas.{codigo}" and parte["campos"]["certo"] == certo
    assert "parêntese" not in b["erro"]
    ler_formula(certo + " =")
    assert blocos[escrita(certo)].get("valor") == valor  # o exemplo, digitado, funciona


@pytest.mark.parametrize("latex, trecho", OUTRAS)
def test_as_outras_mensagens_ficam(blocos, latex, trecho):
    b = blocos[latex]
    assert (b.get("erro") is None) if trecho is None else trecho in b["erro"]


def test_sem_conta_certa_nao_ha_conselho():
    # há outro erro na conta: aconselhar uma escrita que também seria recusada só confunde
    with pytest.raises(ErroDeLeitura) as e:
        ler_formula("se(x = 5; 1; 0")
    assert "==" not in str(e.value)


def test_expoente_dentro_de_um_vazio_diz_o_que_apagar(blocos):
    assert "Apague esse ^" in blocos[VAZIO]["erro"]
