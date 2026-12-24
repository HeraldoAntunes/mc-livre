# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""s passa de 1 por 1,4e-77 e entra na folha como 1, "coincide sem prova". Toda função que compara, ordena, subtrai ou conta com ele diz isso; sem empate, nada muda."""
import pytest

from mc_motor import confirmar as K
from mc_motor import estatistica as E
from mc_motor import matrizes as M
from mc_motor.calculo import calcular_formulas

S = "s := sum(k; -∞; ∞; exp(-k^2/18)/(3*sqrt(2*π)))"
COM_EMPATE = {
    "desvio": "desvio([s | 1])", "desviop": "desviop([s | 1])", "variancia": "variancia([s | 1 | 1])", "variancap": "variancap([s | 1])", "moda": "moda([s | 1 | 3])", "mediana": "mediana([s | 1 | 3])",
    "quartil": "quartil([s | 1 | 3]; 1)", "percentil": "percentil([s | 1 | 3]; 0,5)", "correlacao": "correlacao([s | 1 | 2]; [1 | 1 | 2])", "regressao": "regressao([s | 1 | 2]; [1 | 1 | 2])",
    "ajusteparabola": "ajusteparabola([s | 1 | 2 | 3]; [1 | 1 | 2 | 5])", "ajusteexp": "ajusteexp([s | 1 | 2]; [1 | 1 | 2])", "media": "media([s | 1])", "soma": "soma([s | -1])",
    "det": "det([s; 1 | 1; 1])", "posto": "posto([s; 2 | 2; 4])", "autovalores": "autovalores([s; 1 | 1; 1])", "traço": "traço([s; 1 | 1; -1])", "norma": "norma([s - 1 | 0])"}


def ultima(*linhas):
    return calcular_formulas([("s", S), *((str(i), x) for i, x in enumerate(linhas))])[-1]


@pytest.mark.parametrize("conta", [*COM_EMPATE.values(), "max([s | 1])", "min([s | 1])", "desvio([s | 1])*10^80", "[s | 2] - [1 | 2]", "[s; -1]*[1 | 1]", "raizes(s*x^2 - 2*x + 1; x)", "se(desvio([s | 1]) == 0; 1; 2)"])
def test_quem_usa_a_coincidencia_avisa(conta):
    r = ultima(f"{conta} =")
    assert r.valor is not None and K.COINCIDEM in (r.aviso or ""), (r.valor, r.aviso, r.erro)


def test_toda_funcao_de_estatistica_esta_na_lista():
    assert set(E.FUNCOES) <= set(COM_EMPATE), set(E.FUNCOES) - set(COM_EMPATE)
    faltam = set(M.FUNCOES) - set(COM_EMPATE) - {"inversa", "resolverlin"}  # estas recusam, no teste de baixo
    assert faltam <= {"linhas", "colunas", "identidade", "transposta", "aumentar", "empilhar", "submatriz"}, faltam  # só arrumam os elementos


@pytest.mark.parametrize("conta", ["inversa([s; 1 | 1; 1])", "resolverlin([s; 1 | 1; 1]; [1 | 2])", "[s; 1 | 1; 1]^(-1)"])
def test_a_recusa_por_det_zero_diz_que_e_coincidencia(conta):
    assert K.COINCIDEM in ultima(f"{conta} =").erro


def test_o_nome_leva_o_aviso_adiante():
    assert ultima("v := [s | 1 | 1]", "d := desvio(v)", "d*10^80 =").aviso == K.VEM_DE_COINCIDEM
    assert K.COINCIDEM in ultima("f(x) := desvio([x | 1])", "f(s) =").aviso


@pytest.mark.parametrize("conta", ["desvio([s | 3 | 5])", "media([s | 3])", "moda([s | 5 | 5])", "mediana([s | 3 | 5])", "det([s; 2 | 3; 4])", "max([s | 3])", "regressao([s | 2 | 4]; [3 | 5 | 8])", "norma([s | 3])", "soma([s | 3])",
                                   "autovalores([s; 2 | 2; 5])", "inversa([s; 2 | 3; 4])", "posto([s; 2 | 3; 4])", "percentil([s | 3 | 5]; 0,5)"])
def test_sem_empate_nao_avisa(conta):
    r = ultima(f"{conta} =")
    assert r.valor is not None and r.aviso is None


@pytest.mark.parametrize("conta", ["desvio([2 | 2 | 2])", "moda([1,5 | 1,5 | 2])", "mediana([1 | 1 | 3] [m])", "correlacao([1 | 2 | 3]; [2 | 4 | 6])", "variancia([0,1 | 0,1 | 0,1])", "det([1; 2 | 2; 4])", "posto([1; 2 | 2; 4])",
                                   "regressao([1 | 2 | 3] [s]; [2 | 4 | 6] [m])", "max([3 | 3 | 1])", "raizes(x^2 - 2*x + 1; x)", "3 [s] - 3 [s]", "max(2 [s]; 2 [s])", "[1 | 2] - [1 | 2]", "soma([ln(2) | ln(3) | -ln(6)])"])
def test_dado_de_aula_nao_ganha_aviso(conta):
    r = ultima(f"{conta} =")
    assert r.valor is not None and r.aviso is None
