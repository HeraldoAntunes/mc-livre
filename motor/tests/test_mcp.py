# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""servidor MCP do MC Livre.
Uma guarda por teste e um teste de ponta a ponta com o processo `mc-motor mcp` de verdade, por JSON-RPC."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from mc_motor.mcp.guardas import Config, Recusa, caminho_seguro

MOTOR = Path(__file__).resolve().parents[1]


# ---------- guardas (15.7) ----------

@pytest.fixture
def cfg(tmp_path):
    pasta = tmp_path / "memoriais"
    (pasta / "sub").mkdir(parents=True)
    (pasta / "sub" / "a.mcl").write_text("mc-livre 1\n", encoding="utf-8")
    return Config(True, 3, pasta)


@pytest.mark.parametrize("ruim", [
    "../fora.mcl", "sub/../../fora.mcl", "C:/Windows/x.mcl", "C:x.mcl", "/etc/x.mcl", "\\\\servidor\\x.mcl",
    "//servidor/x.mcl", "CON.mcl", "sub/nul.mcl", "LPT1.mcl", "a.mcl:fluxo", "a.exe", "a.mcl.", "a .mcl ",
    "a?.mcl", "", "x" * 300 + ".mcl", "a\x00.mcl",
])
def test_caminho_recusado(cfg, ruim):
    with pytest.raises(Recusa):
        caminho_seguro(cfg, ruim)


def test_caminho_bom_fica_dentro(cfg):
    assert caminho_seguro(cfg, "sub/a.mcl", deve_existir=True) == (cfg.pasta / "sub" / "a.mcl").resolve()
    assert caminho_seguro(cfg, "novo.mcl").parent == cfg.pasta.resolve()


def _juncao(ponte, alvo) -> bool:
    """Junção do Windows pela API, sem abrir cmd (nenhum teste abre processo de console no PC)."""
    try:
        import _winapi
        _winapi.CreateJunction(str(alvo), str(ponte))
        return True
    except (ImportError, OSError):
        return False


def test_juncao_do_windows_recusada(cfg, tmp_path):
    fora = tmp_path / "fora"
    fora.mkdir()
    (fora / "segredo.mcl").write_text("mc-livre 1\n", encoding="utf-8")
    if not _juncao(cfg.pasta / "ponte", fora):
        pytest.skip("não deu para criar a junção aqui")
    with pytest.raises(Recusa, match="junção"):
        caminho_seguro(cfg, "ponte/segredo.mcl")


def test_link_simbolico_recusado(cfg, tmp_path):
    fora = tmp_path / "fora.mcl"
    fora.write_text("mc-livre 1\n", encoding="utf-8")
    try:
        os.symlink(fora, cfg.pasta / "link.mcl")
    except OSError:
        pytest.skip("o Windows não deixou criar link simbólico sem privilégio")
    with pytest.raises(Recusa):
        caminho_seguro(cfg, "link.mcl")


# ---------- ponta a ponta (A13 sem janela) ----------

class Agente:
    """Um agente de verdade, do ponto de vista do protocolo: abre `mc-motor mcp` e conversa por JSON-RPC."""

    def __init__(self, dados: Path):
        env = {**os.environ, "MCLIVRE_DADOS": str(dados)}
        self.p = subprocess.Popen([sys.executable, "-m", "mc_motor", "mcp"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, cwd=MOTOR, env=env)
        self.n = 0

    def pedir(self, metodo, params=None):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": metodo, "params": params or {}}).encode() + b"\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def chamar(self, ferramenta, **args):
        r = self.pedir("tools/call", {"name": ferramenta, "arguments": args})["result"]
        return json.loads(r["content"][0]["text"]), r["isError"]

    def fechar(self):
        self.p.stdin.close()
        assert self.p.wait(30) == 0


def _configurar(dados: Path, pasta: Path, nivel: int, permitido=True):
    dados.mkdir(parents=True, exist_ok=True)
    (dados / "config.json").write_text(json.dumps({"agentes": {"permitido": permitido, "nivel": nivel, "pasta": str(pasta)}}),
                                       encoding="utf-8")


def test_a13_ponta_a_ponta(tmp_path):
    dados, pasta = tmp_path / "dados", tmp_path / "memoriais"
    pasta.mkdir()
    ag = Agente(dados)
    try:
        assert ag.pedir("initialize", {"protocolVersion": "2025-06-18"})["result"]["serverInfo"]["name"] == "mc-livre"
        nomes = {t["name"] for t in ag.pedir("tools/list")["result"]["tools"]}
        assert {"ler_memorial", "criar_memorial", "inserir_blocos", "mover_para_lixeira", "restaurar"} <= nomes

        # desligado de fábrica
        r, erro = ag.chamar("listar_memoriais")
        assert erro and "desligados" in r["recusado"]

        # nível 1: só ler
        _configurar(dados, pasta, 1)
        r, erro = ag.chamar("criar_memorial", caminho="divisor.mcl", blocos=[{"tipo": "formula", "conteudo": "x := 1"}])
        assert erro and "pede o nível 2 (Criar novos)" in r["recusado"] and "nível liberado é 1" in r["recusado"]

        # nível 2: cria o seu
        _configurar(dados, pasta, 2)
        blocos = [{"tipo": "texto", "conteudo": "Divisor de tensão"},
                  {"tipo": "formula", "conteudo": "V_e := 12 [V]"}, {"tipo": "formula", "conteudo": "R_1 := 10 [kΩ]"},
                  {"tipo": "formula", "conteudo": "R_2 := 4,7 [kΩ]"},
                  {"tipo": "formula", "conteudo": "V_s := V_e * R_2 / (R_1 + R_2)", "legenda": "tensão de saída"},
                  {"tipo": "formula", "conteudo": "V_s = [V]"}]
        r, erro = ag.chamar("criar_memorial", caminho="divisor.mcl", titulo="Divisor (sintético)", blocos=blocos)
        assert not erro and r["ids"] == ["b1", "b2", "b3", "b4", "b5", "b6"]
        assert {b["id"]: b.get("valor") for b in r["resultados"]["blocos"]}["b6"] == "3,836734694"
        texto = (pasta / "divisor.mcl").read_text(encoding="utf-8")
        assert "criado_por: agente" in texto and 'legenda="tensão de saída"' in texto

        # lote com um bloco errado não grava nada
        r, erro = ag.chamar("inserir_blocos", caminho="divisor.mcl",
                            blocos=[{"tipo": "formula", "conteudo": "a := 1"}, {"tipo": "formula", "conteudo": "b := (1 + "}])
        assert erro and "nada foi gravado" in r["recusado"] and "bloco 2" in r["recusado"]
        assert (pasta / "divisor.mcl").read_text(encoding="utf-8") == texto

        # inserir depois de um bloco: os de baixo descem
        r, erro = ag.chamar("inserir_blocos", caminho="divisor.mcl",
                            blocos=[{"tipo": "texto", "conteudo": "Saída para o conversor A/D", "depois_de": "b4"}])
        assert not erro and r["ids"] == ["b7"]
        lido, _ = ag.chamar("ler_memorial", caminho="divisor.mcl", resultados=True, latex=True)
        pos = {b["id"]: float(b["y"].replace(",", ".")) for b in lido["blocos"] if "y" in b}
        assert pos["b4"] < pos["b7"] < pos["b5"] < pos["b6"]
        assert next(b for b in lido["blocos"] if b["id"] == "b5")["latex"] == r"V_s:=V_e\cdot\frac{R_2}{R_1+R_2}"

        # definir_variavel: muda R_2 e diz o que mudou (roteiro de aceite, passo 11)
        r, erro = ag.chamar("definir_variavel", caminho="divisor.mcl", nome="R_2", valor="6,8 [kΩ]")
        assert not erro
        mudou = {m["id"]: m["depois"] for m in r["mudou"]}
        assert mudou["b6"] == ["4,857142857", "V"]

        # unidade da resposta
        r, erro = ag.chamar("mudar_unidade_resultado", caminho="divisor.mcl", id="b6", unidade="mV")
        assert not erro and {b["id"]: (b.get("valor"), b.get("unidade")) for b in r["resultados"]["blocos"]}["b6"] == ("4857,142857", "mV")

        # desfazer volta a cópia anterior do histórico
        r, erro = ag.chamar("desfazer_ultima_mudanca", caminho="divisor.mcl")
        assert not erro and "V_s = [V]" in (pasta / "divisor.mcl").read_text(encoding="utf-8")

        # nível 2 não mexe no que não é seu
        (pasta / "do_professor.mcl").write_text("mc-livre 1\ncriado_por: professor\n\n::: formula {id=b1 x=20 y=20}\nx := 1\n:::\n", encoding="utf-8")
        r, erro = ag.chamar("editar_blocos", caminho="do_professor.mcl", mudancas=[{"id": "b1", "conteudo": "x := 2"}])
        assert erro and "pede o nível 3" in r["recusado"]

        # nível 3: edita o do professor, lixeira e restaurar
        _configurar(dados, pasta, 3)
        r, erro = ag.chamar("editar_blocos", caminho="do_professor.mcl", mudancas=[{"id": "b1", "conteudo": "x := 2"}])
        assert not erro
        r, erro = ag.chamar("mover_para_lixeira", caminho="divisor.mcl", ids=["b7"])
        assert not erro
        texto = (pasta / "divisor.mcl").read_text(encoding="utf-8")
        assert "::: lixeira {id=b7" in texto and "\\::: texto {id=b7" in texto
        r, erro = ag.chamar("restaurar", caminho="divisor.mcl", ids=["b7"])
        assert not erro and r["ids"] == ["b7"] and "lixeira" not in (pasta / "divisor.mcl").read_text(encoding="utf-8")
        r, erro = ag.chamar("mover_para_lixeira", caminho="do_professor.mcl")
        assert not erro and not (pasta / "do_professor.mcl").exists()
        r, erro = ag.chamar("restaurar", caminho="do_professor.mcl")
        assert not erro and (pasta / "do_professor.mcl").exists()

        # pedido fora da pasta: recusado
        r, erro = ag.chamar("ler_memorial", caminho="../fora.mcl")
        assert erro and "sair da pasta" in r["recusado"]

        # memorial aberto na janela: recusado até o nível 4 existir
        (dados / "abertos.json").write_text(json.dumps([str(pasta / "divisor.mcl")]), encoding="utf-8")
        r, erro = ag.chamar("inserir_blocos", caminho="divisor.mcl", blocos=[{"tipo": "formula", "conteudo": "z := 1"}])
        assert erro and "aberto na janela" in r["recusado"]
        (dados / "abertos.json").unlink()

        # exportar precisa da janela
        r, erro = ag.chamar("exportar_pdf", caminho="divisor.mcl")
        assert erro and "abra o MC Livre" in r["recusado"]

        # nível 1 ainda lê, calcula sem gravar, procura e lista
        _configurar(dados, pasta, 1)
        r, erro = ag.chamar("calcular", texto="mc-livre 1\n::: formula {id=a x=20 y=20}\n2 [m] * 3 [m] =\n:::\n")
        assert not erro and (r["blocos"][0]["valor"], r["blocos"][0]["unidade"]) == ("6", "m^2")
        r, _ = ag.chamar("procurar", texto="V_s")
        assert [a["caminho"] for a in r["achados"]] == ["divisor.mcl"]
        r, _ = ag.chamar("listar_memoriais")
        assert sorted(m["caminho"] for m in r["memoriais"]) == ["divisor.mcl", "do_professor.mcl"]
        r, _ = ag.chamar("listar_unidades", busca="kΩ")
        r2, _ = ag.chamar("listar_funcoes")
        assert "trigonométricas" in r2["grupos"] and any(c["nome"] == "c_0" for c in r2["constantes"])

        # registro sem conteúdo
        log = (pasta / ".mc-livre" / "agente.log").read_text(encoding="utf-8")
        assert "criar_memorial\tdivisor.mcl\tb1,b2,b3,b4,b5,b6" in log and "Divisor" not in log

        # protocolo: método e mensagem ruins
        assert ag.pedir("nao/existe")["error"]["code"] == -32601
        ag.p.stdin.write(b"isto nao e json\n")
        ag.p.stdin.flush()
        assert json.loads(ag.p.stdout.readline())["error"]["code"] == -32700
    finally:
        ag.fechar()


def test_conta_que_nao_termina_nao_trava_o_agente(tmp_path):
    dados, pasta = tmp_path / "dados", tmp_path / "memoriais"
    pasta.mkdir()
    _configurar(dados, pasta, 1)
    ag = Agente(dados)
    try:
        r, erro = ag.chamar("calcular", texto="mc-livre 1\n::: formula {id=a x=20 y=20}\nx := 3^(10^9)\n:::\n"
                                              "::: formula {id=b x=20 y=30}\n1 + 1 =\n:::\n")
        assert not erro and r["blocos"][0]["erro"] == "cálculo demorou demais" and r["blocos"][1]["valor"] == "2"
    finally:
        ag.fechar()


def test_exportar_imagem_nivel_e_conferencias(tmp_path):
    """`exportar_imagem` é do nível 2, confere o pedido inteiro e só então pede a janela."""
    dados, pasta = tmp_path / "dados", tmp_path / "memoriais"
    pasta.mkdir()
    (pasta / "ponte.mcl").write_text("mc-livre 1\ntitulo: Ponte (sintético)\n\n::: formula {id=b1 x=20 y=20}\n"
                                     "R_1 := 10 [kΩ]\n:::\n", encoding="utf-8")
    ag = Agente(dados)
    try:
        nomes = {t["name"]: t for t in ag.pedir("tools/list")["result"]["tools"]}
        esquema = nomes["exportar_imagem"]["inputSchema"]
        assert nomes["exportar_imagem"]["description"].startswith("[nível 2]")
        assert esquema["properties"]["ppp"]["enum"] == [300, 600] and esquema["required"] == ["caminho", "destino"]

        _configurar(dados, pasta, 1)
        r, erro = ag.chamar("exportar_imagem", caminho="ponte.mcl", destino="ponte.png")
        assert erro and "pede o nível 2" in r["recusado"]

        _configurar(dados, pasta, 2)
        casos = [
            ({"caminho": "nao_existe.mcl", "destino": "a.png"}, "não achei"),
            ({"caminho": "ponte.mcl", "destino": "../fora.png"}, "sair da pasta"),
            ({"caminho": "ponte.mcl", "destino": "a.jpg"}, "extensão não permitida"),
            ({"caminho": "ponte.mcl", "destino": "C:/a.png"}, "relativo"),
            ({"caminho": "ponte.mcl", "destino": "a.png", "ppp": 450}, "300 ou 600"),
            ({"caminho": "ponte.mcl", "destino": "a.png", "fundo": "azul"}, "branco ou transparente"),
            ({"caminho": "ponte.mcl", "destino": "a.png", "ids": ["b9"]}, "não existem neste memorial: b9"),
        ]
        for args, motivo in casos:
            r, erro = ag.chamar("exportar_imagem", **args)
            assert erro and motivo in r["recusado"], (args, r)

        # pedido certo: conferido, e a imagem fica para a janela; nada é gravado
        for destino, extra in (("ponte.png", {"ppp": 600, "fundo": "transparente", "ids": ["b1"]}), ("ponte.svg", {})):
            r, erro = ag.chamar("exportar_imagem", caminho="ponte.mcl", destino=destino, **extra)
            assert erro and "abra o MC Livre para exportar" in r["recusado"] and "conferido" in r["recusado"]
            assert not (pasta / destino).exists()

        # trocar uma imagem que já existe é mudar arquivo: nível 3
        (pasta / "velha.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        r, erro = ag.chamar("exportar_imagem", caminho="ponte.mcl", destino="velha.png")
        assert erro and "pede o nível 3" in r["recusado"]
        _configurar(dados, pasta, 3)
        r, erro = ag.chamar("exportar_imagem", caminho="ponte.mcl", destino="velha.png")
        assert erro and "abra o MC Livre" in r["recusado"]
        assert (pasta / "velha.png").read_bytes() == b"\x89PNG\r\n\x1a\n"
    finally:
        ag.fechar()


def test_listar_e_procurar_nao_entram_em_juncao(tmp_path):
    """A13: o rglob entrava numa junção do Windows (não é link simbólico para ele) e listava, e o procurar lia,
    memoriais de fora da pasta escolhida."""
    dados, pasta, fora = tmp_path / "dados", tmp_path / "memoriais", tmp_path / "fora"
    pasta.mkdir()
    fora.mkdir()
    (fora / "segredo.mcl").write_text("mc-livre 1\ntitulo: segredo\n", encoding="utf-8")
    (pasta / "meu.mcl").write_text("mc-livre 1\ntitulo: meu\n", encoding="utf-8")
    if not _juncao(pasta / "ponte", fora):
        pytest.skip("não deu para criar a junção aqui")
    _configurar(dados, pasta, 1)
    ag = Agente(dados)
    try:
        r, erro = ag.chamar("listar_memoriais")
        assert not erro and [m["caminho"] for m in r["memoriais"]] == ["meu.mcl"]
        r, erro = ag.chamar("procurar", texto="segredo")
        assert not erro and r["achados"] == []
    finally:
        ag.fechar()
