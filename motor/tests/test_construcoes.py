# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Cada construção do editor, seguida de cada coisa que pode vir depois dela, vale o que se lê na tela. O valor certo vem de construcoes.py, sem passar pelo motor.

O defeito que deu origem a isto (rc.20 a rc.22): ½ seguida de [%] dava 50, porque a fração virava `1 / 2 [%]` no texto, que é 1/(2 [%])."""
import mpmath as mp
import pytest
from construcoes import BLOCOS, FOLHA, igual, lido, tabela

from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.escrita import latex, linear
from mc_motor.formato import folha_para_texto
from mc_motor.latex import ler_latex
from mc_motor.linear import ErroDeLeitura, ler_formula

TUDO = tabela()
SIMPLES = tabela(pares=False)
# o que a tela recusa por outro motivo, sempre com mensagem: letras coladas formam um nome (xx), nome colado em parêntese é função, e o fatorial de uma integral, que é
# um número aproximado. Nada além disto pode ser recusado
RECUSAS = ("ainda não foi definid", "não é uma função", "fatorial só de número inteiro", "deixa dúvida")


def calcular(formulas) -> list:
    regioes = [{"id": i, "x": 0, "y": 10 * k, "latex": t} for k, (i, t) in enumerate([*FOLHA, *((f"r{k}", t) for k, t in enumerate(formulas))])]
    return calcular_regioes_latex(regioes, None)["blocos"][len(FOLHA):]


def erros(casos, blocos, recusa_livre: bool = False) -> list:
    ruins = []
    for (nome, tex, valor), b in zip(casos, blocos, strict=True):
        r = lido(b)
        motivo = b["erro"] or b["aviso"] or ""
        if r is None and valor is not None and (recusa_livre or any(m in motivo for m in RECUSAS)):
            continue
        if not igual(r, valor):
            ruins.append((nome, tex, valor and (mp.nstr(valor[0], 10), valor[1]), b["linear"], b["valor"], b["unidade"], motivo))
    return ruins


@pytest.mark.parametrize("bloco", BLOCOS)
def test_pela_tela(bloco):
    casos = [c for c in TUDO if c[0].split(" + ")[0] == bloco]
    assert len(casos) > 60
    blocos = calcular([t + "=" for _n, t, _v in casos])
    assert erros(casos, blocos) == []
    assert sum(b["valor"] is not None for b in blocos) >= 0.5 * sum(v is not None for _n, _t, v in casos)


def ler(casos) -> list:
    saida = []
    for caso in casos:
        try:
            saida.append((caso, ler_latex(caso[1] + "=")))
        except ErroDeLeitura:
            pass  # test_pela_tela já confere o motivo
    assert len(saida) > 0.8 * len(casos)
    return saida


def test_do_texto_para_a_formula_e_de_volta():
    """Gravar, abrir e gravar de novo: a mesma conta, e o texto não muda mais."""
    lidos = ler(TUDO)
    casos, telas = [], []
    for caso, no in lidos:
        texto = linear(no)
        tela = latex(ler_formula(texto))
        assert linear(ler_latex(tela)) == texto, (caso[1], texto, tela)
        casos.append(caso)
        telas.append(tela)
    assert erros(casos, calcular(telas)) == []


def test_no_arquivo_que_o_agente_le_e_grava():
    lidos = [c for c, _no in ler(SIMPLES)]
    regioes = [{"id": f"r{k}", "tipo": "formula", "pagina": 1, "x": 20, "y": 10 * k, "conteudo": t} for k, t in enumerate([t for _i, t in FOLHA] + [t + "=" for _n, t, _v in lidos])]
    blocos = calcular_memorial(ler_texto(folha_para_texto({"regioes": regioes})))["blocos"][len(FOLHA):]
    assert erros(lidos, [{**b, "linear": b["formula"]} for b in blocos]) == []


# a seta trabalha com as formas exatas; onde ela não sabe responder, recusa. Nunca um valor diferente
XX = ("derivada + letra", "derivada + letra ao quadrado")  # letras coladas são o nome xx, que para a seta é outra letra: a derivada dele em x é 0


def test_a_seta_e_o_que_ela_guarda():
    casos = [c for c in SIMPLES if c[2] is not None and c[0] not in XX]
    guardados = calcular([x for k, (_n, t, _v) in enumerate(casos) for x in (f"g_{{{k}a}}:={t}\\to", f"g_{{{k}a}}=")])
    assert erros(casos, guardados[1::2], recusa_livre=True) == []
    assert sum(b["valor"] is not None for b in guardados[1::2]) > 0.8 * len(casos)
    vistos = [(c, b["valor_latex"]) for c, b in zip(casos, calcular([t + "\\to" for _n, t, _v in casos]), strict=True) if b["valor"] is not None]
    de_volta = calcular([t.replace("\\,", "\\cdot ") + "=" for _c, t in vistos])
    ruins = [(c[0], c[1], t, b["valor"], b["unidade"]) for (c, t), b in zip(vistos, de_volta, strict=True) if c[2][1] == 0 and "mathrm{m}" not in t and b["valor"] is not None and not igual(lido(b), c[2])]
    assert ruins == []


def test_a_substituicao_mostrada_e_a_mesma_conta():
    casos = [c for c in SIMPLES if c[2] is not None]
    regioes = [{"id": i, "x": 0, "y": 10 * k, "latex": t, "substituir": True} for k, (i, t) in enumerate([*FOLHA, *((f"r{k}", c[1] + "=") for k, c in enumerate(casos))])]
    blocos = calcular_regioes_latex(regioes, None)["blocos"][len(FOLHA):]
    postas = [(c, b["latex_substituida"]) for c, b in zip(casos, blocos, strict=True) if b.get("latex_substituida")]
    assert len(postas) > 60
    volta = calcular([t + "=" for _c, t in postas])
    assert [(c[0], t, b["valor"], b["erro"]) for (c, t), b in zip(postas, volta, strict=True) if b["valor"] is not None and not igual(lido(b), c[2])] == []


@pytest.mark.parametrize("conta", ["lim(x [m]!; x; 3) =", "lim(x%!; x; 3) =", "lim(x°!; x; 3) =", "(3 [m])! ->", "(1/2)! ->", "(3 [m])° ->"])
def test_o_limite_e_a_seta_recusam_o_que_o_igual_recusa(conta):
    from mc_motor.calculo import calcular_formulas
    r = calcular_formulas([("a", conta)])[0]
    assert r.valor is None and (r.erro or r.aviso)
