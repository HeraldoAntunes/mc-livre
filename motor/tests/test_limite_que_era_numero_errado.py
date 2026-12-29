# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Contas que saíam com um número errado, ou certo com uma leitura que ninguém queria, sem aviso: agora saem certas, recusam ou avisam."""
import pytest

from mc_motor.calculo import calcular_formulas
from mc_motor.cli import calcular_regioes_latex


def _um(*linhas):
    return calcular_formulas([(str(k), x) for k, x in enumerate(linhas)])[-1]


def test_a_onda_pequena_somada_a_grande():
    """∫ de |sen x| em 0..2π é 4, e de |sen 2x| também: 1000·4 + 0,0001·4 = 4000,0004 = 10000001/2500. Saía 4000,0002."""
    assert _um("integral(1000*abs(sen(x)) + 0,0001*abs(sen(2*x)); x; 0; 2*π) →").valor == "10000001 / 2500"
    assert _um("integral(3 + abs(sen(x)) + abs(cos(3*x)); x; 0; 2*π) →").valor in ("6 * π + 8", "8 + 6 * π")  # 3·2π + 4 + 4


@pytest.mark.parametrize("conta", ["derivada(acos(x)^2; x; 1) =", "derivada(asin(x)^2; x; -1) =", "derivada(acos(2*x)^2; x; 1/2) ="])
def test_a_derivada_na_borda_recusa(conta):
    r = _um(conta)
    assert r.valor is None and "borda do arco seno" in r.erro


def test_a_borda_dentro_de_uma_funcao_da_folha_e_o_ponto_de_dentro():
    assert "borda do arco seno" in _um("f(x) := acos(x)^2", "derivada(f(x); x; 1) =").erro
    assert _um("derivada(acos(x)^2; x; 1/2) =").valor == "-2,418399152"  # −2·acos(1/2)/√(3/4) = −(2π/3)/0,8660254 = −2,4184
    assert _um("derivada(acos(1)*x; x; 1) =").valor == "0"  # o arco não depende de x


def test_a_potencia_de_base_zero_na_integral():
    assert "potência de base zero" in _um("derivada(integral(0^((t - 1)^2); t; 0; x); x; 1) =").erro
    assert _um("derivada(integral(t^2; t; 0; x); x; 2) =").valor == "4"


@pytest.mark.parametrize("linhas, avisa", [
    (["f := 60 [Hz]", "ω := 2*π*f", "ω = [Hz]"], True), (["L := 1 [H]", "C := 1 [F]", "sqrt(1/(L*C)) = [Hz]"], True), (["k := 100 [N/m]", "m := 4 [kg]", "ω := raiz(k/m)", "ω = [Hz]"], True),
    (["f := 60 [Hz]", "ω := 2*π*f", "ω/(2*π) = [Hz]"], False), (["L := 1 [H]", "C := 1 [F]", "1/(2*π*sqrt(L*C)) = [Hz]"], False), (["1/(0,02 [s]) = [Hz]"], False),
    (["F := 100 [N]", "μ := 0,01 [kg/m]", "L := 0,5 [m]", "f := 1/(2*L)*sqrt(F/μ)", "f = [Hz]"], False), (["E := 200 [GPa]", "I := 100 [cm^4]", "μ := 10 [kg/m]", "L := 2 [m]", "π/(2*L^2)*sqrt(E*I/μ) = [Hz]"], False),
    (["k := 100 [N/m]", "m := 4 [kg]", "0,159*sqrt(k/m) = [Hz]"], False), (["k := 100 [N/m]", "m := 4 [kg]", "(k/m)^(1/2) = [Hz]"], True), (["f := 60 [Hz]", "2*f = [kHz]"], False), (["f := 60 [Hz]", "ω := 2*π*f", "ω = [rad/s]"], False)])
def test_o_resultado_em_hz_de_uma_velocidade_angular_avisa(linhas, avisa):
    r = _um(*linhas)
    assert r.valor is not None and ("sem o 2π" in (r.aviso or "")) is avisa, r


def test_a_faixa_solta_na_soma_avisa():
    r = _um("soma(0; 0,5..2) =")
    assert r.valor == "2" and "soma((0; 0,5..2))" in r.aviso
    assert (_um("soma((0; 0,5..2)) =").valor, _um("soma((0; 0,5..2)) =").aviso) == ("5", None)  # 0 + 0,5 + 1 + 1,5 + 2
    assert _um("soma(1; 2; 3) =").aviso is None and _um("soma(1..4) =").aviso is None


def test_o_grau_seguido_de_numero():
    def tela(x):
        b, = calcular_regioes_latex([{"id": "a", "x": 1, "y": 1, "latex": x}], None)["blocos"]
        return b["valor"], b["erro"]
    for x in (r"\sin\left(45\degree30\right)=", "45°30="):
        valor, erro = tela(x)
        assert valor is None and "45° + (30/60)°" in erro and "45° * 30" in erro
    assert tela(r"\sin\left(45\degree+\left(30/60\right)\degree\right)=")[0] == "0,7132504492"  # sen 45,5°
    assert tela(r"2\cdot30\degree=")[1] is None and tela(r"45\degree\cdot30=")[1] is None


def test_os_exemplos_do_programa_nao_saem_com_o_aviso_de_hz():
    from pathlib import Path

    from mc_motor.arquivo import ler_texto
    from mc_motor.cli import calcular_memorial
    raiz = Path(__file__).resolve().parents[2]
    folhas = [p for d in ("docs/exemplos", "motor/exemplos", "web/modelos") for p in sorted((raiz / d).glob("*.mcl")) if "Hz" in p.read_text(encoding="utf-8")]
    assert any(p.name == "placa-vibracao.mcl" for p in folhas)
    for p in folhas:
        assert not [b["aviso"] for b in calcular_memorial(ler_texto(p.read_text(encoding="utf-8")), None)["blocos"] if "sem o 2π" in (b["aviso"] or "")], p.name
