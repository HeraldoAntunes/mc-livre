# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""As contas de contas.txt com o campo V em branco, no motor de outra versão. O esperado é nenhuma linha "SAIU". Uso: LEIA-ME.md."""
from pathlib import Path

from mc_motor import VERSAO
from mc_motor.calculo import calcular_formulas

contas = [t for t in Path(__file__).with_name("contas.txt").read_text(encoding="utf-8").splitlines() if t and not t.startswith("#")]
for unidade in ("", " [kg]"):
    r = calcular_formulas([("a", "V := 5"), ("b", 'V := "falta preencher" * 1' + unidade), *((str(k), t) for k, t in enumerate(contas))])
    saiu = [(t, q.valor) for t, q in zip(contas, r[2:]) if q.valor is not None or (not (q.erro or q.aviso) and t.endswith("="))]
    print(VERSAO, f"branco{unidade}:", len(contas), "contas,", len(saiu), "com valor", *(f"\n  SAIU {t} {v}" for t, v in saiu))
