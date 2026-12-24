# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O mc-motor empacotado (Python embutido oficial; empacotar/montar.ps1) faz o mesmo que o código (item 4: a rodada
pelo motor montado, para pegar diferença causada pelo empacotamento). Pulado se o pacote não foi montado."""
import json
import subprocess
from pathlib import Path

import pytest

from test_referencia import _casos, _perto

PY = Path(__file__).resolve().parents[1] / "build" / "dist" / "mc-motor" / "python" / "python.exe"
EXE = [str(PY), "-m", "mc_motor"]
pytestmark = pytest.mark.skipif(not PY.exists(), reason="pacote não montado (empacotar/montar.ps1)")


def test_rodada_3_pelo_motor_empacotado(tmp_path):
    casos = _casos()
    blocos = "".join(f"::: formula {{id=c{i} x=20 y={20 + 10 * i}}}\n{e} =\n:::\n\n" for i, (e, _v, _f) in enumerate(casos))
    arquivo = tmp_path / "referencia.mcl"
    arquivo.write_text("mc-livre 1\n\n" + blocos, encoding="utf-8")
    p = subprocess.run([*EXE, "calcular", str(arquivo)], capture_output=True)
    assert p.returncode == 0, p.stderr.decode(errors="replace")
    dados = json.loads(p.stdout.decode("utf-8"))
    por_id = {b["id"]: b for b in dados["blocos"]}
    assert [e for i, (e, v, _f) in enumerate(casos) if not _perto(por_id[f"c{i}"]["preciso"], v)] == []


def test_prazo_no_pacote(tmp_path):
    arquivo = tmp_path / "lento.mcl"
    arquivo.write_text("mc-livre 1\n::: formula {id=a x=10 y=10}\nx := 3^(10^8)\n:::\n"
                       "::: formula {id=b x=10 y=20}\n2 + 2 =\n:::\n", encoding="utf-8")
    p = subprocess.run([*EXE, "calcular", str(arquivo), "--prazo", "3"], capture_output=True, timeout=120)
    dados = json.loads(p.stdout.decode("utf-8"))
    assert dados["blocos"][0]["erro"] == "cálculo demorou demais"
    assert dados["blocos"][1]["valor"] == "4"


def test_servir_no_pacote():
    p = subprocess.Popen([*EXE, "servir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        pedido = {"id": 1, "regioes": [{"id": "a", "x": 0, "y": 0, "latex": r"V:=12\left\lbrack V\right\rbrack "},
                                       {"id": "b", "x": 0, "y": 10, "latex": r"V=\left\lbrack mV\right\rbrack "}]}
        p.stdin.write(json.dumps(pedido).encode("utf-8") + b"\n")
        p.stdin.flush()
        r = json.loads(p.stdout.readline().decode("utf-8"))
        assert (r["resultado"]["blocos"][1]["valor"], r["resultado"]["blocos"][1]["unidade"]) == ("12000", "mV")
    finally:
        p.stdin.close()
        assert p.wait(30) == 0


def test_mcp_no_pacote(tmp_path):
    import os
    dados, pasta = tmp_path / "dados", tmp_path / "memoriais"
    pasta.mkdir()
    dados.mkdir()
    (dados / "config.json").write_text(json.dumps({"agentes": {"permitido": True, "nivel": 2, "pasta": str(pasta)}}),
                                       encoding="utf-8")
    p = subprocess.Popen([*EXE, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         env={**os.environ, "MCLIVRE_DADOS": str(dados)})
    try:
        pedido = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "criar_memorial", "arguments": {
            "caminho": "m.mcl", "blocos": [{"tipo": "formula", "conteudo": "c_0 * 2 [s] = [km]"}]}}}
        p.stdin.write(json.dumps(pedido).encode("utf-8") + b"\n")
        p.stdin.flush()
        r = json.loads(json.loads(p.stdout.readline())["result"]["content"][0]["text"])
        assert r["resultados"]["blocos"][0]["valor"] == "599584,916"
    finally:
        p.stdin.close()
        assert p.wait(30) == 0
