# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Os nomes que o motor conhece, para a digitação (web/src/nomes.json). Uso, na pasta motor: python ../web/gerar-nomes.py. tests/test_ponte.py confere que está em dia."""
import json
from pathlib import Path

from mc_motor import calculo as C, catalogo, estatistica as E, textos as T, unidades as U


def nomes() -> dict:
    funcoes = {*catalogo.FUNCOES, *C.FUNCOES_PRONTAS, *C.APELIDOS, *E.APELIDOS, *T.APELIDOS, *C.FUNCOES_ESPECIAIS, *C.SO_SIMBOLICAS}
    return {"funcoes": sorted(n for n in funcoes if n.isidentifier() and len(n) > 1), "constantes": sorted(U.CONSTANTES_FISICAS),
            "palavras": ["ou", "xor", "não", "and", "or", "not"],
            "unidades": sorted(U.UNIDADES), "prefixos": sorted(U.PREFIXOS),
            "com_prefixo": sorted(n for n, (_, _, aceita) in U.UNIDADES.items() if aceita)}


if __name__ == "__main__":
    Path(__file__).with_name("src").joinpath("nomes.json").write_text(json.dumps(nomes(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
