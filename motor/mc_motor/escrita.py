# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Os dois escritores da árvore: texto linear (arquivo .mcl e agente) e LaTeX (editor 2D).

A forma digitada fica: ordem dos termos, parênteses que o professor vê, o número como foi escrito. O SymPy não
desenha a entrada. Só o que é detalhe de escrita muda: espaços, ponto decimal (vira vírgula) e o produto sem
sinal (`2x` no editor vira `2 * x`).
"""
from __future__ import annotations

import re

from dataclasses import dataclass

from .mensagens import diz
from . import linear as L


@dataclass(frozen=True)
class ValorPosto:
    """o valor de uma variável já escrito em LaTeX, no lugar do nome (só para desenhar a substituição)."""
    latex: str

# ---------- texto linear ----------

_ATOMICO_FRACAO = (L.Numero, L.Nome, L.Chamada, L.Fatorial, L.Graus, L.Medida, L.Unidade, L.MatrizLiteral, L.Indice,
                   L.Texto)


def texto_linear(valor: str) -> str:
    """o texto entre aspas, com \\" para a aspa e \\\\ para a barra."""
    return '"' + valor.replace("\\", "\\\\").replace('"', '\\"') + '"'


def unidade_linear(no) -> str:
    """Árvore da unidade -> texto (`kΩ`, `m/s^2`, `kg*m^2/(s^3*A)`), com só os parênteses que a conta precisa."""
    if isinstance(no, L.Nome):
        return no.nome
    if isinstance(no, L.Numero):
        return no.texto
    if isinstance(no, L.Oposto):
        return "-" + unidade_linear(no.arg)
    if isinstance(no, L.Operacao) and no.op == "^":
        e = no.dir
        txt = unidade_linear(e)
        if not isinstance(e, L.Numero):
            txt = f"({txt})"
        base = unidade_linear(no.esq)
        return f"{base}^{txt}" if isinstance(no.esq, L.Nome) else f"({base})^{txt}"
    if isinstance(no, L.Operacao) and no.op in "*/":
        dir_ = unidade_linear(no.dir)
        if isinstance(no.dir, L.Operacao) and no.dir.op in "*/":
            dir_ = f"({dir_})"
        return f"{unidade_linear(no.esq)}{no.op}{dir_}"
    raise TypeError(diz("escrita.unidade_desconhecida", f"unidade desconhecida: {no!r}", no=repr(no)))
_LATEX_COMPARACAO = {"<": "<", ">": ">", "<=": "\\le ", ">=": "\\ge ", "==": "\\equiv ", "<>": "\\ne "}


def _grupo(texto: str) -> str:
    return f"({texto})"


def _encaixe(no, potencia_cabe: bool) -> str:
    """Numerador, denominador e expoente: o que não é atômico vai entre parênteses de estrutura. A potência liga
    mais forte que a fração e cabe no numerador e no denominador sem parênteses."""
    texto = expr_linear(no)
    if isinstance(no, _ATOMICO_FRACAO) or (potencia_cabe and isinstance(no, L.Operacao) and no.op == "^"):
        return texto
    return _grupo(texto)


def _base(no, escrever, envolver) -> str:
    """A base de uma potência: a unidade, o % e o ° também pedem parênteses, (5 [m])^2."""
    return envolver(escrever(no)) if isinstance(no, (L.Medida, L.Graus)) else _bloco(no, escrever, envolver)


def _bloco(no, escrever, envolver, unidade: bool = False) -> str:
    """O que recebe unidade, índice, expoente, !, % ou °: se não é um bloco só, vai entre parênteses. O leitor do editor já protege; isto é a
    trava para a árvore que vem de outro lugar (a resposta em letras, simplificar)."""
    texto = escrever(no)
    if isinstance(no, (*L.ATOMICOS, ValorPosto)) or (unidade and isinstance(no, L.Operacao) and no.op == "*" and isinstance(no.dir, L.ATOMICOS)):
        return texto  # 2 * x [m] já é a mesma grandeza que (2 * x) [m]
    return envolver(texto)


def expr_linear(no) -> str:
    if isinstance(no, L.Numero):
        return no.texto
    if isinstance(no, L.Texto):
        return texto_linear(no.valor)
    if isinstance(no, L.Nome):
        return _nome_linear(no.nome)
    if isinstance(no, L.Parenteses):
        return _grupo(expr_linear(no.expr))
    if isinstance(no, L.Medida):
        if no.direta:
            return _bloco(no.arg, expr_linear, _grupo) + "%"
        return f"{_bloco(no.arg, expr_linear, _grupo, True)} [{unidade_linear(no.unidade.expr)}]"
    if isinstance(no, L.Unidade):
        return f"[{unidade_linear(no.expr)}]"
    if isinstance(no, L.Fatorial):
        return _bloco(no.arg, expr_linear, _grupo) + "!"
    if isinstance(no, L.Graus):
        return _bloco(no.arg, expr_linear, _grupo) + "°"
    if isinstance(no, L.Oposto):
        return "-" + expr_linear(no.arg)
    if isinstance(no, L.Nao):
        return "não " + expr_linear(no.arg)
    if isinstance(no, L.Chamada):
        return f"{no.nome}({'; '.join(_argumento_linear(a) for a in no.args)})"
    if isinstance(no, L.Faixa):  # 0..10 e 0; 0,5..10
        if no.segundo is None:
            return f"{expr_linear(no.inicio)}..{expr_linear(no.fim)}"
        return f"{expr_linear(no.inicio)}; {expr_linear(no.segundo)}..{expr_linear(no.fim)}"
    if isinstance(no, L.MaisMenos):
        return "±" + expr_linear(no.arg)
    if isinstance(no, L.MatrizLiteral):  # [1; 2 | 3; 4]; a de um elemento só, [5;]
        if len(no.linhas) == 1 and len(no.linhas[0]) == 1:
            return f"[{expr_linear(no.linhas[0][0])};]"
        return "[" + " | ".join("; ".join(expr_linear(e) for e in linha) for linha in no.linhas) + "]"
    if isinstance(no, L.Indice):  # v_[2], M_[1; 2]
        return f"{_bloco(no.base, expr_linear, _grupo)}_[{'; '.join(expr_linear(a) for a in no.args)}]"
    if isinstance(no, L.Operacao):
        if no.op == "/":
            return f"{_encaixe(no.esq, True)} / {_encaixe(no.dir, True)}"
        if no.op == "^":
            e = _encaixe(no.dir, False)
            if isinstance(no.dir, (L.Medida, L.Graus)):
                e = f"({e})"  # 2^(30°): sem os parênteses, 10^2° teria duas leituras
            return f"{_base(no.esq, expr_linear, _grupo)}^{e}"
        return f"{expr_linear(no.esq)} {no.op} {expr_linear(no.dir)}"
    raise TypeError(diz("escrita.desconhecido", f"nó desconhecido: {no!r}", no=repr(no)))


def _argumento_linear(no) -> str:
    # o ; separa os argumentos: a faixa com passo vai entre parênteses dentro de uma chamada
    if isinstance(no, L.Faixa) and no.segundo is not None:
        return _grupo(expr_linear(no))
    return expr_linear(no)


def _nome_linear(nome: str) -> str:
    base, sep, sub = nome.partition("_")
    if not sep:
        return base
    return f"{base}_{sub}" if len(sub) == 1 else f"{base}_{{{sub}}}"


def linear(formula) -> str:
    """Escreve uma fórmula (Definicao, DefinicaoDeFuncao ou Pergunta) no texto linear canônico."""
    seta = " ->" if getattr(formula, "simbolica", False) else ""  # etapa 4: f := expr ->
    if isinstance(formula, L.Definicao):
        return f"{_nome_linear(formula.nome)} := {expr_linear(formula.expr)}{seta}"
    if isinstance(formula, L.DefinicaoDeFuncao):
        return (f"{_nome_linear(formula.nome)}({'; '.join(map(_nome_linear, formula.params))}) := "
                f"{expr_linear(formula.expr)}{seta}")
    if isinstance(formula, L.DefinicaoDeElemento):  # v_[2] := 5
        return (f"{_nome_linear(formula.nome)}_[{'; '.join(expr_linear(a) for a in formula.indices)}] := "
                f"{expr_linear(formula.expr)}{seta}")
    if isinstance(formula, L.Pergunta):
        if formula.unidade is not None:
            return f"{expr_linear(formula.expr)} = [{unidade_linear(formula.unidade.expr)}]"
        return f"{expr_linear(formula.expr)} ="
    if isinstance(formula, L.Simbolica):
        return f"{expr_linear(formula.expr)} ->"
    raise TypeError(diz("escrita.formula_desconhecida", f"fórmula desconhecida: {formula!r}", formula=repr(formula)))


# ---------- LaTeX ----------

GREGAS = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "varepsilon", "ϵ": "epsilon", "ζ": "zeta",
    "η": "eta", "θ": "theta", "ϑ": "vartheta", "ι": "iota", "κ": "kappa", "λ": "lambda", "μ": "mu", "ν": "nu",
    "ξ": "xi", "π": "pi", "ρ": "rho", "σ": "sigma", "τ": "tau", "υ": "upsilon", "φ": "varphi", "ϕ": "phi",
    "χ": "chi", "ψ": "psi", "ω": "omega", "Γ": "Gamma", "Δ": "Delta", "Θ": "Theta", "Λ": "Lambda", "Ξ": "Xi",
    "Π": "Pi", "Σ": "Sigma", "Φ": "Phi", "Ψ": "Psi", "Ω": "Omega",
    "ħ": "hbar",  # constante de Planck reduzida
}
# funções que o LaTeX tem como comando; as outras vão em \operatorname{...}
COMANDOS = {"sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh", "coth", "ln", "log", "exp",
            "arcsin", "arccos", "arctan", "max", "min"}


def _letras_latex(texto: str) -> str:
    saida = []
    for i, c in enumerate(texto):
        if c in GREGAS:
            cmd = "\\" + GREGAS[c]
            # depois de um comando, uma letra colada precisa de espaço
            saida.append(cmd + (" " if i + 1 < len(texto) and texto[i + 1].isalpha() and texto[i + 1] not in GREGAS else ""))
        else:
            saida.append(c)
    return "".join(saida)


def _nome_latex(nome: str) -> str:
    if nome == "∞":
        return "\\infty "
    base, sep, sub = nome.partition("_")
    texto = _letras_latex(base)
    if sep:
        texto += f"_{{{_letras_latex(sub)}}}" if len(sub) > 1 else f"_{_letras_latex(sub)}"
    return texto


def _nome_unidade_latex(nome: str) -> str:
    partes = []
    for c in nome:
        if c == "°":
            partes.append("\\degree ")
        elif c in GREGAS or c == "Δ":
            partes.append("\\" + GREGAS.get(c, "Delta") + " ")
        elif c == "%":
            partes.append("\\%")
        else:
            partes.append(c)
    return "\\mathrm{" + "".join(partes).strip() + "}"


def unidade_latex(no) -> str:
    if isinstance(no, L.Nome):
        return _nome_unidade_latex(no.nome)
    if isinstance(no, L.Numero):
        return _numero_latex(no.texto)
    if isinstance(no, L.Oposto):
        return "-" + unidade_latex(no.arg)
    if isinstance(no, L.Operacao) and no.op == "^":
        base = unidade_latex(no.esq)
        if not isinstance(no.esq, L.Nome):
            base = f"\\left({base}\\right)"
        return f"{base}^{{{unidade_latex(no.dir)}}}"
    if isinstance(no, L.Operacao) and no.op == "/":
        return f"\\frac{{{unidade_latex(no.esq)}}}{{{unidade_latex(no.dir)}}}"
    if isinstance(no, L.Operacao) and no.op == "*":
        return f"{unidade_latex(no.esq)}\\cdot {unidade_latex(no.dir)}"
    raise TypeError(diz("escrita.unidade_desconhecida", f"unidade desconhecida: {no!r}", no=repr(no)))


def _numero_latex(texto: str) -> str:
    return texto.replace(",", "{,}")


# dentro do \text{...}, os sinais especiais do LaTeX vão escapados
_ESCAPES_TEXTO = {"\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "$": "\\$", "&": "\\&", "#": "\\#",
                  "_": "\\_", "%": "\\%", "^": "\\textasciicircum{}", "~": "\\textasciitilde{}",
                  '"': "\\textquotedbl{}"}


def escapar_texto(valor: str) -> str:
    return "".join(_ESCAPES_TEXTO.get(c, c) for c in valor)


def sem_escape(texto: str) -> str:
    """A volta de escapar_texto."""
    volta = {v: k for k, v in _ESCAPES_TEXTO.items()}
    return re.sub("|".join(map(re.escape, sorted(volta, key=len, reverse=True))), lambda m: volta[m.group()], texto)


def texto_latex(valor: str) -> str:
    """o texto como valor, `\\text{"abc"}` (as aspas mostram que é texto, e não um nome)."""
    return '\\text{"' + "".join(_ESCAPES_TEXTO.get(c, c) for c in valor) + '"}'


def _envolver(texto: str) -> str:
    return f"\\left({texto}\\right)"


def expr_latex(no) -> str:
    if isinstance(no, ValorPosto):
        return no.latex
    if isinstance(no, L.Numero):
        return _numero_latex(no.texto)
    if isinstance(no, L.Texto):
        return texto_latex(no.valor)
    if isinstance(no, L.Nome):
        return _nome_latex(no.nome)
    if isinstance(no, L.Parenteses):
        return _envolver(expr_latex(no.expr))
    if isinstance(no, L.Medida):
        if no.direta:
            return _bloco(no.arg, expr_latex, _envolver) + "\\%"
        return f"{_bloco(no.arg, expr_latex, _envolver, True)}\\left\\lbrack {unidade_latex(no.unidade.expr)}\\right\\rbrack "
    if isinstance(no, L.Unidade):
        return f"\\left\\lbrack {unidade_latex(no.expr)}\\right\\rbrack "
    if isinstance(no, L.Fatorial):
        return _bloco(no.arg, expr_latex, _envolver) + "!"
    if isinstance(no, L.Graus):
        return _bloco(no.arg, expr_latex, _envolver) + "\\degree"
    if isinstance(no, L.Oposto):
        return "-" + expr_latex(no.arg)
    if isinstance(no, L.Nao):
        return "\\operatorname{não}" + expr_latex(no.arg)
    if isinstance(no, L.Chamada):
        return _chamada_latex(no)
    if isinstance(no, L.Faixa):  # 0\ldots 10 e 0;0{,}5\ldots 10
        meio = "" if no.segundo is None else f";{expr_latex(no.segundo)}"
        return f"{expr_latex(no.inicio)}{meio}\\ldots {expr_latex(no.fim)}"
    if isinstance(no, L.MaisMenos):
        return "\\pm " + expr_latex(no.arg)
    if isinstance(no, L.MatrizLiteral):  # matriz entre colchetes
        corpo = "\\\\".join("&".join(expr_latex(e) for e in linha) for linha in no.linhas)
        return f"\\begin{{bmatrix}}{corpo}\\end{{bmatrix}}"
    if isinstance(no, L.Indice):  # o índice é um subscrito entre colchetes, v_{[2]}
        base = _bloco(no.base, expr_latex, _envolver)
        if isinstance(no.base, L.Indice) or (isinstance(no.base, L.Nome) and "_" in no.base.nome):
            base = "{" + base + "}"
        args = ";".join(expr_latex(a) for a in no.args)
        return f"{base}_{{\\left\\lbrack {args}\\right\\rbrack}}"
    if isinstance(no, L.Operacao):
        if no.op == "/":
            if no.esq == L.Nome("d") and isinstance(no.dir, L.Nome) and no.dir.nome.startswith("d") and len(no.dir.nome) > 1:
                return f"\\frac{{\\mathit{{d}}}}{{{expr_latex(no.dir)}}}"  # d dividido por dt: o d inclinado é a marca de que não é a derivada
            return f"\\frac{{{expr_latex(no.esq)}}}{{{expr_latex(no.dir)}}}"
        if no.op == "^":
            return f"{_base(no.esq, expr_latex, _envolver)}^{{{expr_latex(no.dir)}}}"
        if no.op in _LATEX_COMPARACAO:
            return f"{expr_latex(no.esq)}{_LATEX_COMPARACAO[no.op]}{expr_latex(no.dir)}"
        if no.op in L.LOGICOS:
            return f"{expr_latex(no.esq)}\\operatorname{{{no.op}}}{expr_latex(no.dir)}"
        if no.op == "*":
            dir_ = expr_latex(no.dir)
            return f"{expr_latex(no.esq)}\\cdot{' ' if dir_[:1].isalpha() else ''}{dir_}"
        if no.op in ("×", "∠", "±"):  # produto vetorial forma polar mais ou menos
            cmd = {"×": "\\times", "∠": "\\angle", "±": "\\pm"}[no.op]
            dir_ = expr_latex(no.dir)
            return f"{expr_latex(no.esq)}{cmd}{' ' if dir_[:1].isalpha() else ''}{dir_}"
        return f"{expr_latex(no.esq)}{no.op}{expr_latex(no.dir)}"
    raise TypeError(diz("escrita.desconhecido", f"nó desconhecido: {no!r}", no=repr(no)))


def _corpo_somatorio(no) -> str:
    # o corpo de Σ e Π vai até o fim do produto; soma e subtração no corpo precisam de parênteses de estrutura
    texto = expr_latex(no)
    if isinstance(no, L.Parenteses) or (isinstance(no, L.Operacao) and no.op in "+-") or isinstance(no, L.Oposto):
        return _envolver(texto)
    return texto


def _chamada_latex(no: L.Chamada) -> str:
    args = no.args
    if L.derivada_2d(no):  # d/dx no valor de x definido acima
        return f"\\frac{{\\mathrm{{d}}}}{{\\mathrm{{d}}{_nome_latex(args[1].nome)}}}{_corpo_somatorio(args[0])}"
    if L.integral_2d(no) and len(args) == 2:  # a integral indefinida, sem limites
        return f"\\int {expr_latex(args[0])}\\,\\mathrm{{d}}{_nome_latex(args[1].nome)}"
    if L.integral_2d(no):
        return (f"\\int_{{{expr_latex(args[2])}}}^{{{expr_latex(args[3])}}}{expr_latex(args[0])}"
                f"\\,\\mathrm{{d}}{_nome_latex(args[1].nome)}")
    if L.lim_2d(no):  # \lim_{x\to a} corpo
        return f"\\lim_{{{_nome_latex(args[1].nome)}\\to {expr_latex(args[2])}}}{_corpo_somatorio(args[0])}"
    if no.nome == "sqrt" and len(args) == 1:
        return f"\\sqrt{{{expr_latex(args[0])}}}"
    if no.nome == "root" and len(args) == 2:
        return f"\\sqrt[{expr_latex(args[1])}]{{{expr_latex(args[0])}}}"
    if no.nome == "abs" and len(args) == 1:
        return f"\\left|{expr_latex(args[0])}\\right|"
    if no.nome in ("sum", "prod") and len(args) == 4 and isinstance(args[0], L.Nome):
        cmd = "\\sum" if no.nome == "sum" else "\\prod"
        return (f"{cmd}_{{{_nome_latex(args[0].nome)}={expr_latex(args[1])}}}^{{{expr_latex(args[2])}}}"
                f"{_corpo_somatorio(args[3])}")
    if no.nome in ("sum", "prod") and len(args) == 3 and isinstance(args[0], L.Nome):
        # Σ com o índice percorrendo uma faixa ou um vetor, \sum_{i\in v}
        cmd = "\\sum" if no.nome == "sum" else "\\prod"
        return f"{cmd}_{{{_nome_latex(args[0].nome)}\\in {expr_latex(args[1])}}}{_corpo_somatorio(args[2])}"
    if no.nome in ("sum", "prod") and len(args) == 1:  # Σv, a soma dos elementos
        cmd = "\\sum" if no.nome == "sum" else "\\prod"
        return f"{cmd} {_corpo_somatorio(args[0])}"
    if no.nome in COMANDOS:
        nome = "\\" + no.nome
    elif "_" in no.nome or len(no.nome) == 1 or no.nome in GREGAS:
        nome = _nome_latex(no.nome)
    else:
        nome = f"\\operatorname{{{no.nome}}}"
    return f"{nome}{_envolver(';'.join(_envolver(expr_latex(a)) if isinstance(a, L.Faixa) and a.segundo is not None else expr_latex(a) for a in args))}"


def latex(formula) -> str:
    """Escreve uma fórmula em LaTeX para o editor 2D (MathLive)."""
    seta = "\\to " if getattr(formula, "simbolica", False) else ""  # etapa 4: f := expr →
    if isinstance(formula, L.Definicao):
        return f"{_nome_latex(formula.nome)}:={expr_latex(formula.expr)}{seta}"
    if isinstance(formula, L.DefinicaoDeElemento):
        return f"{expr_latex(L.Indice(L.Nome(formula.nome), formula.indices))}:={expr_latex(formula.expr)}{seta}"
    if isinstance(formula, L.DefinicaoDeFuncao):
        params = ";".join(_nome_latex(p) for p in formula.params)
        cab = _chamada_latex(L.Chamada(formula.nome, tuple(L.Nome(p) for p in formula.params)))
        return f"{cab}:={expr_latex(formula.expr)}{seta}"
    if isinstance(formula, L.Pergunta):
        if formula.unidade is not None:
            return f"{expr_latex(formula.expr)}=\\left\\lbrack {unidade_latex(formula.unidade.expr)}\\right\\rbrack "
        return f"{expr_latex(formula.expr)}="
    if isinstance(formula, L.Simbolica):  # o → (Ctrl+.)
        return f"{expr_latex(formula.expr)}\\to "
    raise TypeError(diz("escrita.formula_desconhecida", f"fórmula desconhecida: {formula!r}", formula=repr(formula)))
