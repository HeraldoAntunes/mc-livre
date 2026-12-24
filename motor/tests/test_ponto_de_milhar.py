# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""1.000 valia 1, sem aviso, e quem escreve no Brasil quer dizer mil. Agora a linha recusa e mostra as duas leituras, no texto, na tela e na tabela colada."""
import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import folha_para_texto, texto_para_folha


def texto(f):
    return calcular_formulas([("a", f)])[0]


def tela(f):
    return calcular_regioes_latex([{"id": "a", "x": 1, "y": 1, "latex": f}], None)["blocos"][0]


RECUSAS = [("1.000", "Escreva 1000 (mil) ou 1,000 (um)"), ("12.345", "Escreva 12345 (com milhar) ou 12,345 (decimal)"), ("999.999", "ou 999,999 (decimal)"), ("1,234.56", "Escreva 1234,56"), ("1,234,567", "Escreva 1234567"),
           ("1,234,567.8", "Escreva 1234567,8"), ("1.23.45", "não entendi o número"), ("0.123.456", "não entendi o número"), ("1.234,5,6", "não entendi o número")]
ACEITOS = [("1,5", "1,5"), ("1,000", "1"), ("1000", "1000"), ("1.234,56", "1234,56"), ("1.234.567", "1234567"), ("12.345.678,9", "12345678,9"), ("1.234,5", "1234,5"), ("12.5", "12,5"), ("2.5", "2,5"), ("0.125", "0,125"), ("0.001", "0,001"),
           ("1234.567", "1234,567"), ("1.0000", "1"), ("1.000e3", "1000"), ("6.022e23", "6,022e23"), ("1.234,5e3", "1234500"), ("3.1416", "3,1416"), ("1.50", "1,5")]


def latex(n):
    return n.replace(",", "{,}").replace(".", r"\mathord{,}")


@pytest.mark.parametrize("n, msg", RECUSAS)
def test_recusa_e_mostra_como_escrever(n, msg):
    for r in (texto(f"{n} ="), texto(f"2*{n}+1 ="), texto(f"x := {n}"), texto(f"{n} [m] ="), texto(f"max(1; {n}) =")):
        assert r.valor is None and msg in r.erro
    for f in (f"{latex(n)}=", f"x:={latex(n)}", rf"\frac{{{latex(n)}}}{{2}}="):
        r = tela(f)
        assert r["valor"] is None and msg in r["erro"], f


@pytest.mark.parametrize("n, valor", ACEITOS)
def test_aceita_o_que_so_tem_uma_leitura(n, valor):
    assert texto(f"{n} =").valor == valor
    if "e" not in n:
        assert tela(f"{latex(n)}=")["valor"] == valor


def test_os_argumentos_continuam_separados_por_ponto_e_virgula():
    assert "max(1; 2)" in texto("max(1,2,3) =").erro and texto("max(1,5; 2.5; 1.234,5) =").valor == "1234,5"


def test_o_grafico_e_a_faixa():
    g = calcular_formulas([("g", "variavel: x\nde: 0\nate: 1.000\npontos: 10\ncurva: x", "grafico")])[0]
    assert "Escreva 1000 (mil) ou 1,000 (um)" in (g.erro or g.aviso or "")
    g = calcular_formulas([("g", "variavel: x\nde: 0\nate: 2\npontos: 10\ncurva: x\nx_max: 1.000", "grafico")])[0]
    assert "Escreva 1000 (mil) ou 1,000 (um)" in (g.erro or g.aviso or "")
    assert texto("0..3 =").tabela and texto("0;0.5..2 =").tabela


FOLHA = """mc-livre 1

::: formula {id=a x=20 y=10 w=40 h=10}
x := 29028 [ft] / 3.281 [ft/m]
:::

::: formula {id=b x=20 y=30 w=40 h=10}
x = [km]
:::

::: formula {id=c x=20 y=50 w=40 h=10}
t := "versão 1.000"
:::

::: grafico {id=g x=20 y=70 w=80 h=60}
variavel: x
de: 0
ate: 1.500
pontos: 11
curva: 2.250*x
nome: lote 1.234
x_max: 1.000
:::
"""


def test_a_folha_gravada_nao_muda_de_resultado():
    """Até a rc.24, 3.281 num arquivo valia 3,281. Continua valendo, e aparece com vírgula."""
    m = ler_texto(FOLHA)
    r = {b["id"]: b for b in calcular_memorial(m)["blocos"]}
    assert r["b"]["valor"] == "8,847302652" and "3,281" in m.blocos[0].conteudo and "versão 1.000" in m.blocos[2].conteudo
    g = r["g"]["grafico"]
    assert not r["g"]["erro"] and g["series"][0]["x"][-1] == 1.5 and "lote 1.234" in repr(g) and m.blocos[3].conteudo.count("1,500") == 1
    folha = texto_para_folha(FOLHA)
    assert "3{,}281" in folha["regioes"][0]["conteudo"] and "3,281" in folha_para_texto(folha)


def test_o_agente_segue_a_regra_nova():
    from mc_motor.mcp.memoriais import validar_bloco
    assert "Escreva 1000 (mil) ou 1,000 (um)" in validar_bloco(0, {"tipo": "formula", "conteudo": "x := 1.000"})[0]
    assert validar_bloco(0, {"tipo": "formula", "conteudo": "x := 1.234,56"}) == []
    r = calcular_memorial(ler_texto(FOLHA, gravado=False))["blocos"]
    assert "Escreva 3281 (com milhar) ou 3,281 (decimal)" in r[0]["erro"]


@pytest.mark.parametrize("n, valor", [("12 500", "12500"), ("1 500", "1500"), ("12 345,67", "12345,67"), ("1 234 567,89", "1234567,89"), ("1 000 000", "1000000")])
def test_o_milhar_com_espaco(n, valor):
    """12 500 é a escrita do Inmetro. No editor, o espaço sumia, e a conta era 12·500, sem aviso."""
    tex = latex(n).replace(" ", r"\:")
    assert texto(f"{n} =").valor == tela(f"{tex}=")["valor"] == valor
    assert texto(f"2*{n} =").numero == tela(rf"2\cdot {tex}=")["numero"] == 2 * float(valor.replace(",", "."))
    r = tela(rf"{tex}\:\left\lbrack N\right\rbrack=")
    assert (r["valor"], r["unidade"]) == (valor, "N")


@pytest.mark.parametrize("n, ensina", [("2 3", "Escreva 23 ou 2*3"), ("12 50", "Escreva 1250 ou 12*50"), ("2,5 300", "Escreva 2,5*300"), ("1 0000", "Escreva 10000 ou 1*0000"), ("0 500", "0*500")])
def test_outro_numero_espaco_numero_recusa(n, ensina):
    assert ensina in texto(f"{n} =").erro and ensina in tela(latex(n).replace(" ", r"\:") + "=")["erro"]


@pytest.mark.parametrize("tex, valor", [(r"2^3\:500=", "4000"), (r"2^{3}\:500=", "4000"), (r"\frac12=", "0,5"), (r"\frac{1}{2}\:3=", "1,5"), (r"\sqrt4\:500=", "1000"), (r"3\:\left(2\right)=", "6")])
def test_o_espaco_que_nao_esta_entre_dois_numeros(tex, valor):
    assert tela(tex)["valor"] == valor


def test_o_nome_dentro_do_numero():
    """E1 := 10; 2E1 valia 20, a notação científica, sem aviso."""
    r = calcular_formulas([(str(i), f) for i, f in enumerate(["2E1 =", "E1 := 10", "E2 := 20", "2E1+3E2 =", "2*E1+3*E2 =", "2E3 =", "2E1*x →", "f(e2) := 3e2", "f(1) ="])])
    assert r[0].valor == "20" and r[3].valor is None and "2*E1 ou 2*10^1" in r[3].erro and r[4].valor == "80" and r[5].valor == "2000" and "2*E1" in r[6].erro and "3*e2" in r[8].erro
