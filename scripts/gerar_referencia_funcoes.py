# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Gera tests/referencia/funcoes.csv: expressão, valor esperado com 30 algarismos, tolerância e
fonte. O oráculo é o mpmath com 50 dígitos (ou o valor exato); nunca o próprio motor.
Uso: motor\\.venv\\Scripts\\python.exe -I scripts\\gerar_referencia_funcoes.py"""
from pathlib import Path

import mpmath as m

m.mp.dps = 50
MEIO = m.mpf(1) / 2
EXATO = "valor exato"
MP = "mpmath 1.3.0, 50 dígitos"
ARRED = "mpmath 1.3.0 (ceil e floor, e round com empate para longe do zero)"


def arred(x, casas=0):
    """Arredondamento com empate para longe do zero, a regra do motor: sinal(x)·⌊|x|·10^c + 1/2⌋ / 10^c."""
    x, escala = m.mpf(x), m.mpf(10) ** casas
    return m.sign(x) * m.floor(abs(x) * escala + MEIO) / escala


CASOS = [
    # aritmética e potência
    ("2^10", 1024, EXATO), ("2^0,5", m.sqrt(2), MP), ("(4)^(1/2)", 2, EXATO), ("2^(-3)", m.mpf(1) / 8, EXATO),
    ("sqrt(2) * sqrt(2)", 2, EXATO), ("root(27; 3)", 3, EXATO), ("root(-8; 3)", -2, EXATO), ("5!", 120, EXATO),
    ("0!", 1, EXATO), ("20!", m.factorial(20), EXATO), ("1e20 + 1 - 1e20", 1, EXATO), ("0,1 + 0,2", m.mpf(3) / 10, EXATO),
    # trigonométricas e inversas
    ("sin(1)", m.sin(1), MP), ("cos(2)", m.cos(2), MP), ("tan(0,5)", m.tan(MEIO), MP), ("cot(1)", m.cot(1), MP),
    ("sec(1)", m.sec(1), MP), ("csc(1)", m.csc(1), MP), ("sin(30°)", MEIO, EXATO), ("sin(90°)", 1, EXATO),
    ("cos(π)", -1, EXATO), ("tan(45°)", 1, EXATO), ("cos(60°)", MEIO, EXATO), ("sin(π/4)", m.sqrt(2) / 2, MP),
    ("asin(0,5)", m.pi / 6, MP), ("acos(0,5)", m.pi / 3, MP), ("atan(1)", m.pi / 4, MP), ("acot(2)", m.acot(2), MP),
    ("atan2(1; -1)", 3 * m.pi / 4, MP), ("atan2(-1; -1)", -3 * m.pi / 4, MP), ("atan2(0; -1)", m.pi, MP),
    ("asec(2)", m.asec(2), MP), ("acsc(2)", m.acsc(2), MP),
    # hiperbólicas e inversas
    ("sinh(1)", m.sinh(1), MP), ("cosh(1)", m.cosh(1), MP), ("tanh(1)", m.tanh(1), MP), ("coth(2)", m.coth(2), MP),
    ("sech(1)", m.sech(1), MP), ("csch(1)", m.csch(1), MP), ("asinh(2)", m.asinh(2), MP), ("acosh(2)", m.acosh(2), MP),
    ("atanh(0,5)", m.atanh(MEIO), MP), ("acoth(2)", m.acoth(2), MP),
    # log e exponencial
    ("ln(10)", m.log(10), MP), ("log(1000)", 3, EXATO), ("log(8; 2)", 3, EXATO), ("log(10; 3)", m.log(10, 3), MP),
    ("exp(1)", m.e, MP), ("exp(-2,5)", m.exp(-2.5), MP), ("ln(exp(3))", 3, EXATO),
    # arredondamento
    ("round(2,5)", 3, EXATO), ("round(-2,5)", -3, EXATO), ("round(2,675; 2)", m.mpf("2.68"), EXATO),
    ("floor(-2,5)", -3, EXATO), ("ceil(-2,5)", -2, EXATO), ("trunc(-2,7)", -2, EXATO), ("mod(7; 3)", 1, EXATO),
    ("mod(-7; 3)", 2, EXATO), ("mod(7; -3)", -2, EXATO), ("abs(-3,5)", m.mpf("3.5"), EXATO), ("sign(-2)", -1, EXATO),
    ("ceil(3,2)", m.ceil(m.mpf("3.2")), ARRED), ("ceil(-3,2)", m.ceil(m.mpf("-3.2")), ARRED),
    ("ceil(-0,5)", m.ceil(m.mpf("-0.5")), ARRED), ("ceil(7)", m.ceil(7), ARRED),
    ("floor(3,8)", m.floor(m.mpf("3.8")), ARRED), ("floor(-3,2)", m.floor(m.mpf("-3.2")), ARRED),
    ("floor(0,999)", m.floor(m.mpf("0.999")), ARRED),
    ("round(3,5)", arred("3.5"), ARRED), ("round(-4,5)", arred("-4.5"), ARRED), ("round(0,49)", arred("0.49"), ARRED),
    ("round(-1,25; 1)", arred("-1.25", 1), ARRED),
    # agregados, Σ e Π
    ("max(1; 5; 3)", 5, EXATO), ("min(4; -2; 0)", -2, EXATO), ("sum(i; 1; 100; i)", 5050, EXATO),
    ("sum(i; 1; 10; 1/i)", sum(m.mpf(1) / i for i in range(1, 11)), EXATO), ("prod(k; 1; 5; k)", 120, EXATO),
    ("sum(i; 3; 1; i)", 0, "valor exato (soma vazia)"), ("prod(i; 3; 1; i)", 1, "valor exato (produto vazio)"),
    # teoria dos números, combinatória, conversões e especiais
    ("mdc(12; 18)", 6, EXATO), ("mdc(48; 36; 120)", 12, EXATO), ("mdc(-12; 18)", 6, EXATO), ("mmc(4; 6)", 12, EXATO),
    ("mmc(2; 3; 4)", 12, EXATO), ("gcd(17; 5)", 1, EXATO), ("lcm(21; 6)", 42, EXATO),
    ("div(7; 2)", 3, EXATO), ("div(-7; 3)", -3, "valor exato (fecha com o mod: -7 = 3·(-3) + 2)"),
    ("div(7,5; 2,5)", 3, EXATO), ("hypot(3; 4)", 5, EXATO), ("hypot(1; 1)", m.sqrt(2), MP),
    ("mround(7,5; 5)", 10, "valor exato (empate para longe do zero)"), ("mround(-7,5; 5)", -10, EXATO),
    ("mround(12; 5)", 10, EXATO), ("mround(1,234; 0,05)", m.mpf("1.25"), EXATO),
    ("nCr(5; 2)", 10, EXATO), ("nCr(52; 5)", 2598960, EXATO), ("comb(10; 0)", 1, EXATO), ("nCr(6; 6)", 1, EXATO),
    ("nPr(5; 2)", 20, EXATO), ("arranjo(10; 3)", 720, EXATO), ("nPr(4; 0)", 1, EXATO),
    ("log10(1000)", 3, EXATO), ("log10(2)", m.log10(2), MP), ("log2(8)", 3, EXATO), ("log2(10)", m.log(10, 2), MP),
    ("graus(π)", 180, EXATO), ("graus(1)", 180 / m.pi, MP), ("rad(180)", m.pi, MP), ("rad(30)", m.pi / 6, MP),
    ("Γ(5)", 24, EXATO), ("gama(0,5)", m.sqrt(m.pi), MP), ("gamma(2,5)", m.gamma(m.mpf("2.5")), MP),
    ("Γ(-1,5)", m.gamma(m.mpf("-1.5")), MP), ("Γ(0,1)", m.gamma(m.mpf("0.1")), MP),
    ("erf(1)", m.erf(1), MP), ("erf(-0,5)", m.erf(-MEIO), MP), ("erf(0)", 0, EXATO), ("erf(3)", m.erf(3), MP),
    ("erfc(1)", m.erfc(1), MP), ("erfc(3)", m.erfc(3), MP), ("erfc(-1)", m.erfc(-1), MP),
    ("J0(1)", m.besselj(0, 1), MP), ("J0(2,404825557695773)", m.besselj(0, m.mpf("2.404825557695773")), MP),
    ("J1(2,5)", m.besselj(1, m.mpf("2.5")), MP), ("Jn(3; 4)", m.besselj(3, 4), MP), ("Jn(0; 10)", m.besselj(0, 10), MP),
    ("Y0(1)", m.bessely(0, 1), MP), ("Y1(2,5)", m.bessely(1, m.mpf("2.5")), MP), ("Yn(2; 3)", m.bessely(2, 3), MP),
    ("Yn(5; 10)", m.bessely(5, 10), MP),
    # números grandes e pequenos
    ("1e308 * 10", m.mpf("1e309"), EXATO), ("1e-320", m.mpf("1e-320"), EXATO),
]


def main():
    linhas = ["# MC Livre: casos de referência das funções. Gerado por scripts/gerar_referencia_funcoes.py.",
              "# Tolerância do A05: |calculado − referência| ≤ max(1e-12·|referência|, 1e-15).",
              "expressao;esperado;fonte"]
    for expr, valor, fonte in CASOS:
        linhas.append(f"{expr};{m.nstr(m.mpf(valor), 30, strip_zeros=True)};{fonte}")
    destino = Path(__file__).resolve().parent.parent / "tests" / "referencia" / "funcoes.csv"
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
    print(destino, len(CASOS), "casos")


if __name__ == "__main__":
    main()
