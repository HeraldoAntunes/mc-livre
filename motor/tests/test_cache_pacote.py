# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A data uniforme do portátil não deve invalidar o cache do motor na abertura."""
import importlib.util
import os
import subprocess
import sys

from empacotar import montar_embutido


def test_reutiliza_o_cache_depois_da_troca_de_data_e_confere_a_fonte(tmp_path):
    fonte = tmp_path / "prova.py"
    fonte.write_text("v = 42\n", encoding="ascii")
    montar_embutido.compilar(sys.executable, tmp_path)
    pyc, = tmp_path.glob("__pycache__/prova.*.pyc")
    dados = pyc.read_bytes()
    assert int.from_bytes(dados[4:8], "little") == 3  # PEP 552, hash com conferência da fonte
    assert dados[8:16] == importlib.util.source_hash(fonte.read_bytes())
    instante = 946684800
    os.utime(fonte, (instante, instante))
    os.utime(pyc, (instante, instante))

    def consultar():
        return subprocess.check_output([sys.executable, "-c", "import sys; sys.path.insert(0, ''); import prova; print(prova.v)"],
                                       cwd=tmp_path, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).strip()

    assert consultar() == b"42"
    assert pyc.stat().st_mtime == instante
    fonte.write_text("v = 43\n", encoding="ascii")
    os.utime(fonte, (instante, instante))
    assert consultar() == b"43"
