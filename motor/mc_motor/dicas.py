# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A recusa ensina: depois do motivo, um exemplo curto de como se escreve. Só para os erros de quem está começando: ponto e vírgula entre os argumentos,
colchete na unidade, expoente e nome de função."""
from __future__ import annotations

import re
from functools import lru_cache

_LEITURA = (
    (re.compile(r"^não entendi o sinal ','|^sobrou ','"), "Separe os argumentos com ponto e vírgula: max(1; 2)"),
    (re.compile(r"^sobrou ',.*' na unidade"), "No vetor, separe com ponto e vírgula: [1; 2; 3]"),
    (re.compile(r"^sobrou '\d.*' na unidade"), "O expoente leva ^: [m/s^2]"),
    (re.compile(r"^não entendi a unidade '\d"), "O número fica fora do colchete: 3 [m]"),
    (re.compile(r"^(não esperava '%'|não conheço \\%|não esperava '\\+%')"), "A porcentagem vem depois do número: 8%"),
    (re.compile(r"^antes de := vem o nome a definir"), "Para dividir, use /: 10/2"),
    (re.compile(r"^não esperava '\*' aqui"), "Falta um número antes do *. A potência leva ^: 2^3"),
    (re.compile(r"^não esperava '=' aqui"), "Falta um número antes do ="),
    (re.compile(r"^não conheço \\(cdot|times|div)$"), "Falta um número entre dois sinais"),
    (re.compile(r"^esperava '\)'"), "Falta fechar um parêntese"),
    (re.compile(r"^sobrou '\)' no fim"), "Há um parêntese fechado a mais"),
    (re.compile(r"^não entendi o sinal '√'"), "A raiz é raiz(4)"),
)

# como outros programas, e quem escreve por extenso, chamam as funções
_OUTROS_NOMES = {
    "seno": "sen", "sine": "sen", "cosseno": "cos", "coseno": "cos", "cosine": "cos", "tangente": "tg", "tangent": "tg", "sqr": "raiz", "raizquadrada": "raiz",
    "raizq": "raiz", "squareroot": "raiz", "cbrt": "root", "raizcubica": "root", "logaritmo": "log", "maximo": "max", "máximo": "max", "maior": "max",
    "maximum": "max", "minimo": "min", "mínimo": "min", "menor": "min", "minimum": "min", "modulo": "abs", "módulo": "abs", "absoluto": "abs", "arredondar": "round",
    "arredonda": "round", "somatorio": "sum", "somatório": "sum", "soma": "sum", "somar": "sum", "produtorio": "prod", "produtório": "prod", "average": "media",
    "avg": "media", "mean": "media", "arcoseno": "arcsen", "arcocosseno": "arccos", "arcotangente": "arctg", "exponencial": "exp", "solve": "resolver", "resolve": "resolver",
    "diff": "derivada", "derivar": "derivada", "integrar": "integral", "int": "integral", "inv": "inversa", "determinante": "det", "resto": "mod",
}
_POTENCIAS = ("pow", "power", "potencia", "potência", "elevado")
_UNIDADES = {"hr": "h", "hrs": "h", "hora": "h", "horas": "h", "seg": "s", "segundo": "s", "segundos": "s", "sec": "s", "mts": "m", "mt": "m", "metro": "m", "metros": "m", "kgs": "kg",
             "quilo": "kg", "quilos": "kg", "gr": "g", "gramas": "g", "litro": "L", "litros": "L", "lt": "L", "minuto": "min", "minutos": "min", "hectare": "ha", "hectares": "ha", "ohm": "Ω", "ohms": "Ω", "volt": "V",
             "volts": "V", "watt": "W", "watts": "W", "newton": "N", "newtons": "N", "pascal": "Pa", "graus": "°", "amp": "A", "ampere": "A"}


# a escrita exata, e o que dizer: não existe no programa, ou uma letra trocada levaria a outra grandeza
_COLUNA = "O metro de coluna de água é 9806,65 [Pa], e o milímetro, 9,80665 [Pa]"
_MOLAR = "Para a concentração molar, use [{}mol/L]"
_AVISOS_DE_UNIDADE = {
    "M": _MOLAR.format(""), "mM": _MOLAR.format("m"), "uM": _MOLAR.format("μ"), "μM": _MOLAR.format("μ"), "µM": _MOLAR.format("μ"), "nM": _MOLAR.format("n"),
    "G": "Se é gauss, use [T]: 1 gauss é 0,0001 [T]", "mG": "Se é miligauss, use [T]: 1 miligauss é 0,0000001 [T]", "kG": "Se é quilograma, use [kg]. Se é quilogauss, 1 quilogauss é 0,1 [T]",
    "pol": "Use [in], a polegada", "pols": "Use [in], a polegada", "ton": "Use [t]", "tons": "Use [t]", "tf": "1 tf é 1000 [kgf]", "dia": "Use [d]", "dias": "Use [d]", "cP": "Use [mPa*s]", "cp": "Use [mPa*s]",
    "cSt": "Use [mm^2/s]", "cst": "Use [mm^2/s]", "mca": _COLUNA, "torr": "Use [mmHg]", "Torr": "Use [mmHg]", "mmhg": "Use [mmHg]", "lux": "Use [lx]", "mph": "Use [mi/h]", "ºC": "Use [°C]", "ºF": "Use [°F]", "º": "Use [°]",
    "Cal": "Use [cal]. A caloria dos alimentos é [kcal]", "PS": "Use [cv]", "Ps": "Use [cv]",
    # 1 rpm em rad/s já traz o 2π, e 2*π*n contaria duas vezes: a pessoa escolhe qual das duas quer
    "rpm": "Para 1750 rpm, escreva a velocidade angular, (1750*2*π/60) [rad/s], ou a frequência, (1750/60) [Hz]",
}
_PRODUTO = re.compile(r"^(k?N|MN|kgf|lbf|k?W|k?V|m?A|T|t)(cm|mm|m|s|h)$")
_SOBRESCRITO = str.maketrans("²³⁴", "234")


def da_unidade(nome: str) -> str | None:
    """O que dizer de uma unidade que não existe. Trocar maiúscula por minúscula só se sugere quando não vira outra grandeza: [Nm] não é [nm], e [M] não é [m]."""
    from . import catalogo
    from . import unidades as U
    if (aviso := _AVISOS_DE_UNIDADE.get(nome) or _AVISOS_DE_UNIDADE.get("rpm" if nome.lower() == "rpm" else "")):
        return aviso
    if nome[-1:] in "²³⁴" and _unidade(nome[:-1]):
        return f"O expoente leva ^: [{nome[:-1]}^{nome[-1].translate(_SOBRESCRITO)}]"
    if m := _PRODUTO.match(nome):
        return f"O produto leva o sinal: [{m[1]}*{m[2]}]"
    if certa := _UNIDADES.get(nome.lower()):
        return f"Use [{certa}]"
    if len(nome) == 1:
        certa = nome.swapcase()
        return f"Use [{certa}], se é {catalogo.NOMES_UNIDADES[certa][0]}" if certa in U.UNIDADES else None
    certa = next((u for u in U.UNIDADES if len(u) > 1 and u.lower() == nome.lower()), None)
    if certa is None and nome[0] == "K" and _unidade("k" + nome[1:]):  # Kg, Km, KPa
        certa = "k" + nome[1:]
    if certa is None and nome in ("KG", "KM", "MM", "CM", "KN", "ML"):
        certa = {"KG": "kg", "KM": "km", "MM": "mm", "CM": "cm", "KN": "kN", "ML": "mL"}[nome]
    return f"Use [{certa}]" if certa else None


def da_leitura(mensagem: str) -> str:
    if mensagem.startswith("sobrou '2O"):  # mH2O, mmH2O
        return f"{mensagem}. {_COLUNA}"
    if re.match(r"^sobrou '\.\w", mensagem):  # kN.m
        return f"{mensagem}. O produto leva *, como em [N*m]"
    if ". " in mensagem:
        return mensagem  # já leva a dica
    for forma, dica in _LEITURA:
        if forma.match(mensagem):
            return f"{mensagem}. {dica}"
    return mensagem


DIFERENTE = "o != é o fatorial e o sinal de igual, como em 5!=. Para comparar, use o ≠ do menu ou digite <>, como em a <> b"


def da_sobra(mensagem: str, antes: str, sobrou: str) -> str:
    """O que sobra no fim de uma fórmula que já estava completa."""
    if antes == "=":
        return f"{mensagem}. Para dar valor a um nome, use :=, como em a := 3"
    if antes and (antes[-1].isalnum() or antes in ")]") and re.match(r"[\w(]", sobrou):
        if _unidade(sobrou):
            return f"{mensagem}. A unidade leva colchetes: 3 [{sobrou}]"
        return f"{mensagem}. Falta um sinal, como em 2*x, ou o parêntese da função, como em sen(x)"
    return da_leitura(mensagem)


def nome_na_tela(nome: str) -> str:
    """O nome como se ensina: sen e tg, e não sin e tan."""
    return {"sin": "sen", "tan": "tg"}.get(nome, nome)


@lru_cache(maxsize=1)
def _de_um_argumento() -> frozenset:
    """As funções que se escrevem sem parênteses no caderno: sen 2x, ln x."""
    from . import calculo as C
    base = {n for n in ("sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh", "asin", "acos", "atan", "ln", "log", "exp", "sqrt")}
    return frozenset(base | {a for a, o in C.APELIDOS.items() if o in base})


def duas_leituras(uma: str, outra: str) -> str:
    return f"a função sem parênteses deixa dúvida. Escreva {uma} ou {outra}"


def funcao_colada(nome: str, resto: str, depois: str = "") -> str | None:
    """`sen 2x` chega do editor como o nome `sen2` e o x: o espaço não separa. A mensagem mostra as duas leituras, sen(2x) e sen(2)·x; só uma, se só há uma (sen30°).
    `depois` é o que vem de um sinal escrito: `sen 2·x`. O nome que é mesmo uma função (log2, atan2) fica."""
    from . import calculo as C
    from . import catalogo
    if nome in catalogo.FUNCOES or C.nome_oficial(nome) != nome or nome in C.FUNCOES_PRONTAS or nome in C.FUNCOES_ESPECIAIS:
        return None
    m = re.fullmatch(r"([^\W\d_]+?)(\d+)", nome)
    if not m or m[1] not in _de_um_argumento():
        return None
    f, n = m[1], m[2]
    if resto and resto != "°" and not resto[0].isdigit():
        fora = f"·{resto[:-1]}°" if resto.endswith("°") else f"·{resto}"
        return duas_leituras(f"{f}({n}{resto}{depois})", f"{f}({n}){fora}{depois}")
    if depois:
        return duas_leituras(f"{f}({n}{resto}{depois})", f"{f}({n}{resto}){depois}")
    return f"a função leva parênteses. Escreva {f}({n}{resto})"


def _unidade(nome: str) -> bool:
    from . import unidades as U
    if nome in U.UNIDADES:
        return True
    return nome[:1] in U.PREFIXOS and nome[1:] in U.UNIDADES and bool(U.UNIDADES[nome[1:]][2])


def _exemplo(nome: str) -> str:
    from . import calculo as C
    from . import catalogo
    uso = catalogo.FUNCOES.get(C.nome_oficial(nome))
    return "" if uso is None else re.sub(r"^\w+(?=\()", nome, re.split(r" ou |, ", uso[1])[0])


def da_conta(mensagem: str, no) -> str:
    """A dica de um erro que só aparece na conta: função, unidade ou nome que não existe, e quantidade de argumentos."""
    from . import calculo as C
    from . import linear as L
    m = re.match(r"^a função (\w+) não existe", mensagem)
    if m:
        nome = m.group(1)
        if nome.lower() in _POTENCIAS:
            return f"{mensagem}. A potência leva ^: 2^3"
        certo = _OUTROS_NOMES.get(nome.lower()) or next((n for n in (nome.lower(),) if _exemplo(n)), None)
        return f"{mensagem}. Use {_exemplo(certo)}" if certo and _exemplo(certo) else mensagem
    m = re.match(r"^unidade desconhecida: (\w+)$", mensagem)
    if m:
        dica = da_unidade(m.group(1))
        return f"{mensagem}. {dica}" if dica else mensagem
    m = re.match(r"^(\w+) ainda não foi definido acima$", mensagem)
    if m:
        nome = m.group(1)
        for f in sorted(_de_um_argumento(), key=len, reverse=True):  # sen x chega do editor como o nome senx
            if nome.startswith(f) and 0 < len(nome) - len(f) <= 2:
                return f"{mensagem}. Se é a função, escreva {f}({nome[len(f):]})"
        colado = any(isinstance(n, L.Operacao) and n.op == "*" and isinstance(n.esq, L.Numero) and n.dir == L.Nome(nome) for n in C._nos(no))
        return f"{mensagem}. Se é uma unidade, use colchetes: 3 [{nome}]" if colado and _unidade(nome) else mensagem
    m = re.match(r"^(\w+) pede [\d ou]+ argumento\(s\)$", mensagem)
    if m and not mensagem.endswith("pede 1 argumento(s)") and _exemplo(m.group(1)):
        return f"{mensagem}, com ponto e vírgula entre eles: {_exemplo(m.group(1))}"
    return mensagem
