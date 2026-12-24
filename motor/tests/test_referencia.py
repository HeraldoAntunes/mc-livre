# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""conferência de correção.

Duas rodadas dos mesmos casos (12.1, item 4): pelo código do motor (rápida) e pela linha de comando
`mc-motor calcular`, que é o que o pacote usa. Casos e fontes em tests/referencia/funcoes.csv; bordas obrigatórias
(12.1, item 6) abaixo.
"""
import json
import subprocess
import sys
from pathlib import Path

import mpmath
import pytest

from mc_motor import linear as L
from mc_motor.calculo import Ambiente, avaliar, calcular_formulas

REF = Path(__file__).resolve().parents[2] / "tests" / "referencia" / "funcoes.csv"


def _casos():
    linhas = [l for l in REF.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")][1:]
    return [tuple(l.rsplit(";", 2)) for l in linhas]  # a expressão pode ter ";" entre argumentos


def _perto(calculado, referencia) -> bool:
    c, r = mpmath.mpf(str(calculado)), mpmath.mpf(str(referencia))
    return abs(c - r) <= max(mpmath.mpf("1e-12") * abs(r), mpmath.mpf("1e-15"))


def test_arquivo_de_casos():
    casos = _casos()
    assert len(casos) >= 80
    assert all(fonte for _e, _v, fonte in casos)


@pytest.mark.parametrize("expressao, esperado, fonte", _casos(), ids=[c[0] for c in _casos()])
def test_rodada_1_pelo_codigo(expressao, esperado, fonte):
    valor = avaliar(L.ler_expressao(expressao), Ambiente()).evalf(30)
    assert _perto(valor, esperado), f"{expressao}: {valor} ≠ {esperado} ({fonte})"


def test_rodada_2_pela_linha_de_comando(tmp_path):
    casos = _casos()
    blocos = "".join(f"::: formula {{id=c{i} x=20 y={20 + 10 * i}}}\n{e} =\n:::\n\n" for i, (e, _v, _f) in enumerate(casos))
    arquivo = tmp_path / "referencia.mcl"
    arquivo.write_text("mc-livre 1\ntitulo: conferência F6b (sintético)\n\n" + blocos, encoding="utf-8")
    p = subprocess.run([sys.executable, "-m", "mc_motor", "calcular", str(arquivo)], capture_output=True,
                       cwd=Path(__file__).resolve().parents[1])
    assert p.returncode == 0, p.stderr.decode()
    dados = json.loads(p.stdout.decode("utf-8"))
    assert dados["erros"] == 0 and dados["avisos"] == 0
    por_id = {b["id"]: b for b in dados["blocos"]}
    falhas = [e for i, (e, v, _f) in enumerate(casos) if not _perto(por_id[f"c{i}"]["preciso"], v)]
    assert falhas == []


# ---------- bordas obrigatórias (item 6) ----------
# o resultado complexo passou a ser aceito; antes, esses casos davam erro.
# Os valores conferem com o mpmath em tests/test_lote_grande_tipos.py.


@pytest.mark.parametrize("texto, valor, erro, aviso", [
    ("1 [V] + 1 [A] =", None, None, "unidades que não combinam: V + A"),
    ("sin(2 [m]) =", None, None, "sin pede número sem unidade"),
    ("ln(5 [V]) =", None, None, "ln pede número sem unidade"),
    ("sin(90°) =", "1", None, None), ("cos(π [rad]) =", "-1", None, None),
    ("sqrt(-4) =", "2i", None, None), ("ln(0) =", None, "o resultado não é um número finito", None),
    ("ln(-1) =", "3,141592654i", None, None), ("asin(2) =", "1,570796327 - 1,316957897i", None, None),
    ("1/0 =", None, "divisão por zero", None), ("0^0 =", None, "0^0 não tem valor definido", None),
    ("tan(90°) =", None, "o resultado não é um número finito", None),
    ("1e308 * 10 =", "1e309", None, None), ("1e-320 =", "1e-320", None, None),
    ("1e20 + 1 - 1e20 =", "1", None, None),
    ("round(0,5) =", "1", None, None), ("round(-2,5) =", "-3", None, None), ("round(2,5) =", "3", None, None),
    ("20 [°C] + 5 [K] =", "25", None, None), ("2 * (20 [°C]) =", "586,3", None,
                                              "temperatura em °C convertida para kelvin"),
    ("2,5 + 0,5 =", "3", None, None), ("max(1; 2,5) =", "2,5", None, None), ("2.5 + 1 =", "3,5", None, None),
    ("(-8)^(1/3) =", "1 + 1,732050808i", None, None), ("root(-8; 3) =", "-2", None, None),
    ("2,5! =", None, "fatorial só de número inteiro e não negativo", None),
    ("acosh(0,5) =", "1,047197551i", None, None), ("atanh(1) =", None, "o resultado não é um número finito", None),
    # K01 rejeita a base antes da divisão. Continua obrigatório não devolver número.
    ("log(5; 1) =", None, "A base do logaritmo deve ser finita e diferente de 0 e de 1. Confira o segundo argumento.", None),
    ("(2 [m])^2 =", "4", None, None), ("(4 [m^2])^0,5 =", "2", None, None),
])
def test_bordas_obrigatorias(texto, valor, erro, aviso):
    r = calcular_formulas([("b", texto)])[0]
    assert (r.valor, r.erro, r.aviso) == (valor, erro, aviso), texto


def test_propriedades_com_valores_sorteados():
    # sin² + cos² = 1 e ida e volta de logaritmo e exponencial, com semente fixa
    import random
    sorteio = random.Random(2026)
    for _ in range(50):
        x = f"{sorteio.uniform(-50, 50):.6f}".replace(".", ",")
        assert _perto(avaliar(L.ler_expressao(f"sin({x})^2 + cos({x})^2"), Ambiente()).evalf(30), 1)
        y = f"{sorteio.uniform(0.001, 1000):.6f}".replace(".", ",")
        valor = avaliar(L.ler_expressao(f"exp(ln({y}))"), Ambiente()).evalf(30)
        assert _perto(valor, y.replace(",", "."))
