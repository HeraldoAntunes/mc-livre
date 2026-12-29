# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A recusa diz o motivo e ensina, com um exemplo curto. E todo exemplo que ela dá funciona."""
import re

import pytest

from mc_motor import calculo as C
from mc_motor import dicas
from mc_motor import linear as L
from mc_motor.latex import ler_latex


def mensagem(formula):
    r = C.calcular_formulas([("0", formula)])[-1]
    assert r.valor is None
    return r.erro or r.aviso


@pytest.mark.parametrize("formula, ensina", [
    ("max(1, 2) =", "ponto e vírgula: max(1; 2)"), ("f(x, y) := x+y", "ponto e vírgula"), ("[1, 2, 3] =", "[1; 2; 3]"), ("root(8) =", "root(x; n)"),
    ("3 kg =", "colchetes: 3 [kg]"), ("9,8 m/s^2 =", "colchetes: 3 [m]"), ("5 kN*m =", "colchetes: 3 [kN]"), ("2 [m/s2] =", "[m/s^2]"), ("[3 m] =", "3 [m]"), ("%5 =", "depois do número: 8%"),
    ("2 [Kg] =", "Use [kg]"), ("2 [hr] =", "Use [h]"), ("2 [seg] =", "Use [s]"), ("2**3 =", "2^3"), ("potencia(2;3) =", "2^3"), ("pow(2;3) =", "2^3"),
    ("seno(1) =", "Use sen(x)"), ("SEN(1) =", "Use sen(x)"), ("Sqrt(4) =", "Use sqrt(x)"), ("raizquadrada(4) =", "Use raiz(x)"), ("maximo(1;2) =", "Use max(a; b"), ("modulo(-3) =", "Use abs(x)"),
    ("sin 30 =", "sen(x)"), ("2x =", "2*x"), ("(2+3 =", "fechar um parêntese"), ("2+3) =", "fechado a mais"), ("√4 =", "raiz(4)"), ("a = 3", "a := 3")])
def test_a_recusa_ensina(formula, ensina):
    texto = mensagem(formula)
    assert ensina in texto and "—" not in texto and "\\" not in texto.split(". ")[-1], texto


@pytest.mark.parametrize("latex, ensina", [("integral\\left(x^2,x,0,1\\right)=", "max(1; 2)"), ("\\left[1,2,3\\right]=", "[1; 2; 3]"), ("\\%5=", "depois do número: 8%"), ("2\\cdot\\cdot3=", "entre dois sinais"),
                                           ("2\\left[m/s2\\right]=", "[m/s^2]"), ("a=3", "a := 3"), ("2**3=", "2^3")])
def test_a_formula_da_tela_ensina_igual(latex, ensina):
    with pytest.raises(L.ErroDeLeitura) as e:
        ler_latex(latex)
    assert ensina in str(e.value)


def test_o_numero_colado_na_unidade_na_tela():
    assert "3 [kg]" in mensagem("3 * kg =") and mensagem("m * 2 =") == "m ainda não foi definido acima"  # sem número na frente, é um nome


def test_os_exemplos_das_dicas_calculam():
    for texto in [d for *_, d in dicas._LEITURA]:
        for ex in re.findall(r"(max\(.*\)|2\^3|raiz\(4\)|3 \[m\]|8%|\[1; 2; 3\])$", texto):
            r = C.calcular_formulas([("0", ex + " =")])[-1]
            assert r.valor is not None, ex
    for certo in dicas._OUTROS_NOMES.values():
        assert dicas._exemplo(certo).startswith(certo + "("), certo
    for unidade in dicas._UNIDADES.values():
        assert unidade == "°" or C.calcular_formulas([("0", f"2 [{unidade}] =")])[-1].valor is not None, unidade


@pytest.mark.parametrize("unidade, ensina", [
    ("M", "[mol/L]"), ("mM", "[mmol/L]"), ("uM", "[μmol/L]"), ("G", "1 gauss é 0,0001 [T]"), ("kG", "Se é quilograma, use [kg]"), ("Nm", "[N*m]"), ("kNm", "[kN*m]"), ("Ns", "[N*s]"), ("tm", "[t*m]"), ("Vs", "[V*s]"),
    ("pol", "[in]"), ("ton", "[t]"), ("tf", "1000 [kgf]"), ("dia", "[d]"), ("cP", "[mPa*s]"), ("cSt", "[mm^2/s]"), ("mca", "9806,65 [Pa]"), ("mH2O", "9806,65 [Pa]"), ("mmH2O", "9,80665 [Pa]"), ("torr", "[mmHg]"), ("lux", "[lx]"),
    ("mph", "[mi/h]"), ("m²", "[m^2]"), ("cm³", "[cm^3]"), ("W/(m²*K)", "[m^2]"), ("ºC", "[°C]"), ("kN.m", "O produto leva *"), ("Cal", "[kcal]"), ("HP", "Use [hp]"), ("KG", "Use [kg]"), ("KPa", "Use [kPa]"), ("pa", "Use [Pa]"),
    ("BTU", "Use [Btu]"), ("j", "Use [J], se é joule"), ("k", "Use [K], se é kelvin"), ("ppm", None), ("Cs", None), ("tg", None), ("dG", None), ("xyz", None)])
def test_a_unidade_que_nao_existe(unidade, ensina):
    texto = mensagem(f"2 [{unidade}] =")
    assert ensina in texto if ensina else texto == f"unidade desconhecida: {unidade}", texto


def test_a_troca_de_caixa_nunca_sugere_outra_grandeza():
    """Todas as escritas de uma e de duas letras: a sugestão por troca de maiúscula é a mesma unidade, ou diz o nome dela."""
    import itertools
    import string
    aceitas = {f"[{u}]" for u in ("kg", "km", "kl", "ks", "mm", "cm", "kN", "mL")}
    from mc_motor import unidades as U
    vistas = 0
    for n in (1, 2):
        for w in map("".join, itertools.product(string.ascii_letters, repeat=n)):
            if dicas._unidade(w) or w in dicas._AVISOS_DE_UNIDADE or not (dica := dicas.da_unidade(w)) or "*" in dica:
                continue
            vistas += 1
            certa = re.search(r"\[(.+?)\]", dica)[1]
            assert "se é" in dica if n == 1 else (certa in U.UNIDADES and certa.lower() == w.lower()) or f"[{certa}]" in aceitas or certa == "k" + w[1:] and w[0] == "K" or certa in dicas._UNIDADES.values(), (w, dica)
    assert vistas > 40


@pytest.mark.parametrize("unidade", [r"m^{\frac{2}{s}}", r"\mathrm{m^{\frac{2}{s}}}", r"\mathrm{kg\cdot m^{2\cdot s}}", r"\mathrm{N\cdot m^{2\cdot K}}"])
def test_unidade_digitada_direto_ensina_a_sair_do_expoente(unidade):
    # [m^2/s] e [kg·m^2·s] digitados sem a seta: a barra e o ponto entram no expoente
    from mc_motor.cli import calcular_regioes_latex
    (b,) = calcular_regioes_latex([{"id": "a", "x": 20, "y": 20, "latex": rf"3\left\lbrack {unidade}\right\rbrack ="}], 20)["blocos"]
    assert "saia dele com a seta" in b["erro"] and "[m^2/s]" in b["erro"]
    assert [p["codigo"] for p in b["erro_partes"]] == ["linear.expoente_unidade_numero"]


def test_toda_unidade_citada_numa_dica_calcula():
    for dica in [*dicas._AVISOS_DE_UNIDADE.values(), dicas._COLUNA]:
        for conta in re.findall(r"(?:\([^()]*\)|[\d,]+)? ?\[[^\]]+\]", dica):
            conta = conta.strip()
            r = C.calcular_formulas([("0", (conta if conta[0] != "[" else "2 " + conta) + " =")])[-1]
            assert r.valor is not None, (dica, conta)
