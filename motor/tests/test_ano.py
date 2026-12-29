# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""MC Livre 1.1. Convenção aprovada de 365 dias, com 24 h/d e 3600 s/h (SI, tabela 8)."""
import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.catalogo import catalogo
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import folha_para_texto, texto_para_folha
from mc_motor.mcp.servidor import dados_unidades
from mc_motor.unidades import resolver


def ultima(*linhas):
    return calcular_formulas([(str(i), x) for i, x in enumerate(linhas)])[-1]


@pytest.mark.parametrize("entrada, destino, esperado", [
    ("1 [ano]", "d", "365"), ("1 [ano]", "h", "8760"), ("1 [ano]", "min", "525600"),
    ("1 [ano]", "s", "31536000"), ("31536000 [s]", "ano", "1"),
    ("1600 [mm/ano]", "mm/d", "4,383561644"), ("1 [m^3/s]", "m^3/ano", "31536000"),
    ("250 [t/ano]", "kg/d", "684,9315068"), ("8760 [kWh/ano]", "kW", "1"),
    ("1 [kW]", "kWh/ano", "8760"), ("365 [1/ano]", "1/d", "1"), ("1 [1/d]", "1/ano", "365"),
    ("1 [mm/d]", "mm/ano", "365"), ("1000 [kg/d]", "t/ano", "365"),
])
def test_conversao(entrada, destino, esperado):
    r = ultima(f"{entrada} = [{destino}]")
    assert (r.valor, r.unidade, r.aviso, r.erro) == (esperado, destino, None, None)


def test_fator_exato_e_sem_prefixo():
    fator, dimensao = resolver("ano")
    assert fator.is_Integer and fator == 31536000 and dimensao == resolver("s")[1]
    for f in ("1 [kano] =", "1 [ano] = [m]", "1 [ano] + 1 [m] ="):
        r = ultima(f)
        assert r.valor is None and r.aviso


def test_preserva_variavel_ampere_e_ano_luz():
    r = ultima("ano := 7", "2*ano =")
    assert (r.valor, r.unidade, r.aviso) == ("14", None, None)
    assert ultima("ano =").valor is None
    assert ultima("1 [a] =").aviso == "unidade desconhecida: a. Use [A], se é ampère"
    assert ultima("1 [A] = [mA]").valor == "1000"
    assert ultima("d_al = [m]").numero == 9460730472580800  # IAU, ano juliano


def test_catalogo_ajuda_e_leitura_do_editor():
    assert dados_unidades("ano")["unidades"] == [{"nome": "ano", "dimensao": "s", "aceita_prefixo": False}]
    item = next(i for i in catalogo() if i["tipo"] == "unidade" and i["nome"] == "ano")
    assert "365" in item["titulo"] and item["descricao"] == "tempo"
    assert item["definicao"] == r"1\,\mathrm{ano}=31536000\,\mathrm{s}"
    regiao = {"id": "u", "x": 0, "y": 0, "latex": "1" + item["inserir"] + "="}
    r = calcular_regioes_latex([regiao], None)["blocos"][0]
    assert (r["valor"], r["unidade"]) == ("31536000", "s")
    assert "[ano]" in r["linear"]


def test_arquivo_preserva_a_variavel_e_a_unidade():
    linhas = ["ano := 7", "2*ano =", "1600 [mm/ano] = [mm/d]", "365 [d] = [ano]"]
    texto = "mc-livre 1\n" + "".join(f"::: formula {{id=r{i} x=20 y={20*i}}}\n{f}\n:::\n" for i, f in enumerate(linhas, 1))
    salvo = folha_para_texto(texto_para_folha(texto))
    assert "ano := 7" in salvo and "[mm/ano]" in salvo and "[ano]" in salvo
    for leitura in (texto, salvo):
        r = calcular_memorial(ler_texto(leitura))
        assert (r["erros"], r["avisos"]) == (0, 0)
        assert [(b["valor"], b["unidade"]) for b in r["blocos"]] == [
            ("7", None), ("14", None), ("4,383561644", "mm/d"), ("1", "ano")]
