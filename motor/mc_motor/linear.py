# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Leitor do texto linear das fórmulas (o que vai no arquivo .mcl e o que o agente escreve).

Gramática fechada, escrita à mão (sem eval nem exec). Vírgula decimal, ";" entre argumentos, ":=" define
e "=" pergunta. O número é guardado exato: "2,675" vira a fração 2675/1000, sem o erro do binário.

Precedência, da mais fraca para a mais forte: + e −; produto; sinal de menos na frente; fração (/); potência (^).
A fração liga mais forte que o produto, como no editor 2D: `a * b/c` é a vezes a fração b/c (o valor é o mesmo).

Parênteses: a árvore guarda os parênteses que o professor vê (`Parenteses`). No texto linear, um nível de
parênteses em volta do numerador, do denominador e do expoente é só de ESTRUTURA (no 2D a fração e o expoente já
agrupam) e não vira nó: `(a + b)/c` é a fração com a + b em cima, sem parênteses desenhados; `((a + b))/c` desenha
os parênteses. O escritor (escrita.py) segue a mesma regra, e a ida e volta não perde nada.

Unidades entre colchetes, depois de um número ou expressão (`4,7 [kΩ]`), e `= [mV]` para escolher a unidade da
resposta. A unidade tem gramática própria e pequena (ler_unidade): nomes, *, /, ^ número e
parênteses; nela não há parênteses "visíveis", e o escritor põe só os que a conta precisa.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction

from .mensagens import diz
from . import dicas, orientacao

MAX_TEXTO = 10_000
MAX_PROFUNDIDADE = 200


class ErroDeLeitura(ValueError):
    """A fórmula não segue a gramática. A mensagem vai para o usuário, em português."""

    def __init__(self, mensagem: str, posicao: int | None = None):
        super().__init__(dicas.da_leitura(mensagem))
        self.posicao = posicao


# ---------- árvore ----------

@dataclass(frozen=True)
class Numero:
    texto: str
    valor: Fraction


@dataclass(frozen=True)
class Nome:
    nome: str  # forma canônica: "R_2", "V_out", "α"


@dataclass(frozen=True)
class Parenteses:
    expr: object


@dataclass(frozen=True)
class Unidade:
    expr: object  # árvore da unidade: Nome, Operacao(*, /, ^), Numero (expoente)


@dataclass(frozen=True)
class Medida:
    arg: object
    unidade: Unidade  # 4,7 [kΩ]
    direta: bool = False  # 8%: a mesma conta de 8 [%], escrita sem os colchetes


@dataclass(frozen=True)
class Fatorial:
    arg: object  # 5!


@dataclass(frozen=True)
class Graus:
    arg: object  # 30° (ângulo em grau)


@dataclass(frozen=True)
class Oposto:
    arg: object


@dataclass(frozen=True)
class Nao:
    arg: object  # não x > 2


@dataclass(frozen=True)
class Operacao:
    op: str  # + - * / ^, comparações, lógicos (e, ou, xor)
    esq: object
    dir: object


@dataclass(frozen=True)
class Chamada:
    nome: str
    args: tuple


@dataclass(frozen=True)
class MatrizLiteral:
    linhas: tuple  # tupla de linhas, cada uma tupla de expressões ([1; 2 | 3; 4])


@dataclass(frozen=True)
class Indice:
    base: object
    args: tuple  # v_[i] (um índice) ou M_[i; j] (dois), a partir de 1


@dataclass(frozen=True)
class Faixa:
    inicio: object  # 0..10 (passo 1) e 0; 0,5..10 (o segundo valor dá o passo)
    segundo: object
    fim: object


@dataclass(frozen=True)
class MaisMenos:
    arg: object  # ±x na frente (vale x e −x)


@dataclass(frozen=True)
class Texto:
    valor: str  # texto entre aspas, "abc" (\" e \\ dentro)


@dataclass(frozen=True)
class Definicao:
    nome: str
    expr: object
    simbolica: bool = False  # etapa 4: `f := expr ->` guarda e mostra a forma simbólica


@dataclass(frozen=True)
class DefinicaoDeElemento:
    nome: str  # v_[2] := 5 e M_[i; j] := x: troca (ou cria) um elemento, e o vetor é redefinido dali para baixo
    indices: tuple
    expr: object
    simbolica: bool = False  # falta 1.0: `v_[2] := expr ->` guarda o elemento na forma simbólica


@dataclass(frozen=True)
class DefinicaoDeFuncao:
    nome: str
    params: tuple
    expr: object
    simbolica: bool = False  # etapa 4: `f(x) := expr ->` guarda o corpo já na forma simbólica


@dataclass(frozen=True)
class Pergunta:
    expr: object
    unidade: object = None  # Unidade pedida para a resposta (= [mV]) ou None


@dataclass(frozen=True)
class Simbolica:
    expr: object  # `expr ->` (no 2D, `\to`): o resultado simbólico; o `=` continua numérico


# ---------- símbolos ----------

_ESPACO = re.compile(r"\s+")
_NUMERO = re.compile(r"\d+(?:[,.]\d+)?(?:[eE][+-]?\d+)?")
_ESPACO_NO_NUMERO = "[ \u00a0\u202f\u2009]+"
_ESCRITA = re.compile(rf"(\d+(?:[.,]\d+)*)((?:{_ESPACO_NO_NUMERO}\d+(?:[.,]\d+)*)*)([eE][+-]?\d+)?")
_COM_ESPACO = re.compile(r"[1-9]\d{0,2}(?: \d{3})+(?:[.,]\d+)?")


_POTENCIA_DEPOIS = re.compile(r"\s*\^\s*(?:\{([^{}\\]*)\}|\(([^()\\]*)\)|(-?\w+))?")


def numero_escrito(texto: str, pos: int = 0, depois: str | None = None) -> tuple[str, int]:
    """(o número no jeito do programa, com vírgula decimal e sem ponto de milhar; quantas letras ele ocupa). A notação é a brasileira (regra do professor):
    1.234,56 e 1.234.567 têm o milhar claro; 2.5, 0.001 e 3.1416 só podem ser decimais. 1.000 pode ser mil ou um: recusa e mostra as duas. 1,234.56 é a escrita
    americana: recusa e mostra a brasileira. 2.10^3 pode ser 2 vezes 10^3: também recusa (`depois`: o que vem depois do número, quando não é o próprio texto). 12 500 e 1 234 567,89, com espaço, são o milhar do Inmetro; outro número, espaço, número recusa, e nunca multiplica calado."""
    m = _ESCRITA.match(texto, pos)
    t, expoente = m.group(1), m.group(3) or ""
    if m.group(2):
        inteiro = re.sub(_ESPACO_NO_NUMERO, " ", t + m.group(2))
        if not _COM_ESPACO.fullmatch(inteiro) or re.search(r"\.\d{3}$", inteiro):
            a, b = inteiro.split(" ")[:2]
            if a.isdigit() and b.isdigit():
                raise ErroDeLeitura(diz("linear.ha_espaco_entre_dois_numeros_opcoes", f"há um espaço entre dois números, {a} {b}. Escreva {a}{b} ou {a}*{b}", a=a, b=b), pos)
            raise ErroDeLeitura(diz("linear.ha_espaco_entre_dois_numeros", f"há um espaço entre dois números, {a} {b}. Escreva {a}*{b}", a=a, b=b), pos)
        return inteiro.replace(" ", "").replace(".", ",") + expoente, m.end() - pos
    sinais = re.sub(r"\d", "", t)
    sem = re.sub(r"[.,]", "", t)
    if len(sinais) < 2:
        if sinais == "." and not expoente and re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", t):
            um = " (mil)", " (um)"
            um = um if t == "1.000" else (" (com milhar)", " (decimal)")
            decimal = t.replace(".", ",")
            raise ErroDeLeitura(diz("linear.ponto_duvidoso_mil" if t == "1.000" else "linear.ponto_duvidoso", f"o ponto em {t} deixa dúvida. Escreva {sem}{um[0]} ou {decimal}{um[1]}", t=t, milhar=sem, decimal=decimal), pos)
        if sinais == "." and not expoente and re.fullmatch(r"0*[1-9]\d*\.10", t) and (p := _POTENCIA_DEPOIS.match(texto[m.end():] if depois is None else depois)):
            e = next((g for g in p.groups() if g), "n")
            e = e if re.fullmatch(r"-?\w+", e) else f"({e})"
            escrita, vezes, decimal = f"{t}^{e}", f"{t[:-3]}*10^{e}", f"{t.replace('.', ',')}^{e}"
            raise ErroDeLeitura(diz("linear.ponto_vezes", f"o ponto em {escrita} deixa dúvida. Escreva {vezes} (vezes) ou {decimal} (decimal)", t=escrita, vezes=vezes, decimal=decimal), pos)
        return t.replace(".", ",") + expoente, m.end() - pos
    if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+(,\d+)?", t):
        return t.replace(".", "") + expoente, m.end() - pos
    if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+(\.\d+)?", t):
        raise ErroDeLeitura(diz("linear.nao_escrita_brasileira_escreva", f"{t} não está na escrita brasileira. Escreva {t.replace(',', '').replace('.', ',')}", t=t, replace=t.replace(',', '').replace('.', ',')), pos)
    separar = "" if "." in t else ". Separe os argumentos com ponto e vírgula: max(1; 2)"
    raise ErroDeLeitura(diz("linear.numero_ou_argumentos" if separar else "linear.numero", f"não entendi o número {t}. Use uma vírgula só, para a parte decimal, como em 1234,56{separar}", t=t), pos)


_COM_DUVIDA = re.compile(r'"(?:\\.|[^"\\])*"|(?<![\w.,])[1-9]\d{0,2}\.\d{3}(?![\d.,]\d|\d|[eE][+-]?\d)|(?<![\w.,])\d+\.10(?=\s*\^)')
_UNIDADE_NO_EXPOENTE = re.compile(r"\^\s*(-?\s*(?:[^\W_][\w.,]*|\([^()]*\)))(\s*(?:°(?!C|F)|%|\[\s*[%°]\s*\]))")
_LINHA_DE_NOME = re.compile(r"\s*(titulo|nome|rotulo_\w+|unidade_\w+|cor|variavel)\s*:")


def do_arquivo(texto: str, grafico: bool = False) -> str:
    """A fórmula, ou o gráfico, de um arquivo já gravado. Até a rc.24, 3.281 valia 3,281, e 2.10^3 valia 2,10^3; folha gravada não muda de resultado, então aqui o ponto vira vírgula."""
    if "^" in texto and not grafico:
        texto = _UNIDADE_NO_EXPOENTE.sub(r"^(\1\2)", texto)  # a tela gravava 2^{30°} assim
    if "." not in texto:
        return texto
    if grafico:
        return "\n".join(t if _LINHA_DE_NOME.match(t) else do_arquivo(t) for t in texto.split("\n"))
    return _COM_DUVIDA.sub(lambda m: m.group() if m.group()[0] == '"' else m.group().replace(".", ","), texto)


CELULAS = "⇥"  # o que a tela põe no lugar da tabulação entre duas células coladas (web/src/colagem.ts)
_DATA = re.compile(r"(?<![\w.,/^])(\d{1,2})/(\d{1,2})/((?:19|20)\d\d)(?![\w.,/^])")
_X_VEZES = re.compile(r"(?<![\w.,])(\d[\d.,]*)(?:\s*[xX]\s*(10\s*\^\s*(?:\(-?\d+\)|-?\d+))|\s+[xX]\s+(\d[\d.,]*))")

# a mesma regra de web/src/colagem.ts; o − do PDF chega aqui como veio quando o texto está no campo de letras
_EXPOENTE_PERDIDO = re.compile(r"(?<![\w.,^])(?:((?:\d{1,3}(?: \d{3})+(?:,\d+)?|\d[\d.,]*)(?:\s*[·∙⋅•∗×]?\s*π)?|π)\s*[·∙⋅•∗×]|([1-9][.,]\d+)\s*\*)\s*10(?:([1-9]\d?)|\s?[-\u2010-\u2015\u2212\ufe63\uff0d](\d{1,2}))(?![\d.,^!%°²³¹⁰⁴-⁹⁻])")
_NEGATIVO_CONTABIL = re.compile(r"(?:^|=)\s*\(\s*(\d[\d. ]*,\d\d)\s*\)(?=\s*(?:$|[-+;=⇥]))")

_DEPOIS_DO_ELEVADO = re.compile(r"[⁰¹²³⁴-⁹]\s*[.,]?\d|[₀-₉]\d|\^\s*-?\d{1,3} \d{3}(?!\d)")
_MILHAR_COM_DUVIDA = re.compile(r"(?:√(\d{1,3})|(?<![\w.,/^ ])(\d{1,2})\s*/\s*(\d{1,2})) ([1-9]\d\d(?: \d{3})*(?:,\d+)?)(?![\d.,])")


def recusar_colado(texto: str) -> None:
    """O texto que se colou e a tela deixou como veio, porque virar conta daria outro número: diz o que ele parece. Só para esse texto: num arquivo, 25/12/2031 é uma divisão."""
    if len(texto) > MAX_TEXTO:
        return  # quem lê a fórmula recusa pelo tamanho
    texto = re.sub(r'"(?:\\.|[^"\\])*"', '""', texto)
    if CELULAS in texto:
        raise ErroDeLeitura(diz("linear.celulas_lado_a_lado", "há células lado a lado, como as de uma planilha. Cole uma de cada vez ou, para abrir a tabela, cole fora da fórmula"))
    if (m := _DATA.search(texto)) and all(1 <= int(n) <= 31 for n in m.groups()[:2]) and min(int(m[1]), int(m[2])) <= 12:
        a, b, c = m.groups()
        raise ErroDeLeitura(diz("linear.parece_data", f"{m.group()} parece uma data, e data não entra na conta. Para dividir, escreva ({a}/{b})/{c}", data=m.group(), a=a, b=b, c=c))
    if m := _X_VEZES.search(texto):
        certo = m[1] + "*" + re.sub(r"\s", "", m[2] or m[3])
        raise ErroDeLeitura(diz("linear.x_vezes", f"o sinal de vezes é * ou ×, e não a letra x. Escreva {certo}", certo=certo))
    if certa := dicas.escrita_do_caderno(texto):
        raise ErroDeLeitura(certa)
    if _DEPOIS_DO_ELEVADO.search(texto):
        raise ErroDeLeitura(diz("linear.numero_depois_do_expoente", "o número logo depois do expoente ou do índice deixa dúvida. Ponha o sinal, como em 10^2*500 e x_2*5, ou junte, como em 10^(2500) e x_25"))
    if m := _MILHAR_COM_DUVIDA.search(texto):
        resto = m[4].replace(" ", "")
        junto, separado = (f"raiz({m[1]}{resto})", f"raiz({m[1]})*{resto}") if m[1] else (f"{m[2]}/{m[3]}{resto}", f"({m[2]}/{m[3]})*{resto}")
        raise ErroDeLeitura(diz("linear.milhar_com_duvida", f"{m.group()} deixa dúvida: o espaço pode separar dois números. Escreva {junto} ou {separado}", escrita=m.group(), junto=junto, separado=separado))
    if m := _EXPOENTE_PERDIDO.search(texto):
        duvidoso = re.fullmatch(r"[1-9]\d{0,2}\.\d{3}(?:\s*[·∙⋅•∗×]?\s*π)?", m[1] or m[2])  # 1.234·103: o ponto também tem duas leituras
        if duvidoso or re.search(r"[\d√∛∜^;]$", texto[:m.start()].rstrip()):  # √2·10-3 e 12 50·103: não se sabe onde o coeficiente começa, e conselho com número errado, nunca
            raise ErroDeLeitura(diz("linear.expoente_perdido_geral", f"{m.group()} deixa dúvida: o PDF costuma perder o expoente. Se é potência de dez, escreva com o ^, como em a*10^n. Se não é, "
                                    "troque o · por *", escrita=m.group()))
        n = re.sub(r"(?<=\d)\s*[·∙⋅•∗×]?\s*π", "*π", (m[1] or m[2]).replace(" ", ""))
        n = n.replace(".", "") if re.match(r"[1-9]\d{0,2}(?:\.\d{3})+(?!\d)", n) else n.replace(".", ",")
        potencia, produto = (f"{n}*10^{m[3]}", f"{n}*(10{m[3]})") if m[3] else (f"{n}*10^-{m[4]}", f"{n}*10 - {m[4]}")
        raise ErroDeLeitura(diz("linear.expoente_perdido", f"{m.group()} deixa dúvida: o PDF costuma perder o expoente. Escreva {potencia} ou {produto}", escrita=m.group(), potencia=potencia, produto=produto))
    if m := _NEGATIVO_CONTABIL.search(texto):
        raise ErroDeLeitura(diz("linear.negativo_contabil", f"({m[1]}) deixa dúvida: a planilha escreve assim o número negativo. Escreva -{m[1]} ou {m[1]}", n=m[1]))


# letra (inclui as gregas), depois letras e dígitos; subscrito opcional com "_x", "_12" ou "_{out}"; o ponto depois
# do nome também é subscrito: `v.max` é o mesmo nome que `v_{max}`
_NOME = re.compile(r"[^\W\d_][^\W_]*(?:_(?:\{[^\W_]+\}|[^\W_]+)|\.[^\W_]+)?")
_TROCAS = {"→": "->", "…": "..", "∓": "±", "·": "*", "−": "-", "÷": "/", "≤": "<=", "≥": ">=", "≠": "<>", "≡": "==",
           "∧": " e ", "∨": " ou ", "¬": " não ", "⊕": " xor "}
_SIMBOLOS = ("->", "..", "±", ":=", "==", "<=", ">=", "<>", "<", ">", "+", "-", "*", "/", "^", "(", ")", ";", "=", "!", "°", "%", "×", "∠",
             "|")
COMPARACOES = ("<", ">", "<=", ">=", "==", "<>")
# lógicos escritos como palavras, entre dois valores (e, ou, xor) ou na frente (não). `e` sozinho, onde cabe um
# valor, continua sendo o número de Euler; entre dois valores, é o "e" lógico.
LOGICOS = ("e", "ou", "xor")
PALAVRAS_LOGICAS = {"e": "e", "ou": "ou", "xor": "xor", "and": "e", "or": "ou"}
PALAVRAS_NAO = ("não", "not")
EQUACAO = ("resolver", "isolar")  # funções cujo primeiro argumento é uma equação


@dataclass(frozen=True)
class Simbolo:
    tipo: str  # num, nome, op, fim
    texto: str
    pos: int
    colado: str = field(default="", compare=False)  # palavra lógica sem espaço de um dos lados: o motivo da recusa


def normalizar_nome(texto: str) -> str:
    """V_{out}, V_out e V.out são o mesmo nome."""
    return texto.replace("{", "").replace("}", "").replace(".", "_", 1)


def _numero_exato(texto: str) -> Fraction:
    mantissa, _, expoente = texto.lower().partition("e")
    valor = Fraction(mantissa.replace(",", "."))
    if expoente:
        e = int(expoente)
        if abs(e) > 400:
            raise ErroDeLeitura(diz("linear.expoente_grande_demais", f"expoente grande demais: {texto}", texto=texto))
        valor *= Fraction(10) ** e
    return valor


def _fecha_colchete(texto: str, i: int) -> int:
    """Posição do "]" que fecha o "[" de texto[i] (contando os de dentro), ou -1."""
    nivel = 0
    for j in range(i, len(texto)):
        if texto[j] == "[":
            nivel += 1
        elif texto[j] == "]":
            nivel -= 1
            if nivel == 0:
                return j
    return -1


MAX_TEXTO_VALOR = 1000  # um texto entre aspas tem até 1000 caracteres


def _trocar_fora_das_aspas(texto: str) -> str:
    """As trocas de sinais (· por *, ≤ por <=...) valem fora do texto entre aspas; dentro, o texto fica como veio."""
    partes, i, inicio = [], 0, 0
    while i < len(texto):
        if texto[i] == '"':
            partes.append(_trocar(texto[inicio:i]))
            try:
                _valor, fim = _ler_texto(texto, i)
            except ErroDeLeitura:
                fim = len(texto)
            partes.append(texto[i:fim])
            i = inicio = fim
            continue
        i += 1
    partes.append(_trocar(texto[inicio:]))
    return "".join(partes)


def _trocar(texto: str) -> str:
    for de, para in _TROCAS.items():
        texto = texto.replace(de, para)
    return texto


def _ler_texto(texto: str, i: int) -> tuple[str, int]:
    """O texto entre aspas que começa em texto[i] (o \" é a aspa, o \\ a barra): (valor, posição depois)."""
    saida, j = [], i + 1
    while j < len(texto):
        c = texto[j]
        if c == "\\" and j + 1 < len(texto) and texto[j + 1] in '"\\':
            saida.append(texto[j + 1])
            j += 2
            continue
        if c == '"':
            valor = "".join(saida)
            if len(valor) > MAX_TEXTO_VALOR:
                raise ErroDeLeitura(diz("linear.texto_longo_demais_caracteres", f"texto longo demais (mais de {MAX_TEXTO_VALOR} caracteres)", MAX_TEXTO_VALOR=MAX_TEXTO_VALOR), i)
            return valor, j + 1
        if c == "\n":
            raise ErroDeLeitura(diz("linear.texto_entre_aspas_fica_numa", "o texto entre aspas fica numa linha só"), i)
        saida.append(c)
        j += 1
    raise ErroDeLeitura(diz("linear.texto_sem_aspa_fim", "texto sem a aspa do fim"), i)


def _palavra_colada(texto: str, i: int, nome: str) -> str:
    """O motivo de recusa se o nome ligar duas partes (Leitor.expr); no lugar de um número, como em e^2, não vale. A palavra lógica leva espaço ou parêntese dos dois lados. Em `2e + 1` o e era lido como "2 e (+1)", que é verdadeiro, e a conta dava 1."""
    if nome not in PALAVRAS_LOGICAS:
        return ""
    antes, depois = texto[i - 1:i], texto[i + len(nome):i + len(nome) + 1]
    if antes and re.match(r"[\w.,!%°]", antes) or depois and re.match(r"[-+*/^!%°.,]", depois):
        n = re.search(r"[\d.,]*$", texto[:i].rstrip()).group() or "2"
        euler = f"{n}*e para o número de Euler, ou " if nome == "e" else ""
        return diz("linear.palavra_colada_euler" if euler else "linear.palavra_colada", f"a palavra {nome!r} colada deixa dúvida. Escreva {euler}espaço dos dois lados para ligar duas condições, como em x > 1 {nome} x < 3", nome=nome, **({"n": n} if euler else {}))
    return ""


def simbolos(texto: str, implicito: bool = False) -> list[Simbolo]:
    """Colchetes: `[`... `]` com `;`, `|` ou outro `[` dentro é matriz (`[1; 2 | 3; 4]`); sem eles, é unidade
    (`[kΩ]`, que nunca tem esses sinais). `_[` depois de um valor abre o índice (`v_[2]`, `M_[1; 2]`).

    Com `implicito` (só nas linhas do gráfico), o número colado a um nome multiplica: `2π` é `2 * π`, `3x` é `3 * x`,
    `2sen(x)` é `2 * sen(x)`. É a mesma regra do `4i`, estendida a qualquer nome. Ficam de fora: o nome logo
    depois de um espaço (`2 x` continua um erro), o `e` e o `E` sozinhos (`2e` lembra o expoente de `2e3`, que segue
    sendo 2000) e o que já era um nome só (`R2`, `x_1`). Fora do gráfico nada muda: o texto do .mcl é o de sempre."""
    if len(texto) > MAX_TEXTO:
        raise ErroDeLeitura(diz("linear.formula_longa_demais_caracteres", f"fórmula longa demais (mais de {MAX_TEXTO} caracteres)", MAX_TEXTO=MAX_TEXTO))
    texto = _trocar_fora_das_aspas(texto)
    saida: list[Simbolo] = []
    abertos: list[str] = []  # colchetes de matriz e de índice abertos
    i = 0
    while i < len(texto):
        m = _ESPACO.match(texto, i)
        if m:
            i = m.end()
            continue
        if texto[i] == '"':  # texto entre aspas, com \" e \\ dentro
            valor, fim = _ler_texto(texto, i)
            saida.append(Simbolo("texto", '"' + valor, i))  # com a aspa na frente: nunca se confunde com um sinal
            i = fim
            continue
        m = _NUMERO.match(texto, i)
        if m:
            n, tamanho = numero_escrito(texto, i)
            saida.append(Simbolo("num", n, i))
            i += tamanho
            # 4i e 4j (número colado à unidade imaginária) valem 4 * i
            if i < len(texto) and texto[i] in "ij" and not (i + 1 < len(texto) and
                                                            (texto[i + 1].isalnum() or texto[i + 1] in "_.")):
                saida += [Simbolo("op", "*", i), Simbolo("nome", texto[i], i)]
                i += 1
            elif implicito and not (texto.startswith("º", i) and orientacao.ordinal(texto, i, saida)):
                n = _NOME.match(texto, i)
                if n and n.group() not in ("e", "E"):
                    saida.append(Simbolo("op", "*", i))  # o nome entra na volta seguinte
            continue
        if texto.startswith("_[", i):
            saida.append(Simbolo("op", "_[", i))
            abertos.append("_[")
            i += 2
            continue
        if texto[i] == "]" and abertos:
            abertos.pop()
            saida.append(Simbolo("op", "]", i))
            i += 1
            continue
        if texto[i] == "[":
            fim = _fecha_colchete(texto, i)
            if fim < 0:
                raise ErroDeLeitura(diz("linear.colchete_sem_fim", "colchete sem ] no fim"), i)
            if any(c in texto[i + 1:fim] for c in ";|["):
                saida.append(Simbolo("op", "[", i))
                abertos.append("[")
                i += 1
                continue
        if texto[i] == "∞":  # o infinito, só nos limites do Σ, do Π, da integral e do lim
            saida.append(Simbolo("nome", "∞", i))
            i += 1
            continue
        if texto[i] == "º" and orientacao.ordinal(texto, i, saida):
            saida.append(Simbolo("op", "°", i))
            i += 1
            continue
        m = _NOME.match(texto, i)
        if m:
            saida.append(Simbolo("nome", normalizar_nome(m.group()), i, _palavra_colada(texto, i, m.group())))
            i = m.end()
            continue
        for s in _SIMBOLOS:
            if texto.startswith(s, i):
                saida.append(Simbolo("op", s, i))
                i += len(s)
                break
        else:
            if texto[i] == "[":
                fim = _fecha_colchete(texto, i)
                saida.append(Simbolo("unid", texto[i + 1:fim], i))
                i = fim + 1
                continue
            raise ErroDeLeitura(diz("linear.nao_entendi_sinal", f"não entendi o sinal {texto[i]!r}", i=repr(texto[i])), i)
    saida.append(Simbolo("fim", "", len(texto)))
    return saida


# ---------- leitor (Pratt) ----------

# ∠ (forma polar, r∠θ) fica entre a soma e o produto: 2·5∠30° é (2·5)∠30°. × (produto vetorial) é um
# produto.
_PRECEDENCIA = {"ou": 2, "xor": 2, "e": 4, "<": 8, ">": 8, "<=": 8, ">=": 8, "==": 8, "<>": 8, "+": 10, "-": 10, "±": 10,
                "∠": 15, "*": 20, "×": 20, "/": 22, "^": 30}
_OPOSTO = 21  # -2^2 = -(2^2); -a/b = -(a/b); -2*3 = (-2)*3
NAO = 6  # não x > 2 e y = (não (x > 2)) e y


def derivada_2d(no) -> bool:
    """derivada(corpo; x; x) é a derivada no valor de x definido acima, desenhada d/dx no 2D."""
    return (isinstance(no, Chamada) and no.nome == "derivada" and len(no.args) == 3 and isinstance(no.args[1], Nome)
            and no.args[1] == no.args[2])


def integral_2d(no) -> bool:
    """A integral desenhada ∫ … dx: com os limites (4 argumentos) ou sem eles (indefinida, 2 argumentos)."""
    return isinstance(no, Chamada) and no.nome == "integral" and len(no.args) in (2, 4) and isinstance(no.args[1], Nome)


def lim_2d(no) -> bool:
    """lim(corpo; x; a), desenhado lim com x → a embaixo e o corpo até o fim do produto (como o Σ)."""
    return isinstance(no, Chamada) and no.nome == "lim" and len(no.args) == 3 and isinstance(no.args[1], Nome)


def _termina_em_somatorio(no) -> bool:
    if isinstance(no, Chamada):
        return (no.nome in ("sum", "prod") and len(no.args) in (1, 3, 4)) or derivada_2d(no) or lim_2d(no)
    if isinstance(no, Oposto):
        return _termina_em_somatorio(no.arg)
    if isinstance(no, Operacao) and no.op in ("*", "×"):
        return _termina_em_somatorio(no.dir)
    return False


def proteger_somatorio(no):
    """No 2D, o corpo de Σ e Π vai até o fim do produto. Um Σ que fica à esquerda de um produto (ou na base de uma
    potência) ganha parênteses, para o desenho dizer o mesmo que a conta: `sum(...) * k` é desenhado (Σ…)·k."""
    if isinstance(no, Chamada):
        return Parenteses(no)
    if isinstance(no, Oposto):
        return Oposto(proteger_somatorio(no.arg))
    if isinstance(no, Operacao):
        return Operacao(no.op, no.esq, proteger_somatorio(no.dir))
    return no


def tirar_estrutura(no):
    """Um nível de parênteses de estrutura sai (numerador, denominador, expoente no texto linear)."""
    return no.expr if isinstance(no, Parenteses) else no


def recusar_expoente(base, expoente) -> None:
    """`5 [m]^2`: no livro é 5 m², e quem lê o expoente como do conjunto espera 25 m². Os dois se escrevem sem dúvida, e este não."""
    if not isinstance(base, (Medida, Graus)):
        return
    from .escrita import expr_linear, unidade_linear
    e = tirar_estrutura(expoente)
    n = expr_linear(e) if isinstance(e, (Numero, Nome)) else f"({expr_linear(e)})"
    if isinstance(base, Medida) and not base.direta and base.unidade.expr != PORCENTO.expr:
        u, v = unidade_linear(base.unidade.expr), expr_linear(base.arg)
        de_todos = f"({v} [{u}])^{n}"
        if _numero_escrito(e):  # expoente de unidade é número
            uma = f"{v} [{u if isinstance(base.unidade.expr, Nome) else f'({u})'}^{n}]"
            raise ErroDeLeitura(diz("linear.expoente_da_unidade_opcoes", f"o expoente depois da unidade deixa dúvida. Escreva {uma} ou {de_todos}", uma=uma, outra=de_todos))
        raise ErroDeLeitura(diz("linear.expoente_depois_unidade_deixa_duvida", f"o expoente depois da unidade deixa dúvida. Escreva {de_todos}", de_todos=de_todos))
    t = expr_linear(base)
    raise ErroDeLeitura(diz("linear.expoente_do_grau" if isinstance(base, Graus) else "linear.expoente_da_porcentagem", f"o expoente depois de {'°' if isinstance(base, Graus) else '%'} deixa dúvida. Escreva ({t})^{n}", t=t, n=n))


def com_unidade(no) -> bool:
    """O expoente termina em unidade, % ou °, sem parênteses por fora?"""
    return isinstance(no, (Medida, Graus)) or isinstance(no, Oposto) and com_unidade(no.arg)


def recusar_unidade_no_expoente(base, expoente) -> None:
    """`5*10^-1 [%]`: quem escreve quer 0,5%, e a unidade ia para o expoente, sem aviso. As duas leituras se escrevem com parênteses."""
    from .escrita import expr_linear
    negativo = isinstance(expoente, Oposto)
    dentro = expoente.arg if negativo else expoente
    n, tudo = ("-" if negativo else "") + expr_linear(dentro.arg), expr_linear(expoente)
    b = expr_linear(base)
    pode = isinstance(dentro, Graus) or dentro.unidade.expr in (PORCENTO.expr, Nome("°"), Nome("rad"))  # as que não têm dimensão
    uma, outra = f"({b}^{n}){tudo[len(n):]}", f"{b}^({tudo})"
    raise ErroDeLeitura(diz("linear.unidade_depois_do_expoente_opcoes" if pode else "linear.unidade_depois_do_expoente", f"a unidade depois do expoente deixa dúvida. Escreva {uma}" + (f" ou {outra}" if pode else ""),
                            uma=uma, **({"outra": outra} if pode else {})))


def _numero_escrito(no) -> bool:
    no = tirar_estrutura(no)
    return isinstance(no, Numero) or isinstance(no, Oposto) and _numero_escrito(no.arg) or isinstance(no, Operacao) and no.op == "/" and _numero_escrito(no.esq) and _numero_escrito(no.dir)


PORCENTO = Unidade(Nome("%"))
# o que é um bloco só no texto e na tela: pode receber unidade, índice, expoente, !, % e ° sem parênteses
ATOMICOS = (Numero, Nome, Chamada, Parenteses, Fatorial, Graus, Medida, Unidade, MatrizLiteral, Indice, Texto)


def _unidade_do_campo(texto: str) -> str:
    """Na entrada, J/kg*K significa J/(kg*K), como em web/src/unidade.ts.
    Parênteses e expoentes já agrupados continuam explícitos."""
    texto = texto.replace("²", "^2").replace("³", "^3").replace("·", "*").replace("⋅", "*")
    nivel, barra, produto = 0, None, False
    letras = list(texto)
    for i, c in enumerate(texto):
        if c in "({":
            nivel += 1
        elif c in ")}":
            nivel -= 1
        elif nivel == 0 and c == "/":
            if barra is None:
                barra = i
            else:
                letras[i] = "*"
        elif nivel == 0 and c == "*" and barra is not None:
            produto = True
    if produto:
        return texto[:barra] + "/(" + "".join(letras[barra + 1:]).strip() + ")"
    return texto


def _fracao_do_campo(esq, dir_):
    """A medida depois de uma fração numérica se aplica à fração inteira.
    O sinal do divisor continua dentro da divisão."""
    negativo = False
    while isinstance(dir_, Oposto):
        negativo = not negativo
        dir_ = dir_.arg
    if not isinstance(dir_, Medida) or dir_.direta or (isinstance(dir_.arg, Medida) and not dir_.arg.direta):
        return None
    denominador = Oposto(dir_.arg) if negativo else dir_.arg
    return Medida(Operacao("/", tirar_estrutura(esq), tirar_estrutura(denominador)), dir_.unidade)


class _Leitor:
    def __init__(self, texto: str, implicito: bool = False, *, campo: bool = False):
        self.s = simbolos(texto, implicito)
        self.campo = campo
        if campo:
            self.s = [Simbolo("unid", _unidade_do_campo(s.texto), s.pos) if s.tipo == "unid" else s for s in self.s]
        self.i = 0
        self.profundidade = 0

    def ver(self) -> Simbolo:
        return self.s[self.i]

    def pegar(self) -> Simbolo:
        s = self.s[self.i]
        self.i += 1
        return s

    def esperar(self, texto: str) -> Simbolo:
        s = self.pegar()
        if s.texto != texto or s.tipo not in ("op",):
            raise ErroDeLeitura(diz("linear.esperava", f"esperava {texto!r}", texto=repr(texto)), s.pos)
        return s

    def expr(self, minimo: int = 0):
        self.profundidade += 1
        if self.profundidade > MAX_PROFUNDIDADE:
            raise ErroDeLeitura(diz("linear.formula_aninhada_demais", "fórmula aninhada demais"))
        fracao_numerica = self.campo and self.ver().tipo == "num"
        esq = self.prefixo(minimo)
        if self.s[self.i - 1].tipo == "unid":
            fracao_numerica = False
        while True:
            s = self.ver()
            if s.tipo == "nome" and s.texto in PALAVRAS_LOGICAS:
                if s.colado:
                    raise ErroDeLeitura(s.colado, s.pos)
                op = PALAVRAS_LOGICAS[s.texto]
            elif s.tipo == "op" and s.texto in _PRECEDENCIA:
                op = s.texto
            else:
                break
            p = _PRECEDENCIA[op]
            if p < minimo or (p == minimo and op != "^"):
                break
            self.pegar()
            inicio = self.i
            # ^ associa à direita: 2^3^2 = 2^(3^2)
            dir_ = self.expr(p if op == "^" else p + 1)
            if op == "/":
                # Não estender a regra a (3)/4 [m], x/4 [m] ou 10 [N]/2 [m].
                # Depois de tirar os parênteses já não daria para distingui-los.
                if fracao_numerica:
                    while self.s[inicio].tipo == "op" and self.s[inicio].texto in ("+", "-"):
                        inicio += 1
                    fracao_numerica = self.s[inicio].tipo == "num"
                    if fracao_numerica and self.s[self.i - 1].tipo == "unid":
                        fracao_numerica = False
                        medida = _fracao_do_campo(esq, dir_)
                        if medida is not None:
                            esq = medida
                            continue
                esq, dir_ = tirar_estrutura(esq), tirar_estrutura(dir_)
            elif op == "^":
                recusar_expoente(esq, dir_)
                if com_unidade(dir_):
                    recusar_unidade_no_expoente(esq, dir_)
                dir_ = tirar_estrutura(dir_)
                if _termina_em_somatorio(esq) or integral_2d(esq):  # no 2D, o expoente iria parar no dx
                    esq = proteger_somatorio(esq)
            elif op in ("*", "×") and _termina_em_somatorio(esq):
                esq = proteger_somatorio(esq)
            esq = Operacao(op, esq, dir_)
            if op in COMPARACOES and self.ver().texto in COMPARACOES:
                raise ErroDeLeitura(diz("linear.comparacao_vez_use_dentro", "uma comparação por vez (use se(...) dentro de se(...))"), self.ver().pos)
        self.profundidade -= 1
        return esq

    def posfixo(self, no):
        while (self.ver().tipo == "op" and self.ver().texto in ("!", "°", "%", "_[")) or self.ver().tipo == "unid":
            if _termina_em_somatorio(no):
                no = proteger_somatorio(no)  # no 2D o "!" ficaria no corpo do Σ
            s = self.pegar()
            if s.texto == "_[" and s.tipo == "op":
                args = [self.expr()]
                while self.ver().texto == ";":
                    self.pegar()
                    args.append(self.expr())
                self.esperar("]")
                no = Indice(no, tuple(args))
            elif s.tipo == "unid":
                no = Medida(no, Unidade(ler_unidade(s.texto)))
            elif s.texto == "%":
                no = Medida(no, PORCENTO, direta=True)
            else:
                no = Fatorial(no) if s.texto == "!" else Graus(no)
        return no

    def prefixo(self, minimo: int = 0):
        """`minimo`: o da operação que vem antes. O sinal não prende menos que ela: 2^-1/4 é (2^-1)/4, e 6/-2/3 é (6/-2)/3."""
        s = self.pegar()
        if s.tipo == "num":
            return self.posfixo(Numero(s.texto, _numero_exato(s.texto)))
        if s.tipo == "texto":
            return Texto(s.texto[1:])
        if s.tipo == "nome" and s.texto in PALAVRAS_NAO:
            return Nao(self.expr(NAO))
        if s.tipo == "nome":
            if self.ver().texto == "(" and self.ver().tipo == "op":
                return self.posfixo(Chamada(s.texto, self.argumentos(equacao=s.texto in EQUACAO)))
            return self.posfixo(Nome(s.texto))
        if s.tipo == "op" and s.texto == "(":
            self.profundidade += 1
            dentro = self.expr_faixa()
            self.profundidade -= 1
            self.esperar(")")
            return self.posfixo(Parenteses(dentro))
        if s.tipo == "op" and s.texto == "[":
            return self.posfixo(self.matriz(s))
        if s.tipo == "op" and s.texto == "-":
            return Oposto(self.expr(max(minimo, _OPOSTO)))
        if s.tipo == "op" and s.texto == "+":
            return self.expr(max(minimo, _OPOSTO))
        if s.tipo == "op" and s.texto == "±":
            return MaisMenos(self.expr(max(minimo, _OPOSTO)))
        if s.tipo == "unid":
            return self.posfixo(Unidade(ler_unidade(s.texto)))
        if s.tipo == "fim":
            raise ErroDeLeitura(diz("linear.formula_terminou_antes_hora", "a fórmula terminou antes da hora"), s.pos)
        if s.texto == "=" and self.i == 1 and self.ver().tipo != "fim":
            raise ErroDeLeitura(dicas.igual_na_frente("".join(x.texto for x in self.s)), s.pos)
        raise ErroDeLeitura(diz("linear.nao_esperava_aqui", f"não esperava {s.texto!r} aqui", texto=repr(s.texto)), s.pos)

    def elemento(self, equacao: bool):
        """Um elemento da matriz; no resolver, cada elemento pode ser uma equação."""
        e = self.expr()
        if equacao and self.ver().tipo == "op" and self.ver().texto == "=":
            self.pegar()
            e = Operacao("=", e, self.expr())
        return e

    def expr_faixa(self, passo: bool = True):
        """uma expressão, ou uma faixa `a..b` (com `passo`, também `a; b..c`)."""
        a = self.expr()
        if self.ver().tipo == "op" and self.ver().texto == "..":
            self.pegar()
            return Faixa(a, None, self.expr())
        if passo and self.ver().tipo == "op" and self.ver().texto == ";":
            pos = self.ver().pos
            self.pegar()
            b = self.expr()
            if not (self.ver().tipo == "op" and self.ver().texto == ".."):
                raise ErroDeLeitura(diz("linear.faixa_passo_inicio_segundo_fim", "faixa com passo: início; segundo..fim (0; 0,5..10)"), pos)
            self.pegar()
            return Faixa(a, b, self.expr())
        return a

    def matriz(self, abre: Simbolo, equacao: bool = False) -> MatrizLiteral:
        """[a; b | c; d]. `;` separa as colunas e `|` as linhas; `[5;]` é a matriz de um elemento só."""
        linhas, linha = [], [self.elemento(equacao)]
        while True:
            s = self.pegar()
            if s.tipo == "op" and s.texto == ";":
                if self.ver().tipo == "op" and self.ver().texto == "]" and not linhas and len(linha) == 1:
                    continue
                linha.append(self.elemento(equacao))
            elif s.tipo == "op" and s.texto == "|":
                linhas.append(tuple(linha))
                linha = [self.elemento(equacao)]
            elif s.tipo == "op" and s.texto == "]":
                linhas.append(tuple(linha))
                break
            else:
                raise ErroDeLeitura(diz("linear.matriz_separa_colunas_separa_linhas", "na matriz, ; separa as colunas e | separa as linhas"), s.pos)
        if any(len(x) != len(linhas[0]) for x in linhas):
            raise ErroDeLeitura(diz("linear.matriz_linhas_tamanhos_diferentes", "matriz com linhas de tamanhos diferentes"), abre.pos)
        return MatrizLiteral(tuple(linhas))

    def argumentos(self, equacao: bool = False) -> tuple:
        self.esperar("(")
        if equacao and self.ver().tipo == "op" and self.ver().texto == "[":
            # resolver([eq1 | eq2]; [x | y]; [x0 | y0]), um vetor de equações
            abre = self.pegar()
            args = [self.posfixo(self.matriz(abre, equacao=True))]
        else:
            args = [self.expr_faixa(passo=False)]
        if equacao and self.ver().tipo == "op" and self.ver().texto == "=":
            self.pegar()  # resolver(f(x) = g(x); x; chute): a equação é o primeiro argumento
            args = [Operacao("=", args[0], self.expr())]
        while self.ver().texto == ";":
            self.pegar()
            args.append(self.expr_faixa(passo=False))
        self._recusar_diferente()
        self.esperar(")")
        return tuple(args)

    def _recusar_diferente(self):
        """`se(a != b; ...)`: depois do fatorial veio um igual que não cabe ali."""
        if self.i and self.ver().texto == "=" and self.s[self.i - 1].texto == "!":
            raise ErroDeLeitura(dicas.DIFERENTE, self.s[self.i - 1].pos)

    def fim(self):
        s = self.ver()
        if s.tipo != "fim" and self.i > 1 and self.s[self.i - 1].texto == "=" and self.s[self.i - 2].texto == "!":
            raise ErroDeLeitura(dicas.DIFERENTE, self.s[self.i - 2].pos)
        if s.tipo != "fim":
            raise ErroDeLeitura(dicas.da_sobra(diz("linear.sobrou_fim_formula", f"sobrou {s.texto!r} no fim da fórmula", texto=repr(s.texto)), self.s[self.i - 1].texto if self.i else "", s.texto), s.pos)


def ler_expressao(texto: str):
    """Lê só uma expressão (sem := nem =)."""
    leitor = _Leitor(texto)
    expr = leitor.expr_faixa()
    leitor.fim()
    return expr


def ler_expressao_grafico(texto: str):
    """Uma expressão de uma linha do gráfico: como ler_expressao, com o número colado ao nome multiplicando (`2π`)."""
    leitor = _Leitor(texto, implicito=True)
    expr = leitor.expr_faixa()
    leitor.fim()
    return expr


def ler_formula(texto: str):
    """Lê uma fórmula do texto linear e devolve Definicao, DefinicaoDeFuncao ou Pergunta."""
    if not texto.strip():
        raise ErroDeLeitura(diz("linear.formula_vazia", "fórmula vazia"))
    try:
        return _ler(_Leitor(texto))
    except ErroDeLeitura as e:
        if melhor := dicas.do_operador(e, texto, lambda t: _ler(_Leitor(t))):
            raise ErroDeLeitura(melhor, e.posicao) from None
        raise


# Índices e potências que o campo converte ao sair, como sinaisDeTexto.
_ALTOS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_BAIXOS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def _grafia_do_campo(t: str) -> str:
    def potencia(m):
        n = m[0].translate(_ALTOS)
        return "^" + (n if n.isdecimal() else "(" + n + ")")

    t = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+", potencia, t)
    return re.sub(r"([^\W\d_])([₀-₉]+)", lambda m: m[1] + "_" + m[2].translate(_BAIXOS), t)


def ler_campo(texto: str, *, em_texto: bool = False):
    """A leitura linear é a primeira validação. Só aplicar a convenção de
    colagem à expressão inteira se o editor admite converter a grafia."""
    recusar_colado(texto)
    comum = ler_formula(texto)
    if em_texto:
        return comum
    if not re.search(r"[\[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺₀-₉]", texto):
        return comum
    # O editor mantém a escrita literal de várias células, de nomes com
    # índice por ponto e de frações com milhar ambíguo (colagem.ts).
    limpo = re.sub(r'"(?:\\.|[^"\\])*"', '""', texto.strip())
    if re.search(r"[\r\n\t]|[^\W\d_]\.[^\W_]|(?<![\w.,/^])\d{1,2}\s*/\s*[+-]?\d{1,2} [1-9]\d{2}(?!\d)", limpo):
        return comum
    partes = re.split(r'("(?:\\.|[^"\\])*")', texto)
    convertido = "".join(p if i % 2 else _grafia_do_campo(p) for i, p in enumerate(partes))
    return _ler(_Leitor(convertido, campo=True))


def nome_definido(texto: str) -> str | None:
    """O nome que uma definição com erro queria definir (`m := 2+`, `f(x) := x+`, `v_[2] := 3+`); None quando não é
    definição. Só olha o lado esquerdo: o erro costuma estar no direito."""
    esquerda, sinal, _ = _trocar_fora_das_aspas(texto).partition(":=")
    if not sinal:
        return None
    try:
        s = simbolos(esquerda)
    except ErroDeLeitura:  # o erro está nos parâmetros ou no índice: basta o começo
        try:
            s = simbolos(re.split(r"\(|_\[", esquerda, maxsplit=1)[0]) + [Simbolo("op", "(", 0)]
        except ErroDeLeitura:
            return None
    if s[0].tipo != "nome" or s[0].texto == "∞" or not (s[1].tipo == "fim" or s[1].texto in ("(", "_[")):
        return None
    return s[0].texto


def _ler(leitor: "_Leitor"):
    tem_definir = any(s.texto == ":=" and s.tipo == "op" for s in leitor.s)
    if tem_definir:
        alvo = leitor.pegar()
        if alvo.tipo != "nome":
            raise ErroDeLeitura(diz("linear.antes_vem_nome_definir", "antes de := vem o nome a definir"), alvo.pos)
        if alvo.texto == "∞":
            raise ErroDeLeitura(diz("linear.nao_pode_redefinido", "∞ não pode ser redefinido"), alvo.pos)
        if leitor.ver().tipo == "op" and leitor.ver().texto == "_[":
            leitor.pegar()  # v_[2] := 5: atribuir a um elemento
            indices = [leitor.expr()]
            while leitor.ver().texto == ";":
                leitor.pegar()
                indices.append(leitor.expr())
            leitor.esperar("]")
            if len(indices) > 2:
                raise ErroDeLeitura(diz("linear.indice_posicao_vetor_duas_linha", "o índice tem uma posição (vetor) ou duas (linha; coluna)"), alvo.pos)
            leitor.esperar(":=")
            expr = leitor.expr()
            simbolica = leitor.ver().tipo == "op" and leitor.ver().texto == "->"
            if simbolica:
                leitor.pegar()  # falta 1.0: v_[2] := expr -> (a seta no fim, como na definição)
            leitor.fim()
            return DefinicaoDeElemento(alvo.texto, tuple(indices), expr, simbolica)
        params: tuple = ()
        eh_funcao = leitor.ver().texto == "("
        if eh_funcao:
            nomes = leitor.argumentos()
            if not all(isinstance(n, Nome) for n in nomes):
                raise ErroDeLeitura(diz("linear.parametros_funcao_nomes_separados", "os parâmetros da função são nomes, separados por ;"), alvo.pos)
            params = tuple(n.nome for n in nomes)
            if len(set(params)) != len(params):
                raise ErroDeLeitura(diz("linear.parametro_repetido", "parâmetro repetido"), alvo.pos)
        leitor.esperar(":=")
        expr = leitor.expr_faixa()
        simbolica = leitor.ver().tipo == "op" and leitor.ver().texto == "->"
        if simbolica:
            leitor.pegar()  # etapa 4: f := expr -> (a seta no fim, como na pergunta)
        leitor.fim()
        if eh_funcao:
            return DefinicaoDeFuncao(alvo.texto, params, expr, simbolica)
        return Definicao(alvo.texto, expr, simbolica)
    expr = leitor.expr_faixa()
    if leitor.ver().tipo == "op" and leitor.ver().texto == "->":
        leitor.pegar()  # o resultado simbólico
        leitor.fim()
        return Simbolica(expr)
    if leitor.ver().texto == "=" and leitor.ver().tipo == "op":
        leitor.pegar()
        unidade = None
        if leitor.ver().tipo == "unid":
            unidade = Unidade(ler_unidade(leitor.pegar().texto))
        leitor.fim()
        return Pergunta(expr, unidade)
    leitor.fim()
    raise ErroDeLeitura(diz("linear.falta_definir_ver_resultado_resultado", "falta := para definir, = para ver o resultado ou → para o resultado simbólico"))


# ---------- unidade (gramática própria) ----------

_NOME_UNIDADE = re.compile(r"Δ?°?[^\W\d_]+|%|°")


_COLADO = "\u22c5"  # o produto escrito só com o espaço, como no SI: m K é m·K


def _espacos_da_unidade(texto: str) -> str:
    """O espaço entre duas unidades é produto, como no SI, e nunca junta um prefixo com uma unidade: `W/(m K)` é W/(m·K), e não W por milikelvin.
    Ao lado de um sinal, de um parêntese por dentro ou depois do °, ele não diz nada; antes de um algarismo, o erro é o de sempre (`m 2`)."""
    texto = re.sub(r"(?<=[°Δ]) (?=[°CF])|(?<=m) (?=Hg\b)| ?([*/^]) ?|(?<=\() | (?=\))| (?=[\d-])", lambda m: m.group(1) or "", texto)
    return texto.replace(" ", _COLADO)


def ler_unidade(texto: str):
    """`kΩ`, `m/s^2`, `kg*m^2/(s^3*A)`, `°C`, `Δ°C`. Devolve a árvore da unidade, sem nós de parênteses."""
    escrita = " ".join(texto.split())
    texto = _espacos_da_unidade(escrita.replace("·", "*").replace("−", "-"))
    if not texto:
        raise ErroDeLeitura(diz("linear.unidade_vazia", "unidade vazia"))
    if len(texto) > 200:
        raise ErroDeLeitura(diz("linear.unidade_longa_demais", "unidade longa demais"))
    pos = 0

    def ver() -> str:
        return texto[pos] if pos < len(texto) else ""

    def fator():
        nonlocal pos
        if ver() == "(":
            pos += 1
            dentro = expr()
            if ver() != ")":
                raise ErroDeLeitura(diz("linear.unidade_parentese_aberto", "unidade com parêntese aberto"))
            pos += 1
            return dentro
        if ver() == "1":
            pos += 1
            return Numero("1", Fraction(1))
        m = _NOME_UNIDADE.match(texto, pos)
        if not m:
            raise ErroDeLeitura(diz("linear.nao_entendi_unidade", f"não entendi a unidade {texto.replace(_COLADO, ' ')!r}", texto=repr(texto.replace(_COLADO, ' '))))
        pos = m.end()
        return Nome(m.group())

    def nao_e_numero() -> ErroDeLeitura:
        return ErroDeLeitura(diz("linear.expoente_unidade_numero", "o expoente de uma unidade é um número. Se a barra ou o ponto entrou no expoente, apague, saia dele com a seta → do teclado e digite de novo: em [m^2/s], a seta vem depois do 2"))

    def expoente():
        nonlocal pos
        if ver() == "(":
            pos += 1
            e = expoente()
            if ver() == "/":
                pos += 1
                e = Operacao("/", e, expoente())
            if ver() != ")" and pos < len(texto):
                raise nao_e_numero()  # [kg*m^(2*s)]: digitado direto, o ponto entrou no expoente
            if ver() != ")":
                raise ErroDeLeitura(diz("linear.expoente_unidade_parentese_aberto", "expoente da unidade com parêntese aberto"))
            pos += 1
            return e
        if ver() == "-":
            pos += 1
            return Oposto(expoente())
        m = _NUMERO.match(texto, pos)
        if not m:
            raise nao_e_numero()
        n, tamanho = numero_escrito(texto, pos)
        pos += tamanho
        return Numero(n, _numero_exato(n))

    def termo():
        nonlocal pos
        base = fator()
        if ver() == "^":
            pos += 1
            return Operacao("^", base, expoente())
        return base

    def expr():
        nonlocal pos
        esq, dividiu = termo(), False
        while ver() in ("*", "/", _COLADO):
            op = ver()
            if op == _COLADO and dividiu:  # W/m K é usado como W/(m·K), e pela ordem da conta seria (W/m)·K
                raise ErroDeLeitura(diz("unidades.duas_leituras", f"a unidade {escrita} tem duas leituras. Use parênteses e o sinal de multiplicar, como em W/(m*K)", escrita=escrita))
            dividiu = dividiu or op == "/"
            pos += 1
            esq = Operacao("*" if op == _COLADO else op, esq, termo())
        return esq

    if re.search(r"\w\s*=\s*[\w(-]", texto.replace(_COLADO, " ")):  # isolar([x + y = 1]; [x | y])
        raise ErroDeLeitura(diz("linear.equacao_no_colchete", "uma equação só não vai entre colchetes: escreva isolar(equação; x). Com mais de uma letra, escreva uma equação para cada letra: [equação 1 | equação 2]"))
    arvore = expr()
    if pos != len(texto):
        raise ErroDeLeitura(diz("linear.sobrou_unidade", f"sobrou {texto[pos:].replace(_COLADO, ' ')!r} na unidade", pos=repr(texto[pos:].replace(_COLADO, ' '))))
    return arvore
