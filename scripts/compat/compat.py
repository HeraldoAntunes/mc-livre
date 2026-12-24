# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Abre uma folha nova com o motor de outra versão, calcula e salva duas vezes. Uso e leitura do resultado: LEIA-ME.md."""
import sys, json, difflib
from pathlib import Path
from mc_motor import VERSAO
from mc_motor.arquivo import ler_texto
from mc_motor.cli import calcular_memorial, calcular_regioes_latex
from mc_motor.formato import texto_para_folha, folha_para_texto
t = Path(sys.argv[1]).read_text(encoding="utf-8")
print("===", VERSAO)
mostra = lambda bs: [print("  ", b["id"], b["valor"], b.get("unidade"), "| erro:", b["erro"], "| aviso:", b["aviso"]) for b in bs]
print("arquivo (agente, linha de comando)"); mostra(calcular_memorial(ler_texto(t))["blocos"])
f = texto_para_folha(t)
print("janela"); mostra(calcular_regioes_latex([{"id": r["id"], "x": r["x"], "y": r["y"], "latex": r["conteudo"]} for r in f["regioes"]], None)["blocos"])
print("r2 na janela:", {k: v for k, v in f["regioes"][1].items() if k in ("conteudo", "linear_bruto", "opcoes_extra")})
v = folha_para_texto(f); w = folha_para_texto(texto_para_folha(v))
print("salvar igual ao original:", v == t, "| salvar de novo igual:", w == v)
print("\n".join(difflib.unified_diff(t.splitlines(), v.splitlines(), lineterm="", n=0)))
