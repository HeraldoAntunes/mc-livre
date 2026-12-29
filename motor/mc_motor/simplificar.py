# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Botão "simplificar": simplifica uma expressão trigonométrica simples, como sin(x)^2 + cos(x)^2 = 1.

Os nomes ficam como letras (não usa os valores da folha). O SymPy simplifica e o resultado volta para a árvore do
MC Livre, para o editor desenhar com as mesmas regras (vírgula decimal, ·). A fórmula que define (`y := ...`) ou
pergunta (`... =`) mantém o lado esquerdo ou o sinal.
"""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

import sympy as sp

from .mensagens import diz
from . import linear as L
from .calculo import _nos, CONSTANTES, FUNCOES_PRONTAS, ErroDeCalculo, nome_oficial, nomes_da_resposta

MAX_NOS = 500


def _simbolico(no, proprios=frozenset()):
    """`proprios`: os nomes que a folha define. Com `i` valendo uma corrente, i·i não é −1."""
    if isinstance(no, L.Numero):
        return sp.Rational(no.valor.numerator, no.valor.denominator)
    if isinstance(no, L.Nome):
        constante = None if no.nome in proprios else CONSTANTES.get(no.nome)
        return sp.Symbol(no.nome) if constante is None else constante
    if isinstance(no, L.Parenteses):
        return _simbolico(no.expr, proprios)
    if isinstance(no, L.Oposto):
        return -_simbolico(no.arg, proprios)
    if isinstance(no, L.Graus):
        return _simbolico(no.arg, proprios) * sp.pi / 180
    if isinstance(no, L.Operacao) and no.op in "+-*/^":
        a, b = _simbolico(no.esq, proprios), _simbolico(no.dir, proprios)
        return {"+": a + b, "-": a - b, "*": a * b, "/": a / b, "^": a ** b}[no.op]
    if isinstance(no, L.Chamada) and no.nome not in proprios:
        oficial = nome_oficial(no.nome)
        if oficial in FUNCOES_PRONTAS and oficial not in ("round", "floor", "ceil", "trunc", "mod", "fact"):
            return FUNCOES_PRONTAS[oficial][1](*[_simbolico(a, proprios) for a in no.args])
    raise ErroDeCalculo(diz("simplificar.so_sei_simplificar_contas_funcoes", "só sei simplificar contas com + − · / ^ e funções como sin, cos, tan, sqrt, ln"))


_DE_FUNCAO = {sp.sin: "sin", sp.cos: "cos", sp.tan: "tan", sp.cot: "cot", sp.sec: "sec", sp.csc: "csc",
              sp.asin: "asin", sp.acos: "acos", sp.atan: "atan", sp.sinh: "sinh", sp.cosh: "cosh",
              sp.tanh: "tanh", sp.exp: "exp", sp.log: "ln", sp.Abs: "abs"}


def _numero(r: sp.Rational):
    if r.q == 1:
        return L.Numero(str(abs(int(r.p))), Fraction(abs(int(r.p))))
    raise ValueError


def _de_sympy(e):
    """Do SymPy para a árvore do MC Livre (só o que a simplificação trigonométrica produz)."""
    if e.is_Integer or e.is_Rational:
        r = sp.Rational(e)
        if r < 0:
            return L.Oposto(_de_sympy(-r))
        if r.q == 1:
            return _numero(r)
        return L.Operacao("/", _numero(sp.Integer(r.p)), _numero(sp.Integer(r.q)))
    if e is sp.pi:
        return L.Nome("π")
    if e.is_Symbol:
        return L.Nome(e.name)
    if e.is_Add:
        termos = list(e.as_ordered_terms())
        arv = _de_sympy(termos[0])
        for t in termos[1:]:
            if t.could_extract_minus_sign():
                arv = L.Operacao("-", arv, _parenteses_se_soma(_de_sympy(-t)))
            else:
                arv = L.Operacao("+", arv, _parenteses_se_soma(_de_sympy(t)))
        return arv
    if e.is_Mul:
        if e.could_extract_minus_sign():
            return L.Oposto(_de_sympy(-e))
        num, den = sp.fraction(e)
        if den != 1:
            return L.Operacao("/", _de_sympy(num), _de_sympy(den))
        fatores = e.as_ordered_factors()
        arv = _fator(fatores[0])
        for f in fatores[1:]:
            arv = L.Operacao("*", arv, _fator(f))
        return arv
    if e.is_Pow:
        base, exp_ = e.as_base_exp()
        if exp_ == sp.Rational(1, 2):
            return L.Chamada("sqrt", (_de_sympy(base),))
        if exp_.is_Rational and exp_ < 0:
            return L.Operacao("/", L.Numero("1", Fraction(1)), _de_sympy(base ** -exp_))
        b = _de_sympy(base)
        if not isinstance(b, (L.Numero, L.Nome, L.Chamada)):
            b = L.Parenteses(b)
        return L.Operacao("^", b, _de_sympy(exp_))
    for f, nome in _DE_FUNCAO.items():
        if e.func == f:
            return L.Chamada(nome, tuple(_de_sympy(a) for a in e.args))
    raise ErroDeCalculo(diz("simplificar.nao_sei_escrever_resultado_simplificado", "não sei escrever este resultado simplificado"))


def _parenteses_se_soma(no):
    return L.Parenteses(no) if isinstance(no, (L.Operacao,)) and no.op in "+-" else no


def _fator(e):
    no = _de_sympy(e)
    if isinstance(no, L.Operacao) and no.op in "+-" or isinstance(no, L.Oposto):
        return L.Parenteses(no)
    return no


def _contar(no) -> int:
    if isinstance(no, (L.Numero, L.Nome)):
        return 1
    filhos = [getattr(no, c) for c in ("expr", "arg", "esq", "dir") if hasattr(no, c)]
    filhos += list(getattr(no, "args", ()))
    return 1 + sum(_contar(f) for f in filhos)


def simplificar_expr(no, proprios=frozenset()):
    if _contar(no) > MAX_NOS:
        raise ErroDeCalculo(diz("simplificar.expressao_grande_demais_simplificar", "expressão grande demais para simplificar"))
    nomes = nomes_da_resposta(no)

    def trocar(n):  # sen continua sen
        if isinstance(n, tuple):
            return tuple(map(trocar, n))
        if not hasattr(n, "__dataclass_fields__"):
            return n
        n = replace(n, **{c: trocar(getattr(n, c)) for c in n.__dataclass_fields__})
        return replace(n, nome=nomes.get(n.nome, n.nome)) if isinstance(n, L.Chamada) else n
    pronta = trocar(_de_sympy(sp.trigsimp(sp.simplify(_simbolico(no, proprios)))))
    antes = {n.nome for n in _nos(no) if isinstance(n, (L.Nome, L.Chamada))}
    novos = {n.nome for n in _nos(pronta) if isinstance(n, (L.Nome, L.Chamada))} - antes
    if novos & proprios:
        raise ErroDeCalculo(diz("simplificar.nao_simplifiquei_resposta_usaria_outro", f"não simplifiquei: a resposta usaria {sorted(novos & proprios)[0]}, que tem outro sentido nesta folha", proprios=sorted(novos & proprios)[0]))
    return pronta


def simplificar(formula, proprios=frozenset()):
    """Recebe a árvore de uma fórmula (ou de uma expressão) e devolve a árvore simplificada, do mesmo tipo."""
    if isinstance(formula, L.Definicao):
        return L.Definicao(formula.nome, simplificar_expr(formula.expr, proprios), formula.simbolica)
    if isinstance(formula, L.Pergunta):
        return L.Pergunta(simplificar_expr(formula.expr, proprios))
    if isinstance(formula, L.Simbolica):  # a fórmula com → continua com →
        return L.Simbolica(simplificar_expr(formula.expr, proprios))
    if isinstance(formula, L.DefinicaoDeFuncao):
        return L.DefinicaoDeFuncao(formula.nome, formula.params, simplificar_expr(formula.expr, proprios | set(formula.params)), formula.simbolica)
    return simplificar_expr(formula, proprios)
