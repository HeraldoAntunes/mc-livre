# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""A trava compara com a resposta pública do =, inclusive se a primeira avaliação estiver errada."""
import pytest

from mc_motor import calculo as C, condicoes, linear as L


@pytest.mark.parametrize("conta,certa,errada", [
    ("floor(ln(8)/ln(2)-10^(-35))", "2", "3"),
    ("ceil(ln(8)/ln(2)+10^(-35))", "4", "3"),
    ("round(ln(8)/ln(2)-1/2-10^(-35))", "2", "3"),
])
def test_rejeita_forma_que_bate_so_com_a_primeira_leitura(conta, certa, errada):
    # Testa a trava isoladamente, mesmo depois de corrigido o gerador de formas.
    r, = C.calcular_formulas([("r", conta+" =")])
    assert r.valor == certa
    with pytest.raises(C.ErroDeCalculo):
        condicoes.travar(L.ler_expressao(conta), L.ler_expressao(errada), C.Ambiente())
    assert condicoes.travar(L.ler_expressao(conta), L.ler_expressao(certa), C.Ambiente()) is None


def test_limite_tem_de_coincidir_ou_a_seta_recusar():
    conta = "lim(t^2;t;floor(ln(8)/ln(2)))"
    igual, seta = C.calcular_formulas([("a", conta+" ="), ("b", conta+" ->")])
    assert igual.valor is not None
    assert seta.valor == igual.valor or (seta.valor is None and seta.erro)


@pytest.mark.parametrize("conta, certo", [
    ("integral(1/x^2; x; (8*10^(-35)); 1)", 1.25e34), ("integral(t; t; 0; 1) - integral(t^2; t; 0; 1) - 1/6 + 10^(-20)", 1e-20), ("Im(ln(-1 + 10^(-31)*i))", 3.141592653589793),
])
def test_a_conferencia_que_completa_algarismos_continua_valendo(conta, certo):
    """Sem um salto na conta, o motor que difere da conferência é o que perdeu algarismos, e a resposta dela sai."""
    r, = C.calcular_formulas([("r", conta + " =")])
    assert r.valor is not None and abs(float(r.preciso) - certo) <= 1e-9 * certo
