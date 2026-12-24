# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Os gráficos de testes/explica-grafico.test.mjs, calculados pelo motor. Uso, na pasta motor: python ../web/testes/apoio/gerar-explica-grafico.py"""
import json
from pathlib import Path

from mc_motor.calculo import calcular_formulas

CASOS = {
    "raiz": "de: -4\nate: 4\npontos: 41\ncurva: sqrt(x)", "raiz sem amostra em zero": "de: -4\nate: 4\npontos: 42\ncurva: sqrt(x)", "raiz toda vazia": "de: -4\nate: -1\npontos: 11\ncurva: sqrt(x)",
    "ln com nome": "de: -4\nate: 4\npontos: 41\ncurva: ln(x)\nnome: logaritmo", "raiz no meio": "de: -3\nate: 3\npontos: 61\ncurva: sqrt(x^2-1)", "arco seno": "de: -2\nate: 2\npontos: 41\ncurva: asin(x)",
    "polo": "de: -4\nate: 4\npontos: 41\ncurva: 1/x", "sem valor nenhum": "de: 0\nate: 4\npontos: 21\ncurva: 1/0", "escala log": "de: -3\nate: 3\npontos: 31\ncurva: x\nescala_y: log",
    "log toda vazia": "de: -3\nate: -1\npontos: 11\ncurva: x\nescala_y: log", "cortada": "de: 0\nate: 10\npontos: 21\ncurva: x^2\ny_max: 20", "fora do quadro": "de: 0\nate: 10\npontos: 21\ncurva: x^2\ny_min: 200\ny_max: 300",
    "atravessa": "de: 0\nate: 10\npontos: 3\ncurva: 100*x\ny_min: 200\ny_max: 300", "nome desconhecido": "de: -4\nate: 4\npontos: 11\ncurva: q*x", "duas curvas": "de: -4\nate: 4\npontos: 41\ncurva: sqrt(x)\ncurva: x",
    "duas vazias": "de: -4\nate: 4\npontos: 41\ncurva: sqrt(x)\ncurva: ln(x)", "função da folha": "de: -4\nate: 4\npontos: 41\ncurva: f(x)", "incerta": "de: -4\nate: 4\npontos: 41\ncurva: x!",
    "milímetro": "de: -4 [mm]\nate: 4 [mm]\npontos: 41\ncurva: sqrt(x)\nunidade_x: mm", "vazio estreito": "de: -0,5\nate: 10\npontos: 106\ncurva: sqrt(x)", "inteira": "de: -4\nate: 4\npontos: 41\ncurva: x^2",
    "ao contrário": "de: 4\nate: -4\npontos: 41\ncurva: sqrt(x)", "paramétrica": "de: -4\nate: 4\npontos: 41\ncurva: (sqrt(x); x)",
}
saida = {}
for nome, texto in CASOS.items():
    r = calcular_formulas([("f", "f(t) := sqrt(t-1)"), ("g", "variavel: x\n" + texto, "grafico")])[1]
    assert r.grafico and not r.erro, (nome, r.erro)
    saida[nome] = r.grafico
Path(__file__).with_name("explica-grafico.json").write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")).replace('"},"', '"},\n"') + "\n", encoding="utf-8", newline="\n")
