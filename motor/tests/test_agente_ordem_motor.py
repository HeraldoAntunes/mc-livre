# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A ordem das contas é a do motor, inclusive na folha reaberta."""
import pytest

from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial
from mc_motor.formato import memorial_para_texto
from mc_motor.mcp import memoriais as M
from mc_motor.mcp import servidor as S
from mc_motor.mcp.guardas import Config, Recusa


def bloco(i, x, y, conteudo, tipo="formula", mais=""):
    return f"::: {tipo} {{id={i} x={x} y={y} w=35 h=9{mais}}}\n{conteudo}\n:::\n\n"


def folha(*partes):
    return ler_texto("mc-livre 1\npapel: A4 retrato\n\n" + "".join(partes))


def reabrir(m):
    return ler_texto(memorial_para_texto(m))


def valores(m):
    return {b["id"]: b["valor"] for b in calcular_memorial(m)["blocos"]}


def vazao(tipo="texto", conteudo="Vazão"):
    return folha(bloco("a", 20, 20, "q := 12"), bloco("b", 20, 35, "r := 3"),
                 bloco("d", 80, 264, "q * r ="), bloco("c", 135, 263, conteudo, tipo),
                 bloco("e", 20, 266, "q := 7"))


@pytest.mark.parametrize("acao", ["retirar", "restaurar", "depois_de", "mover"])
def test_legenda_nao_separa_a_redefinicao_da_pergunta(acao):
    m = vazao()
    assert valores(m)["d"] == "21"
    if acao == "depois_de":
        M.inserir(m, [dict(tipo="texto", conteudo="Nota", depois_de="c")])
    elif acao == "mover":
        ordem = M.ordem_dos_blocos(m)
        c = next(b for b in m.blocos if b.id == "c")
        c.atributos["y"] = "100"
        M.assentar(m, [c], ordem_antes=ordem)
    else:
        M.para_lixeira(m, ["c"])
        if acao == "restaurar":
            M.restaurar_blocos(m, ["c"])
    for atual in (m, reabrir(m)):
        assert valores(atual)["d"] == "21"
        assert [b.atributos["y"] for b in atual.blocos if b.id == "e"] == ["266"]


@pytest.mark.parametrize("tipo", ["imagem", "quebra"])
def test_imagem_e_quebra_nao_abrem_linha_no_calculo(tipo):
    m = vazao(tipo, "")
    M.inserir(m, [dict(tipo="texto", conteudo="Nota", depois_de="d")])
    assert valores(reabrir(m))["d"] == "21"


def test_editar_o_texto_nao_pode_inserir_uma_ancora_que_troque_duas_contas():
    m = vazao()
    ordem = M.ordem_dos_blocos(m)
    next(b for b in m.blocos if b.id == "c").conteudo = "[1=]{formula}"
    with pytest.raises(Recusa, match="ordem das contas"):
        M.assentar(m, [], ordem_antes=ordem)


def test_texto_com_duas_contas_e_grafico_na_secao_fechada():
    m = folha(bloco("s", 15, 20, "Título", "secao", " fechada=sim"),
              bloco("t", 80, 264, "[q=]{formula} [q+1=]{formula}", "texto", " secao=s"),
              bloco("c", 135, 263, "Vazão", "texto", " secao=s"),
              bloco("e", 20, 266, "q := 7", mais=" secao=s"),
              bloco("g", 20, 30, "variavel: x\nde: 0\nate: 1\ncurva: x", "grafico"))
    M.para_lixeira(m, ["c"])
    v = valores(reabrir(m))
    assert list(v) == ["e", "t~f1", "t~f2", "g"]
    assert (v["t~f1"], v["t~f2"]) == ("7", "8")


def test_o_deslocamento_pedido_explicitamente_pode_mudar_a_conta():
    m = vazao()
    ordem = M.ordem_dos_blocos(m)
    e = next(b for b in m.blocos if b.id == "e")
    e.atributos["pagina"], e.atributos["y"] = "2", "30"
    M.assentar(m, [e], ordem_antes=ordem)
    assert valores(reabrir(m))["d"] == "36"


def test_recusa_se_o_arredondamento_para_gravar_inverter_as_contas():
    m = folha(bloco("e", 80, 20, "q := 7"), bloco("d", 20, "22,49", "q ="))
    with pytest.raises(Recusa, match="ordem das contas"):
        M.inserir(m, [dict(tipo="texto", conteudo="Nota")])


@pytest.mark.parametrize("ferramenta, pedido", [
    (S.definir_variavel, {"nome": "z", "valor": "4"}),
    (S.mudar_unidade_resultado, {"id": "u", "unidade": "cm"}),
    (S.editar_blocos, {"mudancas": [{"id": "d", "legenda": "Nota", "x": 20}]}),
    (S.editar_blocos, {"mudancas": [{"id": "d", "y": 22.49}]}),
])
@pytest.mark.parametrize("y", ["22,49", "22,4"])
def test_servidor_so_confirma_o_que_reabre_na_mesma_ordem(arquivo_do_agente, ferramenta, pedido, y):
    arquivo = arquivo_do_agente
    texto = ("mc-livre 1\n\n" + bloco("a", 20, 15, "q := 12") + bloco("e", 80, 20, "q := 7")
             + bloco("d", 20, y, "q =") + bloco("z", 20, 60, "z := 3") + bloco("u", 20, 80, "1 [m] ="))
    arquivo.write_bytes(texto.encode())
    assert valores(M.carregar(arquivo))["d"] == "12"
    args = {"caminho": arquivo.name, **pedido}
    if y == "22,49":
        with pytest.raises(Recusa, match="ordem das contas"):
            ferramenta(args)
        assert arquivo.read_bytes() == texto.encode()
    else:
        resposta = ferramenta(args)
        assert resposta["resultados"] == S._resultados(M.carregar(arquivo))
        assert arquivo.read_bytes() != texto.encode()
        if ferramenta is S.editar_blocos and "y" in pedido["mudancas"][0]:
            # Agora a posição indicada difere da inicial. A pessoa pediu esse deslocamento.
            assert valores(M.carregar(arquivo))["d"] == "7"
            return
    assert valores(M.carregar(arquivo))["d"] == "12"


@pytest.fixture
def arquivo_do_agente(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "ler_config", lambda: Config(True, 3, tmp_path))
    monkeypatch.setattr(S.J, "janela_do", lambda caminho: None)
    monkeypatch.setattr(S, "PRAZO_PADRAO", None)
    return tmp_path / "ordem.mcl"


@pytest.mark.parametrize("posicoes", [
    [{"id": "d", "x": 80}],
    [{"id": "d", "x": 80.01}],
    [{"id": "e", "y": 266.00000000001}],
    [{"id": "e", "y": 266}],
    [{"id": "d", "x": 30}, {"id": "d", "x": 80}],
])
def test_lote_que_termina_no_mesmo_lugar_preserva_a_ordem(arquivo_do_agente, posicoes):
    arquivo = arquivo_do_agente
    texto = memorial_para_texto(vazao())
    arquivo.write_bytes(texto.encode())
    mudancas = [{"id": "c", "conteudo": "[1=]{formula}"}, *posicoes]
    with pytest.raises(Recusa, match="ordem das contas"):
        S.editar_blocos({"caminho": arquivo.name, "mudancas": mudancas})
    assert arquivo.read_bytes() == texto.encode()
    assert valores(M.carregar(arquivo))["d"] == "21"
