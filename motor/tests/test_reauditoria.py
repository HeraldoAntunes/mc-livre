# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Segunda auditoria externa (reauditoria), reproduzida no motor. Triagem em
docs/RESPOSTA-REAUDITORIA-1.0.md.

Cada teste com xfail(strict=True, reason="Rxx") reproduz um defeito ainda não corrigido: a bateria segue verde, e o
teste passa a falhar (XPASS estrito) no dia da correção, para lembrar de tirar a marca. `pytest --runxfail
tests/test_reauditoria.py` mostra a falha real de cada um. Os testes sem xfail provam o comportamento certo que já
existe (a parte do achado que não é defeito, ou o lado do motor de um defeito da tela).
"""
import base64
import json
import queue
import subprocess
import sys
import threading

import pytest

from mc_motor.arquivo import MAX_BLOCOS, ArquivoInvalido, ler_texto
from mc_motor.calculo import calcular_formulas
from mc_motor.formato import VERSAO_FORMATO, folha_para_texto
from mc_motor.mcp import memoriais as M
from mc_motor.mcp.guardas import Config, Recusa


def _uma(formula):
    return calcular_formulas([("a", formula)])[0]


# ---------- achado 5: o escritor aceita mais blocos do que o leitor abre ----------

_SVG = "data:image/svg+xml;base64," + base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg"></svg>').decode()


def _folha(textos: int, imagens: int = 0) -> dict:
    regioes = [{"id": f"t{k}", "tipo": "texto", "pagina": 1, "x": 10, "y": 10 + k * 0.01, "w": 10, "h": 5,
                "conteudo": "a"} for k in range(textos)]
    regioes += [{"id": f"i{k}", "tipo": "imagem", "pagina": 1, "x": 20, "y": 20 + k, "w": 10, "h": 10,
                 "conteudo": _SVG} for k in range(imagens)]
    return {"regioes": regioes}


def test_r05_texto_que_o_escritor_devolve_o_leitor_abre():
    """9.999 textos e uma imagem: a imagem vira dois blocos (a região e o anexo), o texto passaria de MAX_BLOCOS e o
    leitor recusaria ("blocos demais no arquivo"). O escritor recusa antes de devolver o texto, com mensagem clara."""
    with pytest.raises(ArquivoInvalido, match="blocos demais para gravar"):
        folha_para_texto(_folha(MAX_BLOCOS - 1, imagens=1))


def test_r05_imagem_no_limite_exato_grava_e_abre():
    """9.998 textos e uma imagem: 10.000 blocos com o anexo, grava e reabre."""
    ler_texto(folha_para_texto(_folha(MAX_BLOCOS - 2, imagens=1)))


def test_r05_agente_recusa_e_o_arquivo_de_antes_fica_intacto(tmp_path):
    """O agente grava pelo mesmo escritor: blocos demais, recusa antes de tocar no arquivo de antes."""
    cfg = Config(True, 3, tmp_path)
    caminho = tmp_path / "antes.mcl"
    antes = "mc-livre 1\ntitulo: antes\n".encode("utf-8")
    caminho.write_bytes(antes)
    m = ler_texto(folha_para_texto(_folha(3)))
    m.blocos = m.blocos * (MAX_BLOCOS // 3 + 1)
    with pytest.raises(ArquivoInvalido, match="blocos demais para gravar"):
        M.gravar(cfg, caminho, m)
    assert caminho.read_bytes() == antes


def test_r05_no_limite_de_blocos_simples_grava_e_abre():
    """10.000 blocos de texto simples gravam e reabrem (a regra do leitor é > MAX_BLOCOS)."""
    ler_texto(folha_para_texto(_folha(MAX_BLOCOS)))


# ---------- achado 6: cabeçalho aceito como versão 2 regravado como versão 1 pelo agente ----------

@pytest.mark.parametrize("prefixo", ["\n", "  "])
def test_r06_agente_nao_regrava_versao_futura_com_prefixo(tmp_path, prefixo):
    """O leitor ignora linhas vazias e espaços antes de `mc-livre 2`; a guarda do agente (versao_mais_nova) só olha a
    primeira linha física. Com o prefixo, o agente gravava a versão 1 por cima."""
    cfg = Config(True, 3, tmp_path)
    caminho = tmp_path / "futuro.mcl"
    futuro = f"{prefixo}mc-livre {VERSAO_FORMATO + 1}\ntitulo: de amanhã\n"
    caminho.write_bytes(futuro.encode("utf-8"))
    assert ler_texto(futuro).versao == VERSAO_FORMATO + 1  # o leitor reconhece a versão futura
    with pytest.raises(Recusa, match="só para leitura"):
        M.gravar(cfg, caminho, ler_texto(futuro))
    assert caminho.read_bytes() == futuro.encode("utf-8")


@pytest.mark.parametrize("prefixo", ["", "﻿"])
def test_r06_cabecalho_normal_e_com_marca_utf8_sao_recusados(tmp_path, prefixo):
    """Os dois casos que o auditor viu recusados continuam recusados, sem mexer nos bytes."""
    cfg = Config(True, 3, tmp_path)
    caminho = tmp_path / "futuro.mcl"
    futuro = f"{prefixo}mc-livre {VERSAO_FORMATO + 1}\ntitulo: de amanhã\n".encode("utf-8")
    caminho.write_bytes(futuro)
    with pytest.raises(Recusa, match="só para leitura"):
        M.gravar(cfg, caminho, ler_texto("mc-livre 1\ntitulo: do agente\n"))
    assert caminho.read_bytes() == futuro


# ---------- achado 7 (lado do motor): erro global vem sem resultado ----------
# ---------- achado 8: pedido comum com a palavra "cancelar" some ----------

class _Servir:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, "-m", "mc_motor", "servir"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.fila: queue.Queue = queue.Queue()
        threading.Thread(target=self._ler, daemon=True).start()

    def _ler(self):
        for linha in self.p.stdout:
            self.fila.put(json.loads(linha))

    def enviar(self, o):
        self.p.stdin.write(json.dumps(o, ensure_ascii=False).encode("utf-8") + b"\n")
        self.p.stdin.flush()

    def respostas(self, ultimo, prazo=20):
        """As respostas até a do pedido `ultimo` (o motor responde em ordem: o que faltar antes dele não vem)."""
        saida = []
        try:
            while not saida or saida[-1].get("id") != ultimo:
                saida.append(self.fila.get(timeout=prazo))
        except queue.Empty:
            pass
        return saida

    def fechar(self):
        self.p.stdin.close()
        self.p.wait(10)


def test_r07_motor_responde_erro_global_sem_resultado():
    """O motor já distingue: região repetida ou regiões demais vêm como `erro_arquivo`, sem `resultado`. O defeito
    do achado 7 está na tela, que trata essa resposta como cálculo em dia (web/testes/reauditoria.test.mjs)."""
    s = _Servir()
    try:
        regiao = {"id": "a", "x": 0, "y": 0, "latex": "1+1="}
        s.enviar({"id": 1, "regioes": [regiao, dict(regiao, y=10)]})
        s.enviar({"id": 2, "regioes": [dict(regiao, id=f"r{k}", y=k) for k in range(10_001)]})
        r = s.respostas(2)
    finally:
        s.fechar()
    assert [x.get("id") for x in r] == [1, 2]
    for x in r:
        assert x.get("erro_arquivo") and "resultado" not in x, x


@pytest.mark.parametrize("pedido", [
    {"id": 1, "salvar": {"titulo": "cancelar", "regioes": []}},
    {"id": 1, "regioes": [{"id": "a", "x": 0, "y": 0, "latex": "cancelar"}]},
    {"id": 1, "regioes": [{"id": "a", "x": 0, "y": 0, "latex": "1+1=", "texto": "cancelar"}]},
    {"id": 1, "cancelar": 1, "salvar": {"titulo": "x", "regioes": []}},
    {"id": 1, "salvar": {"titulo": "cancelar " + "longo " * 60, "regioes": []}},
])
def test_r08_pedido_comum_com_cancelar_tem_resposta(pedido):
    """O leitor da entrada descarta toda linha curta (< 200 bytes) que contém "cancelar" entre aspas, mesmo quando
    ela não é o comando de cancelar: o pedido 1 ficava sem resposta e a janela esperava até o prazo."""
    s = _Servir()
    try:
        s.enviar(pedido)
        s.enviar({"id": 2, "salvar": {"titulo": "outro", "regioes": []}})
        r = s.respostas(2)
    finally:
        s.fechar()
    assert [x.get("id") for x in r] == [1, 2], r


def test_r08_titulo_cancelado_e_cancelar_vencido_seguem_certos():
    """O título "cancelado" responde; um {"cancelar": n} de um pedido já respondido é ignorado e o seguinte responde."""
    s = _Servir()
    try:
        s.enviar({"id": 1, "salvar": {"titulo": "cancelado", "regioes": []}})
        s.enviar({"cancelar": 1})
        s.enviar({"id": 2, "regioes": [{"id": "a", "x": 0, "y": 0, "latex": "1+1="}]})
        r = s.respostas(2)
    finally:
        s.fechar()
    assert [x.get("id") for x in r] == [1, 2]
    assert "texto" in r[0] and "resultado" in r[1]


# ---------- achado 9: derivada lateral erra nos dois sentidos ----------

@pytest.mark.parametrize("formula, esperado", [
    ("derivada(abs(x)^(3/2); x; 0) =", "0"),
    ("derivada(abs(x)^(6/5); x; 0) =", "0"),
    ("derivada(x + abs(x)^(11/10); x; 0) =", "1"),
])
def test_r09_derivada_que_existe_nao_e_recusada(formula, esperado):
    """O quociente lateral tende a zero dos dois lados (±√|h| em |x|^(3/2)): a derivada existe. O motor dizia que
    "não existe"."""
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


@pytest.mark.parametrize("formula", ["derivada(10^15*x + abs(x); x; 0) =", "derivada(10^(-32)*abs(x); x; 0) ="])
def test_r09_bico_em_escala_grande_ou_pequena_nao_da_numero(formula):
    """Inclinações 10^15 − 1 e 10^15 + 1 (ou ±10^-32): a derivada não existe. O motor devolvia 1e15 e 0."""
    r = _uma(formula)
    assert r.valor is None and "não existe" in (r.erro or ""), (r.valor, r.erro)


@pytest.mark.parametrize("formula, esperado", [
    ("derivada(sin(x); x; 1) =", "0,5403023059"), ("derivada(max(x; 0)^2; x; 0) =", "0"),
    ("derivada(tan(x); x; π/2 - 0.001) =", "1000000,333"), ("derivada(floor(x); x; 0.5) =", "0"),
    ("derivada(exp(100*x); x; 0) =", "100"),
])
def test_r09_funcoes_lisas_nao_sao_recusadas(formula, esperado):
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


@pytest.mark.parametrize("formula", ["derivada(sign(x); x; 0) =", "derivada(floor(x); x; 1) =",
                                     "derivada(se(x > 0; 1; 0); x; 0) ="])
def test_r09_salto_nao_da_numero(formula):
    r = _uma(formula)
    assert r.valor is None and "não existe" in (r.erro or ""), (r.valor, r.erro)


def test_r09_sem_convergencia_e_inconclusivo_e_nao_certeza():
    """Quina somada a uma potência que some devagar demais: os passos não decidem, e o motor não afirma que não
    existe."""
    r = _uma("derivada(abs(x) + abs(x)^(1.01); x; 0) =")
    assert r.valor is None and "inconclusivo" in (r.erro or ""), (r.valor, r.erro)


@pytest.mark.parametrize("formula", ["derivada(abs(x); x; 0) =", "derivada(max(x; 0); x; 0) =",
                                     "derivada(abs(x - 3); x; 3) ="])
def test_r09_bicos_originais_continuam_recusados(formula):
    r = _uma(formula)
    assert r.valor is None and "não existe" in (r.erro or "")


# ---------- achado 10: integral de um pico estreito dá zero ----------

def test_r10_integral_de_triangulo_estreito():
    """Triângulo de base 0,002 e altura 1 centrado em 1/3: área 0,001. A primeira quadratura não vê o pico e não
    sinaliza erro; a divisão nas quinas não é acionada e o motor devolve 0, sem aviso."""
    r = _uma("integral(max(1 - 1000*abs(x - 1/3); 0); x; 0; 1) =")
    assert r.erro is None and r.valor == "0,001", (r.valor, r.erro)


@pytest.mark.parametrize("formula, esperado", [
    ("integral(max(1 - 1000*abs(x - 1/3); 0); x; 1; 0) =", "-0,001"),          # limites invertidos
    ("integral(max(1 - 10000*abs(x - 0.7); 0); x; 0; 1) =", "0,0001"),         # deslocado e mais estreito
    ("integral(-min(1000*abs(x - 0.25) - 1; 0); x; 0; 1) =", "0,001"),         # o mesmo pico por min
    ("integral(se(abs(x - 0.5) < 0.0005; 1; 0); x; 0; 1) =", "0,001"),         # degrau estreito por comparação
    ("integral(abs(sin(x)); x; 0; 10) =", "6,160928471"),                      # 7 − cos(10 − 3π)
])
def test_r10_picos_e_degraus_estreitos_batem_com_a_area(formula, esperado):
    """A troca de ramo de abs, max, min e das comparações vira divisa da quadratura (área geométrica)."""
    r = _uma(formula)
    assert r.erro is None and r.valor == esperado, (r.valor, r.erro)


def test_r10_restrito_ao_pico_e_polo_seguem_certos():
    """No trecho do próprio pico a área sai certa, e 1/x atravessando zero continua sem número."""
    assert _uma("integral(max(1 - 1000*abs(x - 1/3); 0); x; 1/3 - 0.001; 1/3 + 0.001) =").valor == "0,001"
    r = _uma("integral(1/x; x; -1; 2) =")
    assert r.valor is None and "a integral não existe" in r.erro
