# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A recusa ensina: depois do motivo, um exemplo curto de como se escreve. Só para os erros de quem está começando: ponto e vírgula entre os argumentos,
colchete na unidade, expoente e nome de função."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from .mensagens import Molde, diz, frase, juntar, tem

# (os códigos que recebem a dica, a forma do que a mensagem cita, a dica). A primeira que serve vale.
_LEITURA = (
    (("linear.nao_entendi_sinal", "latex.nao_entendi_sinal"), re.compile(r"','"), diz("dicas.separe_argumentos_ponto_virgula_max", "Separe os argumentos com ponto e vírgula: max(1; 2)")),
    (("linear.sobrou_fim_formula", "latex.sobrou_fim_formula"), re.compile(r"','"), diz("dicas.separe_argumentos_ponto_virgula_max", "Separe os argumentos com ponto e vírgula: max(1; 2)")),
    (("linear.sobrou_unidade",), re.compile(r"','"), diz("dicas.separe_argumentos_ponto_virgula_max", "Separe os argumentos com ponto e vírgula: max(1; 2)")),
    (("linear.sobrou_unidade",), re.compile(r"',.*'"), diz("dicas.vetor_separe_ponto_virgula_1", "No vetor, separe com ponto e vírgula: [1; 2; 3]")),
    (("linear.sobrou_unidade",), re.compile(r"'\d.*'"), diz("dicas.expoente_leva_2", "O expoente leva ^: [m/s^2]")),
    (("linear.nao_entendi_unidade",), re.compile(r"'\d.*"), diz("dicas.numero_fica_fora_colchete_3", "O número fica fora do colchete: 3 [m]")),
    (("linear.nao_esperava_aqui", "latex.nao_esperava_aqui"), re.compile(r"'%'"), diz("dicas.porcentagem_vem_depois_numero_8", "A porcentagem vem depois do número: 8%")),
    (("latex.nao_conheco",), re.compile(r"\\%.*"), diz("dicas.porcentagem_vem_depois_numero_8", "A porcentagem vem depois do número: 8%")),
    (("linear.nao_esperava_aqui", "latex.nao_esperava_aqui"), re.compile(r"'\\+%'"), diz("dicas.porcentagem_vem_depois_numero_8", "A porcentagem vem depois do número: 8%")),
    (("linear.antes_vem_nome_definir", "latex.antes_vem_nome_definir"), re.compile(r".*"), diz("dicas.dividir_use_10_2", "Para dividir, use /: 10/2")),
    (("linear.nao_esperava_aqui", "latex.nao_esperava_aqui"), re.compile(r"'\*'"), diz("dicas.falta_numero_antes_potencia_leva", "Falta um número antes do *. A potência leva ^: 2^3")),
    (("linear.nao_esperava_aqui", "latex.nao_esperava_aqui"), re.compile(r"'='"), diz("dicas.falta_numero_antes", "Falta um número antes do =")),
    (("latex.nao_conheco",), re.compile(r"\\(cdot|times|div)"), diz("dicas.falta_numero_entre_dois_sinais", "Falta um número entre dois sinais")),
    (("linear.nao_entendi_sinal", "latex.nao_entendi_sinal"), re.compile(r"'%'"), diz("dicas.porcentagem_vem_depois_numero_8", "A porcentagem vem depois do número: 8%")),
    (("linear.nao_entendi_sinal", "latex.nao_entendi_sinal"), re.compile(r"'[²³]'"), diz("dicas.potencia_sozinha", "O ² vem depois do número ou da letra: x^2")),
    (("linear.nao_entendi_sinal", "latex.nao_entendi_sinal"), re.compile(r"'∆'"), diz("dicas.triangulo_do_word", "Esse triângulo é um símbolo de outro programa. Use a letra Δ da paleta")),
    (("linear.nao_esperava_aqui", "latex.nao_esperava_aqui"), re.compile(r"'\^'"), diz("dicas.circunflexo_sozinho", "Falta o que vem antes do ^. Apague esse ^, ou escreva antes dele o número ou a letra, como em x^2")),
    (("latex.nao_esperava_aqui",), re.compile(r"'_'"), diz("dicas.base_do_logaritmo", "A base do logaritmo vem depois do número: log(8; 2)")),
    (("linear.esperava",), re.compile(r"'\)'"), diz("dicas.falta_fechar_parentese", "Falta fechar um parêntese")),
    (("linear.sobrou_fim_formula", "latex.sobrou_fim_formula"), re.compile(r"'\)'"), diz("dicas.ha_parentese_fechado", "Há um parêntese fechado a mais")),
    (("linear.nao_entendi_sinal", "latex.nao_entendi_sinal"), re.compile(r"'√'"), diz("dicas.raiz_raiz_4", "A raiz é raiz(4)")),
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
_COLUNA = diz("dicas.metro_coluna_agua_9806_65", "O metro de coluna de água é 9806,65 [Pa], e o milímetro, 9,80665 [Pa]")
_MOLAR = Molde("dicas.concentracao_molar_use_mol", "Para a concentração molar, use [{}mol/L]", "valor")


def _use(unidade: str) -> str:
    return diz("dicas.use_unidade", f"Use [{unidade}]", unidade=unidade)


_AVISOS_DE_UNIDADE = {
    "M": _MOLAR.format(""), "mM": _MOLAR.format("m"), "uM": _MOLAR.format("μ"), "μM": _MOLAR.format("μ"), "µM": _MOLAR.format("μ"), "nM": _MOLAR.format("n"),
    "G": diz("dicas.gauss_use_1_gauss_0", "Se é gauss, use [T]: 1 gauss é 0,0001 [T]"), "mG": diz("dicas.miligauss_use_1_miligauss_0", "Se é miligauss, use [T]: 1 miligauss é 0,0000001 [T]"), "kG": diz("dicas.quilograma_use_kg_quilogauss_1", "Se é quilograma, use [kg]. Se é quilogauss, 1 quilogauss é 0,1 [T]"),
    "pol": diz("dicas.use_in_polegada", "Use [in], a polegada"), "pols": diz("dicas.use_in_polegada", "Use [in], a polegada"), "ton": _use("t"), "tons": _use("t"), "tf": diz("dicas.1_tf_1000_kgf", "1 tf é 1000 [kgf]"), "dia": _use("d"), "dias": _use("d"), "cP": _use("mPa*s"), "cp": _use("mPa*s"),
    "cSt": _use("mm^2/s"), "cst": _use("mm^2/s"), "mca": _COLUNA, "torr": _use("mmHg"), "Torr": _use("mmHg"), "mmhg": _use("mmHg"), "lux": _use("lx"), "mph": _use("mi/h"), "ºC": _use("°C"), "ºF": _use("°F"), "º": _use("°"),
    "Cal": diz("dicas.use_cal", "Use [cal]. A caloria dos alimentos é [kcal]"), "PS": _use("cv"), "Ps": _use("cv"),
    # 1 rpm em rad/s já traz o 2π, e 2*π*n contaria duas vezes: a pessoa escolhe qual das duas quer
    "rpm": diz("dicas.1750_rpm_escreva_velocidade_angular", "Para 1750 rpm, escreva a velocidade angular, (1750*2*π/60) [rad/s], ou a frequência, (1750/60) [Hz]"),
}
_PRODUTO = re.compile(r"^(k?N|MN|kgf|lbf|k?W|k?V|m?A|T|t)(cm|mm|m|s|h)$")
_SOBRESCRITO = str.maketrans("²³⁴", "234")


# as que só se confundem na maiúscula, por extenso, para a tela traduzir
_POR_EXTENSO = {"A": diz("dicas.unidade_ampere", "ampère"), "C": diz("dicas.unidade_coulomb", "coulomb"), "F": diz("dicas.unidade_farad", "farad"), "J": diz("dicas.unidade_joule", "joule"), "K": diz("dicas.unidade_kelvin", "kelvin"), "N": diz("dicas.unidade_newton", "newton"), "V": diz("dicas.unidade_volt", "volt"), "W": diz("dicas.unidade_watt", "watt"), "d": diz("dicas.unidade_dia", "dia")}


def da_unidade(nome: str) -> str | None:
    """O que dizer de uma unidade que não existe. Trocar maiúscula por minúscula só se sugere quando não vira outra grandeza: [Nm] não é [nm], e [M] não é [m]."""
    from . import catalogo
    from . import unidades as U
    if (aviso := _AVISOS_DE_UNIDADE.get(nome) or _AVISOS_DE_UNIDADE.get("rpm" if nome.lower() == "rpm" else "")):
        return aviso
    if nome[-1:] in "²³⁴" and _unidade(nome[:-1]):
        return diz("dicas.expoente_leva", f"O expoente leva ^: [{nome[:-1]}^{nome[-1].translate(_SOBRESCRITO)}]", nome=nome[:-1], sobrescrito=nome[-1].translate(_SOBRESCRITO))
    if m := _PRODUTO.match(nome):
        return diz("dicas.produto_leva_sinal", f"O produto leva o sinal: [{m[1]}*{m[2]}]", m=m[1], m2=m[2])
    if certa := _UNIDADES.get(nome.lower()):
        return diz("dicas.use_3", f"Use [{certa}]", certa=certa)
    if len(nome) == 1:
        certa = nome.swapcase()
        return diz("dicas.use_4", f"Use [{certa}], se é {_POR_EXTENSO.get(certa) or catalogo.NOMES_UNIDADES[certa][0]}", certa=certa, certa2=_POR_EXTENSO.get(certa) or catalogo.NOMES_UNIDADES[certa][0]) if certa in U.UNIDADES else None
    certa = next((u for u in U.UNIDADES if len(u) > 1 and u.lower() == nome.lower()), None)
    if certa is None and nome[0] == "K" and _unidade("k" + nome[1:]):  # Kg, Km, KPa
        certa = "k" + nome[1:]
    if certa is None and nome in ("KG", "KM", "MM", "CM", "KN", "ML"):
        certa = {"KG": "kg", "KM": "km", "MM": "mm", "CM": "cm", "KN": "kN", "ML": "mL"}[nome]
    return diz("dicas.use_3", f"Use [{certa}]", certa=certa) if certa else None


def _citado(mensagem) -> str | None:
    """O que a mensagem de leitura cita, com as aspas: o ',' de "não entendi o sinal ','". "" se ela não cita nada; None se não tem código."""
    partes = [p for p in getattr(mensagem, "partes", ()) if isinstance(p, tuple)]
    return None if len(partes) != 1 else str(next(iter(partes[0][1].values()), ""))


_SOBROU = ("linear.sobrou_unidade", "linear.sobrou_fim_formula", "latex.sobrou_fim_formula")


TEXTO_COLADO = diz("dicas.texto_colado_no_meio", "o texto colado não entrou na conta. Apague esse pedaço e digite: a porcentagem vem depois do número, como em 8%, e a potência leva ^, como em x^2")
IGUAL_NA_FRENTE = diz("dicas.tire_igual_da_frente", "tire o = da frente. Aqui o = vem no fim, como em 2+3*4 =")


_MENOS_E_POTENCIA = re.compile(r"(?:^|[=(;+*/^{-])\s*-\s*[\w.,]+\s*\^")
_POTENCIA_DE_POTENCIA = re.compile(r"\^\s*[({]?-?[\w.,]+[)}]?\s*\^|\^\{[^{}]*\^")


def igual_na_frente(texto: str) -> str:
    """=2+3*4, da planilha. O Excel faz -2^2 = 4 e 2^3^2 = 64; aqui, como nos livros, são -4 e 512: sem o aviso, quem tira o = fica com outro número."""
    if _MENOS_E_POTENCIA.search(texto) or _POTENCIA_DE_POTENCIA.search(texto):
        return juntar(". ", [IGUAL_NA_FRENTE, diz("dicas.potencia_no_excel", "E confira os parênteses: no Excel, -2^2 vale 4 e 2^3^2 vale 64; aqui valem -4 e 512")])
    return IGUAL_NA_FRENTE


def letras_de_fora(texto: str) -> str:
    """As letras de equação de um PDF ou do Word que há no texto, na escrita do teclado: 𝐹 e 𝑚 são F e m."""
    return ", ".join(dict.fromkeys(unicodedata.normalize("NFKC", c) for c in texto if "\U0001d400" <= c <= "\U0001d7ff" or c == "ℎ"))


def _do_teclado(texto: str) -> str:
    return "".join(unicodedata.normalize("NFKC", c) if "\U0001d400" <= c <= "\U0001d7ff" or c == "ℎ" else c for c in texto)


def com_letras_de_fora(mensagem: str, texto: str) -> str:
    certa = letras_de_fora(texto)
    return diz("dicas.letras_de_pdf", f"{mensagem}. E há letras que vieram de outro programa e não são as do teclado. Digite de novo: {certa}", mensagem=mensagem, certa=certa) if certa else mensagem


def da_leitura(mensagem: str) -> str:
    citado = _citado(mensagem) or ""
    if "\\texttt" in citado:  # a caixa do texto recusado, no meio de uma fórmula: é nossa, e a pessoa nunca a escreveu
        return TEXTO_COLADO
    if tem(mensagem, *_SOBROU) and citado.startswith("'2O"):  # mH2O, mmH2O
        return juntar(". ", [mensagem, _COLUNA])
    if tem(mensagem, *_SOBROU) and re.match(r"'\.\w", citado):  # kN.m
        return diz("dicas.produto_leva_como", f"{mensagem}. O produto leva *, como em [N*m]", mensagem=mensagem)
    if ". " in mensagem:
        return mensagem  # já leva a dica
    citado = _citado(mensagem)
    for deles, forma, dica in _LEITURA:
        if citado is not None and tem(mensagem, *deles) and forma.fullmatch(citado):
            return juntar(". ", [mensagem, dica])
    return mensagem


DIFERENTE = diz("dicas.fatorial_sinal_igual_como_5", "o != é o fatorial e o sinal de igual, como em 5!=. Para comparar, use o ≠ do menu ou digite <>, como em a <> b")


_BAIXOS, _ALTOS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"), str.maketrans("²³⁴⁵⁶⁷⁸⁹", "23456789")
_FUNCAO_SEM_PAR = re.compile(r"(?<!\w)([^\W\d_]+)\s*(?:\^\s*(\d)|([²³⁴-⁹]))\s*(\d+(?:,\d+)?\s*°?|[^\W\d_])(?![\w(^²³⁴-⁹°,.])")
_INVERSA = re.compile(r"(?<!\w)(sen|sin|cos|tg|tan)\s*(?:\^\s*\(?\s*[-−]\s*1\s*\)?|⁻¹)\s*\(([^()]*)\)")
_LOG_SEM_PAR = re.compile(r"(?<!\w)log([₀-₉]+)\s*(\d+(?:,\d+)?|[^\W\d_])(?![\w(^²³⁴-⁹,.])")
_FUNCAO_ELEVADA = re.compile(r"(?<!\w)([^\W\d_]+)\s*(?:\^\s*\(?(\d)\)?|([²³⁴-⁹]))\s*\(([^()]*)\)")
_LOG_NA_BASE = re.compile(r"(?<!\w)log\s*(?:_\s*(\d+)|([₀-₉]+))\s*\(([^();]*)\)")
_RAIZ_N = re.compile(r"(?<![\w)])(?:(?:\^\s*\(?(\d)\)?|([²³⁴-⁹]))\s*√|([∛∜]))\s*(\d+(?:,\d+)?|[^\W\d_]\w*|\([^()]*\))(?![\w,.])")
_MODULO = re.compile(r"\|([^|;\[\]]+)\|")


def _escreva(escrita: str, certo: str) -> str:
    return diz("dicas.escrita_certa", f"{escrita} não se lê assim aqui. Escreva {certo}", escrita=escrita, certo=certo)


def escrita_do_caderno(texto: str) -> str | None:
    """sen²(30°), log₂(8), ³√8 e |−5|, como no caderno: a escrita daqui, com o que a pessoa escreveu. Só quando dá para saber onde cada pedaço acaba."""
    if (m := _FUNCAO_ELEVADA.search(texto)) and m[1] in _de_um_argumento():
        return _escreva(m.group(), f"({m[1]}({m[4]}))^{m[2] or m[3].translate(_ALTOS)}")
    if (m := _FUNCAO_SEM_PAR.search(texto)) and m[1] in _de_um_argumento():
        return _escreva(m.group(), f"({m[1]}({m[4]}))^{m[2] or m[3].translate(_ALTOS)}")
    if m := _INVERSA.search(texto):
        return _escreva(m.group(), f"{ {'sen': 'asin', 'sin': 'asin', 'cos': 'acos', 'tg': 'atan', 'tan': 'atan'}[m[1]]}({m[2]})")
    if m := _LOG_SEM_PAR.search(texto):
        return _escreva(m.group(), f"log({m[2]}; {m[1].translate(_BAIXOS)})")
    if m := re.search(r"(?<!\w)PI\s*\(\s*\)", texto, re.I):
        return _escreva(m.group(), "π")
    if m := _LOG_NA_BASE.search(texto):
        return _escreva(m.group(), f"log({m[3]}; {m[1] or m[2].translate(_BAIXOS)})")
    if m := _RAIZ_N.search(texto):
        n, dentro = m[1] or (m[2] or "").translate(_ALTOS) or {"∛": "3", "∜": "4"}[m[3]], m[4]
        return _escreva(m.group(), f"root({dentro[1:-1] if dentro[0] == '(' else dentro}; {n})")
    if texto.count("|") in (2, 4, 6) and "[" not in texto and _MODULO.search(texto):
        so = re.sub(r"\s*=\s*$", "", texto).strip()
        certo = _MODULO.sub(lambda m: f"abs({m[1].strip()})", so)
        return _escreva(so, certo) if "|" not in certo else None
    # 𝐹 = 𝑚𝑎, a equação de um PDF: com as letras do teclado e com os sinais
    if letras_de_fora(texto) and (m := re.fullmatch(r"\s*([^\W\d_²³])\s*=\s*([^\W\d_²³]{1,4})(?:\^(\d)|([²³]))?\s*", unicodedata.normalize("NFC", _do_teclado(texto)))):
        potencia = m[3] or (m[4] or "").translate(_ALTOS)
        return _escreva(texto.strip(), f"{m[1]} := {'*'.join(m[2])}" + (f"^{potencia}" if potencia else ""))
    return None


_COMPARA = r"<=|>=|==|<>|≤|≥|≠|<|>"
_IGUAL_SO = re.compile(r"(?<![<>=:!≤≥≠])=(?![<>=])")
_VIRGULA_DE_CONDICAO = re.compile(rf"((?:{_COMPARA})[^;(),]+),(?=[^;(),]+(?:{_COMPARA}))")


def _sem_igual_do_fim(texto: str) -> tuple:
    m = re.fullmatch(r"(.*?)(\s*(?:=|->|→)\s*)?", texto, re.S)
    return m[1], m[2] or ""


def _dentro_de_parenteses(texto: str, troca, forma) -> str:
    """Troca só o que está dentro de algum parêntese: fora dele, o = é o que pede o resultado."""
    saida, nivel = [], 0
    for k, c in enumerate(texto):
        nivel += (c == "(") - (c == ")")
        saida.append(troca if nivel > 0 and forma.match(texto, k) else c)
    return "".join(saida)


def _comparacoes_partidas(texto: str) -> str:
    """1 < x < 9 vira 1 < x e x < 9, em cada pedaço entre parênteses, ponto e vírgula e conectivo."""
    pedacos = re.split(r"(;|:=|\s(?:e|ou|xor|and|or)\s)", texto)
    for k in range(0, len(pedacos), 2):
        nivel, cortes, inicio = 0, [], 0
        p = pedacos[k]
        while inicio < len(p) and p.count("(", inicio) > p.count(")", inicio):  # o parêntese que abre aqui e fecha noutro pedaço
            inicio = p.index("(", inicio) + 1
        fim = len(p)
        while p.count(")", inicio, fim) > p.count("(", inicio, fim):
            fim = p.rindex(")", inicio, fim)
        meio = p[inicio:fim]
        for m in re.finditer(rf"[()]|{_COMPARA}", meio):
            nivel += (m[0] == "(") - (m[0] == ")")
            if nivel == 0 and m[0] not in "()":
                cortes.append(m)
        if len(cortes) < 2:
            continue
        limites = [0, *(m.end() for m in cortes)]
        termos = [meio[a:b].strip() for a, b in zip(limites, [*(m.start() for m in cortes), len(meio)])]
        pedacos[k] = p[:inicio] + " e ".join(f"{termos[j]} {cortes[j][0]} {termos[j + 1]}" for j in range(len(cortes))) + p[fim:]
    return "".join(pedacos)


def dos_operadores(texto: str, le) -> str | None:
    """O sinal de comparar ou de juntar condições escrito como na planilha ou em outra linguagem: =, =<, =>, &&, || e 1 < x < 9. A mensagem traz a conta da pessoa, já certa, e só quando `le` consegue
    lê-la; o que a conta aceita ou recusa não muda."""
    if '"' in texto or "[" in texto or len(texto) > 500:
        return None
    so, fim = _sem_igual_do_fim(texto.strip())
    trocada = re.sub(r"=\s*<", "<=", re.sub(r"=\s*>", ">=", so))
    juntas = re.sub(r"\s*\|\s?\|\s*", " ou ", re.sub(r"\s*&\s?&?\s*", " e ", trocada))
    juntas = _VIRGULA_DE_CONDICAO.sub(r"\1 e ", juntas)
    comparada = _dentro_de_parenteses(juntas, "==", _IGUAL_SO)
    partida = _comparacoes_partidas(comparada)
    if partida == so:
        return None
    try:
        le(partida + (fim.strip() if fim else "" if ":=" in partida else " ="))
    except Exception:  # noqa: BLE001 - há mais alguma coisa errada: não se dá um conselho que também seria recusado
        return None
    certo = re.sub(r"\s+", " ", partida).strip()
    if trocada != so:
        return diz("dicas.menor_ou_igual", f"menor ou igual é <=, e maior ou igual é >=, ou o ≤ e o ≥ do menu. Escreva {certo}", certo=certo)
    if juntas != trocada:
        return diz("dicas.junte_condicoes", f"para juntar duas condições, use a palavra e ou a palavra ou, com espaço dos dois lados. Escreva {certo}", certo=certo)
    if comparada != juntas:
        return diz("dicas.para_comparar", f"para comparar, use ==, e não =. Escreva {certo}", certo=certo)
    return diz("dicas.comparacao_partida", f"uma comparação por vez. Escreva {certo}", certo=certo)


_DE_OPERADOR = ("linear.esperava", "linear.nao_entendi_sinal", "linear.nao_esperava_aqui", "linear.comparacao_vez_use_dentro", "latex.nao_entendi_sinal", "latex.nao_esperava_aqui", "latex.comparacao_vez",
                *_SOBROU)


def do_operador(erro, texto: str | None, le) -> str | None:
    """A mensagem de dos_operadores no lugar da recusa que falava de parêntese ou de sinal; None se o motivo é outro."""
    return dos_operadores(texto, le) if texto and tem(frase(erro), *_DE_OPERADOR) else None


def da_sobra(mensagem: str, antes: str, sobrou: str) -> str:
    """O que sobra no fim de uma fórmula que já estava completa."""
    if antes == "=":
        return diz("dicas.dar_valor_nome_use_como", f"{mensagem}. Para dar valor a um nome, use :=, como em a := 3", mensagem=mensagem)
    if antes and (antes[-1].isalnum() or antes in ")]") and re.match(r"[\w(]", sobrou):
        if _unidade(sobrou):
            return diz("dicas.unidade_leva_colchetes_3", f"{mensagem}. A unidade leva colchetes: 3 [{sobrou}]", mensagem=mensagem, sobrou=sobrou)
        return diz("dicas.falta_sinal_como_2_parentese", f"{mensagem}. Falta um sinal, como em 2*x, ou o parêntese da função, como em sen(x)", mensagem=mensagem)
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
    return diz("dicas.funcao_sem_parenteses_deixa_duvida", f"a função sem parênteses deixa dúvida. Escreva {uma} ou {outra}", uma=uma, outra=outra)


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
    return diz("dicas.funcao_leva_parenteses_escreva", f"a função leva parênteses. Escreva {f}({n}{resto})", valor=f, n=n, resto=resto)


def _unidade(nome: str) -> bool:
    from . import unidades as U
    if nome in U.UNIDADES:
        return True
    return nome[:1] in U.PREFIXOS and nome[1:] in U.UNIDADES and bool(U.UNIDADES[nome[1:]][2])


PEDE_ARGUMENTO = ("calculo.pede_argumento*", "simbolico.pede_argumento*", "matrizes.pede_argumento", "textos.pede_argumento")


def _exemplo(nome: str) -> str:
    from . import calculo as C
    from . import catalogo
    uso = catalogo.FUNCOES.get(C.nome_oficial(nome))
    return "" if uso is None else re.sub(r"^\w+(?=\()", nome, re.split(r" ou |, ", uso[1])[0])


def _soma_de_valores(no, nome: str) -> str | None:
    """soma([1 | 2 | 4]) para SOMA(1; 2; 4). None para o somatório, que tem o índice, o início, o fim e o termo."""
    from . import calculo as C
    from . import linear as L
    from .escrita import expr_linear
    chamada = next((n for n in C._nos(no) if isinstance(n, L.Chamada) and n.nome == nome), None)
    if chamada is None or not chamada.args or (len(chamada.args) == 4 and any(isinstance(a, L.Nome) and a in list(C._nos(chamada.args[b])) for a, b in ((chamada.args[0], 3), (chamada.args[3], 0)))):
        return None
    if len(chamada.args) == 1:
        return f"soma({expr_linear(chamada.args[0])})"
    return None if any(isinstance(a, L.Faixa) for a in chamada.args) else f"soma([{' | '.join(map(expr_linear, chamada.args))}])"


def da_conta(mensagem: str, no) -> str:
    """A dica de um erro que só aparece na conta: função, unidade ou nome que não existe, e quantidade de argumentos."""
    from . import calculo as C
    from . import linear as L
    cita = _citado(mensagem) or ""
    if tem(mensagem, "calculo.inconclusivo_tempo_esgotado_tempo_calculo"):  # a função da folha dentro da integral dupla leva 25 s; a expressão no lugar dela, 2
        integrais = [n for n in C._nos(no) if isinstance(n, L.Chamada) and C.nome_oficial(n.nome) == "integral" and len(n.args) == 4]
        dela = next((m for n in integrais for d in C._nos(n.args[0]) if d in integrais for m in C._nos(d.args[0]) if isinstance(m, L.Chamada) and C.nome_oficial(m.nome) not in C.FUNCOES_PRONTAS), None)
        if dela is not None:
            from .escrita import expr_linear
            chamada = expr_linear(dela)
            return diz("dicas.integral_dupla_da_funcao", f"{mensagem}. Na integral dupla, escreva a expressão no lugar de {chamada}: sai bem mais depressa", mensagem=mensagem, chamada=chamada)
    um_nome = re.fullmatch(r"\w+", cita) is not None
    if um_nome and tem(mensagem, "calculo.nao_funcao_existe_ainda_definida"):
        nome = cita
        if m := re.fullmatch(r"log_?(\d+|[₀-₉]+)", nome):
            from .escrita import expr_linear
            base, chamada = m[1].translate(_BAIXOS), next((n for n in C._nos(no) if isinstance(n, L.Chamada) and n.nome == nome and len(n.args) == 1), None)
            if chamada is not None:
                dentro = expr_linear(chamada.args[0])
                return _escreva(f"log_{base}({dentro})", f"log({dentro}; {base})")
        if nome.lower() in ("soma", "somar", "sum") and (certa := _soma_de_valores(no, nome)):  # SOMA(1; 2; 4) da planilha
            return diz("dicas.use_5", f"{mensagem}. Use {certa}", mensagem=mensagem, certo=certa)
        if nome.lower() in _POTENCIAS:
            return diz("dicas.potencia_leva_2_3", f"{mensagem}. A potência leva ^: 2^3", mensagem=mensagem)
        certo = _OUTROS_NOMES.get(nome.lower()) or next((n for n in (nome.lower(),) if _exemplo(n)), None)
        return diz("dicas.use_5", f"{mensagem}. Use {_exemplo(certo)}", mensagem=mensagem, certo=_exemplo(certo)) if certo and _exemplo(certo) else mensagem
    if um_nome and tem(mensagem, "unidades.unidade_desconhecida", "escrita.unidade_desconhecida"):
        dica = da_unidade(cita)
        return juntar(". ", [mensagem, dica]) if dica else mensagem
    if um_nome and tem(mensagem, "calculo.nao_ainda_definido_acima", "simbolico.nao_ainda_definido_acima*"):
        nome = cita
        if nome in ("²", "³"):
            return TEXTO_COLADO
        if any("\U0001d400" <= c <= "\U0001d7ff" or c == "ℎ" for c in nome):  # a letra da equação de um PDF: igual na tela, e outro nome para a conta
            certa = unicodedata.normalize("NFKC", nome)
            return diz("dicas.letra_de_pdf", f"{mensagem}. Essa letra veio de outro programa e não é a do teclado. Digite {certa}", mensagem=mensagem, certa=certa)
        if m := re.fullmatch(r"log_(\d+)([^\W\d_]\w*)", nome):  # log₂x colado: o x vai para o índice
            return _escreva(f"log_{m[1]} {m[2]}", f"log({m[2]}; {m[1]})")
        if nome in _de_um_argumento() and any(isinstance(n, L.Operacao) and n.op == "^" and n.esq == L.Nome(nome) for n in C._nos(no)):  # sen^2(30°) digitado: o expoente fica entre o nome e o parêntese
            return diz("dicas.funcao_elevada", f"{mensagem}. A potência da função vai por fora: ({nome}(x))^2", mensagem=mensagem, valor=nome)
        if re.fullmatch(r"π[^\W\d_]{1,3}", nome):
            return diz("dicas.pi_colado", f"{mensagem}. Se é um produto, falta o *: π*{'*'.join(nome[1:])}", mensagem=mensagem, resto="*".join(nome[1:]))
        for f in () if _exemplo(nome) else sorted(_de_um_argumento(), key=len, reverse=True):  # sen x chega do editor como o nome senx
            if nome.startswith(f) and 0 < len(nome) - len(f) <= 2:
                return diz("dicas.funcao_escreva", f"{mensagem}. Se é a função, escreva {f}({nome[len(f):]})", mensagem=mensagem, valor=f, n=nome[len(f):])
        colado = any(isinstance(n, L.Operacao) and n.op == "*" and isinstance(n.esq, L.Numero) and n.dir == L.Nome(nome) for n in C._nos(no))
        if colado and re.fullmatch(r"[a-zA-Zα-ωΑ-Ω]{2,3}", nome) and not _unidade(nome):  # 2rx
            n = next(n.esq.texto for n in C._nos(no) if isinstance(n, L.Operacao) and n.op == "*" and isinstance(n.esq, L.Numero) and n.dir == L.Nome(nome))
            certo = "*".join([n, *nome])
            return diz("dicas.produto_colado", f"{mensagem}. Se é um produto, separe com *: {certo}", mensagem=mensagem, certo=certo)
        return diz("dicas.unidade_use_colchetes_3", f"{mensagem}. Se é uma unidade, use colchetes: 3 [{nome}]", mensagem=mensagem, nome=nome) if colado and _unidade(nome) else mensagem
    if um_nome and tem(mensagem, *PEDE_ARGUMENTO) and re.fullmatch(r"[\d ou]+", quantos := str((*mensagem.partes[0][1].values(), "", "")[1])) and quantos != "1" and _exemplo(cita):
        return diz("dicas.ponto_virgula_entre_eles", f"{mensagem}, com ponto e vírgula entre eles: {_exemplo(cita)}", mensagem=mensagem, group=_exemplo(cita))
    return mensagem


def da_falha(no) -> str:
    """A conta parou com um erro que não é nosso: o nome interno dele não ajuda ninguém."""
    from . import calculo as C
    from . import linear as L
    if any(isinstance(n, L.Chamada) and C.nome_oficial(n.nome) == "autovalores" for n in C._nos(no)):
        return diz("dicas.autovalores_seta", "não consegui calcular os autovalores com o =. Use a seta: autovalores(A) →")
    return diz("calculo.nao_consegui_calcular", "não consegui calcular esta linha. Simplifique a expressão ou divida em partes")
