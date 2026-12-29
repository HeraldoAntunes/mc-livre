# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Leitor do LaTeX que o editor 2D (MathLive) produz, para a mesma árvore do texto linear.

Escrito à mão, com a gramática do EngineeringPaper (src/parser/LatexParser.g4 da cópia de estudo, fora do Git)
como referência e como oráculo nos testes (web/testes/gramatica-ep.test.mjs). Gramática fechada, sem eval. Só o pedaço de
LaTeX que o editor produz: números com {,}, nomes com subscrito e letras gregas, + − · × /, \\frac, potência,
\\sqrt e \\sqrt[n], \\left( \\right), \\left| \\right|, funções, Σ e Π com limites, := e =.

Regras de árvore (as mesmas do linear): a fração liga mais forte que o produto; o produto sem sinal (`2x`) vira
produto; letras coladas formam um nome só (`ab` é a variável ab); uma base de potência que não é
atômica ganha parênteses (`\\frac{a}{b}^{2}` é desenhado com eles).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .mensagens import diz, frase
from . import dicas, orientacao
from . import linear as L
from .escrita import COMANDOS, GREGAS

MAX_TEXTO = 20_000

_LETRA_DE_GREGA = {v: k for k, v in GREGAS.items()}
_ESPACOS = {"\\,", "\\:", "\\;", "\\!", "\\ ", "\\quad", "\\qquad", "\\thinspace", "\\medspace", "\\thickspace"}
_PRODUTO = {"\\cdot", "*"}
# \times é o produto vetorial (entre números, o produto de sempre); \angle é a forma polar (r∠θ)
_OPERADORES_CMD = {"\\times": "×", "\\angle": "∠", "\\pm": "±", "\\mp": "±", "\\div": "/"}  # ÷ é a divisão
_RETICENCIAS = ("\\ldots", "\\dots", "\\cdots", "\\dotsc")  # a faixa 0\ldots 10 (também 0..10)
_MATRIZES = ("pmatrix", "bmatrix", "matrix", "vmatrix", "Bmatrix")
_FRACAO = {"\\frac", "\\dfrac", "\\tfrac"}
_DEFINIR = {"\\coloneq", "\\coloneqq"}
_EXTRA_FUNCOES = {"sqrt", "root", "abs", "sum", "prod"}


@dataclass(frozen=True)
class T:
    tipo: str  # num, letra, cmd, sim, fim
    texto: str
    pos: int


# \mathord{,}: a vírgula que a tela pôs no lugar do ponto digitado
_NUM = re.compile(r"\d+(?:(?:\{,\}|\\mathord\{,\}|,|\.)\d+)*(?:[eE][+-]?\d+)?")
_ESPACO_E_NUMERO = re.compile(r"(?:\\(?:[,:;! ]|quad(?![a-zA-Z])|qquad(?![a-zA-Z])|(?:thin|med|thick)space(?![a-zA-Z]))|~|\s)+(" + _NUM.pattern + ")")
_FRACAO_ABERTA = re.compile(r"\\[dt]?frac\s*$")
_CMD = re.compile(r"\\(?:[a-zA-Z]+|.)")


_ABRE_UNIDADE = re.compile(r"\\left\s*(?:\[|\\lbrack)|\\lbrack|\[")
_FECHA_UNIDADE = re.compile(r"\\right\s*(?:\]|\\rbrack)|\\rbrack|\]")


def _chaves(texto: str, i: int) -> int:
    """Índice logo depois da chave que fecha a que abre em texto[i]."""
    nivel = 0
    for j in range(i, len(texto)):
        nivel += {"{": 1, "}": -1}.get(texto[j], 0)
        if nivel == 0:
            return j + 1
    raise L.ErroDeLeitura(diz("latex.chave_sem_fechar_unidade", "chave sem fechar na unidade"))


def _pular_espaco(s: str, i: int) -> int:
    while i < len(s) and s[i] == " ":
        i += 1
    return i


def _argumento(s: str, i: int) -> int:
    """O fim do argumento que começa em i: um grupo entre chaves, um comando ou, sem chaves, um caractere só."""
    if i >= len(s):
        raise L.ErroDeLeitura(diz("latex.falta_parte_fracao_unidade", "falta uma parte da fração na unidade"))
    if s[i] == "{":
        return _chaves(s, i)
    m = _CMD.match(s, i)
    if m and m.group() in ("\\mathrm", "\\text", "\\operatorname", "\\mathit"):
        return _chaves(s, s.index("{", i))
    return m.end() if m else i + 1


def latex_para_unidade(raw: str) -> str:
    """LaTeX de dentro do bloco de unidade -> texto da unidade (`\\frac{\\mathrm{m}}{\\mathrm{s}^{2}}` -> `(m)/(s^(2))`)."""
    raw = raw.replace("\\mathord{,}", ",").replace("{,}", ",")  # m^{0{,}5}: a chave da vírgula não abre grupo
    s = re.sub(r"\^\s*\{\s*\\circ\s*\}|\^\s*\\circ|\\degree|°", "°", raw)
    saida, i = [], 0
    while i < len(s):
        if s.startswith("\\frac", i) or s.startswith("\\dfrac", i):
            j = _pular_espaco(s, s.index("frac", i) + 4)
            k = _argumento(s, j)
            j2 = _pular_espaco(s, k)
            m = _argumento(s, j2)
            saida.append(f"(({latex_para_unidade(s[j:k])})/({latex_para_unidade(s[j2:m])}))")  # a fração desenhada é um fator só
            i = m
            continue
        mw = re.match(r"\\(mathrm|text|operatorname|mathit)\s*\{", s[i:])
        if mw:
            j = i + mw.end() - 1
            k = _chaves(s, j)
            saida.append(latex_para_unidade(s[j + 1:k - 1]))
            i = k
            continue
        mc = _CMD.match(s, i)
        if mc:
            cmd = mc.group()
            i = mc.end()
            if cmd in ("\\cdot", "\\times"):
                saida.append("*")
            elif cmd == "\\%":
                saida.append("%")
            elif cmd in ("\\left", "\\right", "\\!"):
                pass
            elif cmd in _ESPACOS:  # o espaço que a pessoa digitou: m K é m·K (linear.ler_unidade)
                saida.append(" ")
            elif cmd == "\\psi":  # a unidade de pressão, digitada letra a letra
                saida.append("psi")
            elif cmd[1:] in GREGAS.values() or cmd == "\\Delta":
                saida.append(_LETRA_DE_GREGA.get(cmd[1:], "Δ"))
            else:
                raise L.ErroDeLeitura(diz("latex.nao_conheco_numa_unidade", f"não conheço {cmd} numa unidade", cmd=cmd))
            continue
        c = s[i]
        # o espaço comum do LaTeX não se desenha (\mu F, \mathrm{k} \Omega); entre duas letras soltas, como em \mathrm{W/(m K)}, é o da pessoa
        solto = c.isspace() and 0 < i and s[i - 1].isalpha() and s[i + 1:i + 2].isalpha() and not re.search(r"\\[a-zA-Z]+$", s[:i])
        saida.append(" " if solto else "" if c.isspace() else {"{": "(", "}": ")"}.get(c, c))
        i += 1
    return "".join(saida)


# o MathLive grava as aspas dentro do \text como as do TeX (`''`): valem como `"`
_TEXTO_ABRE = re.compile(r"\\text\s*\{\s*(?:[\"“]|'')")
_TEXTO_ESCAPE = re.compile(r"\\(textbackslash|textasciicircum|textasciitilde|textquotedbl|lbrack|rbrack|lbrace|rbrace)\b ?(?:\s*\{\s*\})?|\\([{}$&#_%\"])")
_TEXTO_CMD = {"textbackslash": "\\", "textasciicircum": "^", "textasciitilde": "~", "textquotedbl": '"', "lbrack": "[", "rbrack": "]", "lbrace": "{", "rbrace": "}"}


def _texto_entre_aspas(texto: str, i: int) -> tuple[str, int] | None:
    """`\\text{"abc"}` a partir de texto[i] (o \\text): (valor, posição depois da chave), ou None quando o
    \\text não traz aspas (aí é um nome ou uma palavra lógica)."""
    m = _TEXTO_ABRE.match(texto, i)
    if not m:
        return None
    saida, j = [], m.end()
    while j < len(texto):
        e = _TEXTO_ESCAPE.match(texto, j)
        if e:
            saida.append(_TEXTO_CMD[e.group(1)] if e.group(1) else e.group(2))
            j = e.end()
            continue
        if texto[j] in '"”' or texto.startswith("''", j):
            k = j + (2 if texto.startswith("''", j) else 1)
            while k < len(texto) and texto[k].isspace():
                k += 1
            if k < len(texto) and texto[k] == "}":
                valor = "".join(saida)
                if len(valor) > L.MAX_TEXTO_VALOR:
                    raise L.ErroDeLeitura(diz("latex.texto_longo_demais_caracteres", f"texto longo demais (mais de {L.MAX_TEXTO_VALOR} caracteres)", MAX_TEXTO_VALOR=L.MAX_TEXTO_VALOR), i)
                return valor, k + 1
        if texto[j] == "\n":
            break
        saida.append(texto[j])
        j += 1
    raise L.ErroDeLeitura(diz("latex.texto_sem_aspa_fim", "texto sem a aspa do fim"), i)


_PARTE_DE_MATRIZ = re.compile(r"\\left\s*(?:\[|\\lbrack|\(|\||\\lbrace)|\\right\s*(?:\]|\\rbrack|\)|\||\\rbrace)|\\(?:lbrack|rbrack|mid|vert)(?![a-zA-Z])|\\[a-zA-Z]+|\\.|[\[\](){};|]", re.S)


def _matriz_escrita(texto: str, i: int, antes: list) -> tuple[str, int] | None:
    """Um colchete aberto em i com a matriz escrita à mão, `[1; 2 | 3; 4]`: (o bmatrix, a posição depois do colchete). None se é uma unidade: a unidade não tem
    `;` nem `|`, e não vem logo depois de um parêntese ou de um ponto e vírgula."""
    linhas, inicio, nivel, j = [[]], i, 0, i
    while True:
        m = _PARTE_DE_MATRIZ.search(texto, j)
        if not m:
            return None
        p, j = m.group(), m.end()
        abre = p in ("[", "(", "{", "\\lbrack") or p.startswith("\\left") and not re.match(r"\\left[a-zA-Z]", p)
        fecha = p in ("]", ")", "}", "\\rbrack") or p.startswith("\\right") and not re.match(r"\\right[a-zA-Z]", p)
        if fecha and nivel == 0:
            if "]" not in p and "rbrack" not in p:
                return None
            linhas[-1].append(texto[inicio:m.start()])
            break
        nivel += abre - fecha
        if nivel == 0 and p in (";", "|", "\\mid", "\\vert"):
            linhas[-1].append(texto[inicio:m.start()])
            inicio = j
            if p != ";":
                linhas.append([])
    if len(linhas) == 1 and len(linhas[0]) == 1 and not (antes and antes[-1].tipo == "sim" and antes[-1].texto in ("(", ";")):
        return None
    if any(not c.strip() for linha in linhas for c in linha):
        return None
    return "\\begin{bmatrix}" + "\\\\".join("&".join(linha) for linha in linhas) + "\\end{bmatrix}", j


def _ultimo_inteiro(no) -> str | None:
    """O inteiro que está logo antes da fração montada, sem sinal entre os dois: em 1 1/2 [in], o 1."""
    while isinstance(no, (L.Oposto, L.Operacao)):
        if isinstance(no, L.Operacao) and no.op != "*":
            return None
        no = no.arg if isinstance(no, L.Oposto) else no.dir
    return no.texto if isinstance(no, L.Numero) and no.texto.isdigit() else None


def _fracao_de_inteiros(no) -> str | None:
    while not (isinstance(no, L.Operacao) and no.op == "/"):  # 1/2 [in], 1/2·x e (1/2)^2 começam pela fração
        no = no.arg if isinstance(no, (L.Medida, L.Graus, L.Fatorial)) else no.expr if isinstance(no, L.Parenteses) else no.esq if isinstance(no, L.Operacao) else None
        if no is None:
            return None
    lados = no.esq, no.dir
    if not all(isinstance(n, L.Numero) and n.texto.isdigit() for n in lados) or int(lados[0].texto) >= int(lados[1].texto):
        return None  # 6 3/2 é produto: num número misto, a fração é menor que 1
    return "/".join(n.texto for n in lados)


def _simbolos(texto: str) -> list[T]:
    if len(texto) > MAX_TEXTO:
        raise L.ErroDeLeitura(diz("latex.formula_longa_demais", "fórmula longa demais"))
    saida: list[T] = []
    i = 0
    while i < len(texto):
        c = texto[i]
        if c.isspace() or c == "~":
            i += 1
            continue
        m = _NUM.match(texto, i)
        if m:
            escrito = m.group()
            # 2^3 500 é a potência vezes 500: o 3 é só o expoente. Em \frac1 2, o 1 é só o numerador
            if texto[:i].rstrip()[-1:] not in ("^", "_") and not _FRACAO_ABERTA.search(texto, 0, i):
                while (outro := _ESPACO_E_NUMERO.match(texto, m.end())):
                    escrito, m = f"{escrito} {outro.group(1)}", outro
            escrito = escrito.replace("\\mathord{,}", ".").replace("{,}", ",")
            lido, tamanho = L.numero_escrito(escrito, depois=texto[m.end():])
            if tamanho != len(escrito):  # 1E3 500: a potência de 10 já fechou o número, e o 500 sumia
                resto = escrito[tamanho:].split()[0]
                raise L.ErroDeLeitura(diz("latex.ha_espaco_entre_dois_numeros", f"há um espaço entre dois números, {lido} {resto}. Escreva {lido}*{resto}", lido=lido, resto=resto), i)
            saida.append(T("num", lido, i))
            i = m.end()
            continue
        if texto.startswith(":=", i):
            saida.append(T("sim", ":=", i))
            i += 2
            continue
        if c == "\\" and texto.startswith("\\text", i):
            achado = _texto_entre_aspas(texto, i)
            if achado is not None:
                saida.append(T("texto", '"' + achado[0], i))
                i = achado[1]
                continue
        if c == "\\":
            m = _CMD.match(texto, i)
            cmd = m.group()
            i = m.end()
            if cmd in _ESPACOS:
                continue
            mu = _ABRE_UNIDADE.match(texto, m.start())
            if mu:
                escrita = _matriz_escrita(texto, mu.end(), saida)
                if escrita:
                    saida += _simbolos(escrita[0])[:-1]
                    i = escrita[1]
                    continue
                fecha = _FECHA_UNIDADE.search(texto, mu.end())
                if not fecha:
                    raise L.ErroDeLeitura(diz("latex.unidade_sem_fim", "unidade sem ] no fim"), m.start())
                saida.append(T("unid", latex_para_unidade(texto[mu.end():fecha.start()]), m.start()))
                i = fecha.end()
                continue
            if cmd in ("\\left", "\\right", "\\bigl", "\\bigr", "\\Bigl", "\\Bigr"):
                while i < len(texto) and texto[i].isspace():
                    i += 1
                d = _CMD.match(texto, i) if texto.startswith("\\", i) else None
                delim = d.group() if d else texto[i:i + 1]
                i = d.end() if d else i + 1
                lado = "abre" if cmd in ("\\left", "\\bigl", "\\Bigl") else "fecha"
                if delim in ("(", ")"):
                    saida.append(T("sim", "(" if lado == "abre" else ")", m.start()))
                elif delim in ("|", "\\vert", "\\lvert", "\\rvert"):
                    saida.append(T("sim", "|<" if lado == "abre" else "|>", m.start()))
                else:
                    raise L.ErroDeLeitura(diz("latex.nao_entendi_parentese", f"não entendi o parêntese {delim!r}", delim=repr(delim)), m.start())
                continue
            if cmd in _DEFINIR:
                saida.append(T("sim", ":=", m.start()))
                continue
            if cmd in ("\\begin", "\\end"):  # \begin{bmatrix} ... \end{bmatrix}
                amb = re.match(r"\s*\{\s*([a-zA-Z]+)\s*\}", texto[i:])
                if not amb or amb.group(1) not in _MATRIZES:
                    raise L.ErroDeLeitura(diz("latex.so_conheco_matrizes_pmatrix_bmatrix", "só conheço as matrizes pmatrix, bmatrix, matrix e vmatrix"), m.start())
                saida.append(T("mat" if cmd == "\\begin" else "fimmat", amb.group(1), m.start()))
                i += amb.end()
                continue
            saida.append(T("cmd", cmd, m.start()))
            continue
        if c == "º" and orientacao.ordinal(texto, i, saida):
            c = "°"
        if c.isalpha():
            saida.append(T("letra", c, i))
            i += 1
            continue
        if c == "°":
            saida.append(T("cmd", "\\degree", i))
            i += 1
            continue
        if c == "[":
            escrita = _matriz_escrita(texto, i + 1, saida)
            if escrita:
                saida += _simbolos(escrita[0])[:-1]
                i = escrita[1]
                continue
            fecha = _FECHA_UNIDADE.search(texto, i + 1)
            if not fecha:
                raise L.ErroDeLeitura(diz("latex.unidade_sem_fim", "unidade sem ] no fim"), i)
            saida.append(T("unid", latex_para_unidade(texto[i + 1:fecha.start()]), i))
            i = fecha.end()
            continue
        if c in "+-*/^_{}()=;|]<>!.&":
            saida.append(T("sim", c, i))
            i += 1
            continue
        if c == "−":
            saida.append(T("sim", "-", i))
            i += 1
            continue
        if c in "·×∠±∞…→":
            saida.append(T("cmd", {"·": "\\cdot", "×": "\\times", "∠": "\\angle", "±": "\\pm", "∞": "\\infty",
                                   "…": "\\ldots", "→": "\\to"}[c], i))
            i += 1
            continue
        raise L.ErroDeLeitura(diz("latex.nao_entendi_sinal", f"não entendi o sinal {c!r}", c=repr(c)), i)
    saida.append(T("fim", "", len(texto)))
    return saida


_PREC = {"ou": 2, "xor": 2, "e": 4, "cmp": 8, "+": 10, "-": 10, "±": 10, "∠": 15, "*": 20, "×": 20, "/": 22}
_CMD_COMPARACAO = {"\\le": "<=", "\\leq": "<=", "\\ge": ">=", "\\geq": ">=", "\\ne": "<>", "\\neq": "<>",
                   "\\lt": "<", "\\gt": ">", "\\equiv": "=="}
# lógicos. O editor escreve \operatorname{e}, \operatorname{ou}, \operatorname{xor} e \operatorname{não}
# (a paleta); \land, \lor, \oplus, \neg e \lnot também valem (colar LaTeX de fora).
_CMD_LOGICO = {"\\land": "e", "\\wedge": "e", "\\lor": "ou", "\\vee": "ou", "\\oplus": "xor", "\\veebar": "xor"}
_CMD_NAO = ("\\neg", "\\lnot")
_OPOSTO = 21


class _Leitor:
    na_equacao = False  # dentro de resolver(...) e isolar(...), onde o = é da equação
    nomes = frozenset()  # os nomes que a folha define: com d e dt na folha, \\frac{d}{dt} é uma divisão

    def __init__(self, texto: str):
        self.texto = texto
        self.s = _simbolos(texto)
        self.i = 0
        self.profundidade = 0

    def ver(self, k: int = 0) -> T:
        return self.s[min(self.i + k, len(self.s) - 1)]

    def pegar(self) -> T:
        t = self.s[self.i]
        self.i += 1
        return t

    def e(self, texto: str, k: int = 0) -> bool:
        t = self.ver(k)
        return t.tipo in ("sim", "cmd") and t.texto == texto

    def esperar(self, texto: str) -> T:
        t = self.pegar()
        if t.texto != texto:
            raise L.ErroDeLeitura(diz("linear.esperava", f"esperava {texto!r}", texto=repr(texto)), t.pos)
        return t

    # ---------- expressões ----------

    def _comparacao(self) -> tuple[str, int] | None:
        """Devolve (operador, quantos símbolos ele ocupa) se vier uma comparação."""
        t = self.ver()
        if t.tipo == "cmd" and t.texto in _CMD_COMPARACAO:
            return _CMD_COMPARACAO[t.texto], 1
        if t.tipo == "sim" and t.texto in "<>":
            if self.e("=", 1):
                return t.texto + "=", 2
            if t.texto == "<" and self.e(">", 1):
                return "<>", 2
            return t.texto, 1
        if self.e("=") and self.e("=", 1):
            return "==", 2
        return None

    def _recusar_diferente(self) -> None:
        """`!=` é o fatorial e o sinal de igual (`5!=`), e na equação do resolver também (`x! = 6`). Com uma conta depois, quem escreveu podia querer ≠: recusa e
        ensina, como no texto."""
        depois = self.ver(2)
        if not self.na_equacao and self.e("!") and self.e("=", 1) and (self._comeca_primario(depois) and depois.tipo != "unid" or self.e("-", 2) or self.e("{", 2)):
            raise L.ErroDeLeitura(L.dicas.DIFERENTE, self.ver().pos)

    def _palavra(self, k: int = 0) -> tuple[str, int] | None:
        """\\operatorname{palavra} ou \\text{palavra} a partir de ver(k): (palavra, quantos símbolos ocupa)."""
        t = self.ver(k)
        if t.tipo != "cmd" or t.texto not in ("\\operatorname", "\\text") or not self.e("{", k + 1):
            return None
        letras, j = [], k + 2
        dentro = self.ver(j).tipo == "cmd" and self.ver(j).texto == "\\mathrm" and self.e("{", j + 1)  # o editor grava o `e` como \operatorname{\mathrm{e}}
        j += 2 * dentro
        while self.ver(j).tipo == "letra":
            letras.append(self.ver(j).texto)
            j += 1
        if letras and self.e("}", j) and (not dentro or self.e("}", j + 1)):
            return "".join(letras), j + 1 + dentro - k
        return None

    def _logico(self) -> tuple[str, int] | None:
        t = self.ver()
        if t.tipo == "cmd" and t.texto in _CMD_LOGICO:
            return _CMD_LOGICO[t.texto], 1
        p = self._palavra()
        if p and p[0] in L.PALAVRAS_LOGICAS:
            return L.PALAVRAS_LOGICAS[p[0]], p[1]
        return None

    def _nao(self) -> int:
        """Quantos símbolos ocupa um "não" que começa aqui (0 se não há)."""
        if self.ver().tipo == "cmd" and self.ver().texto in _CMD_NAO:
            return 1
        p = self._palavra()
        return p[1] if p and p[0] in L.PALAVRAS_NAO else 0

    def _operador(self) -> str | None:
        t = self.ver()
        if self._comparacao():
            return "cmp"
        if t.tipo == "sim" and t.texto in "+-/":
            return t.texto
        if t.texto in _PRODUTO:
            return "*"
        if t.tipo == "cmd" and t.texto in _OPERADORES_CMD:
            return _OPERADORES_CMD[t.texto]
        if self._comeca_primario(t):
            return "implicito"
        return None

    def _comeca_primario(self, t: T) -> bool:
        if t.tipo in ("num", "letra"):
            return True
        if t.tipo in ("unid", "mat", "texto"):
            return True
        if t.tipo == "sim":
            return t.texto in ("(", "|<")
        if t.tipo == "cmd":
            nome = t.texto[1:]
            return (t.texto in _FRACAO or nome in GREGAS.values() or nome in COMANDOS or
                    t.texto in ("\\infty", "\\sqrt", "\\mcraiz", "\\sum", "\\prod", "\\int", "\\lim", "\\mathrm", "\\operatorname", "\\text",
                                "\\mathit"))
        return False

    def expr(self, minimo: int = 0):
        self.profundidade += 1
        if self.profundidade > L.MAX_PROFUNDIDADE:
            raise L.ErroDeLeitura(diz("latex.formula_aninhada_demais", "fórmula aninhada demais"))
        esq = self.prefixo(minimo)
        while True:
            logico = self._logico()
            if logico:
                p = _PREC[logico[0]]
                if p <= minimo:
                    break
                for _ in range(logico[1]):
                    self.pegar()
                esq = L.Operacao(logico[0], esq, self.expr(p + 1))
                continue
            op = self._operador()
            if op is None:
                break
            p = _PREC["*" if op == "implicito" else op]
            if p < minimo or p == minimo:
                break
            if op == "cmp":
                op, quantos = self._comparacao()
                for _ in range(quantos):
                    self.pegar()
                dir_ = self.expr(p + 1)
                esq = L.Operacao(op, esq, dir_)
                if self._comparacao():
                    raise L.ErroDeLeitura(diz("latex.comparacao_vez", "uma comparação por vez"), self.ver().pos)
                continue
            if op != "implicito":
                self.pegar()
            misto = _ultimo_inteiro(esq) if op == "implicito" and self.ver().texto in _FRACAO else None
            dir_ = self.expr(p + 1)
            if misto is not None and (fracao := _fracao_de_inteiros(dir_)):
                raise L.ErroDeLeitura(diz("latex.numero_misto", f"{misto} {fracao} pode ser {misto} + {fracao} ou {misto} vezes {fracao}. Escreva com o sinal: ({misto}+{fracao}) ou {misto}*({fracao})", misto=misto, fracao=fracao))
            if op == "implicito":
                _recusar_medidas_juntas(esq, dir_)
                _recusar_grau_e_numero(esq, dir_)
            if op == "/":
                esq, dir_ = L.tirar_estrutura(esq), L.tirar_estrutura(dir_)
            esq = L.Operacao("*" if op == "implicito" else op, esq, dir_)
        self.profundidade -= 1
        return esq

    def prefixo(self, minimo: int = 0):
        """`minimo`: o da operação que vem antes, como em linear.py: 6 ÷ −2 ÷ 3 é (6 ÷ −2) ÷ 3."""
        quantos = self._nao()
        if quantos:
            for _ in range(quantos):
                self.pegar()
            return L.Nao(self.expr(L.NAO))
        if self.e("-"):
            self.pegar()
            return L.Oposto(self.expr(max(minimo, _OPOSTO)))
        if self.e("+"):
            self.pegar()
            return self.expr(max(minimo, _OPOSTO))
        if self.e("\\pm") or self.e("\\mp"):
            self.pegar()
            return L.MaisMenos(self.expr(max(minimo, _OPOSTO)))
        return self.potencia(self.posfixo(self.primario()))

    def _reticencias(self) -> int:
        """Quantos símbolos ocupa o .. ou o \\ldots da faixa aqui (0 se não há)."""
        if self.ver().tipo == "cmd" and self.ver().texto in _RETICENCIAS:
            return 1
        if self.e(".") and self.e(".", 1):
            return 3 if self.e(".", 2) else 2
        return 0

    def expr_faixa(self, passo: bool = True):
        """uma expressão, ou a faixa a..b (com passo, a;b..c)."""
        a = self.expr()
        n = self._reticencias()
        if n:
            for _ in range(n):
                self.pegar()
            return L.Faixa(a, None, self.expr())
        if passo and self.e(";"):
            pos = self.ver().pos
            self.pegar()
            b = self.expr()
            n = self._reticencias()
            if not n:
                raise L.ErroDeLeitura(diz("latex.faixa_passo_inicio_segundo_fim", "faixa com passo: início; segundo..fim (0; 0,5..10)"), pos)
            for _ in range(n):
                self.pegar()
            return L.Faixa(a, b, self.expr())
        return a

    def _tem_sufixo(self) -> bool:
        """Vem agora algo que se prende ao bloco inteiro de antes: unidade, índice, !, % ou °?"""
        return self.ver().tipo == "unid" or any(self.e(s) for s in ("\\mcindice", "!", "\\%", "\\degree", "\\circ")) or (
            self.e("^") and (self.e("\\circ", 1) or (self.e("{", 1) and self.e("\\circ", 2) and self.e("}", 3))))

    def posfixo(self, no):
        while self._tem_sufixo():
            self._recusar_diferente()
            # na tela a fração, a potência e o sinal formam um bloco. No texto, `1 / 2 [m]` seria 1/(2 [m]): o bloco entra entre parênteses
            if not isinstance(no, L.ATOMICOS):
                no = L.Parenteses(no)
            if self.ver().tipo == "unid":
                no = L.Medida(no, L.Unidade(L.ler_unidade(self.pegar().texto)))
            elif self.e("\\mcindice"):  # v_{[i]} e M_{[i;j]}, trocados antes dos símbolos
                self.pegar()
                self.esperar("{")
                args = [self.expr()]
                while self.e(";"):
                    self.pegar()
                    args.append(self.expr())
                self.esperar("}")
                no = L.Indice(no, tuple(args))
            elif self.e("!"):
                self.pegar()
                no = L.Fatorial(no)
            elif self.e("\\%"):
                self.pegar()
                no = L.Medida(no, L.PORCENTO, direta=True)
            elif self.e("\\degree") or self.e("\\circ"):
                self.pegar()
                no = L.Graus(no)
            else:  # ^\\circ
                for _ in range(2 if self.e("\\circ", 1) else 4):
                    self.pegar()
                no = L.Graus(no)
        return no

    def potencia(self, base):
        while self.e("^"):
            if self.e("\\circ", 1) or (self.e("{", 1) and self.e("\\circ", 2)):
                base = self.posfixo(base)
                continue
            self.pegar()
            expoente = self.grupo_ou_simbolo()
            L.recusar_expoente(base, expoente)
            if not isinstance(base, L.ATOMICOS) or \
                    (isinstance(base, L.Chamada) and base.nome in ("sum", "prod")) or L.derivada_2d(base) or \
                    L.integral_2d(base) or L.lim_2d(base):
                base = L.Parenteses(base)
            base = L.Operacao("^", base, expoente)
            base = self.posfixo(base)  # 8²% é (8²)%, e 3²! é (3²)!
        return base

    def grupo(self):
        """{ expr } com as chaves de estrutura do LaTeX."""
        self.esperar("{")
        if self.e("}"):
            raise L.ErroDeLeitura(diz("latex.ha_lugar_vazio_formula", "há um lugar vazio na fórmula"), self.ver().pos)
        dentro = self.expr()
        if self.e("=") and not self.e("=", 1):  # 2^3= sem sair do expoente
            raise L.ErroDeLeitura(diz("latex.ficou_dentro_expoente_raiz_fracao", "o = ficou dentro do expoente, da raiz ou da fração. Apague o =, saia com a seta → do teclado e digite de novo"), self.ver().pos)
        solto = next((s for s in (";", "<=", ">=", "==", "<", ">", "->", "\\to") if self.e(s)), None)
        if solto:
            solto = "->" if solto == "\\to" else solto
            raise L.ErroDeLeitura(diz("latex.ficou_dentro_expoente_raiz_fracao_2", f"o {solto} ficou dentro do expoente, da raiz ou da fração. Apague o {solto}, saia com a seta → do teclado e digite de novo", solto=solto), self.ver().pos)
        self.esperar("}")
        return dentro

    def grupo_ou_simbolo(self):
        if self.e("{"):
            return self.grupo()
        t = self.pegar()
        if t.tipo == "num":
            # TeX: sem chaves, o expoente (ou o limite da integral) é um caractere só. O editor escreve 2² seguido de
            # 3 como `2^23`, e ∫ de 0 a 2 de 3x como `\\int_0^23x`: o resto do número volta para a fila.
            if len(t.texto) > 1 and t.texto[1].isdigit():
                self.s.insert(self.i, T("num", t.texto[1:], t.pos + 1))
                return L.Numero(t.texto[0], L._numero_exato(t.texto[0]))
            if t.texto[1:2] in ("e", "E"):  # x²E − 10 chega como x^2E-10, e ½E − 10 como \frac12E-10: o 2 é do desenho de antes, e não de uma potência de 10
                self.s[self.i:self.i] = [T(s.tipo, s.texto, t.pos + 1 + s.pos) for s in _simbolos(t.texto[1:]) if s.tipo != "fim"]
                return L.Numero(t.texto[0], L._numero_exato(t.texto[0]))
            return L.Numero(t.texto, L._numero_exato(t.texto))
        if t.tipo == "letra":
            return L.Nome(t.texto)
        if t.tipo == "cmd" and t.texto[1:] in GREGAS.values():
            return L.Nome(_LETRA_DE_GREGA[t.texto[1:]])
        if t.tipo == "cmd" and t.texto == "\\infty":
            return L.Nome("∞")
        raise L.ErroDeLeitura(diz("latex.esperava_expoente", "esperava o expoente"), t.pos)

    def primario(self):
        t = self.ver()
        if t.tipo == "num":
            self.pegar()
            return L.Numero(t.texto, L._numero_exato(t.texto))
        if t.tipo == "unid":
            self.pegar()
            return L.Unidade(L.ler_unidade(t.texto))
        if t.tipo == "texto":
            self.pegar()
            return L.Texto(t.texto[1:])
        if t.tipo == "mat":
            return self._matriz()
        if self.e("{"):  # chaves soltas só agrupam: {R_{2}}_{[1]} é o índice de R_2
            dentro = self.grupo()
            atomico = (L.Numero, L.Nome, L.Chamada, L.Parenteses, L.MatrizLiteral, L.Indice)
            return dentro if isinstance(dentro, atomico) else L.Parenteses(dentro)
        if self.e("("):
            self.pegar()
            self.profundidade += 1
            dentro = self.expr_faixa()
            self.profundidade -= 1
            self.esperar(")")
            return L.Parenteses(dentro)
        if self.e("|<") or self.e("|"):
            fecha = "|>" if self.pegar().texto == "|<" else "|"
            dentro = self.expr()
            self.esperar(fecha)
            return L.Chamada("abs", (dentro,))
        if t.tipo == "cmd":
            if t.texto in _FRACAO:
                derivada = self._derivada()
                if derivada is not None:
                    return derivada
                self.pegar()
                return L.Operacao("/", self.grupo_ou_simbolo(), self.grupo_ou_simbolo())  # o editor escreve 1/5 como \\frac15
            if t.texto == "\\int":
                return self._integral()
            if t.texto == "\\sqrt":
                self.pegar()
                return L.Chamada("sqrt", (self.grupo_ou_simbolo(),))
            if t.texto == "\\mcraiz":
                self.pegar()
                indice = self.grupo()
                return L.Chamada("root", (self.grupo_ou_simbolo(), indice))
            if t.texto in ("\\sum", "\\prod"):
                return self._somatorio()
            if t.texto == "\\lim":
                return self._lim()
            if t.texto in ("\\mathrm", "\\operatorname", "\\text", "\\mathit"):
                self.pegar()
                return self._depois_do_nome(self._texto_do_grupo())
            nome = t.texto[1:]
            if nome in COMANDOS:
                self.pegar()
                return self._funcao(nome)
            if nome in GREGAS.values():
                return self._depois_do_nome(self._nome())
            if t.texto == "\\infty":
                self.pegar()
                return L.Nome("∞")
            if t.texto == "\\placeholder":
                raise L.ErroDeLeitura(diz("latex.ha_lugar_vazio_formula", "há um lugar vazio na fórmula"), t.pos)
            raise L.ErroDeLeitura(diz("latex.nao_conheco", f"não conheço {t.texto}", texto=t.texto), t.pos)
        if t.tipo == "letra":
            return self._depois_do_nome(self._nome())
        if t.tipo == "fim":
            raise L.ErroDeLeitura(diz("latex.formula_terminou_antes_hora", "a fórmula terminou antes da hora"), t.pos)
        if t.texto == "=" and self.i == 0 and self.ver(1).tipo != "fim":
            raise L.ErroDeLeitura(dicas.igual_na_frente(self.texto), t.pos)
        raise L.ErroDeLeitura(diz("latex.nao_esperava_aqui", f"não esperava {t.texto!r} aqui", texto=repr(t.texto)), t.pos)

    def _matriz(self, equacao: bool = False):
        """\\begin{bmatrix} a & b \\\\ c & d \\end{bmatrix} (também pmatrix e matrix; vmatrix é o determinante).
        No resolver, cada elemento pode ser uma equação."""
        abre = self.pegar()
        linhas, linha = [], []
        while True:
            t = self.ver()
            if t.tipo == "fimmat":
                if t.texto != abre.texto:
                    raise L.ErroDeLeitura(diz("latex.matriz_fecha_outro_nome", "a matriz fecha com outro nome"), t.pos)
                self.pegar()
                if linha:
                    linhas.append(tuple(linha))
                break
            elemento = self.expr()
            if equacao and self.e("=") and not self.e("=", 1):
                self.pegar()
                elemento = L.Operacao("=", elemento, self.expr())
            linha.append(elemento)
            if self.e("&"):
                self.pegar()
            elif self.e("\\\\"):
                self.pegar()
                linhas.append(tuple(linha))
                linha = []
            elif self.ver().tipo != "fimmat":
                raise L.ErroDeLeitura(diz("latex.matriz_separa_colunas_separa_linhas", "na matriz, & separa as colunas e \\\\ separa as linhas"), self.ver().pos)
        if not linhas:
            raise L.ErroDeLeitura(diz("latex.matriz_vazia", "matriz vazia"), abre.pos)
        if any(len(x) != len(linhas[0]) for x in linhas):
            raise L.ErroDeLeitura(diz("latex.matriz_linhas_tamanhos_diferentes", "matriz com linhas de tamanhos diferentes"), abre.pos)
        matriz = L.MatrizLiteral(tuple(linhas))
        return L.Chamada("det", (matriz,)) if abre.texto == "vmatrix" else matriz

    def _texto_do_grupo(self) -> str:
        self.esperar("{")
        partes = []
        while not self.e("}"):
            t = self.pegar()
            if t.tipo == "letra" or (t.tipo == "num" and "," not in t.texto):
                partes.append(t.texto)
            elif t.tipo == "cmd" and t.texto[1:] in GREGAS.values():
                partes.append(_LETRA_DE_GREGA[t.texto[1:]])
            elif t.tipo == "cmd" and t.texto in ("\\mathrm", "\\text", "\\mathit", "\\operatorname"):
                partes.append(self._texto_do_grupo())
            else:
                raise L.ErroDeLeitura(diz("latex.nome_sinal_estranho", "nome com sinal estranho"), t.pos)
        self.esperar("}")
        if not partes:
            raise L.ErroDeLeitura(diz("latex.nome_vazio", "nome vazio"))
        return "".join(partes)

    def _nome(self) -> str:
        """Letras (e gregas) coladas, depois dígitos, formam um nome só; subscrito opcional."""
        partes = []
        while True:
            t = self.ver()
            if partes and self._funcao_e_espaco("".join(partes)):
                break  # `sen θ`, com o espaço, é a função e o argumento, como em cos θ
            if t.tipo == "letra":
                partes.append(t.texto)
            elif t.tipo == "cmd" and t.texto[1:] in GREGAS.values() and t.texto[1:] not in COMANDOS:
                partes.append(_LETRA_DE_GREGA[t.texto[1:]])
            elif t.tipo == "num" and partes and re.fullmatch(r"\d+", t.texto):
                partes.append(t.texto)
                self.pegar()
                break
            else:
                break
            self.pegar()
        nome = "".join(partes)
        if partes and self.e(".") and self.ver(1).tipo in ("letra", "num"):
            # o ponto depois do nome é subscrito (v.max é v_{max})
            self.pegar()
            sub = []
            while self.ver().tipo == "letra" or (self.ver().tipo == "num" and re.fullmatch(r"\d+", self.ver().texto)):
                sub.append(self.pegar().texto)
            return f"{nome}_{''.join(sub)}"
        if self.e("_"):
            self.pegar()
            if self.e("{"):
                sub = self._texto_do_grupo()
            else:
                s = self.pegar()
                if s.tipo == "letra":
                    sub = s.texto
                elif s.tipo == "num" and re.fullmatch(r"\d+", s.texto):
                    sub = s.texto
                elif s.tipo == "cmd" and s.texto[1:] in GREGAS.values():
                    sub = _LETRA_DE_GREGA[s.texto[1:]]
                else:
                    raise L.ErroDeLeitura(diz("latex.nao_subscrito_entendi", "subscrito que não entendi"), s.pos)
            nome = f"{nome}_{sub}"
        return nome

    def _funcao_e_espaco(self, nome: str) -> bool:
        """`sen`, `tg`, `raiz`... e um espaço digitado antes do que vem agora: vale como o \\cos do editor. Se a folha tem um nome assim, vale o nome."""
        return self.texto[:self.ver().pos].rstrip().endswith("\\:") and self._comeca_primario(self.ver()) and nome not in self.nomes and nome in dicas._de_um_argumento()

    def _depois_do_nome(self, nome: str):
        if self.e("("):
            return L.Chamada(nome, self._argumentos(equacao=nome in L.EQUACAO))
        if self._funcao_e_espaco(nome):
            from .calculo import nome_oficial
            return self._funcao(nome_oficial(nome))
        if nome not in self.nomes and (dica := dicas.funcao_colada(nome, *self._resto_do_termo())):  # sen 2x chega como o nome sen2 e x
            raise L.ErroDeLeitura(dica)
        return L.Nome(nome)

    def _resto_do_termo(self) -> tuple[str, str]:
        """As letras e os algarismos colados depois do nome, e o que vem depois de um sinal de vezes ou de uma barra, para a dica mostrar a conta como a pessoa a quis."""
        def colado(k):
            saida = ""
            while self.ver(k).tipo in ("letra", "num") or (self.ver(k).tipo == "cmd" and self.ver(k).texto[1:] in GREGAS.values()):
                t = self.ver(k)
                saida += _LETRA_DE_GREGA[t.texto[1:]] if t.tipo == "cmd" else t.texto
                k += 1
            return saida, k
        saida, k = colado(0)
        if self.e("\\degree", k) or (self.e("^", k) and (self.e("\\circ", k + 1) or self.e("\\circ", k + 2))):
            return saida + "°", ""
        t = self.ver(k)
        sinal = "·" if t.texto in _PRODUTO else "/" if self.e("/", k) else ""
        return saida, sinal + (colado(k + 1)[0] or "…") if sinal else ""

    def _argumentos(self, equacao: bool = False) -> tuple:
        antes, self.na_equacao = self.na_equacao, equacao
        try:
            return self._ler_argumentos(equacao)
        finally:
            self.na_equacao = antes

    def _ler_argumentos(self, equacao: bool) -> tuple:
        self.esperar("(")
        if equacao and self.ver().tipo == "mat":  # vetor de equações
            args = [self.posfixo(self._matriz(equacao=True))]
        else:
            args = [self.expr_faixa(passo=False)]
        if equacao and self.e("=") and not self.e("=", 1):
            self.pegar()  # resolver(f(x) = g(x); x; chute)
            args = [L.Operacao("=", args[0], self.expr())]
        while self.e(";"):
            self.pegar()
            args.append(self.expr_faixa(passo=False))
        self.esperar(")")
        return tuple(args)

    def _funcao(self, nome: str):
        if self.e("("):
            return L.Chamada(nome, self._argumentos())
        # \sin x: o argumento é o que vem logo depois. Com o sinal de vezes escrito depois de um nome ou de um ângulo, o produto fica fora, como em qualquer livro: F·cos θ·d.
        # Fatores colados (cos 2x, sen xy), número seguido de vezes (cos 2·x) e barra (cos x/2) têm duas leituras: recusar e mostrar as duas
        antes, no = self.i, self.potencia(self.posfixo(self.primario()))
        op = self._operador()
        if op in ("implicito", "/") or op in ("*", "×") and not self._fechado(no):
            raise L.ErroDeLeitura(self._duas_leituras(nome, antes, no))
        return L.Chamada(nome, (no,))

    @staticmethod
    def _fechado(no) -> bool:
        """O argumento que ninguém lê junto do fator seguinte: um nome, com índice ou expoente (θ, v_1, x²), ou o que termina em ° ou unidade (30°, t [s]). O π e o e
        contam como número: em cos π·x cabem as duas leituras."""
        if isinstance(no, (L.Graus, L.Medida)):
            return True
        if isinstance(no, L.Operacao) and no.op == "^":
            no = no.esq
        if isinstance(no, L.Indice):
            no = no.base
        return isinstance(no, L.Nome) and no.nome not in ("π", "e")

    def _duas_leituras(self, nome: str, inicio: int, primeiro) -> str:
        """`cos 2x` -> cos(2x) ou cos(2)·x; `cos x/2` -> cos(x/2) ou cos(x)/2; `sen x cos x` -> sen(x)·cos(x) ou sen(x·cos(x))."""
        from .escrita import expr_linear

        def curto(no, junta=True):
            t = expr_linear(no).replace(" * ", "·").replace(" / ", "/")
            for a, b in (("sin(", "sen("), ("tan(", "tg(")):
                t = re.sub(r"(?<!\w)" + re.escape(a), b, t)
            return re.sub(r"(?<![/\d,])(\d+(?:,\d+)?)·(?=[^\W\d_]|\()", r"\1", t) if junta else t
        nome, barra, so = dicas.nome_na_tela(nome), self.e("/"), curto(primeiro)
        try:
            if barra or self._operador() != "implicito":
                self.pegar()
            fora = curto(self.expr(_PREC["*"] - 1), junta=not barra)  # depois da barra, 2L seria um denominador só
        except L.ErroDeLeitura:
            fora = "…"
        fora = f"{nome}({so}){'/' if barra else '·'}{fora}"
        try:
            self.i = inicio
            junto = curto(self.expr(_PREC["*"] - 1))
        except L.ErroDeLeitura:
            junto = f"{so}{'/' if barra else '·'}…"
        dentro = f"{nome}({junto})"
        return dicas.duas_leituras(*((fora, dentro) if re.search(r"·\w+\(", junto) else (dentro, fora)))

    def _somatorio(self):
        cmd = self.pegar().texto
        nome = "sum" if cmd == "\\sum" else "prod"
        if not self.e("_"):  # Σv, a soma dos elementos do vetor
            corpo = L.tirar_estrutura(self.expr(_PREC["*"] - 1))
            return L.Chamada(nome, (corpo,))
        self.esperar("_")
        self.esperar("{")
        indice = self._nome()
        if self.e("\\in"):  # \sum_{i\in v}, o índice percorre uma faixa ou um vetor
            self.pegar()
            faixa = self.expr_faixa(passo=False)
            self.esperar("}")
            corpo = L.tirar_estrutura(self.expr(_PREC["*"] - 1))
            return L.Chamada(nome, (L.Nome(indice), faixa, corpo))
        self.esperar("=")
        inicio = self.expr()
        self.esperar("}")
        self.esperar("^")
        fim = self.grupo_ou_simbolo()
        corpo = L.tirar_estrutura(self.expr(_PREC["*"] - 1))
        return L.Chamada("sum" if cmd == "\\sum" else "prod", (L.Nome(indice), inicio, fim, corpo))

    def _lim(self):
        """`\\lim_{x\\to a} corpo` (também \\rightarrow); o corpo vai até o fim do produto, como o Σ."""
        t = self.pegar()
        self.esperar("_")
        self.esperar("{")
        if not self._comeca_nome(0):
            raise L.ErroDeLeitura(diz("latex.lim_embaixo_vai_to", "no lim, embaixo vai x \\to a"), t.pos)
        variavel = self._nome()
        if not (self.e("\\to") or self.e("\\rightarrow") or self.e("\\longrightarrow")):
            raise L.ErroDeLeitura(diz("latex.lim_embaixo_vai_to", "no lim, embaixo vai x \\to a"), t.pos)
        self.pegar()
        ponto = self.expr()
        self.esperar("}")
        corpo = L.tirar_estrutura(self.expr(_PREC["*"] - 1))
        return L.Chamada("lim", (corpo, L.Nome(variavel), ponto))

    # ---------- derivada d/dx e integral com limites ----------

    def _diferencial(self, k: int) -> int:
        """Quantos símbolos ocupa o "d" de um diferencial em ver(k): `d` (1) ou `\\mathrm{d}` (4); 0 se não é. `\\mathit{d}` é o nome d."""
        t = self.ver(k)
        if t.tipo == "letra" and t.texto == "d":
            return 1
        if t.tipo == "cmd" and t.texto in ("\\mathrm", "\\operatorname", "\\text") and self.e("{", k + 1) \
                and self.ver(k + 2).tipo == "letra" and self.ver(k + 2).texto == "d" and self.e("}", k + 3):
            return 4
        return 0

    def _comeca_nome(self, k: int) -> bool:
        t = self.ver(k)
        return t.tipo == "letra" or (t.tipo == "cmd" and t.texto[1:] in GREGAS.values() and t.texto[1:] not in COMANDOS)

    def _derivada(self):
        """`\\frac{\\mathrm{d}}{\\mathrm{d}x}` seguido do corpo (até o fim do produto, como o Σ); None se a fração é outra coisa.

        O d reto é a marca da derivada. Com o d comum, `\\frac{d}{dx}` tanto pode ser a derivada quanto a divisão de d por dx: vale a que tem
        sentido com os nomes da folha, e, se os dois têm, a fórmula é recusada."""
        inicio = self.i
        try:
            self.pegar()
            self.esperar("{")
            n = self._diferencial(0)
            if not n or not self.e("}", n):
                raise L.ErroDeLeitura("")
            marcada = n == 4
            for _ in range(n + 1):
                self.pegar()
            self.esperar("{")
            if marcada and self.ver().texto == "\\mathrm":  # \\mathrm{d}t, ou \\mathrm{dt} de quem trocou a letra por cima
                self.pegar()
                junto = self._texto_do_grupo()
                if not junto.startswith("d"):
                    raise L.ErroDeLeitura("")
                variavel = junto[1:] or self._nome()
            else:
                n = self._diferencial(0)
                if not n or not self._comeca_nome(n):
                    raise L.ErroDeLeitura("")
                marcada = marcada or n == 4
                for _ in range(n):
                    self.pegar()
                variavel = self._nome()
            self.esperar("}")
        except L.ErroDeLeitura:
            self.i = inicio
            return None
        if not marcada:
            tem = [n in self.nomes for n in ("d", "d" + variavel)]
            if all(tem):
                self.i = inicio
                return None
            if any(tem):
                raise L.ErroDeLeitura(diz("latex.pode_derivada_divisao_derivar_use", f"d/d{variavel} pode ser a derivada em {variavel} ou a divisão de d por d{variavel}. Para derivar, use "
                                      f"derivada(f; {variavel}; {variavel}); para dividir, dê valor a d e a d{variavel}", variavel=variavel))
        if self.e("-") or self.e("+"):
            raise L.ErroDeLeitura(diz("latex.depois_vem_deriva_sinal_frente", f"depois de d/d{variavel} vem o que se deriva. Com sinal na frente, use parênteses: d/d{variavel}(-{variavel})", variavel=variavel))
        corpo = L.tirar_estrutura(self.expr(_PREC["*"] - 1))
        return L.Chamada("derivada", (corpo, L.Nome(variavel), L.Nome(variavel)))

    def _fim_do_diferencial(self, j: int, so_marcado: bool = False) -> int | None:
        """Se em s[j] começa um diferencial (d e o nome), o índice logo depois dele; senão None. O d reto (\\mathrm{d}) é a marca."""
        k = j - self.i
        n = self._diferencial(k)
        if not n or not self._comeca_nome(k + n) or (so_marcado and n != 4):
            return None
        guardado = self.i
        try:
            self.i = j + n
            self._nome()
            depois = self.i
        except L.ErroDeLeitura:
            return None
        finally:
            self.i = guardado
        if n == 4:
            return depois
        # "d" solto: precisa de um espaço (\\,) antes, ou ser o fim do termo (senão é o começo de um nome, como dt)
        antes = self.s[j - 1].pos if j > 0 else 0
        if re.search(r"\\[,;: ]|\\quad|\\qquad|\\thinspace|\\medspace|\\thickspace", self.texto[antes:self.s[j].pos]):
            return depois
        t = self.s[depois]
        termina = t.tipo == "fim" or (t.tipo == "sim" and t.texto in (")", "}", "=", ";", "+", "-", "|>", "|", "<", ">")) \
            or (t.tipo == "cmd" and (t.texto in _CMD_COMPARACAO or t.texto in _CMD_LOGICO))
        return depois if termina else None

    def _diferenciais(self, so_marcado: bool) -> list:
        """Onde esta integral pode acabar: os diferenciais fora de parênteses e que não são de uma integral de dentro."""
        j, nivel, dentro, achados = self.i, 0, 0, []
        while self.s[j].tipo != "fim":
            t = self.s[j]
            if t.tipo == "sim" and t.texto in ("{", "(", "|<"):
                nivel += 1
            elif t.tipo == "sim" and t.texto in ("}", ")", "|>"):
                nivel -= 1
                if nivel < 0:
                    break
            elif nivel == 0 and t.tipo == "cmd" and t.texto == "\\int" and not achados:
                dentro += 1
            elif nivel == 0 and self._fim_do_diferencial(j, so_marcado) is not None:
                if dentro == 0:
                    achados.append(j)
                dentro = max(0, dentro - 1)
            j += 1
        return achados

    def _integral(self):
        """`\\int_{a}^{b} corpo \\,dx`: o corpo vai até o diferencial (integrais dentro contam os seus)."""
        self.pegar()
        limites = {}
        for _ in range(2):
            if self.e("_") and "_" not in limites:
                self.pegar()
                limites["_"] = self.grupo_ou_simbolo()
            elif self.e("^") and "^" not in limites:
                self.pegar()
                limites["^"] = self.grupo_ou_simbolo()
        if len(limites) == 1:
            raise L.ErroDeLeitura(diz("latex.integral_pede_dois_limites_baixo", "a integral pede os dois limites (de baixo e de cima) ou nenhum (indefinida)"),
                                  self.ver().pos)
        achados = self._diferenciais(True) or self._diferenciais(False)
        if not achados:
            raise L.ErroDeLeitura(diz("latex.integral_precisa_dx_fim", "a integral precisa do dx no fim"), self.s[self.i].pos)
        j = achados[0]
        if len(achados) > 1 and self._diferencial(j - self.i) == 1:
            nome = "".join(t.texto for t in self.s[j:self._fim_do_diferencial(j)])
            if nome in self.nomes:
                raise L.ErroDeLeitura(diz("latex.pode_seu_nome_fim_integral", f"{nome} pode ser o seu nome {nome} ou o fim da integral. Escreva integral(função; x; de; até), ou use a tecla &", nome=nome))
        if j == self.i:
            corpo = L.Numero("1", L._numero_exato("1"))  # ∫ dx
        else:
            sub = _Leitor.__new__(_Leitor)
            sub.texto, sub.s, sub.i, sub.profundidade = self.texto, self.s[self.i:j] + [T("fim", "", self.s[j].pos)], 0, \
                self.profundidade + 1
            sub.nomes = self.nomes
            corpo = sub.expr()
            sub.fim()
        n = self._diferencial(j - self.i)
        self.i = j + n
        variavel = self._nome()
        if not limites:  # a integral indefinida, ∫ f dx
            return L.Chamada("integral", (corpo, L.Nome(variavel)))
        return L.Chamada("integral", (corpo, L.Nome(variavel), limites["_"], limites["^"]))

    def fim(self):
        t = self.ver()
        if t.tipo != "fim":
            raise L.ErroDeLeitura(dicas.da_sobra(diz("latex.sobrou_fim_formula", f"sobrou {t.texto!r} no fim da fórmula", texto=repr(t.texto)), self.s[self.i - 1].texto if self.i else "", t.texto), t.pos)


def _recusar_grau_e_numero(esq, dir_) -> None:
    """45°30: quem escreve quer 45 graus e 30 minutos, e saía 45° vezes 30."""
    while isinstance(esq, L.Operacao) and esq.op in ("*", "×"):
        esq = esq.dir
    if isinstance(esq, L.Graus) and isinstance(esq.arg, L.Numero) and isinstance(dir_, L.Numero):
        a, b = esq.arg.texto, dir_.texto
        raise L.ErroDeLeitura(diz("latex.grau_e_numero", f"{a}°{b} deixa dúvida. Para graus e minutos, escreva {a}° + ({b}/60)°; para multiplicar, {a}° * {b}", a=a, b=b))


def _recusar_medidas_juntas(esq, dir_) -> None:
    """1 [h] 30 [min]: quem escreve quer a soma, e sem sinal entre as duas saía o produto, em s²."""
    from .escrita import expr_linear
    while isinstance(esq, L.Operacao) and esq.op in ("*", "×"):
        esq = esq.dir
    if all(isinstance(m, L.Medida) and not m.direta and isinstance(m.arg, L.Numero) for m in (esq, dir_)):
        a, b = expr_linear(esq), expr_linear(dir_)
        raise L.ErroDeLeitura(diz("latex.medidas_lado_a_lado", f"há duas medidas lado a lado, sem sinal. Para somar, escreva {a} + {b}; para multiplicar, {a} * {b}", a=a, b=b))


# 1.234E+05 digitado: o editor põe a potência, e até o =, dentro da marca do ponto. Com a potência, o ponto é decimal
_PONTO_COM_POTENCIA = re.compile(r"\\mathord\{,(\d+\s*(?:\\times|\\cdot)\s*10\^(?:\{[^{}]*\}|\d)(?:[^{}]|\{[^{}]*\})*)\}")


def _preparar(texto: str) -> str:
    texto = _PONTO_COM_POTENCIA.sub(r"{,}\1", texto)
    return _trocar_indice(_trocar_transposta(_trocar_raiz_n(texto)))


def ler_expressao_latex(texto: str, nomes=frozenset()):
    """Lê só uma expressão (sem := nem =), como um pedaço do editor. `nomes`: os que a folha define."""
    leitor = _Leitor(_preparar(texto))
    leitor.nomes = frozenset(nomes)
    expr = leitor.expr_faixa()
    leitor.fim()
    return expr


def _seta(leitor) -> bool:
    """etapa 4: a seta do → no fim de uma definição (`f:=x^2\\to`)."""
    if leitor.e("\\to") or leitor.e("\\rightarrow") or leitor.e("\\longrightarrow"):
        leitor.pegar()
        return True
    return False


def _alvo(leitor) -> str:
    """O nome antes de := (ou do índice, ou dos parâmetros)."""
    alvo = leitor.ver()
    if alvo.tipo not in ("letra", "cmd") or (alvo.tipo == "cmd" and alvo.texto not in
                                             ("\\mathrm", "\\operatorname") and alvo.texto[1:] not in GREGAS.values()):
        raise L.ErroDeLeitura(diz("latex.antes_vem_nome_definir", "antes de := vem o nome a definir"), alvo.pos)
    if alvo.texto in ("\\mathrm", "\\operatorname"):
        leitor.pegar()
        return leitor._texto_do_grupo()
    return leitor._nome()


def nomes_da_folha(formulas) -> frozenset:
    """Os nomes que as fórmulas (LaTeX do editor) definem, só pelo lado esquerdo."""
    return frozenset(n for f in formulas if isinstance(f, str) and (n := nome_definido(f)))


_DEFINE = re.compile(r"(?<!\\):=")  # 3 [m] = com um espaço antes do igual chega como \:=, que é o espaço \: e o =


_CRU = re.compile(r"\\texttt\{(.*)\}", re.S)


def cru(texto: str) -> str:
    """O texto do arquivo que o motor não lê, numa caixa de letras: a tela mostra o que está escrito, a conta recusa com o motivo, e gravar devolve o mesmo texto. Ia como se
    fosse fórmula do editor, e `2x^10 =` virava x¹ vezes 0."""
    from .escrita import escapar_texto
    return "\\texttt{" + escapar_texto(texto) + "}"


def texto_cru(latex) -> str | None:
    """O texto dentro da caixa de `cru`, ou None se a fórmula é outra coisa. A tela mostra e edita esse texto num campo de letras (web/src/folha/textoCru.ts, com a mesma escrita):
    ele nunca passa pelo editor de fórmulas, que trocaria sinais ao montar."""
    from .escrita import sem_escape
    achado = _CRU.fullmatch(latex) if isinstance(latex, str) else None
    return None if achado is None else sem_escape(achado.group(1)).replace("{,}", ",")  # a tela em inglês já gravou 3{,}0·108


def nome_definido(texto: str) -> str | None:
    """Como linear.nome_definido, para o LaTeX do editor."""
    if (letras := texto_cru(texto)) is not None:
        return L.nome_definido(letras)
    partes = _DEFINE.split(texto, maxsplit=1)
    if len(partes) < 2:
        return None
    esquerda = partes[0]
    for pedaco in (esquerda, re.split(r"\\left|\(|_\{\\left|_\{\[", esquerda, maxsplit=1)[0]):
        try:
            leitor = _Leitor(_preparar(pedaco))
            nome = _alvo(leitor)
        except Exception:  # noqa: BLE001 - uma fórmula estranha não pode levar a folha inteira junto
            continue
        return nome if leitor.ver().tipo == "fim" or leitor.e("(") or leitor.e("\\mcindice") else None
    return None


def ler_latex(texto: str, nomes=frozenset(), *, em_texto: bool = False):
    """Lê o LaTeX de uma fórmula do editor e devolve Definicao, DefinicaoDeFuncao ou Pergunta. `nomes`: os que a folha define."""
    try:
        return _ler_latex(texto, nomes, em_texto)
    except L.ErroDeLeitura as erro:
        if melhor := dicas.do_operador(erro, _em_texto(texto), L.ler_formula) or orientacao.leitura(texto, frase(erro)):
            raise L.ErroDeLeitura(melhor, erro.posicao) from None
        raise
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ArithmeticError, RecursionError) as e:  # o erro é desta fórmula, e não da folha
        raise L.ErroDeLeitura(diz("latex.nao_entendi_formula", "não entendi esta fórmula")) from e


_SINAIS_EM_TEXTO = ((r"\\(?:left|right)(?![A-Za-z])", ""), (r"\\(?:le|leq|leqslant)(?![A-Za-z])", "<="), (r"\\(?:ge|geq|geqslant)(?![A-Za-z])", ">="),
                    (r"\\lt(?![A-Za-z])", "<"), (r"\\gt(?![A-Za-z])", ">"), (r"\\(?:ne|neq)(?![A-Za-z])", "<>"), (r"\\(?:lvert|rvert|vert|mid)(?![A-Za-z])", "|"), (r"\\(?:cdot|times)(?![A-Za-z])", "*"),
                    (r"\\equiv(?![A-Za-z])", "=="), (r"\\(?:to|rightarrow)(?![A-Za-z])", "->"), (r"\\Rightarrow(?![A-Za-z])", "=>"), (r"\\Leftarrow(?![A-Za-z])", "=<"), (r"\\coloneqq?(?![A-Za-z])", ":="), (r"\\&", "&"), (r"\\(?:[:;,! ]|quad(?![A-Za-z]))", " "),
                    (r"\{([,;.])\}", r"\1"), (r"\^\{(-?\w+)\}", r"^\1"), (r"\\(pi|alpha|beta|gamma|delta|theta|lambda|mu|rho|sigma|tau|phi|omega)(?![A-Za-z])", r"\1"),
                    (r"_\{(\w+)\}", r"_\1"), (r"\\(?:operatorname|mathrm)\{([^{}]*)\}", r"\1"))


def _em_texto(latex: str) -> str | None:
    """A fórmula simples, de uma linha só, como se digita; None se há fração, raiz, matriz ou outra coisa que não cabe numa linha."""
    if texto_cru(latex) is not None:
        return None  # já passou por ler_formula
    for forma, troca in _SINAIS_EM_TEXTO:
        latex = re.sub(forma, troca, latex)
    junto = lambda t: t if re.fullmatch(r"\w+", t) else f"({t})"  # noqa: E731
    for _ in range(6):  # de dentro para fora: a fração, a raiz e a potência de uma conta
        antes, latex = latex, re.sub(r"(?<![/^])\\d?frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: f"{junto(m[1])}/{junto(m[2])}", latex)
        latex = re.sub(r"\^\{([^{}]*)\}", r"^(\1)", re.sub(r"\\sqrt\{([^{}]*)\}", r"raiz(\1)", latex))
        if latex == antes:
            break
    return None if re.search(r"[\\{}]", latex) else latex


def _ler_latex(texto: str, nomes, em_texto: bool = False):
    if (letras := texto_cru(texto)) is not None:
        try:
            return L.ler_campo(letras, em_texto=em_texto)
        except L.ErroDeLeitura as e:
            if dicas.letras_de_fora(letras):  # 𝐹 = 𝑚𝑎, copiado de um PDF: há dois consertos a fazer
                raise L.ErroDeLeitura(dicas.com_letras_de_fora(frase(e), letras)) from None
            raise
    if m := re.search(r"(?<![A-Za-z\\])PI\s*\\left\(\s*\\right\)", texto, re.I):  # PI() da planilha
        raise L.ErroDeLeitura(dicas.escrita_do_caderno("PI()"))
    if "\\texttt" in texto:  # o texto colado no meio de uma fórmula; o editor parte a caixa em várias
        from .escrita import sem_escape
        letras = re.sub(r"\\textasciicircum(?:\{\})?", "^", texto)
        letras = sem_escape(re.sub(r"\}\s*(?:\{\}\s*)?\\texttt\{", "", letras).replace("\\texttt{", " ")).replace("}", "").replace("{", "")
        L.recusar_colado(letras)
        for m in re.finditer(r"(?<![\w.,])\d+\.10(?=\s*\^)", letras):
            L.numero_escrito(letras, m.start())
    if not texto.strip():
        raise L.ErroDeLeitura(diz("latex.formula_vazia", "fórmula vazia"))
    texto = _preparar(texto)
    leitor = _Leitor(texto)
    leitor.nomes = frozenset(nomes)
    if any(t.texto == ":=" and t.tipo == "sim" for t in leitor.s):
        nome = _alvo(leitor)
        if leitor.e("\\mcindice"):  # v_{[2]} := 5: atribuir a um elemento
            leitor.pegar()
            leitor.esperar("{")
            indices = [leitor.expr()]
            while leitor.e(";"):
                leitor.pegar()
                indices.append(leitor.expr())
            leitor.esperar("}")
            if len(indices) > 2:
                raise L.ErroDeLeitura(diz("latex.indice_posicao_vetor_duas_linha", "o índice tem uma posição (vetor) ou duas (linha; coluna)"))
            leitor.esperar(":=")
            expr = leitor.expr()
            simbolica = _seta(leitor)  # falta 1.0: v_{[2]} := expr \to guarda o elemento na forma simbólica
            leitor.fim()
            return L.DefinicaoDeElemento(nome, tuple(indices), expr, simbolica)
        if leitor.e("("):
            params = leitor._argumentos()
            if not all(isinstance(p, L.Nome) for p in params):
                raise L.ErroDeLeitura(diz("latex.parametros_funcao_nomes_separados", "os parâmetros da função são nomes, separados por ;"))
            nomes = tuple(p.nome for p in params)
            if len(set(nomes)) != len(nomes):
                raise L.ErroDeLeitura(diz("latex.parametro_repetido", "parâmetro repetido"))
            leitor.nomes |= {*nomes}
            leitor.esperar(":=")
            expr = leitor.expr()
            simbolica = _seta(leitor)
            leitor.fim()
            return L.DefinicaoDeFuncao(nome, nomes, expr, simbolica)
        leitor.esperar(":=")
        expr = leitor.expr_faixa()
        simbolica = _seta(leitor)
        leitor.fim()
        return L.Definicao(nome, expr, simbolica)
    expr = leitor.expr_faixa()
    if leitor.e("\\to") or leitor.e("\\rightarrow") or leitor.e("\\longrightarrow"):
        leitor.pegar()  # o → simbólico
        leitor.fim()
        return L.Simbolica(expr)
    if leitor.e("="):
        leitor.pegar()
        unidade = None
        if leitor.ver().tipo == "unid":
            unidade = L.Unidade(L.ler_unidade(leitor.pegar().texto))
        leitor.fim()
        return L.Pergunta(expr, unidade)
    leitor.fim()
    raise L.ErroDeLeitura(diz("latex.falta_definir_ver_resultado_resultado", "falta := para definir, = para ver o resultado ou → para o resultado simbólico"))


_RAIZ_N = re.compile(r"\\sqrt\s*\[")


def _trocar_raiz_n(texto: str, nivel: int = 0) -> str:
    r"""\sqrt[n]{x} vira \mcraiz{n}{x} antes dos símbolos (o "[" sozinho é reservado às unidades)."""
    if nivel > L.MAX_PROFUNDIDADE:
        raise L.ErroDeLeitura(diz("latex.formula_aninhada_demais", "fórmula aninhada demais"))
    m = _RAIZ_N.search(texto)
    if not m:
        return texto
    abertos, j = 1, m.end()
    while j < len(texto) and abertos:
        abertos += {"[": 1, "]": -1}.get(texto[j], 0)
        j += 1
    if abertos:
        raise L.ErroDeLeitura(diz("latex.raiz_esima_sem", "raiz n-ésima sem ]"))
    indice = _trocar_raiz_n(texto[m.end():j - 1], nivel + 1)
    return texto[:m.start()] + "\\mcraiz{" + indice + "}" + _trocar_raiz_n(texto[j:], nivel + 1)


_TRANSPOSTA = re.compile(r"\^\s*(?:\{\s*(?:\\top|\\intercal|\\mathsf\s*\{\s*T\s*\})\s*\}|\\top|\\intercal)")


def _trocar_transposta(texto: str) -> str:
    r"""M^{\top}, M^{\intercal} e M^{\mathsf{T}} são M^{T} (a transposta)."""
    return _TRANSPOSTA.sub("^{T}", texto)


_INDICE = re.compile(r"_\s*\{\s*(?=\\left\s*(?:\[|\\lbrack)|\\lbrack|\[)")
_ABRE_COLCHETE = re.compile(r"\\left\s*(?:\[|\\lbrack)|\\lbrack|\[")
_FECHA_COLCHETE = re.compile(r"\\right\s*(?:\]|\\rbrack)|\\rbrack|\]")


def _trocar_indice(texto: str, nivel: int = 0) -> str:
    r"""o índice é um subscrito só com o colchete, v_{\left\lbrack i\right\rbrack} (ou v_{[i]}); vira
    v\mcindice{i} antes dos símbolos, porque o "[" sozinho é das unidades."""
    if nivel > L.MAX_PROFUNDIDADE:
        raise L.ErroDeLeitura(diz("latex.formula_aninhada_demais", "fórmula aninhada demais"))
    m = _INDICE.search(texto)
    if not m:
        return texto
    abre = _ABRE_COLCHETE.match(texto, m.end())
    pos, nivel_colchete = abre.end(), 1
    while pos < len(texto):
        fecha = _FECHA_COLCHETE.match(texto, pos)
        if fecha:
            nivel_colchete -= 1
            if nivel_colchete == 0:
                break
            pos = fecha.end()
            continue
        outro = _ABRE_COLCHETE.match(texto, pos)
        if outro:
            nivel_colchete += 1
            pos = outro.end()
            continue
        pos += 1
    if nivel_colchete:
        raise L.ErroDeLeitura(diz("latex.indice_sem_fim", "índice sem ] no fim"))
    dentro = texto[abre.end():pos]
    depois = fecha.end()
    while depois < len(texto) and texto[depois].isspace():
        depois += 1
    if depois >= len(texto) or texto[depois] != "}":
        raise L.ErroDeLeitura(diz("latex.subscrito_indice_vai_so_colchete", "no subscrito do índice vai só o colchete: v_{[i]}"))
    return (texto[:m.start()] + "\\mcindice{" + _trocar_indice(dentro, nivel + 1) + "}" +
            _trocar_indice(texto[depois + 1:], nivel + 1))
