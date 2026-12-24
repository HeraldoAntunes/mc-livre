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

from . import dicas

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


def numero_escrito(texto: str, pos: int = 0) -> tuple[str, int]:
    """(o número no jeito do programa, com vírgula decimal e sem ponto de milhar; quantas letras ele ocupa). A notação é a brasileira (regra do professor):
    1.234,56 e 1.234.567 têm o milhar claro; 2.5, 0.001 e 3.1416 só podem ser decimais. 1.000 pode ser mil ou um: recusa e mostra as duas. 1,234.56 é a escrita
    americana: recusa e mostra a brasileira. 12 500 e 1 234 567,89, com espaço, são o milhar do Inmetro; outro número, espaço, número recusa, e nunca multiplica calado."""
    m = _ESCRITA.match(texto, pos)
    t, expoente = m.group(1), m.group(3) or ""
    if m.group(2):
        inteiro = re.sub(_ESPACO_NO_NUMERO, " ", t + m.group(2))
        if not _COM_ESPACO.fullmatch(inteiro) or re.search(r"\.\d{3}$", inteiro):
            a, b = inteiro.split(" ")[:2]
            junto = f"{a}{b} ou " if a.isdigit() and b.isdigit() else ""
            raise ErroDeLeitura(f"há um espaço entre dois números, {a} {b}. Escreva {junto}{a}*{b}", pos)
        return inteiro.replace(" ", "").replace(".", ",") + expoente, m.end() - pos
    sinais = re.sub(r"\d", "", t)
    sem = re.sub(r"[.,]", "", t)
    if len(sinais) < 2:
        if sinais == "." and not expoente and re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", t):
            um = " (mil)", " (um)"
            um = um if t == "1.000" else (" (com milhar)", " (decimal)")
            raise ErroDeLeitura(f"o ponto em {t} deixa dúvida. Escreva {sem}{um[0]} ou {t.replace('.', ',')}{um[1]}", pos)
        return t.replace(".", ",") + expoente, m.end() - pos
    if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+(,\d+)?", t):
        return t.replace(".", "") + expoente, m.end() - pos
    if re.fullmatch(r"[1-9]\d{0,2}(,\d{3})+(\.\d+)?", t):
        raise ErroDeLeitura(f"{t} não está na escrita brasileira. Escreva {t.replace(',', '').replace('.', ',')}", pos)
    separar = "" if "." in t else ". Separe os argumentos com ponto e vírgula: max(1; 2)"
    raise ErroDeLeitura(f"não entendi o número {t}. Use uma vírgula só, para a parte decimal, como em 1234,56{separar}", pos)


_COM_DUVIDA = re.compile(r'"(?:\\.|[^"\\])*"|(?<![\w.,])[1-9]\d{0,2}\.\d{3}(?![\d.,]\d|\d|[eE][+-]?\d)')
_UNIDADE_NO_EXPOENTE = re.compile(r"\^\s*(-?\s*(?:[^\W_][\w.,]*|\([^()]*\)))(\s*(?:°(?!C|F)|%|\[\s*[%°]\s*\]))")
_LINHA_DE_NOME = re.compile(r"\s*(titulo|nome|rotulo_\w+|unidade_\w+|cor|variavel)\s*:")


def do_arquivo(texto: str, grafico: bool = False) -> str:
    """A fórmula, ou o gráfico, de um arquivo já gravado. Até a rc.24, 3.281 valia 3,281; folha gravada não muda de resultado, então aqui ele vira 3,281."""
    if "^" in texto and not grafico:
        texto = _UNIDADE_NO_EXPOENTE.sub(r"^(\1\2)", texto)  # a tela gravava 2^{30°} assim
    if "." not in texto:
        return texto
    if grafico:
        return "\n".join(t if _LINHA_DE_NOME.match(t) else do_arquivo(t) for t in texto.split("\n"))
    return _COM_DUVIDA.sub(lambda m: m.group() if m.group()[0] == '"' else m.group().replace(".", ","), texto)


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
            raise ErroDeLeitura(f"expoente grande demais: {texto}")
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
                raise ErroDeLeitura(f"texto longo demais (mais de {MAX_TEXTO_VALOR} caracteres)", i)
            return valor, j + 1
        if c == "\n":
            raise ErroDeLeitura("o texto entre aspas fica numa linha só", i)
        saida.append(c)
        j += 1
    raise ErroDeLeitura("texto sem a aspa do fim", i)


def _palavra_colada(texto: str, i: int, nome: str) -> str:
    """O motivo de recusa se o nome ligar duas partes (Leitor.expr); no lugar de um número, como em e^2, não vale. A palavra lógica leva espaço ou parêntese dos dois lados. Em `2e + 1` o e era lido como "2 e (+1)", que é verdadeiro, e a conta dava 1."""
    if nome not in PALAVRAS_LOGICAS:
        return ""
    antes, depois = texto[i - 1:i], texto[i + len(nome):i + len(nome) + 1]
    if antes and re.match(r"[\w.,!%°]", antes) or depois and re.match(r"[-+*/^!%°.,]", depois):
        n = re.search(r"[\d.,]*$", texto[:i].rstrip()).group() or "2"
        euler = f"{n}*e para o número de Euler, ou " if nome == "e" else ""
        return f"a palavra {nome!r} colada deixa dúvida. Escreva {euler}espaço dos dois lados para ligar duas condições, como em x > 1 {nome} x < 3"
    return ""


def simbolos(texto: str, implicito: bool = False) -> list[Simbolo]:
    """Colchetes: `[`... `]` com `;`, `|` ou outro `[` dentro é matriz (`[1; 2 | 3; 4]`); sem eles, é unidade
    (`[kΩ]`, que nunca tem esses sinais). `_[` depois de um valor abre o índice (`v_[2]`, `M_[1; 2]`).

    Com `implicito` (só nas linhas do gráfico), o número colado a um nome multiplica: `2π` é `2 * π`, `3x` é `3 * x`,
    `2sen(x)` é `2 * sen(x)`. É a mesma regra do `4i`, estendida a qualquer nome. Ficam de fora: o nome logo
    depois de um espaço (`2 x` continua um erro), o `e` e o `E` sozinhos (`2e` lembra o expoente de `2e3`, que segue
    sendo 2000) e o que já era um nome só (`R2`, `x_1`). Fora do gráfico nada muda: o texto do .mcl é o de sempre."""
    if len(texto) > MAX_TEXTO:
        raise ErroDeLeitura(f"fórmula longa demais (mais de {MAX_TEXTO} caracteres)")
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
            elif implicito:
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
                raise ErroDeLeitura("colchete sem ] no fim", i)
            if any(c in texto[i + 1:fim] for c in ";|["):
                saida.append(Simbolo("op", "[", i))
                abertos.append("[")
                i += 1
                continue
        if texto[i] == "∞":  # o infinito, só nos limites do Σ, do Π, da integral e do lim
            saida.append(Simbolo("nome", "∞", i))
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
            raise ErroDeLeitura(f"não entendi o sinal {texto[i]!r}", i)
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
            raise ErroDeLeitura(f"o expoente depois da unidade deixa dúvida. Escreva {v} [{u if isinstance(base.unidade.expr, Nome) else f'({u})'}^{n}] ou {de_todos}")
        raise ErroDeLeitura(f"o expoente depois da unidade deixa dúvida. Escreva {de_todos}")
    t = expr_linear(base)
    raise ErroDeLeitura(f"o expoente depois de {'°' if isinstance(base, Graus) else '%'} deixa dúvida. Escreva ({t})^{n}")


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
    raise ErroDeLeitura(f"a unidade depois do expoente deixa dúvida. Escreva ({b}^{n}){tudo[len(n):]}" + (f" ou {b}^({tudo})" if pode else ""))


def _numero_escrito(no) -> bool:
    no = tirar_estrutura(no)
    return isinstance(no, Numero) or isinstance(no, Oposto) and _numero_escrito(no.arg) or isinstance(no, Operacao) and no.op == "/" and _numero_escrito(no.esq) and _numero_escrito(no.dir)


PORCENTO = Unidade(Nome("%"))
# o que é um bloco só no texto e na tela: pode receber unidade, índice, expoente, !, % e ° sem parênteses
ATOMICOS = (Numero, Nome, Chamada, Parenteses, Fatorial, Graus, Medida, Unidade, MatrizLiteral, Indice, Texto)


class _Leitor:
    def __init__(self, texto: str, implicito: bool = False):
        self.s = simbolos(texto, implicito)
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
            raise ErroDeLeitura(f"esperava {texto!r}", s.pos)
        return s

    def expr(self, minimo: int = 0):
        self.profundidade += 1
        if self.profundidade > MAX_PROFUNDIDADE:
            raise ErroDeLeitura("fórmula aninhada demais")
        esq = self.prefixo(minimo)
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
            # ^ associa à direita: 2^3^2 = 2^(3^2)
            dir_ = self.expr(p if op == "^" else p + 1)
            if op == "/":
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
                raise ErroDeLeitura("uma comparação por vez (use se(...) dentro de se(...))", self.ver().pos)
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
            raise ErroDeLeitura("a fórmula terminou antes da hora", s.pos)
        raise ErroDeLeitura(f"não esperava {s.texto!r} aqui", s.pos)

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
                raise ErroDeLeitura("faixa com passo: início; segundo..fim (0; 0,5..10)", pos)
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
                raise ErroDeLeitura("na matriz, ; separa as colunas e | separa as linhas", s.pos)
        if any(len(x) != len(linhas[0]) for x in linhas):
            raise ErroDeLeitura("matriz com linhas de tamanhos diferentes", abre.pos)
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
            raise ErroDeLeitura(dicas.da_sobra(f"sobrou {s.texto!r} no fim da fórmula", self.s[self.i - 1].texto if self.i else "", s.texto), s.pos)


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
        raise ErroDeLeitura("fórmula vazia")
    leitor = _Leitor(texto)
    return _ler(leitor)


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
            raise ErroDeLeitura("antes de := vem o nome a definir", alvo.pos)
        if alvo.texto == "∞":
            raise ErroDeLeitura("∞ não pode ser redefinido", alvo.pos)
        if leitor.ver().tipo == "op" and leitor.ver().texto == "_[":
            leitor.pegar()  # v_[2] := 5: atribuir a um elemento
            indices = [leitor.expr()]
            while leitor.ver().texto == ";":
                leitor.pegar()
                indices.append(leitor.expr())
            leitor.esperar("]")
            if len(indices) > 2:
                raise ErroDeLeitura("o índice tem uma posição (vetor) ou duas (linha; coluna)", alvo.pos)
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
                raise ErroDeLeitura("os parâmetros da função são nomes, separados por ;", alvo.pos)
            params = tuple(n.nome for n in nomes)
            if len(set(params)) != len(params):
                raise ErroDeLeitura("parâmetro repetido", alvo.pos)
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
    raise ErroDeLeitura("falta := para definir, = para ver o resultado ou → para o resultado simbólico")


# ---------- unidade (gramática própria) ----------

_NOME_UNIDADE = re.compile(r"Δ?°?[^\W\d_]+|%|°")


def ler_unidade(texto: str):
    """`kΩ`, `m/s^2`, `kg*m^2/(s^3*A)`, `°C`, `Δ°C`. Devolve a árvore da unidade, sem nós de parênteses."""
    texto = texto.strip().replace("·", "*").replace("−", "-").replace(" ", "")
    if not texto:
        raise ErroDeLeitura("unidade vazia")
    if len(texto) > 200:
        raise ErroDeLeitura("unidade longa demais")
    pos = 0

    def ver() -> str:
        return texto[pos] if pos < len(texto) else ""

    def fator():
        nonlocal pos
        if ver() == "(":
            pos += 1
            dentro = expr()
            if ver() != ")":
                raise ErroDeLeitura("unidade com parêntese aberto")
            pos += 1
            return dentro
        if ver() == "1":
            pos += 1
            return Numero("1", Fraction(1))
        m = _NOME_UNIDADE.match(texto, pos)
        if not m:
            raise ErroDeLeitura(f"não entendi a unidade {texto!r}")
        pos = m.end()
        return Nome(m.group())

    def expoente():
        nonlocal pos
        if ver() == "(":
            pos += 1
            e = expoente()
            if ver() == "/":
                pos += 1
                e = Operacao("/", e, expoente())
            if ver() != ")":
                raise ErroDeLeitura("expoente da unidade com parêntese aberto")
            pos += 1
            return e
        if ver() == "-":
            pos += 1
            return Oposto(expoente())
        m = _NUMERO.match(texto, pos)
        if not m:
            raise ErroDeLeitura("o expoente de uma unidade é um número")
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
        esq = termo()
        while ver() in ("*", "/"):
            op = ver()
            pos += 1
            esq = Operacao(op, esq, termo())
        return esq

    arvore = expr()
    if pos != len(texto):
        raise ErroDeLeitura(f"sobrou {texto[pos:]!r} na unidade")
    return arvore
