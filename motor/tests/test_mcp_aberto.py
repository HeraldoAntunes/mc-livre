# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""o agente no memorial aberto na janela, pela conversa por arquivos.

Uma janela de mentira (uma linha de execução deste teste, com o processo deste teste no `abertos.json`) atende os
pedidos como a de verdade (web/src/folha/agenteAberto.ts): `ler`, `aplicar` (uma entrada do Desfazer; recusa se o
professor está editando ou se o agente está pausado) e `exportar`. O servidor MCP é o processo de verdade."""
import base64
import json
import os
import threading
import time
from pathlib import Path

import pytest

from mc_motor.mcp import janela as J
from mc_motor.mcp.guardas import Recusa
from test_mcp import Agente, _configurar

MEMORIAL = ("mc-livre 1\ntitulo: Viga (sintético)\ncriado_por: professor\n\n"
            "::: formula {id=b1 x=20 y=20}\nq := 2 [kN/m]\n:::\n\n"
            "::: formula {id=b2 x=20 y=35}\nL := 4 [m]\n:::\n\n"
            "::: formula {id=b3 x=20 y=50}\nM := q * L^2 / 8\n:::\n\n"
            "::: formula {id=b4 x=20 y=65}\nM = [kN*m]\n:::\n")


class JanelaDeMentira:
    def __init__(self, dados: Path, caminho: Path | None, texto: str):
        self.dados, self.caminho, self.texto = dados, caminho, texto
        self.codigo = "c0d1g0" * 5
        self.desfazer: list[str] = []   # pilha do Desfazer: o texto de antes de cada entrada
        self.editando = False
        self.pausado = False
        self.pedidos: list[dict] = []
        self.chegadas: list[float] = []  # quando cada pedido chegou, em ms
        self.parar = threading.Event()
        self.pid = os.getpid()
        (dados / "abertos.json").write_text(json.dumps([{"pid": self.pid, "codigo": self.codigo,
                                                         "caminho": str(caminho) if caminho else None}]), encoding="utf-8")
        self.t = threading.Thread(target=self._rodar, daemon=True)
        self.t.start()

    def _rodar(self):
        base = self.dados / "agente" / str(self.pid)
        while not self.parar.is_set():
            for p in sorted((base / "pedidos").glob("*.json")) if (base / "pedidos").is_dir() else []:
                try:
                    ped = json.loads(p.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                p.unlink()
                self.chegadas.append(time.time() * 1000)
                self.pedidos.append(ped)
                resp = self._atender(ped)
                (base / "respostas").mkdir(parents=True, exist_ok=True)
                tmp = base / "respostas" / f".{ped['id']}.tmp"
                tmp.write_text(json.dumps(resp), encoding="utf-8")
                os.replace(tmp, base / "respostas" / f"{ped['id']}.json")
            time.sleep(0.02)

    def _atender(self, ped):
        if ped.get("codigo") != self.codigo:
            return {"recusado": "código de acesso errado"}
        if ped["acao"] == "ler":
            return {"texto": self.texto}
        if ped["acao"] == "aplicar":
            if self.pausado:
                return {"recusado": "o professor pausou o agente de IA no MC Livre; tente mais tarde"}
            if self.editando:
                return {"recusado": "o professor está editando uma região agora; tente de novo em alguns segundos"}
            if ped.get("base") != self.texto:
                return {"recusado": "o memorial mudou na janela enquanto o agente trabalhava; leia de novo e tente outra vez"}
            self.desfazer.append(self.texto)
            self.texto = ped["texto"]
            return {"ok": True}
        if ped["acao"] == "exportar":
            corpo = b"%PDF-1.7 de mentira" if ped["formato"] == "pdf" else b"\x89PNG\r\n\x1a\n de mentira"
            return {"base64": base64.b64encode(corpo).decode(), "paginas": 1, **getattr(self, "extra", {})}
        return {"recusado": "ação desconhecida"}

    def ctrl_z(self):
        self.texto = self.desfazer.pop()

    def fechar(self):
        self.parar.set()
        self.t.join(5)


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    dados, pasta = tmp_path / "dados", tmp_path / "memoriais"
    pasta.mkdir()
    dados.mkdir()
    monkeypatch.setenv("MCLIVRE_DADOS", str(dados))
    (pasta / "viga.mcl").write_text(MEMORIAL, encoding="utf-8")
    return dados, pasta


def _resultado(r, ident):
    return {b["id"]: (b.get("valor"), b.get("unidade")) for b in r["resultados"]["blocos"]}[ident]


def test_nivel_4_le_e_grava_no_aberto_numa_entrada_do_desfazer(ambiente):
    dados, pasta = ambiente
    disco = (pasta / "viga.mcl").read_text(encoding="utf-8")
    # na janela, o professor já mudou o L e não salvou: o agente vê o que está na tela
    jan = JanelaDeMentira(dados, pasta / "viga.mcl", MEMORIAL.replace("L := 4 [m]", "L := 6 [m]"))
    _configurar(dados, pasta, 4)
    ag = Agente(dados)
    try:
        r, erro = ag.chamar("ler_memorial", caminho="viga.mcl", resultados=True)
        assert not erro and _resultado(r, "b4") == ("9", "kN*m")
        r, erro = ag.chamar("editar_blocos", caminho="viga.mcl", mudancas=[{"id": "b1", "conteudo": "q := 3 [kN/m]"}])
        assert not erro and r["na_janela"] == "viga.mcl" and _resultado(r, "b4") == ("13,5", "kN*m")
        r, erro = ag.chamar("inserir_blocos", caminho="viga.mcl", blocos=[
            {"tipo": "texto", "conteudo": "Momento no meio do vão", "depois_de": "b2"},
            {"tipo": "formula", "conteudo": "V := q * L / 2"}, {"tipo": "formula", "conteudo": "V = [kN]"}])
        assert not erro and r["ids"] == ["b5", "b6", "b7"] and _resultado(r, "b7") == ("9", "kN")
        # o lote inteiro é uma entrada só do Desfazer; o disco não muda (o professor salva quando quiser)
        assert len(jan.desfazer) == 2 and "V := q * L / 2" in jan.texto and "Momento no meio" in jan.texto
        assert (pasta / "viga.mcl").read_text(encoding="utf-8") == disco
        assert not (pasta / ".mc-livre" / "historico").exists()
        jan.ctrl_z()
        assert "V := q" not in jan.texto and "q := 3 [kN/m]" in jan.texto
        # lote com um bloco errado: nada chega à janela
        n = len(jan.pedidos)
        r, erro = ag.chamar("inserir_blocos", caminho="viga.mcl", blocos=[{"tipo": "formula", "conteudo": "a := 1"},
                                                                          {"tipo": "formula", "conteudo": "b := (1 +"}])
        assert erro and "nada foi gravado" in r["recusado"] and len(jan.desfazer) == 1
        assert [p["acao"] for p in jan.pedidos[n:]] == ["ler"]
        # desfazer pelo agente no aberto: é o Ctrl+Z do professor
        r, erro = ag.chamar("desfazer_ultima_mudanca", caminho="viga.mcl")
        assert erro and "Ctrl+Z" in r["recusado"]
        # o memorial inteiro para a lixeira: só fechado
        r, erro = ag.chamar("mover_para_lixeira", caminho="viga.mcl")
        assert erro and "fecha antes" in r["recusado"] and (pasta / "viga.mcl").exists()
        # bloco para a lixeira do arquivo e de volta, na janela
        r, erro = ag.chamar("mover_para_lixeira", caminho="viga.mcl", ids=["b2"])
        assert not erro and "::: lixeira {id=b2" in jan.texto
        r, erro = ag.chamar("restaurar", caminho="viga.mcl", ids=["b2"])
        assert not erro and "lixeira" not in jan.texto
        log = (pasta / ".mc-livre" / "agente.log").read_text(encoding="utf-8")
        assert "editar_blocos\tviga.mcl\tb1" in log and "Momento" not in log
        assert all(p["codigo"] == jan.codigo and p["ate"] > chegou for p, chegou in zip(jan.pedidos, jan.chegadas, strict=True))
    finally:
        ag.fechar()
        jan.fechar()


def test_recusas_no_aberto_editando_pausado_e_niveis(ambiente):
    dados, pasta = ambiente
    jan = JanelaDeMentira(dados, pasta / "viga.mcl", MEMORIAL)
    ag = Agente(dados)
    try:
        _configurar(dados, pasta, 1)
        r, erro = ag.chamar("editar_blocos", caminho="viga.mcl", mudancas=[{"id": "b1", "conteudo": "q := 3 [kN/m]"}])
        assert erro and "pede o nível 2" in r["recusado"]
        for nivel in (2, 3):
            _configurar(dados, pasta, nivel)
            for ferramenta, args in (("editar_blocos", {"mudancas": [{"id": "b1", "conteudo": "q := 3 [kN/m]"}]}),
                                     ("inserir_blocos", {"blocos": [{"tipo": "formula", "conteudo": "z := 1"}]}),
                                     ("desfazer_ultima_mudanca", {})):
                r, erro = ag.chamar(ferramenta, caminho="viga.mcl", **args)
                assert erro and "viga.mcl está aberto na janela do MC Livre: feche o memorial ou suba o nível" in r["recusado"], (nivel, ferramenta)
        assert not jan.pedidos, "abaixo do 4, a janela nem é consultada"
        # nível 3 lê do disco, mesmo aberto
        r, erro = ag.chamar("ler_memorial", caminho="viga.mcl")
        assert not erro and not jan.pedidos
        _configurar(dados, pasta, 4)
        jan.editando = True
        r, erro = ag.chamar("definir_variavel", caminho="viga.mcl", nome="L", valor="5 [m]")
        assert erro and "editando uma região" in r["recusado"] and jan.texto == MEMORIAL
        jan.editando, jan.pausado = False, True
        r, erro = ag.chamar("definir_variavel", caminho="viga.mcl", nome="L", valor="5 [m]")
        assert erro and "pausou o agente" in r["recusado"] and jan.texto == MEMORIAL
        jan.pausado = False
        r, erro = ag.chamar("definir_variavel", caminho="viga.mcl", nome="L", valor="5 [m]")
        assert not erro and "L := 5 [m]" in jan.texto and len(jan.desfazer) == 1
        # o memorial que não está aberto continua no disco, com histórico
        (pasta / "outro.mcl").write_text(MEMORIAL, encoding="utf-8")
        r, erro = ag.chamar("definir_variavel", caminho="outro.mcl", nome="L", valor="5 [m]")
        assert not erro and r["gravado"] == "outro.mcl" and "L := 5 [m]" in (pasta / "outro.mcl").read_text(encoding="utf-8")
    finally:
        ag.fechar()
        jan.fechar()


def test_exportar_pela_janela_aberta(ambiente):
    dados, pasta = ambiente
    _configurar(dados, pasta, 2)
    ag = Agente(dados)
    try:
        r, erro = ag.chamar("exportar_pdf", caminho="viga.mcl")
        assert erro and "abra o MC Livre para exportar" in r["recusado"] and not (pasta / "viga.pdf").exists()
        # qualquer janela aberta serve, mesmo sem memorial (a tela do professor não muda)
        jan = JanelaDeMentira(dados, None, "")
        try:
            r, erro = ag.chamar("exportar_pdf", caminho="viga.mcl")
            assert not erro and r["exportado"] == "viga.pdf" and (pasta / "viga.pdf").read_bytes().startswith(b"%PDF")
            pedido = jan.pedidos[-1]
            assert pedido["acao"] == "exportar" and pedido["formato"] == "pdf" and "q := 2 [kN/m]" in pedido["texto"]
            r, erro = ag.chamar("exportar_pdf", caminho="viga.mcl")
            assert erro and "pede o nível 3" in r["recusado"]
            # um papel com menos mensagens: a resposta diz quantas marcas faltam, e só no PDF
            assert "marcas_ocultas" not in ag.chamar("exportar_pdf", caminho="viga.mcl", destino="todas.pdf")[0]
            jan.extra = {"marcas_ocultas": 3}
            r, erro = ag.chamar("exportar_pdf", caminho="viga.mcl", destino="limpo.pdf")
            assert not erro and r["marcas_ocultas"] == 3 and "Configurar página" in r["aviso"]
            r, erro = ag.chamar("exportar_imagem", caminho="viga.mcl", destino="figs/outra.png")
            assert not erro and "marcas_ocultas" not in r
            jan.extra = {}
            r, erro = ag.chamar("exportar_imagem", caminho="viga.mcl", destino="figs/viga.png", ppp=600,
                                fundo="transparente", ids=["b3", "b4"])
            assert not erro and (pasta / "figs" / "viga.png").read_bytes().startswith(b"\x89PNG")
            assert {k: jan.pedidos[-1][k] for k in ("formato", "ppp", "fundo", "ids")} == \
                {"formato": "png", "ppp": 600, "fundo": "transparente", "ids": ["b3", "b4"]}
            log = (pasta / ".mc-livre" / "agente.log").read_text(encoding="utf-8")
            assert "exportar_pdf\tviga.mcl" in log and "exportar_imagem\tviga.mcl\tb3,b4" in log
        finally:
            jan.fechar()
    finally:
        ag.fechar()


def test_entrada_de_processo_morto_nao_vale(ambiente, monkeypatch):
    dados, pasta = ambiente
    (dados / "abertos.json").write_text(json.dumps([{"pid": 999_999_999, "codigo": "x", "caminho": str(pasta / "viga.mcl")},
                                                    str(pasta / "antigo.mcl")]), encoding="utf-8")
    assert J.abertos() == {str((pasta / "antigo.mcl").resolve()).lower()}
    assert J.alguma_janela() is None
    with pytest.raises(Recusa, match="não atende"):
        J.pedir({"pid": 0, "codigo": "", "caminho": "x"}, "ler")


def test_janela_que_nao_responde(ambiente, monkeypatch):
    dados, _ = ambiente
    t0 = time.monotonic()
    with pytest.raises(Recusa, match="não respondeu"):
        J.pedir({"pid": os.getpid(), "codigo": "abc"}, "ler", prazo=0.3)
    assert time.monotonic() - t0 < 3
    assert not list((dados / "agente" / str(os.getpid()) / "pedidos").glob("*.json")), "o pedido vencido sai da fila"


# ---------- PDF e imagem com o MC Livre fechado: a janela só de exportar (janela/src/exportar.rs) ----------

FALSA = r'''
import base64, json, os, sys, time
from pathlib import Path
modo = os.environ["MCLIVRE_FALSA"]
dados = Path(os.environ["MCLIVRE_DADOS"])
pid = os.getppid()  # o cmd.exe do .cmd é o "programa" que o servidor abriu
def vivo(p):
    import ctypes
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, p)
    if not h:
        return False
    c = ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(c))
    k.CloseHandle(ctypes.c_void_p(h))
    return c.value == 259
(dados / "args.json").write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
if modo == "cai":
    sys.exit(1)
(dados / "abertos.json").write_text(json.dumps([{"pid": pid, "codigo": "k" * 32, "caminho": None, "so_exportar": True}]),
                                    encoding="utf-8")
base = dados / "agente" / str(pid)
fim = time.monotonic() + 30
while time.monotonic() < fim:
    if not vivo(pid):  # o "programa" foi fechado à força: sai também (no Windows, os.kill(pid, 0) mataria o pai)
        sys.exit(0)
    if modo == "ok" and (base / "pedidos").is_dir():
        for p in (base / "pedidos").glob("*.json"):
            ped = json.loads(p.read_text(encoding="utf-8"))
            p.unlink()
            (dados / "pedido.json").write_text(json.dumps(ped), encoding="utf-8")
            corpo = b"%PDF-1.7 fora da tela" if ped["formato"] == "pdf" else b"\x89PNG\r\n\x1a\n fora da tela"
            (base / "respostas").mkdir(parents=True, exist_ok=True)
            (base / "respostas" / (ped["id"] + ".json")).write_text(json.dumps({"base64": base64.b64encode(corpo).decode(),
                                                                               "paginas": 2}), encoding="utf-8")
            (dados / "abertos.json").write_text("[]", encoding="utf-8")  # a página chama `sair`, que retira a entrada
            sys.exit(0)
    time.sleep(0.05)
'''


def _exe_falso(tmp_path, monkeypatch, modo):
    import sys as _sys
    script = tmp_path / "falsa.py"
    script.write_text(FALSA, encoding="utf-8")
    exe = tmp_path / "MCLivre.cmd"
    # o Python de base (o do .venv é um lançador que abre outro processo, e o getppid seria o dele)
    exe.write_text(f'@"{getattr(_sys, "_base_executable", _sys.executable)}" "{script}" %*\r\n', encoding="utf-8")
    monkeypatch.setenv("MCLIVRE_EXE", str(exe))
    monkeypatch.setenv("MCLIVRE_FALSA", modo)
    return exe


def test_exportar_com_o_mc_livre_fechado_abre_a_janela_so_de_exportar(ambiente, tmp_path, monkeypatch):
    dados, pasta = ambiente
    _configurar(dados, pasta, 2)
    _exe_falso(tmp_path, monkeypatch, "ok")
    ag = Agente(dados)
    try:
        r, erro = ag.chamar("exportar_pdf", caminho="viga.mcl")
        assert not erro and r["exportado"] == "viga.pdf" and r["paginas"] == 2
        assert (pasta / "viga.pdf").read_bytes() == b"%PDF-1.7 fora da tela"
        assert json.loads((dados / "args.json").read_text(encoding="utf-8")) == ["--so-exportar"]
        ped = json.loads((dados / "pedido.json").read_text(encoding="utf-8"))
        assert ped["acao"] == "exportar" and ped["codigo"] == "k" * 32 and "q := 2 [kN/m]" in ped["texto"]
        r, erro = ag.chamar("exportar_imagem", caminho="viga.mcl", destino="viga.png", ids=["b4"])
        assert not erro and (pasta / "viga.png").read_bytes().startswith(b"\x89PNG")
        assert json.loads((dados / "pedido.json").read_text(encoding="utf-8"))["ids"] == ["b4"]
        assert J.entradas() == [], "a janela de exportar saiu do abertos.json"
        assert not (dados / "agente").exists() or not any((dados / "agente").iterdir()), "a pasta da conversa dela sai"
    finally:
        ag.fechar()


def test_janela_de_exportar_que_cai_ou_prende(ambiente, tmp_path, monkeypatch):
    dados, _ = ambiente
    _exe_falso(tmp_path, monkeypatch, "cai")
    with pytest.raises(Recusa, match="não abriu para exportar"):
        with J.janela_so_para_exportar():
            pass
    # anuncia e não responde: o pedido vence e o servidor fecha o programa (nunca fica preso)
    monkeypatch.setenv("MCLIVRE_FALSA", "prende")
    monkeypatch.setattr(J, "PRAZO_FECHAR", 0.5)
    t0 = time.monotonic()
    with pytest.raises(Recusa, match="não respondeu"):
        with J.janela_so_para_exportar() as e:
            assert e["so_exportar"] and J.alguma_janela() is None, "a de exportar não serve a outro pedido"
            pid = e["pid"]
            J.pedir(e, "exportar", {"formato": "pdf"}, prazo=0.5)
    assert not J._vivo(pid) and time.monotonic() - t0 < 15


def test_sem_o_exe_ao_lado_do_motor_pede_para_abrir(monkeypatch, tmp_path):
    monkeypatch.delenv("MCLIVRE_EXE", raising=False)
    # esta montagem: no código não há pasta mc-motor; no pacote, o exe que estiver ao lado dela é o achado
    aqui = Path(J.__file__).resolve()
    ao_lado = aqui.parents[4] / "MCLivre.exe" if aqui.parents[3].name.lower() == "mc-motor" else None
    assert J.exe_do_programa() == (ao_lado if ao_lado and ao_lado.is_file() else None)
    # a pasta do pacote, sem o exe e depois com ele
    codigo = tmp_path / "mc-motor" / "codigo" / "mc_motor" / "mcp" / "janela.py"
    monkeypatch.setattr(J, "__file__", str(codigo))
    assert J.exe_do_programa() is None
    with J.janela_so_para_exportar() as e:
        assert e is None
    (tmp_path / "MCLivre.exe").write_bytes(b"")
    assert J.exe_do_programa() == tmp_path / "MCLivre.exe"