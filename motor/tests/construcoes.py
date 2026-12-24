# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A tabela das construções da tela: cada bloco do editor seguido de cada coisa que pode vir depois dele.

O valor certo sai daqui, por conta feita à parte no mpmath: nada passa pelo motor. Um valor é (número, expoente do metro). Três blocos têm corpo aberto (Σ, d/dx e lim), e o que vem depois
entra no corpo, como se lê na tela; o sinal de menos fica por fora do que vem depois (−3² é −9)."""
import re

import mpmath as mp

UNID = "\\left\\lbrack m\\right\\rbrack "
X = 4  # x := 4 e v := [6 | 2] na folha
FOLHA = [("x", "x:=4"), ("v", "v:=\\begin{bmatrix}6\\\\2\\end{bmatrix}"), ("M", "M:=\\begin{bmatrix}6&2\\\\1&3\\end{bmatrix}"), ("f", "f\\left(t\\right):=t+2")]


letra = [mp.mpf(X)]  # quanto vale x neste ponto da conta


class Recusa(Exception):
    """A conta não tem resposta: fatorial de metro, metro no expoente."""


def num(a, b=0):
    return mp.mpmathify(a), b


def vezes(a, b):
    return a[0] * b[0], a[1] + b[1]


def sobre(a, b):
    return a[0] / b[0], a[1] - b[1]


def mais(a, b):
    if a[1] != b[1]:
        raise Recusa
    return a[0] + b[0], a[1]


def fatorial(a):
    if a[1] or mp.im(a[0]) or a[0] < 0 or a[0] != int(a[0]):
        raise Recusa
    return num(mp.factorial(a[0]))


def elevado(n, d=1):
    def faz(a):
        return mp.power(a[0], mp.mpf(n) / d), a[1] * mp.mpf(n) / d  # raiz de negativo é complexa, como no programa
    return faz


# nome: (LaTeX, valor). Nos blocos de corpo aberto o valor é uma função do que vem depois.
def fixo(a, b=0):
    return lambda s: s(num(a, b))


BLOCOS = {
    "número": ("6", fixo(6)), "letra": ("x", fixo(X)), "fração": ("\\frac{6}{2}", fixo(3)), "fração sem chaves": ("\\frac62", fixo(3)), "fração quebrada": ("\\frac{3}{2}", fixo(mp.mpf(3) / 2)),
    "fração na fração, em cima": ("\\frac{\\frac{12}{2}}{3}", fixo(2)), "fração na fração, embaixo": ("\\frac{6}{\\frac{4}{2}}", fixo(3)), "fração com soma": ("\\frac{x+2}{3-1}", fixo(3)),
    "fração negativa em cima": ("\\frac{-6}{2}", fixo(-3)), "raiz": ("\\sqrt{16}", fixo(4)), "raiz de fração": ("\\sqrt{\\frac{8}{2}}", fixo(2)), "raiz de ordem 3": ("\\sqrt[3]{8}", fixo(2)),
    "potência": ("2^{2}", fixo(4)), "potência sem chaves": ("2^2", fixo(4)), "expoente fração": ("4^{\\frac{2}{4}}", fixo(2)), "expoente negativo": ("2^{-1}", fixo(mp.mpf(1) / 2)), "fração ao quadrado": ("\\left(\\frac{4}{2}\\right)^{2}", fixo(4)),
    "menos número": ("-3", lambda s: vezes(num(-1), s(num(3)))), "menos fração": ("-\\frac{6}{2}", lambda s: vezes(num(-1), s(num(3)))), "parênteses com soma": ("\\left(1+2\\right)", fixo(3)),
    "parênteses com fração": ("\\left(\\frac{6}{2}\\right)", fixo(3)), "parênteses com menos": ("\\left(-3\\right)", fixo(-3)), "módulo": ("\\left|-3\\right|", fixo(3)), "módulo de fração": ("\\left|\\frac{-6}{2}\\right|", fixo(3)),
    "função": ("\\exp\\left(0\\right)", fixo(1)), "função por extenso": ("\\operatorname{max}\\left(2;3\\right)", fixo(3)), "função da folha": ("f\\left(1\\right)", fixo(3)), "elemento de vetor": ("v_{\\left\\lbrack 1\\right\\rbrack }", fixo(6)),
    "elemento de matriz": ("M_{\\left\\lbrack 2;2\\right\\rbrack }", fixo(3)), "fatorial": ("3!", fixo(6)), "com unidade": ("6" + UNID, fixo(6, 1)), "fração com unidade": ("\\frac{6" + UNID + "}{2}", fixo(3, 1)), "porcento": ("50\\%", fixo(mp.mpf(1) / 2)),
    "integral": ("\\int_{0}^{2}2t\\,\\mathrm{d}t", fixo(4)), "integral de fração": ("\\int_{0}^{2}\\frac{t}{2}\\,\\mathrm{d}t", fixo(1)),
    "somatório": ("\\sum_{k=1}^{3}k", lambda s: soma(s, (1, 2, 3))), "somatório de fração": ("\\sum_{k=1}^{2}\\frac{6}{k}", lambda s: soma(s, (6, 3))), "produtório": ("\\prod_{k=1}^{3}k", lambda s: produto(s, (1, 2, 3))),
    "derivada": ("\\frac{\\mathrm{d}}{\\mathrm{d}x}x", lambda s: derivada(s, lambda t: t, X)), "derivada de fração": ("\\frac{\\mathrm{d}}{\\mathrm{d}x}\\frac{x}{2}", lambda s: derivada(s, lambda t: t / 2, X)), "limite": ("\\lim_{x\\to 3}x", lambda s: com_x(3, lambda v: s(num(v)))),
}
ABERTOS = ("somatório", "somatório de fração", "produtório", "derivada", "derivada de fração", "limite")


def com_x(x, conta):
    letra[0] = mp.mpmathify(x)
    try:
        return conta(letra[0])
    finally:
        letra[0] = mp.mpf(X)


def soma(s, termos):
    total = None
    for t in termos:
        total = s(num(t)) if total is None else mais(total, s(num(t)))
    return total


def produto(s, termos):
    total = num(1)
    for t in termos:
        total = vezes(total, s(num(t)))
    return total


def derivada(s, f, em):
    """d/dx: a letra x de dentro do corpo anda junto, seja do bloco, seja do que veio depois."""
    def corpo(t):
        return com_x(t, lambda v: s(num(f(v))))
    return mp.diff(lambda t: corpo(t)[0], em), corpo(mp.mpf(em))[1]


# nome: (LaTeX, o que faz com o valor, fica preso ao bloco?). Os presos entram no corpo aberto e ficam por dentro do sinal de menos; o produto também entra no corpo.
SEGUINTES = {
    "nada": ("", lambda a: a), "unidade": (UNID, lambda a: vezes(a, num(1, 1))), "%": ("\\%", lambda a: vezes(a, num(mp.mpf(1) / 100))), "°": ("\\degree ", lambda a: grau(a)), "° do teclado": ("^{\\circ}", lambda a: grau(a)),
    "fatorial": ("!", fatorial), "quadrado": ("^{2}", elevado(2)), "expoente sem chaves": ("^2", elevado(2)), "expoente negativo": ("^{-1}", elevado(-1)), "expoente fração": ("^{\\frac{1}{2}}", elevado(1, 2)),
    "letra": ("x", lambda a: vezes(a, (letra[0], 0))), "vezes letra": ("\\cdot x", lambda a: vezes(a, (letra[0], 0))), "vezes fração": ("\\cdot \\frac{3}{2}", lambda a: vezes(a, num(mp.mpf(3) / 2))), "outra fração": ("\\frac{3}{2}", lambda a: vezes(a, num(mp.mpf(3) / 2))),
    "parênteses": ("\\left(1+1\\right)", lambda a: vezes(a, num(2))), "raiz": ("\\sqrt{9}", lambda a: vezes(a, num(3))), "módulo": ("\\left|-2\\right|", lambda a: vezes(a, num(2))), "função": ("\\exp\\left(0\\right)", lambda a: a),
    "letra ao quadrado": ("x^{2}", lambda a: vezes(a, (letra[0] ** 2, 0))),
}
SUFIXOS = ("unidade", "%", "°", "° do teclado")
EXPOENTES = ("quadrado", "expoente sem chaves", "expoente negativo", "expoente fração")
PRESOS = ("unidade", "%", "°", "° do teclado", "fatorial", "quadrado", "expoente sem chaves", "expoente negativo", "expoente fração")
SOLTOS = {"mais": ("+2", lambda a: mais(a, num(2))), "menos fração": ("-\\frac{3}{2}", lambda a: mais(a, num(-mp.mpf(3) / 2))), "menos": ("-x", lambda a: mais(a, num(-X)))}  # ficam por fora de tudo


def grau(a):
    if a[1]:
        raise Recusa
    return a[0] * mp.pi / 180, 0


def certo(bloco, *seguintes):
    """O valor de `bloco` seguido de cada coisa, em ordem; None quando a conta não tem resposta."""
    if any(q in EXPOENTES and (p in SUFIXOS or p in ("com unidade", "porcento")) for p, q in zip((bloco, *seguintes), seguintes)):
        return None  # 5 [m]^2: 25 m² ou 5 m²? A tela recusa e ensina as duas escritas (decisão registrada na lista)
    dentro = [SEGUINTES[s][1] for s in seguintes if s in SEGUINTES]
    fora = [SOLTOS[s][1] for s in seguintes if s in SOLTOS]

    def aplicar(a):
        for f in dentro:
            a = f(a)
        return a
    try:
        v = BLOCOS[bloco][1](aplicar)
        for f in fora:
            v = f(v)
        return None if mp.isnan(v[0]) or mp.isinf(v[0]) else v
    except (Recusa, ZeroDivisionError):
        return None


def escrita(bloco, *seguintes) -> str | None:
    """O LaTeX, ou None se a tela não escreve isso: número colado em número, dois expoentes seguidos."""
    t = BLOCOS[bloco][0]
    for s in seguintes:
        novo = (SEGUINTES.get(s) or SOLTOS.get(s))[0]
        if s in EXPOENTES and termina_em_expoente(t.removesuffix("^{\\circ}")):
            return None
        t += novo
    return t


def termina_em_expoente(t) -> bool:
    if len(t) > 2 and t[-2] == "^":
        return True
    if not t.endswith("}"):
        return False
    fundo = 0
    for i in range(len(t) - 1, -1, -1):
        fundo += (t[i] == "}") - (t[i] == "{")
        if fundo == 0:
            return i > 0 and t[i - 1] == "^"
    return False


def lido(b: dict):
    """O que o motor respondeu, na forma da tabela; None se recusou."""
    if b["valor"] is None:
        return None
    m = re.fullmatch(r"(1/)?m(?:\^\(?(\d+)(?:/(\d+))?\)?)?", b["unidade"] or "") if b["unidade"] else None
    if b["unidade"] and not m:
        return "?", b["unidade"]
    grau_ = 0 if not m else (-1 if m[1] else 1) * mp.mpf(int(m[2] or 1)) / int(m[3] or 1)
    txt = b["valor"].replace(" ", "").replace(",", ".")
    return mp.mpmathify(complex(txt[:-1] + "j")) if txt.endswith("i") else mp.mpf(txt), grau_


def igual(a, b) -> bool:
    if a is None or b is None or a[0] == "?":
        return a is b
    return abs(a[1] - b[1]) < 1e-12 and abs(a[0] - b[0]) <= 1e-8 * max(abs(b[0]), mp.mpf(10) ** -30)


def tabela(pares: bool = True) -> list:
    """[(nome, LaTeX, valor certo ou None)]: cada bloco com cada seguinte, e com dois seguintes em seguida."""
    saida = []
    for b in BLOCOS:
        for s in (*SEGUINTES, *SOLTOS):
            saida.append((b, s))
        if pares:
            saida += [(b, p, q) for p in PRESOS for q in (*PRESOS, "letra", "vezes fração", "mais")]
    return [(" + ".join(c), escrita(*c), certo(*c)) for c in saida if escrita(*c) is not None]
