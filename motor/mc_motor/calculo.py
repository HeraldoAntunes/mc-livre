# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Cálculo de cima para baixo, com redefinição.

Cada definição ganha um nome interno numerado (x, x__2, x__3...). Cada uso aponta para a definição mais recente
ACIMA dele, e o valor é tomado ali, na hora: o que vem depois não muda o que já foi calculado. Uso antes da
definição vira aviso só naquela região. Os números ficam exatos (frações do SymPy) até a exibição.

As funções prontas aqui são só as da F3; a lista completa, com apelidos em português e as regras de
arredondamento, entra na F6. Unidades, na F7.
"""
from __future__ import annotations

import dataclasses
import itertools
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace as _replace
from functools import cache, lru_cache
from decimal import MAX_EMAX, MIN_EMIN, ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from fractions import Fraction

import mpmath
import sympy as sp

from .em_json import em_float
from .mensagens import DERIVADA_NAO_EXISTE, DO_DETERMINANTE, INTEGRAL_NAO_EXISTE, Molde, diz, em_texto, frase, juntar, ou, para_json, tem
from . import dominio as D
from . import linear as L
from . import campos
from . import confirmar
from . import dicas, orientacao
from . import selos
from . import estatistica as E
from . import matrizes as M
from . import polos as _polos
from .memoria import MEMORIA
from . import reuso
from . import textos as T
from . import unidades as U

CASAS_SIGNIFICATIVAS = 10
PRECISAO = 30  # algarismos, depois dos racionais exatos


def precisao() -> int:
    """Os algarismos desta conta: os 30 do motor, ou os do nível em que ela está sendo confirmada (confirmar.py)."""
    return D.nivel.get() or PRECISAO


MAX_NOS_EXATO = 200  # expressão exata maior que isto passa a 30 algarismos
# Tamanho da expressão na releitura sem arredondar, que confirma um divisor ou refaz uma parcela perdida. O desvio de n
# valores pede perto de 8n termos, e desvio/média, 11n. Uma lista de 500 senos já gasta quase todo o prazo da região só
# para ser definida, e 1/desvio dela pede 3.998. Acima disto a releitura leva mais de 6 s e pode estourar o prazo num
# computador lento: melhor recusar logo e dizer por quê.
MAX_NOS_RELEITURA = 4000
# Somas dentro de somas que ainda se aceitam acima de MAX_NOS_RELEITURA. Cada nível repete a avaliação dos de dentro. Com 5.000
# a 7.200 termos, em tempo de processador e com a máquina ocupada: até 6 níveis, 6,6 s no pior caso; 8 níveis, de 14 a 17 s;
# 9 ou 10, de 17 a 28 s. O prazo da região é de 15 s, e a folga é para um computador mais lento.
MAX_SOMAS_ANINHADAS = 6
PRAZO_RELEITURA = 3.0  # segundos, só acima de MAX_NOS_EXATO termos; as contas que respondem usaram até 2 s
COMPLEXO = diz("calculo.nao_resultado_numero_real_raiz", "o resultado não é um número real (para a raiz real de negativo, use root(x; n))")
_TRANSCENDENTES = (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc, sp.asin, sp.acos, sp.atan, sp.acot, sp.asec,
                   sp.acsc, sp.atan2, sp.sinh, sp.cosh, sp.tanh, sp.coth, sp.sech, sp.csch, sp.asinh, sp.acosh,
                   sp.atanh, sp.acoth, sp.asech, sp.acsch, sp.log, sp.exp, sp.gamma, sp.erf, sp.erfc, sp.besselj,
                   sp.bessely)


def _olhar_tamanho(nos: int) -> None:
    """Uma releitura grande demais, ou grande e demorada, é recusada antes de gastar o prazo da região."""
    fim = getattr(_releitura, "fim", None)
    _releitura.grande = nos > MAX_NOS_EXATO or getattr(_releitura, "grande", False)
    if nos > MAX_NOS_RELEITURA or (nos > MAX_NOS_EXATO and fim is not None and time.monotonic() > fim):
        raise DominioIncerto(CONTA_GRANDE)


def _somas_aninhadas(v) -> int:
    """Quantas somas há, uma dentro da outra, no ramo mais fundo da expressão."""
    return max(map(_somas_aninhadas, v.args), default=0) + v.is_Add


def compactar(valor):
    """Precisão: fica exato enquanto for racional, π ou raiz e pequeno; função transcendente que não deu
    valor exato, ou expressão com mais de 200 nós, passa a ponto flutuante de 30 algarismos."""
    if not isinstance(valor, sp.Expr) or valor.is_Rational:
        return valor
    if D.preservar.get():
        _olhar_tamanho(sp.count_ops(valor))
        return valor
    if D.nivel.get() is not None:
        return valor if valor.free_symbols else confirmar.arredondar(valor)
    if valor.has(*_TRANSCENDENTES) or sp.count_ops(valor, visual=False) > MAX_NOS_EXATO:
        return sp.N(valor, PRECISAO)
    return valor


class Aviso(Exception):
    """Problema da região (nome não definido acima, por exemplo): aparece só nela."""


class ErroDeCalculo(Exception):
    pass


class ForaDoDominio(ErroDeCalculo):
    """O operando está fora do domínio antes da simplificação."""


class DominioIncerto(ErroDeCalculo):
    """A precisão ou o orçamento não bastou para autorizar o resultado."""


class _Inconclusivo(ErroDeCalculo):
    """Derivada ou integral numérica que não se confirmou (auditoria 5): nem dois cálculos independentes concordaram
    na precisão exibida, nem a forma simbólica conferiu com os números. Não sai número."""


# Funções prontas (lista fechada). Cada uma recebe e devolve expressões do SymPy.


def _round(x, casas=sp.Integer(0)):
    """Meio para longe do zero, sobre o valor exato quando existe."""
    if not casas.is_Integer:
        raise ErroDeCalculo(diz("calculo.round_casas_numero_inteiro", "round: as casas são um número inteiro"))
    exato = _racional(x)
    escala = sp.Integer(10) ** int(casas)
    return sp.sign(exato) * sp.floor(abs(exato) * escala + sp.Rational(1, 2)) / escala


def _degrau(x, funcao):
    if not x.has(_H_LATERAL):
        return funcao(_racional(x))
    # Entre inteiros o degrau é constante. No inteiro, cada lado pode ocupar
    # um patamar distinto, inclusive ao tocar o inteiro sem atravessá-lo.
    if _ramo_regular(x, _H_LATERAL):
        centro = x.subs(_H_LATERAL, 0)
        if centro.is_integer is False:
            return funcao(centro)
        if centro.is_integer:
            sentido = _sinal_lateral(x - centro)
            return funcao(centro + sp.Rational(sentido, 2))
    raise _Inconclusivo(diz("calculo.resultado_derivada_inconclusivo_perto_degrau", "o resultado da derivada é inconclusivo perto de um degrau"))


def _racional(x):
    if x.is_Rational:
        return x
    if x.is_Float and getattr(_relogio, "fim", None) is not None:
        # Um ponto interior da quadratura não pode virar o extremo ao arredondar
        # para 30 casas antes de aplicar floor/ceil. Manter a fração binária recebida.
        return sp.Rational(x)
    if not x.is_real:
        if eh_complexo(x):
            raise ErroDeCalculo(SEM_COMPLEXO_ARREDONDAR)
        raise ErroDeCalculo(diz("calculo.arredondamento_pede_numero_real", "este arredondamento pede um número real"))
    return sp.Rational(str(sp.N(x, precisao())))


# ---------- números complexos ----------

SEM_COMPLEXO_ARREDONDAR = diz("calculo.round_floor_ceil_trunc_outros", "round, floor, ceil, trunc e os outros arredondamentos não aceitam número complexo")


def partes(valor) -> tuple:
    """Decompor antes de arredondar. O tamanho de uma componente não prova que a outra é zero."""
    if isinstance(valor, sp.logic.boolalg.Boolean) or valor.is_real:
        return valor, sp.S.Zero
    return valor.as_real_imag()


def eh_complexo(valor) -> bool:
    """Só tratar como real quando a parte imaginária se anula."""
    if isinstance(valor, sp.logic.boolalg.Boolean) or not isinstance(valor, sp.Expr) or valor.is_real:
        return False
    if not valor.is_number:
        return False
    return not partes(valor)[1].is_zero


CONTA_GRANDE = (diz("calculo.nao_possivel_conferir_conta_sem", "Não foi possível conferir a conta sem arredondar, porque ela tem termos demais. Use menos "
                "valores ou arredonde os dados antes da conta, como em round(v; 12)."))
DOMINIO_INCERTO = (diz("calculo.nao_possivel_confirmar_dominio_logaritmo", "Não foi possível confirmar o domínio do logaritmo. "
                    "Simplifique a expressão ou confira a base e o argumento."))
BASE_INVALIDA = diz("calculo.base_logaritmo_deve_finita_diferente", "A base do logaritmo deve ser finita e diferente de 0 e de 1. Confira o segundo argumento.")


def _logaritmo(x, base=sp.Integer(10)):
    """Validar os operandos originais, inclusive no caso log(1, b)."""
    real = D.grafico.get()
    coletor = D.coletor.get()
    if coletor is not None:
        coletor[0].extend(D.restricoes(x, base))
    # Em uma sonda simbólica as restrições são resolvidas na malha, inclusive
    # se o SymPy cancelar um numerador igual ao denominador.
    if base is not None and not base.free_symbols:
        base = D.reduzir(base)
        for v, positivo in ((base, real), (base-1, False)):
            ok = D.admissivel(v, positivo=positivo)
            if ok is None:
                raise DominioIncerto(DOMINIO_INCERTO)
            if not ok:
                raise ForaDoDominio(BASE_INVALIDA)
    if not x.free_symbols:
        x = D.reduzir(x)
        ok = D.admissivel(x, positivo=real)
        if ok is None:
            raise DominioIncerto(DOMINIO_INCERTO)
        if not ok:
            raise ForaDoDominio(diz("calculo.nao_resultado_numero_finito", "o resultado não é um número finito"))
    if x.free_symbols or (base is not None and base.free_symbols):
        return sp.log(x) if base is None else sp.log(x, base)
    try:
        num = D.ln_perto_de_um(x)
        den = None if base is None else D.ln_perto_de_um(base)
        # No ramo real, a simplificação automática de log pode introduzir iπ
        # a partir de uma hipótese de sinal sem precisão suficiente.
        if num is None and D.trigonometrica_exata(x):
            num = sp.log(x, evaluate=False)
        if den is None and base is not None and D.trigonometrica_exata(base):
            den = sp.log(base, evaluate=False)
        if num is None and den is None:
            v = sp.log(x) if base is None else sp.log(x, base)
        else:
            if num is None:
                num = sp.log(x)
            v = num if base is None else num / (sp.log(base) if den is None else den)
        # Ao mudar de base, o denominador pode continuar simbólico. Uma
        # amostra com precisão de trabalho não deve ser compactada a 30 casas.
        if v.has(sp.Float) and v.has(sp.log) and not D.preservar.get():
            return sp.N(v, _dps())
        return v
    except (ArithmeticError, ValueError, TypeError):
        raise DominioIncerto(DOMINIO_INCERTO) from None


def _trunc(x):
    # Escolher o patamar antes de truncar, como em floor e ceil.
    # Em torno de zero, os dois patamares laterais têm o mesmo valor.
    return _degrau(x, lambda v: sp.sign(v) * sp.floor(abs(v)))


def _fatorial(n):
    if not (n.is_Integer and n >= 0):
        raise ErroDeCalculo(diz("calculo.fatorial_so_numero_inteiro_negativo", "fatorial só de número inteiro e não negativo"))
    if n > 10_000:
        raise ErroDeCalculo(diz("calculo.fatorial_grande_demais", "fatorial grande demais"))
    return sp.factorial(n)


def _mod(a, b):
    if b.is_zero:
        raise ErroDeCalculo(diz("calculo.mod_zero", "mod por zero"))
    return sp.Mod(a, b)  # o resto tem o sinal do divisor (mod(-7; 3) = 2)


def _como_inteiro(x):
    """O número inteiro que x é (exato, ou ponto flutuante sem parte decimal), ou None."""
    if x.is_Integer:
        return x
    if x.is_Float and x == int(x):
        return sp.Integer(int(x))
    return None


def _inteiros(vals: list, msg: str) -> list:
    saida = [_como_inteiro(v) for v in vals]
    if any(v is None for v in saida):
        raise ErroDeCalculo(msg)
    return saida


def _mdc(*vals):
    from functools import reduce
    return sp.Integer(reduce(sp.igcd, _inteiros(list(vals), diz("calculo.mdc_mmc_so_numeros_inteiros", "mdc e mmc: só de números inteiros")), 0))


def _mmc(*vals):
    from functools import reduce
    return sp.Integer(reduce(sp.ilcm, _inteiros(list(vals), diz("calculo.mdc_mmc_so_numeros_inteiros", "mdc e mmc: só de números inteiros")), 1))


def _div(a, b):
    """Quociente inteiro, para baixo, que fecha com o mod: a = b·div(a; b) + mod(a; b) (div(-7; 3) = -3)."""
    if b.is_zero:
        raise ErroDeCalculo(diz("calculo.div_zero", "div por zero"))
    return sp.floor(_racional(a / b))


def _mround(x, m):
    """Arredonda para o múltiplo de m mais perto, com o empate para longe do zero (a regra do round)."""
    if m.is_zero:
        raise ErroDeCalculo(diz("calculo.nao_mround_multiplo_pode_zero", "mround: o múltiplo não pode ser zero"))
    return _round(x / m) * m


def _n_k(n, k, nome: str) -> tuple:
    n, k = _como_inteiro(n), _como_inteiro(k)
    if n is None or k is None or n < 0 or k < 0:
        raise ErroDeCalculo(diz("calculo.numeros_inteiros_negativos", f"{nome}: n e k são números inteiros e não negativos", nome=nome))
    if k > n:
        raise ErroDeCalculo(diz("calculo.nao_pode_maior", f"{nome}: k não pode ser maior que n", nome=nome))
    if n > 100_000:
        raise ErroDeCalculo(diz("calculo.grande_demais", f"{nome}: n grande demais", nome=nome))
    return n, k


def _ncr(n, k):
    n, k = _n_k(n, k, "nCr")
    return sp.binomial(n, k)


def _npr(n, k):
    n, k = _n_k(n, k, "nPr")
    return sp.ff(n, k)  # n!/(n-k)!


def _gama(x):
    inteiro = _como_inteiro(x)
    if inteiro is not None and inteiro <= 0:
        raise ErroDeCalculo(diz("calculo.nao_existe_0_nem_inteiros", "Γ não existe em 0 nem nos inteiros negativos"))
    return sp.gamma(x)


def _ordem(n, nome: str):
    inteiro = _como_inteiro(n)
    if inteiro is None:
        raise ErroDeCalculo(diz("calculo.ordem_numero_inteiro", f"{nome}: a ordem é um número inteiro", nome=nome))
    return inteiro


def _bessel_y(n, x):
    if not (x.is_real and sp.N(x, precisao()) > 0):
        raise ErroDeCalculo(diz("calculo.y0_y1_yn_so_maior", "Y0, Y1 e Yn: só para x maior que zero"))
    return sp.bessely(n, x)


FUNCOES_PRONTAS = {
    "sqrt": (1, lambda a: sp.sqrt(a)),
    "root": (2, lambda a, n: sp.real_root(a, n)),
    "ln": (1, lambda a: _logaritmo(a, None)),
    "log": ((1, 2), _logaritmo),
    "exp": (1, lambda a: sp.exp(a)),
    "sin": (1, sp.sin), "cos": (1, sp.cos), "tan": (1, sp.tan),
    "cot": (1, sp.cot), "sec": (1, sp.sec), "csc": (1, sp.csc),
    "asin": (1, sp.asin), "acos": (1, sp.acos), "atan": (1, sp.atan),
    "acot": (1, sp.acot), "asec": (1, sp.asec), "acsc": (1, sp.acsc),
    "atan2": (2, lambda y, x: sp.atan2(y, x)),
    "sinh": (1, sp.sinh), "cosh": (1, sp.cosh), "tanh": (1, sp.tanh),
    "coth": (1, sp.coth), "sech": (1, sp.sech), "csch": (1, sp.csch),
    "asinh": (1, sp.asinh), "acosh": (1, sp.acosh), "atanh": (1, sp.atanh),
    "acoth": (1, sp.acoth), "asech": (1, sp.asech), "acsch": (1, sp.acsch),
    "abs": (1, sp.Abs),
    "sign": (1, sp.sign),
    "round": ((1, 2), _round),
    "floor": (1, lambda a: _degrau(a, sp.floor)),
    "ceil": (1, lambda a: _degrau(a, sp.ceiling)),
    "trunc": (1, _trunc),
    "mod": (2, _mod),
    "max": ("n", lambda *a: sp.Max(*a)),
    "min": ("n", lambda *a: sp.Min(*a)),
    "fact": (1, _fatorial),
    "gcd": ("n", _mdc), "lcm": ("n", _mmc), "div": (2, _div), "hypot": ("n", lambda *a: sp.sqrt(sum(v ** 2 for v in a))), "mround": (2, _mround),
    "nCr": (2, _ncr), "nPr": (2, _npr),
    "log10": (1, lambda a: _logaritmo(a, sp.Integer(10))), "log2": (1, lambda a: _logaritmo(a, sp.Integer(2))),
    "graus": (1, lambda a: a * 180 / sp.pi), "rad": (1, lambda a: a * sp.pi / 180),
    "gamma": (1, _gama), "erf": (1, sp.erf), "erfc": (1, sp.erfc),
    "J0": (1, lambda x: sp.besselj(0, x)), "J1": (1, lambda x: sp.besselj(1, x)),
    "Jn": (2, lambda n, x: sp.besselj(_ordem(n, "Jn"), x)),
    "Y0": (1, lambda x: _bessel_y(0, x)), "Y1": (1, lambda x: _bessel_y(1, x)),
    "Yn": (2, lambda n, x: _bessel_y(_ordem(n, "Yn"), x)),
    # números complexos. polar(r; θ) monta o número; polar(z) e ret(z) devolvem z e
    # pedem que o resultado apareça nessa forma.
    "Re": (1, sp.re), "Im": (1, sp.im), "arg": (1, sp.arg), "conj": (1, sp.conjugate),
    "polar": ((1, 2), lambda r, t=None: r if t is None else r * sp.exp(sp.I * t)), "ret": (1, lambda z: z),
}
# funções de número real: com complexo, dão erro claro
SO_REAIS = {"round", "floor", "ceil", "trunc", "mod", "max", "min", "sign", "fact", "gcd", "lcm", "div", "mround",
            "nCr", "nPr", "atan2", "root", "Y0", "Y1", "Yn"}

# Apelidos em português e outros nomes de costume. O nome escrito fica na fórmula; a conta usa o oficial.
APELIDOS = {
    "sen": "sin", "tg": "tan", "cotg": "cot", "cossec": "csc", "cosec": "csc",
    "arcsen": "asin", "arcsin": "asin", "arccos": "acos", "arctg": "atan", "arctan": "atan", "arccot": "acot",
    "senh": "sinh", "tgh": "tanh", "cotgh": "coth",
    "arcsenh": "asinh", "arcsinh": "asinh", "arccosh": "acosh", "arctgh": "atanh", "arctanh": "atanh",
    "raiz": "sqrt", "sinal": "sign", "arred": "round", "piso": "floor", "teto": "ceil", "fatorial": "fact",
    "ceiling": "ceil", "sgn": "sign",
    "mdc": "gcd", "mmc": "lcm", "comb": "nCr", "arranjo": "nPr", "gama": "gamma", "Γ": "gamma", "γ": "gamma",
    "âng": "arg", "ang": "arg", "conjugado": "conj",
    # matrizes
    "traco": "traço", "tr": "traço", "rank": "posto", "norm": "norma", "eye": "identidade", "augment": "aumentar",
    "stack": "empilhar", "submatrix": "submatriz", "eigenvals": "autovalores", "rows": "linhas", "cols": "colunas",
    # sistemas e raízes
    "raízes": "raizes", "roots": "raizes", "linsolve": "resolverlin",
}
FUNCOES_ESPECIAIS = {"sum", "prod", "se", "if", "derivada", "integral", "resolver", "isolar", "matriz", "raizes"}  # olham os argumentos antes
NUMERICAS = ("derivada", "integral", "resolver")  # pelo mpmath, com unidades
# Σ e Π: sum(i; início; fim; corpo) e prod(...). O índice é um nome que só vale dentro do corpo.
MAX_TERMOS = 100_000


def nome_oficial(nome: str) -> str:
    return APELIDOS.get(nome, E.APELIDOS.get(nome, T.APELIDOS.get(nome, nome)))


# Como a resposta em letras escreve cada função para quem usa os nomes em português.
EM_PORTUGUES = {"sin": "sen", "tan": "tg", "cot": "cotg", "csc": "cossec", "asin": "arcsen", "acos": "arccos", "atan": "arctg",
                "acot": "arccot", "sinh": "senh", "tanh": "tgh", "coth": "cotgh", "asinh": "arcsenh", "acosh": "arccosh",
                "atanh": "arctgh"}
_SO_EM_PORTUGUES = frozenset(p for p in EM_PORTUGUES.values() if p not in ("arccos", "arccot", "arccosh"))


def nomes_da_resposta(expr, amb=None) -> dict:
    """{nome do motor: nome a escrever}. Vale o nome que a pessoa escreveu na conta, ou nas definições que ela usa. As funções que
    só aparecem na resposta (a derivada de sen traz cos; a de tg, tg²) seguem o português se ele aparece na conta."""
    escritos, vistos, pilha = {}, set(), [(expr, amb)]
    while pilha:
        no, onde = pilha.pop(0)
        for n in _nos(no):
            if not isinstance(n, (L.Nome, L.Chamada)):
                continue
            definida = onde.nomes.get(n.nome) if onde is not None else None
            if definida is not None:
                corpo, de = ((definida[1].expr, definida[1].ambiente) if isinstance(definida[1], (_Funcao, _Falhou))
                             else (onde.exprs.get(n.nome), onde))
                if corpo is not None and (n.nome, id(corpo)) not in vistos:
                    vistos.add((n.nome, id(corpo)))
                    pilha.append((corpo, de or onde))
            elif isinstance(n, L.Chamada):
                escritos.setdefault(nome_oficial(n.nome), n.nome)
    saida = dict(EM_PORTUGUES) if _SO_EM_PORTUGUES & set(escritos.values()) else {}
    saida.update((o, e) for o, e in escritos.items() if o != e)
    saida.update((o, o) for o, e in escritos.items() if o == e and o in saida)
    # um nome que a folha usa para outra coisa não serve para escrever a função
    return {o: e for o, e in saida.items() if o != e and (amb is None or e not in amb.nomes)}


# Só π, e (Euler), i e j ficam embutidos com letra solta; as físicas têm nome próprio (unidades.CONSTANTES_FISICAS).
# j também é a unidade imaginária (costume da eletrônica); uma definição do usuário de i ou de j vale mais.
CONSTANTES = {"π": sp.pi, "pi": sp.pi, "e": sp.E, "i": sp.I, "j": sp.I}
CONSTANTES_DESCRICAO = {"π": diz("calculo.numero_pi", "número pi"), "e": diz("calculo.numero_euler_2_718", "número de Euler, 2,718…"), "i": diz("calculo.unidade_imaginaria", "unidade imaginária"),
                        "j": diz("calculo.unidade_imaginaria_como_eletronica", "unidade imaginária (como na eletrônica)")}

# constantes embutidas usadas na região que está sendo calculada (a tela as marca)
_usadas: set = set()


@dataclass
class _Funcao:
    params: tuple
    expr: object
    ambiente: "Ambiente"
    forma: object = None  # guardada com a seta: a fórmula pronta, que vale no →; no =, vale `expr`, a conta escrita
    condicoes: tuple = ()  # quando a forma vale (condicoes.py)

    def __post_init__(self):
        self.usa_dominio = any(
            (isinstance(n, L.Chamada) and (n.nome in ("se", "if", "sum", "prod") or self.ambiente.proteger(n.nome)))
            # Se a função subtrair dois valores próximos, a releitura do corpo
            # só recupera o resultado se os argumentos ainda tiverem a origem.
            or (isinstance(n, L.Chamada) and (nome_oficial(n.nome) in ("det", "traço") or
                                              nome_oficial(n.nome) in E.FUNCOES))
            or (isinstance(n, L.Operacao) and (n.op in L.COMPARACOES or n.op in ("+", "-", "/", "^")))
            for n in _nos(self.expr))


@dataclass
class _Falhou:
    regiao: str
    expr: object = None  # a definição que não deu número (x ainda sem valor) ainda vale no → simbólico
    ambiente: object = None
    simbolica: bool = False  # etapa 4: `f := expr ->` com nomes sem valor; não é falha, é a forma guardada
    conta: object = None  # a conta escrita, de onde a forma saiu
    condicoes: tuple = ()  # quando a forma vale (condicoes.py)
    motivo: str = ""  # o que dizer a quem usa o nome, no lugar de "não pôde ser calculado" (campos.py)


@dataclass
class Ambiente:
    """Nomes definidos até aqui: nome do usuário -> (nome interno, valor). `exprs` guarda a expressão de cada
    definição (falta 1.0: o polar sabe se a faixa da variável veio em grau)."""
    nomes: dict = field(default_factory=dict)
    contagem: dict = field(default_factory=dict)
    exprs: dict = field(default_factory=dict)
    originais: dict = field(default_factory=dict)
    # Só da região atual. As cópias usadas por funções e definições anteriores não levam suas barras.
    medidas: dict[int, bool | None] = field(default_factory=dict)

    def copia(self) -> "Ambiente":
        return Ambiente(dict(self.nomes), dict(self.contagem), dict(self.exprs), dict(self.originais))

    def proteger(self, nome):
        alvo = self.nomes.get(nome)
        if alvo and isinstance(alvo[1], _Funcao):
            return alvo[1].usa_dominio
        return nome_oficial(nome) in D.LOGS

    def valor(self, nome):
        if nome in self.nomes and isinstance(self.nomes[nome][1], _ParteDaFaixa):
            return self.nomes[nome][1].ler()
        if D.nivel.get() is not None:
            return self._no_nivel(nome)
        if nome in self.originais:
            calcular, usa_dominio, _nivel = self.originais[nome]
            real = D.grafico.get()
            guardado = self.nomes[nome][1]
            if not real and isinstance(guardado, U.Grandeza) and confirmar.exato(guardado.valor):
                return guardado  # já confirmado e exato: voltar à origem só traria o ruído de volta
            if D.preservar.get() or (real and usa_dominio):
                try:
                    q = calcular(real)
                except RecursionError:
                    raise DominioIncerto(CONTA_GRANDE) from None
                if (isinstance(q, M.Matriz) and q.lista == "faixa" and q.origem is None
                        and isinstance(guardado, M.Matriz)):
                    return M.marcar(q, q.lista, guardado.origem)  # refeita, a faixa continua sendo o x: é a coluna da tabela
                return q
        return self.nomes[nome][1]

    def _no_nivel(self, nome):
        """O valor do nome refeito com os algarismos do nível. O racional já está provado ou é exato."""
        guardado = self.nomes[nome][1]
        if nome not in self.originais or isinstance(guardado, (_Falhou, _Funcao, T.Texto)):
            return guardado
        if isinstance(guardado, U.Grandeza) and confirmar.exato(guardado.valor):
            return guardado
        q = confirmar.definicao(lambda: self.originais[nome][2](D.nivel.get(), confirmar.folha().a_fundo))
        if isinstance(guardado, M.Matriz) and isinstance(q, M.Matriz):
            # o elemento exato fica como está, e a faixa continua sendo faixa
            linhas = [[g if confirmar.exato(_num(g).valor) else e for g, e in zip(a, b)] for a, b in zip(guardado.linhas, q.linhas)]
            return M.marcar(M.criar(linhas), guardado.lista, guardado.origem) if guardado.m == q.m and guardado.n == q.n else q
        return q

    def _origem(self, expr):
        # Capturar somente os nomes lidos, ANTES da redefinição. A reavaliação
        # usa o próprio motor, uma vez e apenas quando uma restrição precisa do valor.
        usados = {n.nome for n in _nos(expr) if isinstance(n, (L.Nome, L.Chamada, L.DefinicaoDeElemento))}
        anterior = Ambiente({k: self.nomes[k] for k in usados if k in self.nomes},
                            originais={k: self.originais[k] for k in usados if k in self.originais})

        usa_dominio = any(self.proteger(k) or (k in self.originais and self.originais[k][1]) for k in usados)

        @cache
        def exata(real):
            # Uma conta complexa escalar não autoriza seu uso em um gráfico real.
            usadas = _usadas.copy()
            try:
                with D.durante(D.preservar):
                    if isinstance(expr, L.DefinicaoDeElemento):
                        return _atribuir_elemento(expr, anterior)
                    return _conferir_finito(avaliar_grandeza(expr, anterior))
            finally:
                _usadas.clear()
                _usadas.update(usadas)

        @cache
        def no_nivel(_algarismos, _a_fundo):
            if isinstance(expr, L.DefinicaoDeElemento):
                return _atribuir_elemento(expr, anterior)
            return _num(avaliar_grandeza(expr, anterior))
        return exata, usa_dominio, no_nivel

    def novo_interno(self, nome: str) -> str:
        n = self.contagem.get(nome, 0) + 1
        self.contagem[nome] = n
        return nome if n == 1 else f"{nome}__{n}"

    def definir(self, nome: str, valor, expr=None, corrigido: bool = False) -> str:
        """`corrigido`: a conferência trocou o valor do motor por um melhor. A releitura desde a origem não o desfaz."""
        if expr is not None and not isinstance(expr, L.Numero):
            exata, usa_dominio, no_nivel = self._origem(expr)
            if corrigido:
                do_motor = exata

                def exata(real=False):
                    q = do_motor(real)
                    return valor if not real and confirmar.arredondado(q) else q
            self.originais[nome] = exata, usa_dominio, no_nivel
            confirmar.anotar_nome(no_nivel)
        else:
            self.originais.pop(nome, None)
        interno = self.novo_interno(nome)
        self.nomes[nome] = (interno, valor)
        return interno


def avaliar(no, amb: Ambiente, locais: dict | None = None):
    """O valor (SymPy) de uma expressão sem unidade. Com unidade, use avaliar_grandeza."""
    q = avaliar_grandeza(no, amb, locais)
    if isinstance(q, M.Matriz):
        raise ErroDeCalculo(diz("calculo.resultado_matriz", "o resultado é uma matriz"))
    if not q.sem_dimensao:
        raise U.ErroDeUnidade(diz("calculo.resultado_unidade", "o resultado tem unidade"))
    return q.valor


def _sem_unidade(q: U.Grandeza, nome: str) -> sp.Expr:
    if isinstance(q, M.Matriz):
        raise ErroDeCalculo(diz("calculo.pede_numero_vetor_nem_matriz", f"{nome} pede um número, não um vetor nem uma matriz", nome=nome))
    if not q.sem_dimensao:
        raise U.ErroDeUnidade(diz("calculo.pede_numero_sem_unidade", f"{nome} pede número sem unidade", nome=nome))
    return q.valor


def _em_kelvin(q: U.Grandeza) -> U.Grandeza:
    if isinstance(q, M.Matriz):
        return q
    if q.absoluta:
        return U.Grandeza(q.valor, q.dims, False, None, q.avisos | {U.AVISO_KELVIN}, papel=U.KELVIN)
    return q


@lru_cache(maxsize=512)
def _reduzir_componentes(v):
    """Resolver cancelamentos internos de uma expressão pequena antes da avaliação decimal."""
    if not v.is_number or not v.has(sp.I) or v.has(sp.Float) or sp.count_ops(v) > 40:
        return v
    # Uma base comum permite cancelar fatores em quocientes e potências
    # sem arredondar primeiro a fase. Só aceitar a forma se for mais curta.
    if v.has(sp.sin, sp.cos):
        equivalente = v.rewrite(sp.sin, sp.cos, sp.exp)
        if sp.count_ops(equivalente) < sp.count_ops(v):
            v = equivalente
    real, imag = v.as_real_imag()
    a, b = D.reduzir(real), D.reduzir(imag)
    if (a.is_Rational and b.is_Rational) or a != real or b != imag:
        return a + sp.I * b
    return v


def _perdeu_precisao(x, y, resultado) -> bool | None:
    """O limiar escolhe o método de avaliação. Nunca autoriza arredondar um valor a zero."""
    bits = min((f._prec for v in (x, y) for f in v.atoms(sp.Float)), default=None)
    if bits is None:
        return False
    # Em particular, um Float dentro de um produto afeta a precisão da parcela inteira.
    # max e bool não decidem uma desigualdade simbólica. Uma comparação
    # indeterminada pede a mesma releitura que uma perda confirmada.
    n, nx, ny = (sp.N(v, 15) for v in (resultado, x, y))
    if all(v.is_Float and v._prec > 40 for v in (n, nx, ny)):
        # 15 algarismos certos decidem quando a folga é grande; só perto do limiar a expressão exata precisa responder
        folga = [abs(n) * 2 ** (bits // 2) / abs(v) for v in (nx, ny)]
        if all(f < 0.5 or f > 2 for f in folga):
            return any(f < 1 for f in folga)
    escala = abs(resultado) * 2**(bits//2)
    menor = (escala <= abs(x), escala <= abs(y))
    if sp.true in menor:
        return True
    if all(v is sp.false for v in menor):
        return False
    return None


def _confirmar_parcela(v):
    v = D.reduzir(v)
    if v.is_Rational:
        return v
    if not v.has(sp.Float):
        if v.is_zero or D.nulo(v):
            return sp.S.Zero
        v = D.separar(v)
    if v is None or (v.is_Float and v._prec < 2):
        raise DominioIncerto(diz("calculo.nao_diferenca_pode_confirmada_simplifique", "A diferença não pôde ser confirmada. Simplifique a expressão."))
    return v


def _pode_reavaliar():
    return not D.preservar.get() and getattr(_relogio, "fim", None) is None and D.nivel.get() is None


def _combina_componentes(*valores):
    """Uma redução soma parcelas internamente, inclusive com matrizes inteiramente reais."""
    aproximado = False
    # Misturar um fator simbólico com um aproximado também pode produzir
    # cancelamento. Dois escalares já numéricos conservam a via rápida.
    combina = any(isinstance(q, M.Matriz) for q in valores)
    for q in valores:
        for e in (q.elementos() if isinstance(q, M.Matriz) else (q,)):
            if not isinstance(e, U.Grandeza) or e.valor.is_Rational:
                continue
            v = e.valor
            aproximado = aproximado or v.has(sp.Float)
            combina = combina or (v.is_number and not v.is_Float)
            if aproximado and combina:
                return True
    return False


def _cancelou(a, b, q):
    # O resultado de dois termos aproximados pode até ser um zero inteiro.
    # Decidir pelos operandos, inclusive nas somas internas de uma redução.
    if a.valor.is_Rational and b.valor.is_Rational:
        return False
    return any(_perdeu_precisao(*t) is not False
               for t in zip(partes(a.valor), partes(b.valor), partes(q.valor)))


def _reler_soma(no, amb, locais):
    original = _operando(no, amb, locais)
    real, imag = map(_confirmar_parcela, partes(original.valor))
    valor = real + sp.I * imag
    if isinstance(original.valor, sp.Expr) and not original.valor.has(sp.Float):
        confirmar.diferenca_exata(no, valor)
    return dataclasses.replace(original, valor=valor)


def _expoente(v):
    """O expoente de 2 do tamanho de um real aproximado, ou None (zero, complexo ou exato)."""
    if not v.has(sp.Float):
        return None
    v = v if v.is_Float else sp.N(v, 15)
    return v._mpf_[2] + v._mpf_[3] if v.is_Float and v._mpf_[1] else None


def _perda(op, a, b, q) -> int:
    """Quantos bits de `q` já são ruído. O erro de uma soma é o da parcela de maior erro, e pesa mais quando o
    resultado encolhe. Produto e quociente levam a maior das perdas."""
    if q.valor.is_Rational:
        return 0
    if op not in ("+", "-"):
        return max(a.perda, b.perda)
    fim = _expoente(q.valor)
    if fim is None:
        return max(a.perda, b.perda)
    erros = [e + x.perda for x in (a, b) if (e := _expoente(x.valor)) is not None]
    return max(0, max(erros, default=fim) - fim)


def _soma_sensivel(no, a, b, q, amb, locais):
    """Reavaliar o nó original inteiro quando uma componente perde algarismos."""
    if not isinstance(q, U.Grandeza):
        return q
    a, b = _num(a), _num(b)  # uma comparação solta vale 1 ou 0 na soma
    x, y = a.valor, b.valor
    if (x.is_Rational and y.is_Rational) or not q.valor.is_number:
        return q
    if D.preservar.get():
        v = D.reduzir(q.valor)
        # Provar a anulação antes de transformar os fasores em senos e cossenos.
        if D.identidade.soma_de_fases_nula(v):
            v = sp.S.Zero
        return q if v is q.valor else dataclasses.replace(q, valor=v)
    if D.nivel.get() is not None:  # a parcela pequena que a grande absorve tem de deixar rastro
        return q if q.valor.free_symbols else dataclasses.replace(q, valor=confirmar.arredondar(q.valor))
    if getattr(_relogio, "fim", None) is not None:
        return q
    if not x.has(sp.Float) and not y.has(sp.Float):
        # As duas escritas são exatas: a diferença que parece nula vira 0 se há prova, em vez de seguir como uma expressão que ninguém
        # reconhece. Com um lado arredondado, até um zero inteiro pode ser só a parcela que se perdeu.
        if D.identidade.cabe(q.valor) and abs(sp.N(q.valor, 15)) <= sp.Float("1e-12") * abs(sp.N(x, 15)):
            if D.nulo(q.valor):
                return dataclasses.replace(q, valor=sp.S.Zero)
            # O sinal, o módulo e o arco de uma diferença assim o SymPy lê com poucos algarismos, e erra: ela segue já calculada.
            v = D.separar(q.valor) if q.valor.is_real else None
            if v is not None:
                return dataclasses.replace(q, valor=confirmar.diferenca_exata(no, sp.N(v, PRECISAO + 5)))
    if _cancelou(a, b, q):
        return _reler_soma(no, amb, locais)
    # Uma cadeia pode gastar poucos algarismos por vez e acabar só com ruído.
    perda = _perda(no.op, a, b, q)
    if perda >= min((f._prec for f in q.valor.atoms(sp.Float)), default=2 * perda + 2) // 2:
        return _reler_soma(no, amb, locais)
    return dataclasses.replace(q, perda=perda) if perda else q


def _estatistica(no, nome, args, amb, locais):
    if nome == "moda":
        return confirmar.escolha(no, args, locais, lambda: _estatistica_direta(no, nome, args, amb, locais))
    return _estatistica_direta(no, nome, args, amb, locais)


def _estatistica_direta(no, nome, args, amb, locais):
    """Se a conta perder algarismos, ou se dois dados aproximados puderem ser iguais, avaliar os argumentos desde a
    expressão original, com as definições que valiam aqui, e repetir."""
    if not _pode_reavaliar():
        return E.chamar(nome, args)
    try:
        return E.chamar(nome, args, verificar=True)
    except E.PerdaDePrecisao:
        exatos = [_num(_operando(x, amb, locais)) for x in no.args]
        return E.chamar(nome, exatos, origem=True)


def _operando(no, amb, locais):
    """Avaliar antes de arredondar o que decide um ramo ou restringe uma conta."""
    if D.preservar.get() or D.nivel.get() is not None or isinstance(no, L.Numero) or (
            isinstance(no, L.Nome) and no.nome in locais):
        return avaliar_grandeza(no, amb, locais)
    if getattr(_relogio, "fim", None) is None:  # dentro de derivada e integral vale o relógio delas
        _releitura.fim = time.monotonic() + PRAZO_RELEITURA
    _releitura.grande = False
    try:
        with D.durante(D.preservar):
            q = avaliar_grandeza(no, amb, locais)
            # A soma e o produto não passam por compactar, e o resultado pode sair daqui acima do limite. Se for raso, é
            # rápido de calcular. Se for fundo, conferir o divisor leva mais que o prazo da região.
            if (_releitura.grande and isinstance(q, U.Grandeza) and isinstance(q.valor, sp.Expr)
                    and sp.count_ops(q.valor) > MAX_NOS_RELEITURA and _somas_aninhadas(q.valor) > MAX_SOMAS_ANINHADAS):
                raise DominioIncerto(CONTA_GRANDE)
            return q
    finally:
        _releitura.fim = None


LIDO_COM_E = "lido como potência de 10: "


def _leitura_do_e(no, nomes) -> str | None:
    """Número, e, sinal e algarismos é sempre potência de 10 (regra do professor): 10E-6 [F] numa folha com E := 12 [V]. O aviso de como se leu só sai na dúvida de verdade:
    2e+1 e 2E-3, com inteiro na frente, um algarismo no expoente e a letra com valor na folha (o e sempre tem). Em 1,8e-5 e 12E-60 não há dúvida, nem dentro de um vetor de dados."""
    em_vetor = {id(n) for v in _nos(no) if isinstance(v, L.MatrizLiteral) for n in _nos(v)}
    for n in _nos(no):
        if isinstance(n, L.Numero) and id(n) not in em_vetor and (m := re.fullmatch(r"(\d+)([eE])([+-])(\d)", n.texto)) and (m[2] == "e" or m[2] in nomes):
            outra = "Para o número de Euler, escreva" if m[2] == "e" and "e" not in nomes else f"Para multiplicar por {m[2]}, escreva"
            b, certo = f"{m[3].strip('+')}{m[4]}", f"{m[1]}*{m[2]} {m[3]} {m[4]}"
            return diz("calculo.lido_com_e.euler" if m[2] == "e" and "e" not in nomes else "calculo.lido_com_e.nome", f"{LIDO_COM_E}{n.texto} é {m[1]}*10^{b}. {outra} {certo}",
                       texto=n.texto, a=m[1], b=b, nome=m[2], certo=certo)
    return None


def recusar_nome_no_numero(no, amb, locais) -> None:
    """2E1 é 20 em notação científica; mas numa folha que define E1, quem escreve pode querer 2·E1. As duas leituras se escrevem sem dúvida."""
    m = re.fullmatch(r"([\d.,]+)([eE]\d+)", no.texto)
    if m and (m.group(2) in amb.nomes or m.group(2) in (locais or {})):
        raise ErroDeCalculo(diz("calculo.deixa_duvida_porque_folha_nome", f"{no.texto} deixa dúvida, porque a folha tem o nome {m.group(2)}. Escreva {m.group(1)}*{m.group(2)} ou {m.group(1)}*10^{m.group(2)[1:]}", texto=no.texto, group=m.group(2), group2=m.group(1), group3=m.group(2)[1:]))


def avaliar_grandeza(no, amb: Ambiente, locais: dict | None = None) -> U.Grandeza:
    locais = locais or {}
    if D.nivel.get() is not None:
        confirmar.olhar_prazo()
    if isinstance(no, L.Numero):
        if "E" in no.texto or "e" in no.texto:
            recusar_nome_no_numero(no, amb, locais)
        return U.pura(sp.Rational(no.valor.numerator, no.valor.denominator))
    if isinstance(no, L.Texto):
        return T.Texto(no.valor)
    if isinstance(no, L.Nome):
        if no.nome in locais:
            return locais[no.nome]
        if no.nome in amb.nomes:
            valor = amb.valor(no.nome)
            if isinstance(valor, _Falhou):
                if valor.simbolica:
                    from . import condicoes
                    if condicoes.guardadas.get() and valor.conta is not None:  # a conta dela, com o que já tinha valor quando foi guardada
                        onde = valor.ambiente
                        return avaliar_grandeza(valor.conta, Ambiente({**amb.nomes, **onde.nomes}, amb.contagem, {**amb.exprs, **onde.exprs},
                                                                      {**amb.originais, **onde.originais}), locais)
                    raise Aviso(diz("calculo.forma_simbolica_nomes_sem_valor", f"{no.nome} é uma forma simbólica com nomes sem valor (região {valor.regiao}): "
                                "use → para vê-la", nome=no.nome, regiao=valor.regiao))
                if valor.motivo:
                    raise Aviso(valor.motivo)
                raise Aviso(diz("calculo.nao_pode_calculado_regiao", f"{no.nome} não pôde ser calculado (região {valor.regiao})", nome=no.nome, regiao=valor.regiao))
            if isinstance(valor, _Funcao):
                raise ErroDeCalculo(diz("calculo.funcao_use", f"{no.nome} é uma função: use {no.nome}(...)", nome=no.nome))
            return valor
        if no.nome == "∞":
            raise ErroDeCalculo(INFINITO_FORA)
        if no.nome in CONSTANTES:
            _usadas.add(no.nome)
            return U.pura(CONSTANTES[no.nome])
        fisica = U.constante(no.nome)
        if fisica is not None:
            _usadas.add(U.normalizar(no.nome))
            return fisica
        raise Aviso(diz("calculo.nao_ainda_definido_acima", f"{no.nome} ainda não foi definido acima", nome=no.nome))
    if isinstance(no, L.Parenteses):
        return avaliar_grandeza(no.expr, amb, locais)
    if isinstance(no, L.Medida):
        q = _sem_texto(avaliar_grandeza(no.arg, amb, locais), diz("calculo.unidade", "a unidade"))
        if isinstance(q, M.Matriz):  # [1; 2] [V] põe a unidade em cada elemento
            return M.mapear(q, lambda e: U.medida(e, no.unidade.expr))
        medida = U.medida(q, no.unidade.expr)
        return dataclasses.replace(medida, perda=q.perda) if q.perda else medida
    if isinstance(no, L.MatrizLiteral):
        return M.criar([[_sem_texto(avaliar_grandeza(e, amb, locais), diz("calculo.vetor_matriz", "o vetor e a matriz")) for e in linha]
                        for linha in no.linhas])
    if isinstance(no, L.Faixa):
        return _faixa(no, amb, locais)
    if isinstance(no, L.MaisMenos):  # ±x vale x e −x
        return _mais_menos(U.pura(sp.Integer(0)), _num(_sem_texto(avaliar_grandeza(no.arg, amb, locais), "o ±")))
    if isinstance(no, L.Indice):  # v[i] e M[i; j], a partir de 1
        base = _sem_texto(avaliar_grandeza(no.base, amb, locais), diz("calculo.indice", "o índice"))
        return _indice(base, [confirmar.inteiro(a, _sem_texto(avaliar_grandeza(a, amb, locais), diz("calculo.indice", "o índice")), amb, locais) for a in no.args])
    if isinstance(no, L.Unidade):
        q = U.grandeza_da_unidade(no.expr)
        if q.absoluta:
            raise U.ErroDeUnidade(diz("calculo.temperatura_vem_numero_20", "temperatura em °C ou °F vem com o número: 20 [°C]"))
        return q
    if isinstance(no, L.Fatorial):
        n = confirmar.inteiro(no.arg, _sem_texto(avaliar_grandeza(no.arg, amb, locais), diz("calculo.fatorial", "o fatorial")), amb, locais)
        return U.pura(_fatorial(_sem_unidade(n, diz("calculo.fatorial", "o fatorial"))))
    if isinstance(no, L.Graus):
        q = _sem_texto(avaliar_grandeza(no.arg, amb, locais), "o °")
        if isinstance(q, M.Matriz):
            return M.mapear(q, lambda e: U.pura(_sem_unidade(e, diz("calculo.angulo_grau", "o ângulo em grau")) * sp.pi / 180))
        return U.pura(_sem_unidade(q, diz("calculo.angulo_grau", "o ângulo em grau")) * sp.pi / 180)
    if isinstance(no, L.Oposto):
        alvo = no.arg
        if isinstance(alvo, L.Medida) and isinstance(alvo.unidade.expr, L.Nome) and \
                U.normalizar(alvo.unidade.expr.nome) in U.TEMPERATURAS:
            # -40 [°C] é a temperatura −40 °C, não o oposto de 40 °C em kelvin
            return U.medida(-avaliar_grandeza(alvo.arg, amb, locais), alvo.unidade.expr)
        q = _sem_texto(avaliar_grandeza(alvo, amb, locais), diz("calculo.sinal_menos", "o sinal de menos"))
        if isinstance(q, M.Matriz):
            return M.oposto(q)
        oposto = _em_kelvin(-q) if q.absoluta else -q
        return dataclasses.replace(oposto, perda=q.perda) if q.perda else oposto
    if isinstance(no, L.Nao):
        return FALSO if _verdade(_operando(no.arg, amb, locais), diz("calculo.nao", "o não"), no.arg, locais) else VERDADE
    if isinstance(no, L.Operacao) and no.op in L.LOGICOS:
        onde = {"e": "o e", "ou": "o ou", "xor": diz("calculo.xor", "o xor")}[no.op]
        a = _verdade(_operando(no.esq, amb, locais), onde, no.esq, locais)
        if no.op == "e" and not a:  # para no primeiro: se(x <> 0 e 1/x > 2; ...) não divide por zero
            return FALSO
        if no.op == "ou" and a:
            return VERDADE
        b = _verdade(_operando(no.dir, amb, locais), onde, no.dir, locais)
        return VERDADE if (b if no.op != "xor" else a != b) else FALSO
    if isinstance(no, L.Operacao):
        comparar = no.op in L.COMPARACOES
        # Uma potência com expoente variável pode representar um recíproco.
        potencia = no.op == "^" and not (isinstance(no.dir, L.Numero) and no.dir.valor > 0)
        esquerda = _operando if comparar or potencia else avaliar_grandeza
        direita = _operando if comparar or potencia or no.op == "/" else avaliar_grandeza
        a = esquerda(no.esq, amb, locais)
        if no.op == "/" and amb.medidas:
            denominador = no.dir
            while isinstance(denominador, L.Oposto):
                denominador = denominador.arg
            # O editor escreve o coeficiente e a potência como produto. A unidade está no último fator.
            if isinstance(denominador, L.Operacao) and denominador.op in ("*", "×"):
                denominador = denominador.dir
            chave = id(denominador)
            # Se o mesmo nó é usado várias vezes, só marcar quando todos os numeradores são adimensionais.
            if chave in amb.medidas:
                amb.medidas[chave] = amb.medidas[chave] is not False and isinstance(a, U.Grandeza) and a.sem_dimensao
        if isinstance(a, M.Matriz) and no.op == "^" and isinstance(no.dir, L.Nome) and no.dir.nome == "T":
            return M.transposta(a)  # M^T é sempre a transposta, mesmo com um T definido acima
        b = direita(no.dir, amb, locais)
        if no.op == "^":
            b = confirmar.inteiro(no.dir, b, amb, locais)
        elif no.op == "/" and isinstance(b, U.Grandeza):
            b = curto.argumento(no.dir, b, amb, locais)
            if b.valor.is_zero and curto.apoiado(no.dir):
                raise ErroDeCalculo(diz("calculo.divisao_zero", f"divisão por zero. {confirmar.COINCIDEM}", COINCIDEM=confirmar.COINCIDEM))
            confirmar.firme(no.dir, locais, b)
        elif comparar and isinstance(a, U.Grandeza) and isinstance(b, U.Grandeza):
            a, b = curto.argumento(no.esq, a, amb, locais), curto.argumento(no.dir, b, amb, locais)
        # Produtos e reduções podem perder uma parcela antes da próxima operação escalar.
        composta = no.op in ("*", "×", "/", "^") or isinstance(a, M.Matriz) or isinstance(b, M.Matriz)
        if composta and not comparar and _pode_reavaliar() and _combina_componentes(a, b):
            return _operando(no, amb, locais)
        try:
            q = _aplicar(no.op, a, b) if not comparar else confirmar.comparacao(no, amb, locais, a, b, lambda: _aplicar(no.op, a, b))
        except ErroDeCalculo as motivo:
            if isinstance(a, M.Matriz) and curto.apoiado(no) and tem(motivo, *DO_DETERMINANTE):  # A^-1 com o det nulo só por coincidência
                raise ErroDeCalculo(juntar(". ", [frase(motivo), confirmar.COINCIDEM])) from None
            raise
        if not comparar and (isinstance(a, M.Matriz) or isinstance(b, M.Matriz)):
            curto.na_lista((no.esq, no.dir), (a, b), q, iguais=False)
        if composta and isinstance(q, U.Grandeza) and not q.valor.is_Rational:
            v = _reduzir_componentes(q.valor)
            # A sonda simbólica e a amostra de alta precisão pertencem ao
            # cálculo em andamento. O arredondamento da folha deve esperar.
            if no.op == "/" and not v.free_symbols and getattr(_relogio, "fim", None) is None:
                v = compactar(v)
            escalares = isinstance(a, U.Grandeza) and isinstance(b, U.Grandeza)
            perda = _perda(no.op, a, b, q) if escalares and (a.perda or b.perda) else 0
            if v is not q.valor or perda:
                q = dataclasses.replace(q, valor=v, perda=perda)
        if no.op not in ("+", "-"):
            return q
        q = _soma_sensivel(no, a, b, q, amb, locais)
        q = confirmar.racional_provado(no, q, amb, locais, (a, b))
        # com letra (x0 + h, na derivada), só o zero já escrito: o is_zero do SymPy procura as raízes do polinômio em h, e cos(40°)·x³ + sin(40°)·x² levava meio minuto
        if isinstance(q, U.Grandeza) and not q.valor.free_symbols and q.valor.is_zero and not a.valor.is_zero:
            curto.avisar(no)
        return q
    if isinstance(no, L.Chamada) and no.nome in ("sum", "prod") and no.nome not in amb.nomes:
        return _somatorio(no, amb, locais)
    if isinstance(no, L.Chamada) and nome_oficial(no.nome) in SO_SIMBOLICAS and no.nome not in amb.nomes:
        # no =, simplificar, expandir e fatorar não mudam o valor (o → é que mostra a expressão)
        if len(no.args) != 1:
            raise ErroDeCalculo(diz("calculo.pede_argumento_expressao", f"{no.nome} pede um argumento: {no.nome}(expressão)", nome=no.nome))
        return avaliar_grandeza(no.args[0], amb, locais)
    if isinstance(no, L.Chamada) and no.nome == "isolar" and no.nome not in amb.nomes:
        from . import isolar
        return isolar.numerico(no, amb, locais)
    if isinstance(no, L.Chamada) and no.nome == "lim" and no.nome not in amb.nomes:
        from .simbolico import limite_numerico
        q = confirmar.sondagem(no, amb, locais, lambda: limite_numerico(no, amb, locais))
        curto.no_limite(no, amb, locais)
        return U.Grandeza(compactar(q.valor), q.dims, False, None, q.avisos)
    if isinstance(no, L.Chamada) and no.nome in NUMERICAS and no.nome not in amb.nomes:
        if (achado := curto.guardado(no, locais)) is not None:
            return achado
        if no.nome == "integral":
            q = confirmar.integral(no, amb, locais, lambda: _numerica(no, amb, locais))
        else:
            q = confirmar.sondagem(no, amb, locais, lambda: _numerica(no, amb, locais))
        if isinstance(q, M.Matriz):
            return q
        prova = {"integral": curto.da_integral, "derivada": curto.da_derivada, "resolver": curto.da_raiz}[no.nome](no, amb, locais)
        return curto.encaixar(no, locais, U.Grandeza(compactar(q.valor), q.dims, False, None, q.avisos), lambda: _numerica(no, amb, locais), prova, True,
                              getattr(_erro_integral, "valor", None) if no.nome == "integral" else None)
    if isinstance(no, L.Chamada) and nome_oficial(no.nome) == "raizes" and no.nome not in amb.nomes:
        q = _raizes(no, amb, locais)
        if curto.apoiado(no) and (len({e.valor for e in q.elementos()}) < len(list(q.elementos())) or any(e.valor == 0 for e in q.elementos())):
            curto.avisar(no)  # a raiz dupla, ou a raiz zero, vem de um discriminante que só coincide com zero
        return q
    if isinstance(no, L.Chamada) and no.nome == "matriz" and no.nome not in amb.nomes:
        return _matriz_de_funcao(no, amb, locais)
    if isinstance(no, L.Chamada) and no.nome in ("se", "if") and no.nome not in amb.nomes:
        if len(no.args) != 3:
            raise ErroDeCalculo(diz("calculo.pede_condicao_valor_sim_valor", "se pede (condição; valor se sim; valor se não)"))
        try:
            condicao = _operando(no.args[0], amb, locais)
        except ErroDeCalculo as e:  # x > 0 e x < 1,5, com x em faixa: o "e" se decide em cada x
            if tem(e, "calculo.pede_comparacao_numero_vetor_nem") and any(isinstance(n, (L.Nao, L.Operacao)) and (isinstance(n, L.Nao) or n.op in L.LOGICOS) for n in _nos(no.args[0])):
                return _se_por_elemento(no, amb, locais)
            raise
        if _eh_lista(condicao):  # se(x > 5; ...) com x uma faixa vale para cada valor
            return _se_por_elemento(no, amb, locais)
        cond = _verdade(condicao, diz("calculo.condicao", "a condição do se"), no.args[0], locais)
        return avaliar_grandeza(no.args[1] if cond else no.args[2], amb, locais)
    if isinstance(no, L.Chamada):
        if amb.proteger(no.nome) and not D.preservar.get():
            with D.durante(D.preservar):
                args = [_num(avaliar_grandeza(x, amb, locais)) for x in no.args]
        else:
            args = [_num(avaliar_grandeza(x, amb, locais)) for x in no.args]
        definida = amb.nomes.get(no.nome)
        if definida is not None and isinstance(definida[1], _Funcao):
            f = definida[1]
            if len(args) != len(f.params):
                raise ErroDeCalculo(diz("calculo.pede_argumento", f"{no.nome} pede {len(f.params)} argumento(s)", nome=no.nome, n=len(f.params)))
            if _pode_reavaliar() and any(isinstance(q, M.Matriz) for q in args) and _combina_componentes(*args):
                # Uma vez ligados aos parâmetros, os elementos perderiam a origem.
                return _operando(no, amb, locais)
            args = [confirmar.argumento(x, curto.argumento(x, a, amb, locais) if isinstance(a, U.Grandeza) else a, amb, locais) for x, a in zip(no.args, args)]
            args = dict(zip(f.params, args))
            if f.forma is None:
                return confirmar.dentro_de(no, lambda: avaliar_grandeza(f.expr, f.ambiente, args), f.params)
            from . import condicoes
            if f.expr is f.forma:
                condicoes.exigir(f.condicoes, f.ambiente, args)
            if D.grafico.get() and condicoes.serve(f, args):  # cem integrais por curva levavam 10 s; a fórmula já foi conferida, e a condição vale aqui
                try:
                    return confirmar.dentro_de(no, lambda: avaliar_grandeza(f.forma, f.ambiente, args), f.params)
                except ForaDoDominio:
                    pass  # o valor é real, mas a fórmula passa por ln(-t): aqui vale a conta escrita, como no `=`
            return confirmar.dentro_de(no, lambda: condicoes.direta(f.expr, f.ambiente, args), f.params)
        if definida is not None and isinstance(definida[1], _Falhou):
            raise Aviso(diz("calculo.nao_pode_calculado_regiao", f"{no.nome} não pôde ser calculado (região {definida[1].regiao})", nome=no.nome, regiao=definida[1].regiao))
        oficial = nome_oficial(no.nome)
        if definida is None and oficial in confirmar.ARGUMENTOS_INTEIROS:
            args = confirmar.argumentos_inteiros(oficial, no.args, args, amb, locais)
        if oficial in T.FUNCOES and definida is None:  # texto (textos.py)
            try:
                return T.chamar(oficial, no.nome, args)
            except T.ErroDeTexto as e:
                raise ErroDeCalculo(frase(e)) from None
        if any(isinstance(a, T.Texto) for a in args) and definida is None:
            raise ErroDeCalculo(diz("calculo.nao_aceita_texto_funcoes_texto", f"{no.nome} não aceita texto (as funções de texto são juntar, comprimento, "
                                "maiusculas, minusculas, trocar, texto e numero)", nome=no.nome))
        if oficial in E.FUNCOES:  # estatística (estatistica.py)
            q = _estatistica(no, oficial, args, amb, locais)
            curto.na_lista(no.args, args, q)
            # soma(0; 0,5..2): o número antes da faixa parece o começo dela, e entra como mais um valor
            if any(isinstance(b, L.Faixa) and isinstance(a, L.Numero) for a, b in zip(no.args, no.args[1:])) and isinstance(q, U.Grandeza):
                q = _replace(q, avisos=frozenset(q.avisos) | {E.FAIXA_SOLTA})
            return q
        if oficial in M.FUNCOES:
            if oficial in ("det", "traço") and _pode_reavaliar() and _combina_componentes(*args):
                q = _operando(no, amb, locais)
                curto.na_lista(no.args, args, q)
                return q
            try:
                q = M.chamar(oficial, args)
            except ErroDeCalculo as motivo:
                if any(map(curto.apoiado, no.args)) and tem(motivo, *DO_DETERMINANTE):  # o zero do determinante é só coincidência conferida
                    raise ErroDeCalculo(juntar(". ", [frase(motivo), confirmar.COINCIDEM])) from None
                raise
            curto.na_lista(no.args, args, q)
            if oficial == "posto" and q.valor < min(len(args[0].linhas), len(args[0].linhas[0])):
                curto.avisar(no)  # [s; 2 | 2; 4] só perde posto porque s coincide com 1
            return q if isinstance(q, M.Matriz) else U.Grandeza(compactar(q.valor), q.dims, q.absoluta, q.escala,
                                                                q.avisos)
        if oficial in FUNCOES_PRONTAS:
            if oficial in confirmar.DEGRAUS or oficial == "atan2":
                args = [curto.argumento(x, a, amb, locais) if isinstance(a, U.Grandeza) else a for x, a in zip(no.args, args)]
                confirmar.em_cima(oficial, no.args, args)
            if oficial == "atan2" and len(args) == 2 and all(isinstance(a, U.Grandeza) for a in args):
                confirmar.angulo(no.args, locais, args)
            q = _pronta(no.nome, oficial, args, lambda: _sem_arredondar(no.args, amb, locais), no)
            if any(isinstance(a, M.Matriz) for a in args):
                curto.na_lista(no.args, args, q)
            elif oficial not in confirmar.DEGRAUS:
                # Uma componente muito menor apenas motiva a releitura. Quem
                # decide se ela se anula é a expressão antes do arredondamento.
                if (_pode_reavaliar() and isinstance(q, U.Grandeza) and q.valor.has(sp.I)
                        and q.valor.has(sp.Float) and any(a.valor.has(sp.I) for a in args)):
                    real, imag = partes(q.valor)
                    if real and imag and (_perdeu_precisao(real, real, imag) or _perdeu_precisao(imag, imag, real)):
                        try:
                            q = _reler_soma(no, amb, locais)
                        except ErroDeCalculo:
                            pass  # a releitura não decide: Im(ln(-1 + 10^(-31)*i)) continua com o valor que já tinha
                curto.na_funcao(oficial, no.args, args, q)
            return q if oficial in confirmar.DEGRAUS else confirmar.racional_provado(no, q, amb, locais, args, soma=False)
        if definida is None:
            raise Aviso(diz("calculo.nao_funcao_existe_ainda_definida", f"a função {no.nome} não existe ou ainda não foi definida acima", nome=no.nome))
        raise ErroDeCalculo(diz("calculo.nao_funcao", f"{no.nome} não é uma função", nome=no.nome))
    raise ErroDeCalculo(diz("calculo.parte_formula_motor_conhece", "parte da fórmula que o motor não conhece"))


def _inteiro_de(no, amb, locais):
    return confirmar.inteiro(no, avaliar_grandeza(no, amb, locais), amb, locais)


def _sem_arredondar(nos, amb, locais) -> list | None:
    """Os valores exatos dos argumentos, para a prova de um salto; None se a conta não cabe na releitura."""
    try:
        qs = [_em_kelvin(_num(_operando(x, amb, locais))) for x in nos]
    except (ErroDeCalculo, Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, RecursionError):
        return None
    return [tuple(_num(e).valor for e in q.elementos()) if isinstance(q, M.Matriz) else q.valor for q in qs]


def _reler_elemento(reler, k: int):
    """A releitura exata do elemento k: num vetor, cada elemento tem a prova dele."""
    exatos = reler() if reler is not None else None
    if exatos is None or any(isinstance(e, tuple) and k >= len(e) for e in exatos):
        return None
    return [e[k] if isinstance(e, tuple) else e for e in exatos]


def _pronta(escrito: str, oficial: str, args: list, reler=None, no=None):
    """Uma função pronta de número (FUNCOES_PRONTAS). Com vetor ou matriz: max, min, mdc, mmc
    e hypot juntam todos os elementos (com outro argumento e uma faixa ou ±, um valor por x: max(0; x)); as outras valem elemento a elemento (sin(v)); abs de vetor comum dá erro
    (norma ou det), e de faixa ou ± vale por elemento."""
    aridade, fn = FUNCOES_PRONTAS[oficial]
    if aridade == "n":
        if not args:
            raise ErroDeCalculo(diz("calculo.pede_menos_argumento", f"{escrito} pede ao menos um argumento", escrito=escrito))
    else:
        aceitas = aridade if isinstance(aridade, tuple) else (aridade,)
        if len(args) not in aceitas:
            raise ErroDeCalculo(diz("calculo.pede_argumento", f"{escrito} pede {' ou '.join(map(str, aceitas))} argumento(s)", nome=escrito, n=ou(aceitas)))
    if any(isinstance(a, M.Matriz) for a in args):
        por_x = oficial in AGREGADAS and len(args) > 1 and any(map(_eh_lista, args))
        if por_x and any(isinstance(a, M.Matriz) and not a.lista for a in args):  # max(x; [3 | 7]): os do vetor entram todos, em cada x. A releitura dos argumentos não segue essa troca
            args, reler = [e for a in args for e in (a.elementos() if isinstance(a, M.Matriz) and not a.lista else (a,))], None
        if oficial in AGREGADAS and not por_x:
            args = [e for a in args for e in (a.elementos() if isinstance(a, M.Matriz) else (a,))]
        elif oficial == "abs" and not _eh_lista(args[0]):
            raise ErroDeCalculo(diz("calculo.nao_abs_aceita_vetor_nem", "abs não aceita vetor nem matriz: use norma(v) ou det(M) (para o valor absoluto de "
                                "cada elemento, use uma faixa)"))
        else:
            relidos, vez = cache(reler) if reler is not None else None, itertools.count()

            def um(*xs):
                k = next(vez)
                return _pronta(escrito, oficial, list(xs), lambda: _reler_elemento(relidos, k), no)
            return _por_elemento(um, args, escrito)
    if any(isinstance(a.valor, sp.Expr) and _X_DAS_RAIZES in a.valor.free_symbols for a in args):
        raise _NaoPolinomio
    juntos = set()
    if oficial in ("max", "min"):
        for a, b in itertools.combinations(args, 2):
            juntos |= U.comparaveis(a, b)
    args = [_em_kelvin(a) for a in args]
    q = confirmar.degrau(oficial, args, lambda xs: _chamar_pronta(escrito, oficial, fn, xs), reler, no)
    papeis = {a.papel for a in args} if oficial in ("abs", "max", "min") else ()
    return U.Grandeza(compactar(q.valor), q.dims, q.absoluta, q.escala, q.avisos | juntos, papel=papeis.pop() if len(papeis) == 1 else None)


# funções prontas que, com vetor, juntam todos os elementos (max(v) é o maior deles)
AGREGADAS = ("max", "min", "gcd", "lcm", "hypot")
INFINITO_FORA = diz("calculo.so_vale_como_limite_integral", "∞ só vale como limite do Σ, do Π, da integral e do lim")
# funções que só mudam a forma da expressão no →; no =, valem o próprio argumento
SO_SIMBOLICAS = ("simplificar", "expandir", "fatorar")
TEXTO_NA_CONTA = diz("calculo.nao_texto_entra_conta_numero", "texto não entra em conta de número (para juntar textos, use juntar; para comparar, == no se)")


def _sem_texto(q, onde: str):
    """texto só vale como valor, em funções de texto e na comparação == (≡) e <>."""
    if isinstance(q, T.Texto):
        raise ErroDeCalculo(diz("calculo.nao_aceita_texto", f"{onde} não aceita texto", onde=onde))
    return q


def _eh_lista(q) -> bool:
    return isinstance(q, M.Matriz) and q.lista is not None


def _mesma_forma(mats, onde, listas):
    forma = (mats[0].m, mats[0].n)
    if any((a.m, a.n) != forma for a in mats):
        tamanhos = ", ".join(a.tamanho for a in mats)
        raise ErroDeCalculo(diz("calculo.tamanhos_diferentes." + ("faixas" if listas else "matrizes"), f"{onde}: {'faixas' if listas else 'matrizes'} de tamanhos diferentes ({tamanhos})",
                                onde=onde, tamanhos=tamanhos))
    return forma


def _por_elemento(f, args: list, onde: str):
    """f elemento a elemento. Os vetores e matrizes dos argumentos têm de ter o mesmo tamanho;
    um número vale para todos os elementos. Faixa e ± não se misturam com vetor comum. O resultado guarda a marca de
    lista (faixa vence ±) e a origem da primeira faixa."""
    mats = [a for a in args if isinstance(a, M.Matriz)]
    listas = [a for a in mats if a.lista]
    if listas and len(listas) != len(mats):
        raise ErroDeCalculo(diz("calculo.faixa_vetor_matriz_comum_misturam", f"{onde}: faixa (ou ±) com vetor ou matriz comum não se misturam; use o índice, v_[i], "
                            "com i uma faixa", onde=onde))
    forma = _mesma_forma(mats, onde, bool(listas))
    elementos = [list(a.elementos()) if isinstance(a, M.Matriz) else None for a in args]
    saida = []
    for k in range(forma[0] * forma[1]):
        valor = f(*(e[k] if e is not None else a for a, e in zip(args, elementos)))
        if isinstance(valor, M.Matriz):
            raise ErroDeCalculo(diz("calculo.cada_elemento_vetor_aqui_vale", f"{onde}: cada elemento dá um vetor; aqui vale só número", onde=onde))
        saida.append(_num(valor))
    nova = M.criar([saida[i * forma[1]:(i + 1) * forma[1]] for i in range(forma[0])])
    if not listas:
        return nova
    tipo = "faixa" if any(a.lista == "faixa" for a in listas) else "±"
    origem = next((a.origem for a in listas if a.lista == "faixa" and a.origem), None)
    return M.marcar(nova, tipo, origem)


def _mais_menos(a, b):
    """a ± b é o vetor dos dois valores, [a + b | a − b], marcado para a tela mostrar "x = 2 e x = −3". Vários ±
    na mesma conta andam juntos: o primeiro valor usa todos os +, o segundo todos os −."""
    def dois(q):
        if q.lista == "±" and q.m * q.n == 2:
            return list(q.elementos())
        raise ErroDeCalculo(diz("calculo.vale_entre_numeros_outro_vetor", "o ± vale entre números (ou com outro ±), não com vetor, matriz nem faixa"))
    xa = dois(a) if isinstance(a, M.Matriz) else [a, a]
    xb = dois(b) if isinstance(b, M.Matriz) else [b, b]
    return M.marcar(M.criar([[_aplicar("+", xa[0], xb[0])], [_aplicar("-", xa[1], xb[1])]]), "±")


def _indice(base, args: list):
    """v_[i] e M_[i; j]; com o índice numa faixa (i := 1..3), dá a faixa dos elementos (v_[i]^2)."""
    if any(_eh_lista(a) for a in args):
        return _por_elemento(lambda *xs: M.indice(base, list(xs)), args, diz("calculo.indice", "o índice"))
    return M.indice(base, args)


def _nomes_em(no, saida: set) -> set:
    if isinstance(no, L.Nome):
        saida.add(no.nome)
    elif isinstance(no, tuple):
        for x in no:
            _nomes_em(x, saida)
    elif hasattr(no, "__dataclass_fields__"):
        for campo in no.__dataclass_fields__:
            _nomes_em(getattr(no, campo), saida)
    return saida


def _junta_a_lista(no, amb: Ambiente, nomes: set, fundo: int = 0) -> bool:
    """Esta chamada usa a faixa de `nomes` inteira? max(x), media(x), sum(x), norma(x), e a função da folha que faz isso com o argumento dela."""
    usam = [a for a in no.args if nomes & _nomes_em(a, set())]
    definida = amb.nomes.get(no.nome)
    if definida is not None:
        f = definida[1]
        if not isinstance(f, _Funcao) or fundo > 20:
            return False
        params = {p for p, a in zip(f.params, no.args) if nomes & _nomes_em(a, set())}
        return bool(params) and any(isinstance(n, L.Chamada) and _junta_a_lista(n, f.ambiente, params, fundo + 1) for n in _nos(f.expr))
    oficial = nome_oficial(no.nome)
    if any(isinstance(n, L.MatrizLiteral) for a in usam for n in _nos(a)):  # det([x; 1 | 1; x]) é a matriz de cada x
        return False
    if oficial in ("sum", "prod"):
        return len(no.args) == 1 and bool(usam) or len(no.args) == 3 and no.args[1] in usam
    return bool(usam) and (oficial in E.FUNCOES or oficial in M.FUNCOES or oficial in AGREGADAS and len(no.args) == 1)


@dataclass
class _ParteDaFaixa:
    """Um nome interno do se. Só consulta a faixa se o ramo for usado."""
    ler: Callable


_trocadas: dict = {}  # id do nó -> (o nó, as faixas, a conta trocada, as partes): a mesma conta tem de dar sempre a mesma árvore, porque várias memórias guardam pelo id dos nós


def _da_faixa_inteira(no, amb: Ambiente, nomes: set) -> tuple:
    """A conta com um nome no lugar de cada parte que usa a faixa inteira, e o valor desses nomes: em se(x > max(x)/2; 1; 0), o maior é o da faixa toda, e não o do x da vez."""
    partes: dict = {}

    def parte(n):
        marca = f"⟦inteira{len(partes)}⟧"
        partes[marca] = n
        return L.Nome(marca)

    def trocar(n, nomes):
        if isinstance(n, tuple):
            novo = tuple(trocar(x, nomes) for x in n)
            return n if all(a is b for a, b in zip(novo, n)) else novo
        if not hasattr(n, "__dataclass_fields__"):
            return n
        if isinstance(n, L.Indice) and isinstance(n.base, L.Nome) and n.base.nome in nomes:
            # x_[x-1] usa a faixa como base e o valor corrente no índice.
            return L.Indice(parte(n.base), trocar(n.args, nomes))
        if isinstance(n, L.Chamada):
            if nomes and _junta_a_lista(n, amb, nomes):
                return parte(n)
            if n.nome not in amb.nomes and nome_oficial(n.nome) in {**_COM_VARIAVEL, "resolver": 0}:  # a letra da integral ou da soma é outra
                nomes = nomes - {a.nome for a in n.args[:2] if isinstance(a, L.Nome)}
        mudou = {c: v for c in n.__dataclass_fields__ if (v := trocar(getattr(n, c), nomes)) is not getattr(n, c)}
        return dataclasses.replace(n, **mudou) if mudou else n

    guardada = _trocadas.get(id(no))
    if guardada is None or guardada[0] is not no or guardada[1] != nomes:
        guardada = _trocadas[id(no)] = (no, frozenset(nomes), trocar(no, frozenset(nomes)), partes)
    return guardada[2], guardada[3]


def _se_por_elemento(no, amb: Ambiente, locais: dict):
    """se(condição; a; b) com faixa na condição: a conta inteira do se é feita valor a valor (o lado que não vale não
    é calculado, então se(x <> 0; 1/x; 0) não divide por zero)."""
    faixas = {}
    for nome in _nomes_em(no, set()):
        valor = locais.get(nome, amb.nomes.get(nome, (None, None))[1])
        if _eh_lista(valor):
            faixas[nome] = valor
    if not faixas:
        raise ErroDeCalculo(diz("calculo.condicao_varios_valores_use_variavel", "a condição do se dá vários valores: use uma variável de faixa nela"))
    no, inteiras = _da_faixa_inteira(no, amb, set(faixas))
    nomes = list(faixas)
    ambiente = amb.copia() if inteiras else amb
    if inteiras:
        ambiente.medidas = amb.medidas  # mesma região, inclusive quando uma parte usa a faixa inteira
    posicao = -1

    @cache
    def inteira(marca):
        expr = inteiras[marca]
        valor = _operando(expr, amb, locais)
        if isinstance(expr, L.Nome) or not _eh_lista(valor):
            return valor
        # f(x) pode combinar x e max(x) e devolver outra faixa.
        _mesma_forma([faixas[nomes[0]], valor], "o se", True)
        return list(valor.elementos())

    def ler(marca):
        valor = inteira(marca)
        return valor[posicao] if isinstance(valor, list) else valor

    for marca in inteiras:
        ambiente.nomes[marca] = (marca, _ParteDaFaixa(lambda m=marca: ler(m)))

    def um(*xs):
        nonlocal posicao
        posicao += 1
        return avaliar_grandeza(no, ambiente, {**locais, **dict(zip(nomes, xs))})

    return _por_elemento(um, [faixas[n] for n in nomes], "o se")


_X_DAS_RAIZES = sp.Symbol("x_raizes")


class _NaoPolinomio(Exception):
    """O x de raizes() num denominador, ou dentro de ln, exp...: (x-13)^2/(x-13) se simplifica num polinômio, mas a conta escrita não existe em 13."""


def _valor_divisor(v):
    """Conferir antes da divisão e de uma potência negativa."""
    if _X_DAS_RAIZES in v.free_symbols:
        raise _NaoPolinomio
    if v.is_Rational and v:
        return v
    v = D.reduzir(v)
    if v.is_zero:
        raise ErroDeCalculo(diz("calculo.divisao_zero_2", "divisão por zero"))
    if not v.free_symbols and not v.is_Rational:
        if v.is_zero is None or (v.is_Float and v._prec < 2):
            if D.nulo(v):
                raise ErroDeCalculo(diz("calculo.divisao_zero_2", "divisão por zero"))
            if v.has(sp.Float) or D.separar(v) is None:
                raise DominioIncerto(diz("calculo.nao_possivel_distinguir_divisor_zero", "Não foi possível distinguir o divisor de zero. Simplifique a expressão."))
        if v.is_Add and not v.has(sp.Float):
            # Conhecer o sinal não basta para formar o recíproco. Se a avaliação
            # normal não conservar as casas pedidas, refazer a diferença antes.
            try:
                v.evalf(precisao(), strict=True, maxn=3 * precisao())
            except sp.PrecisionExhausted:
                v = D.separar(v)
                if v is None:
                    raise DominioIncerto(diz("calculo.nao_possivel_confirmar_divisor_simplifique", "Não foi possível confirmar o divisor. Simplifique a expressão."))
    return v


def _divisor(q):
    v = _valor_divisor(q.valor)
    # A restrição já foi verificada. Manter a precisão até combinar os
    # operandos. Arredondar só o divisor aqui altera o próprio quociente.
    return q if v is q.valor else dataclasses.replace(q, valor=v)


def _potencia_de_soma(a, b):
    """soma^n na releitura, com n inteiro maior que 1, ou None se não for o caso.

    O SymPy guarda essa potência como está, mas antes pergunta se alguma parcela é infinita, e com milhares de termos
    isso leva segundos. Nas parcelas finitas a resposta já se sabe, e a expressão montada aqui é a mesma."""
    v, n = a.valor, b.valor
    if not (D.preservar.get() and b.sem_dimensao and n.is_Integer and n > 1 and v.is_Add and v.is_number):
        return None
    if v.has(sp.Float, sp.oo, -sp.oo, sp.zoo, sp.nan) or sp.count_ops(v) <= MAX_NOS_EXATO:
        return None
    _olhar_tamanho(sp.count_ops(v) + 1)
    um = dataclasses.replace(a, valor=sp.Integer(1)) ** b  # a unidade e os avisos, pela regra de sempre
    return dataclasses.replace(um, valor=sp.Pow(v, n, evaluate=False))


def _potencia_longa(a, b):
    """(1/3)^(10^8), 1,000001^(10^6): exata, a fração teria milhões de algarismos, e nem o prazo da região alcança a conta de inteiros. Sai com os algarismos
    do nível em que está. None se não é o caso, ou se o resultado passa de 10^20: esse número ainda pode ir a um mod ou floor, que pedem o inteiro exato."""
    v, n = a.valor, b.valor
    if not (a.sem_dimensao and b.sem_dimensao and v.is_Rational and n.is_Integer and v):
        return None
    p, q = abs(int(v.p)), int(v.q)
    if abs(int(n)) * min(p.bit_length(), q.bit_length()) < 1 << 20 and abs(int(n)) * max(p.bit_length(), q.bit_length()) < 1 << 25:
        return None
    casas = precisao() + 15 + len(str(n))
    with mpmath.workdps(casas):
        r = (mpmath.mpf(int(v.p)) / q) ** int(n)
        if not abs(r) < mpmath.mpf(10) ** 20:
            return None
        return dataclasses.replace(a ** U.pura(sp.Integer(1)), valor=sp.Float(r, precisao()), avisos=a.avisos | b.avisos)


def _aplicar(op: str, a, b):
    """Uma operação de dois valores (número, complexo ou matriz)."""
    if isinstance(a, T.Texto) or isinstance(b, T.Texto):
        return _texto_na_conta(op, a, b)
    if op == "±":
        return _mais_menos(a, b)
    if _eh_lista(a) or _eh_lista(b):  # faixa e ± fazem a conta valor a valor
        return _por_elemento(lambda x, y: _aplicar(op, x, y), [a, b], diz("calculo.conta", f"a conta {op}", op=op))
    if op in L.COMPARACOES:
        if isinstance(a, M.Matriz) or isinstance(b, M.Matriz):
            raise ErroDeCalculo(diz("calculo.nao_vetor_matriz_comparam_compare", "vetor e matriz não se comparam com < > ≤ ≥ = ≠ (compare os elementos)"))
        return _comparar(op, a, b)
    a, b = _num(a), _num(b)
    if isinstance(a, M.Matriz) or isinstance(b, M.Matriz):
        if op == "^":
            if isinstance(b, M.Matriz):
                raise ErroDeCalculo(diz("calculo.nao_expoente_pode_vetor_nem", "o expoente não pode ser um vetor nem uma matriz"))
            if a.vetor and a.m != a.n:
                raise ErroDeCalculo(diz("calculo.nao_vetor_eleva_potencia_produto", "vetor não se eleva a potência: para o produto escalar use v·v; para elevar cada "
                                    "elemento, use uma faixa (i := 1..n e v_[i]^2)"))
            return M.potencia(a, b)
        if op == "∠":
            raise ErroDeCalculo(diz("calculo.forma_polar_numeros_matrizes", "a forma polar r∠θ é de números, não de matrizes"))
        return M.operar(op, a, b)
    if op == "∠":  # r∠θ = r·e^(iθ)
        t = _sem_unidade(b, diz("calculo.angulo_forma_polar", "o ângulo da forma polar"))
        if eh_complexo(t) or eh_complexo(a.valor):
            raise ErroDeCalculo(diz("calculo.modulo_angulo_numeros_reais", "r∠θ: o módulo e o ângulo são números reais"))
        return U.Grandeza(compactar(a.valor * sp.exp(sp.I * t)), a.dims, avisos=a.avisos | b.avisos)
    if op == "×":  # entre números, × é o produto de sempre
        op = "*"
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return a / _divisor(b)
    if op == "^":
        if b.valor.is_zero and a.valor.is_zero:  # nesta ordem: o sinal da base pode custar caro
            raise ErroDeCalculo(diz("calculo.nao_0_0_valor_definido", "0^0 não tem valor definido"))
        if b.valor.is_zero and _X_DAS_RAIZES in a.valor.free_symbols and (bases := getattr(_relogio, "bases_a_zero", None)) is not None:
            bases.append(a.valor)
        if b.valor.is_negative:
            a = _divisor(a)
        q = _potencia_longa(a, b) or _potencia_de_soma(a, b) or a ** b
        return U.Grandeza(compactar(q.valor), q.dims, q.absoluta, q.escala, q.avisos)
    raise ErroDeCalculo(diz("calculo.operacao_motor_conhece", f"operação que o motor não conhece: {op}", op=op))


def _texto_na_conta(op: str, a, b):
    """dois textos se comparam com == (≡) e <> (no se); o resto dá erro claro."""
    if op in ("==", "<>"):
        if not (isinstance(a, T.Texto) and isinstance(b, T.Texto)):
            raise ErroDeCalculo(diz("calculo.texto_so_compara_texto_numero", "texto só se compara com texto (para o número escrito num texto, use numero(t))"))
        return VERDADE if (a.texto == b.texto) == (op == "==") else FALSO
    if op in L.COMPARACOES:
        raise ErroDeCalculo(diz("calculo.textos_comparam", "textos se comparam com == (≡) e <>, não com < > ≤ ≥"))
    raise ErroDeCalculo(TEXTO_NA_CONTA)


def _booleana(q: U.Grandeza) -> bool:
    # BooleanAtom (sim e não): um Symbol do SymPy também é Boolean, e o Σ infinito e o raizes usam símbolos
    return isinstance(q, U.Grandeza) and isinstance(q.valor, sp.logic.boolalg.BooleanAtom)


VERDADE, FALSO = U.Grandeza(sp.true), U.Grandeza(sp.false)


def _num(q: U.Grandeza) -> U.Grandeza:
    """comparação solta vale 1 ou 0 na conta."""
    if _booleana(q):
        return U.pura(sp.Integer(1 if q.valor == sp.true else 0))
    return q


def _verdade(q: U.Grandeza, onde: str, no, locais: dict) -> bool:
    """Valor lógico: uma comparação, ou um número sem unidade (zero é não, o resto é sim)."""
    if _booleana(q):
        return q.valor == sp.true
    if isinstance(q, T.Texto):
        raise ErroDeCalculo(diz("calculo.pede_comparacao_numero_texto_compare", f"{onde} pede uma comparação ou um número, não um texto (compare: t == \"sim\")", onde=onde))
    if isinstance(q, M.Matriz):
        raise ErroDeCalculo(diz("calculo.pede_comparacao_numero_vetor_nem", f"{onde} pede uma comparação ou um número, não um vetor nem uma matriz", onde=onde))
    if not q.sem_dimensao:
        raise U.ErroDeUnidade(diz("calculo.pede_comparacao_numero_sem_unidade", f"{onde} pede uma comparação ou um número sem unidade", onde=onde))
    if eh_complexo(q.valor):
        raise ErroDeCalculo(diz("calculo.pede_numero_real_aceita_numero", f"{onde} pede um número real, e não aceita número complexo", onde=onde))
    return confirmar.verdade(no, locais, q.valor, lambda: VERDADE if _decidir_sinal(q.valor) != 0 else FALSO)


def _mesmas(args: list, nome: str) -> tuple:
    dims = args[0].dims
    if any(a.dims != dims for a in args[1:]):
        raise U.ErroDeUnidade(diz("calculo.valores_unidades_combinam", f"{nome}: os valores têm unidades que não combinam", nome=nome))
    return dims


def _extremo(fn, vals: list, maior: bool):
    """max e min. Entre valores que coincidem nos algarismos guardados, o escolhido pode não ser o certo. Ele sai
    como aproximado, para a conta seguinte voltar à origem, e na volta a escolha é pela diferença exata."""
    if D.preservar.get():
        melhor = D.reduzir(vals[0])
        for v in map(D.reduzir, vals[1:]):
            try:
                d = _sinal_da_diferenca(v, melhor)
            except (DominioIncerto, TypeError):
                return fn(*vals)
            if v.free_symbols or melhor.free_symbols:
                return fn(*vals)
            if (d > 0) if maior else (d < 0):
                melhor = v
        return melhor
    q = fn(*vals)
    if q.is_Rational and any(v.is_Float and abs(v - q) <= abs(q) * sp.Float("1e-27") for v in vals):
        return sp.N(q, precisao())
    return q


MODULO_LONGO = 12  # parcelas


def _modulo(v):
    """|z^n| = |z|^n, com n inteiro. O SymPy chega ao mesmo valor pelo logaritmo de z, e com z numa soma longa isso leva segundos."""
    if v.is_Pow and v.exp.is_Integer and v.is_number and not v.has(sp.Float):
        return _modulo(v.base) ** v.exp
    if v.is_Add and len(v.args) > MODULO_LONGO and v.is_number and not v.has(sp.Float):
        # √(a² + b²) sem abrir o quadrado de uma soma de centenas de parcelas
        reais, imaginarias = [], []
        for t in v.args:
            if t.is_real:
                reais.append(t)
            elif (-sp.I * t).is_real:
                imaginarias.append(-sp.I * t)
            else:
                break
        else:
            if imaginarias:
                return D.potencia(sp.Add(*reais) ** 2 + sp.Add(*imaginarias) ** 2, sp.S.Half)
    if not v.is_number or v.is_real:
        if v.is_real and D.trigonometrica_exata(v):
            return -v if _decidir_sinal(v) < 0 else v
        return sp.Abs(v)
    # Uma rotação exp(iθ) conserva o módulo. Removê-la antes de decompor
    # evita deixar produtos de fases dentro de re() e im() na releitura exata.
    if (v.is_Mul or v.func is sp.exp) and not v.has(sp.Float):
        fatores = sp.Mul.make_args(v)
        sem_fase = [t for t in fatores if not (t.func is sp.exp and t.args[0].is_imaginary)]
        if len(sem_fase) < len(fatores):
            return _modulo(sp.Mul(*sem_fase))
    # Em fasores, expandir z·conj(z) antes de separar os eixos pode
    # deixar uma parte imaginária residual no módulo. Como em hypot,
    # somar os quadrados das componentes sem arredondar nenhuma delas.
    real, imag = partes(v)
    return D.potencia(real ** 2 + imag ** 2, sp.S.Half)


def _chamar_pronta(escrito: str, oficial: str, fn, args: list) -> U.Grandeza:
    """Funções prontas com unidades: as que aceitam unidade cuidam das dimensões; as outras pedem número puro."""
    avisos = frozenset().union(*(a.avisos for a in args))
    vals = [a.valor for a in args]
    if oficial in ("sin", "cos", "tan") and getattr(_relogio, "fim", None) is not None and not D.grafico.get() and len(vals) == 1 and (vals[0].is_Mul or vals[0].is_Add) and vals[0].is_number and vals[0].has(sp.Float):
        vals[0] = sp.N(vals[0], _dps())  # num ponto da quadratura: em sen(120·π·0,00123…) o SymPy procurava o múltiplo de π, e cada seno levava dez vezes mais
    if oficial in SO_REAIS and any(eh_complexo(v) for v in vals):
        if oficial in ("round", "floor", "ceil", "trunc", "mround", "div"):
            raise ErroDeCalculo(SEM_COMPLEXO_ARREDONDAR)
        raise ErroDeCalculo(diz("calculo.nao_aceita_numero_complexo", f"{escrito} não aceita número complexo", escrito=escrito))
    if oficial in ("Re", "Im", "conj", "ret"):
        return U.Grandeza(fn(vals[0]), args[0].dims, avisos=avisos)
    if oficial in ("arg", "sign", "abs") and vals[0].is_Add and vals[0].is_number and not vals[0].has(sp.Float) and vals[0].is_real:
        s = D.sinal(vals[0])  # na releitura a diferença ainda é exata
        if s is None:
            raise DominioIncerto(diz("calculo.nao_possivel_confirmar_sinal_valor", "Não foi possível confirmar o sinal do valor. Simplifique a expressão."))
        if s and oficial != "arg":
            return U.Grandeza(sp.Integer(s), avisos=avisos) if oficial == "sign" else U.Grandeza(vals[0] * s, args[0].dims, avisos=avisos)
        if s:
            return U.Grandeza(sp.S.Zero if s > 0 else sp.pi, avisos=avisos)
    if oficial == "arg":
        if vals[0].is_zero:
            raise ErroDeCalculo(diz("calculo.angulo_zero_existe", "o ângulo de zero não existe"))
        return U.Grandeza(sp.arg(vals[0]), avisos=avisos)
    if oficial == "polar":
        if len(args) == 2:
            t = _sem_unidade(args[1], diz("calculo.angulo_polar", "o ângulo do polar"))
            if eh_complexo(t) or eh_complexo(vals[0]):
                raise ErroDeCalculo(diz("calculo.polar_modulo_angulo_numeros_reais", "polar(r; θ): o módulo e o ângulo são números reais"))
            return U.Grandeza(vals[0] * sp.exp(sp.I * t), args[0].dims, avisos=avisos)
        return U.Grandeza(vals[0], args[0].dims, avisos=avisos)
    if oficial == "abs":
        return U.Grandeza(_modulo(vals[0]), args[0].dims, avisos=avisos)
    if oficial == "sqrt":
        return U.Grandeza(D.potencia(vals[0], sp.S.Half), tuple(x / 2 for x in args[0].dims), avisos=avisos)
    if oficial == "root":
        n = _sem_unidade(args[1], diz("calculo.indice_raiz", "o índice da raiz"))
        if not args[0].sem_dimensao and not n.is_Integer:
            raise U.ErroDeUnidade(diz("calculo.raiz_grandeza_unidade_indice_numero", "raiz de grandeza com unidade: o índice é um número inteiro"))
        if not n.is_Rational and vals[0].is_negative and confirmar.perto_de_inteiro(n):
            raise DominioIncerto(diz("calculo.nao_root_possivel_provar_ordem", "root: não foi possível provar que a ordem da raiz é um número inteiro. Escreva a ordem direto, como em root(-8; 3)."))
        if n.is_Integer and n != 0 and D.trigonometrica_exata(vals[0]):
            v = vals[0]
            if n.is_odd and v.is_real:
                sinal = _decidir_sinal(v)
                raiz = -D.potencia(-v, 1/n) if sinal < 0 else D.potencia(v, 1/n)
            else:
                raiz = D.potencia(v, 1/n)
        else:
            raiz = sp.real_root(vals[0], n)
        return U.Grandeza(raiz, tuple(x / n for x in args[0].dims), avisos=avisos)
    if oficial in ("max", "min", "mod"):
        dims = _mesmas(args, escrito)
        if oficial == "mod":
            return U.Grandeza(_mod(vals[0], vals[1]), dims, avisos=avisos)
        return U.Grandeza(_extremo(fn, vals, oficial == "max"), dims, avisos=avisos)
    if oficial in ("hypot", "mround"):
        dims = _mesmas(args, escrito)
        valor = D.potencia(sum(v ** 2 for v in vals), sp.S.Half) if oficial == "hypot" else _mround(vals[0], vals[1])
        return U.Grandeza(valor, dims, avisos=avisos)
    if oficial == "div":
        _mesmas(args, escrito)  # div(7 [m]; 2 [m]) = 3, sem unidade
        return U.Grandeza(_div(vals[0], vals[1]), avisos=avisos)
    if oficial == "atan2":
        _mesmas(args, escrito)
        return U.Grandeza(sp.atan2(vals[0], vals[1]), avisos=avisos)
    if oficial == "sign":
        return U.Grandeza(sp.sign(vals[0]), avisos=avisos)
    for a in args:
        _sem_unidade(a, escrito)
    v = fn(*vals)
    if oficial in ("tan", "cot", "sec", "csc") and v.has(sp.tan, sp.cot, sp.sec, sp.csc):
        x = vals[0]
        if x.is_number and x.is_real and not x.has(sp.Float):
            # Nas razões de constantes, o sinal inferido em baixa precisão pode fazer
            # Abs e sqrt(v²) eliminarem o módulo antes da avaliação numérica.
            # Seno e cosseno usam a redução de argumento adaptativa de evalf.
            # Conservar a razão exata também nas releituras de comparações e ramos.
            numerador = sp.sin(x) if oficial == "tan" else sp.cos(x) if oficial == "cot" else sp.S.One
            denominador = sp.cos(x) if oficial in ("tan", "sec") else sp.sin(x)
            v = numerador / denominador
    return U.Grandeza(v, avisos=avisos)


SEM_COMPLEXO_COMPARAR = (diz("calculo.nao_numero_complexo_compara_so", "número complexo não se compara com < > ≤ ≥ (só = e ≠; para a ordem, compare abs(z), Re(z) "
                         "ou Im(z))"))


# Só a derivada exata usa este símbolo. Em cada lado ele tende a zero por valores positivos.
_H_LATERAL = sp.Dummy("h", positive=True)


def _sinal_lateral(expr):
    """Sinal para h > 0 suficientemente pequeno. Não há um passo mínimo universal."""
    h = _H_LATERAL
    if expr.is_zero:
        return 0
    if expr.is_positive:
        return 1
    if expr.is_negative:
        return -1
    if _ramo_regular(expr, h):
        limite = expr.subs(h, 0)
        if limite.is_positive:
            return 1
        if limite.is_negative:
            return -1
    if expr.is_rational_function(h):
        # O coeficiente de menor grau não nulo determina o sinal de cada polinômio.
        num, den = (sp.Poly(p, h) for p in expr.as_numer_denom())
        if num.is_zero:
            return 0
        produto = num.terms()[-1][1] * den.terms()[-1][1]
        if produto.is_positive:
            return 1
        if produto.is_negative:
            return -1
    raise _Inconclusivo(diz("calculo.resultado_derivada_inconclusivo_porque_condicao", "o resultado da derivada é inconclusivo porque a condição pode mudar perto do ponto"))


def _decidir_sinal(diferenca):
    if diferenca.is_Rational:
        return diferenca
    if diferenca.has(_H_LATERAL):
        # As raízes da condição já particionam a malha do gráfico.
        celula = D.coletor.get()
        if celula is None:
            return _sinal_lateral(D.reduzir(diferenca))
        diferenca = diferenca.subs(_H_LATERAL, celula[1])
    sinal = D.sinal(diferenca)
    if sinal is None:
        raise DominioIncerto(diz("calculo.nao_possivel_decidir_comparacao_simplifique", "Não foi possível decidir a comparação. Simplifique a condição."))
    return sinal


def _sinal_da_diferenca(a, b):
    """O sinal de a - b, reais. É o critério de igualdade e de ordem da folha, e também o da moda."""
    d = None
    if a.is_Float:
        d = D.comparar_amostra(a, b)
    elif b.is_Float:
        inverso = D.comparar_amostra(b, a)
        if inverso is not None:
            d = -inverso
    return _decidir_sinal(a - b) if d is None else d


def _comparar(op: str, a: U.Grandeza, b: U.Grandeza) -> U.Grandeza:
    a, b = _num(a), _num(b)  # (a > b) ≡ (c > d) compara os dois valores lógicos
    if a.dims != b.dims:
        raise U.ErroDeUnidade(diz("calculo.comparacao_entre_valores_unidades_combinam", "comparação entre valores com unidades que não combinam"))
    for texto in U.comparaveis(a, b):  # o 1 ou o 0 não leva aviso de unidade: quem o leva é a linha, também pelo `se`
        confirmar.ressalva(texto)
    if a.valor.has(sp.zoo, sp.nan) or b.valor.has(sp.zoo, sp.nan):  # tan(π/2) > 1
        raise ErroDeCalculo(diz("calculo.nao_resultado_numero_finito", "o resultado não é um número finito"))
    if eh_complexo(a.valor) or eh_complexo(b.valor):
        # igualdade e diferença valem para complexos; a ordem, não
        if op not in ("==", "<>"):
            raise ErroDeCalculo(SEM_COMPLEXO_COMPARAR)
        diferenca = sp.expand(a.valor - b.valor)
        iguais = all(_decidir_sinal(p) == 0 for p in (sp.re(diferenca), sp.im(diferenca)))
        return U.Grandeza(sp.true if iguais == (op == "==") else sp.false)
    d = _sinal_da_diferenca(a.valor, b.valor)
    r = {"<": d < 0, ">": d > 0, "<=": d <= 0, ">=": d >= 0, "==": d == 0, "<>": d != 0}[op]
    return U.Grandeza(sp.true if bool(r) else sp.false)


def _maior(a, b):
    """A parcela aproximada de maior módulo, que dá a escala do erro de arredondamento da soma."""
    if a is None or not a.valor.has(sp.Float):
        return b
    if not b.valor.has(sp.Float):
        return a
    return b if (abs(b.valor) > abs(a.valor)) is sp.true else a


def _juntar_sem_arredondar(termos, somar: bool) -> tuple:
    """(total, None) de números, juntando as parcelas da soma ou os fatores do produto de uma vez: um a um, a expressão
    inteira é refeita a cada passo. O primeiro termo que não for número comum volta em (total até ele, termo)."""
    valores, avisos, dims, nos = [], frozenset(), None, 0

    def total():
        if dims is None:
            return None
        return U.Grandeza(compactar((sp.Add if somar else sp.Mul)(*valores)), dims, avisos=avisos)
    for termo in termos:
        termo = _num(termo)
        if not isinstance(termo, U.Grandeza) or termo.absoluta or (somar and dims is not None and termo.dims != dims):
            return total(), termo
        dims = termo.dims if dims is None or somar else tuple(a + b for a, b in zip(dims, termo.dims))
        avisos |= termo.avisos
        valores.append(termo.valor)
        nos += 0 if termo.valor.is_Rational else 1 + int(sp.count_ops(termo.valor))
        _olhar_tamanho(nos)
    return (total() if valores else U.pura(sp.Integer(0 if somar else 1))), None


def _acumular(no, termos, amb, locais) -> U.Grandeza:
    # Reavaliar a redução inteira pela origem. Uma soma parcial já arredondada
    # não permite reconstruir a parcela que se perdeu. Séries grandes continuam
    # em fluxo, sem guardar todas as entradas em memória.
    nome = no.nome
    if D.preservar.get():
        termos = iter(termos)
        total, resto = _juntar_sem_arredondar(termos, nome == "sum")
        if resto is None:
            return total
        termos = itertools.chain([total, resto] if total is not None else [resto], termos)
    total = maior = None
    verificar = _pode_reavaliar()
    for termo in termos:
        termo = _num(termo)
        anterior = total
        total = termo if total is None else _aplicar("+" if nome == "sum" else "*", total, termo)
        if verificar and anterior is not None:
            if isinstance(total, M.Matriz):
                if _combina_componentes(anterior, termo):
                    return _operando(no, amb, locais)
            elif nome == "sum":
                # Cada passo pode perder poucos algarismos e o conjunto perder todos.
                maior = _maior(_maior(maior, anterior), termo)
                if _cancelou(anterior, termo, total) or _cancelou(maior, termo, total):
                    return _reler_soma(no, amb, locais)
        if not isinstance(total, M.Matriz):
            total = U.Grandeza(compactar(total.valor), total.dims, total.absoluta, total.escala, total.avisos)
    if total is None:  # soma vazia é 0, produto vazio é 1
        return U.pura(sp.Integer(0) if nome == "sum" else sp.Integer(1))
    return total


def _somatorio(no, amb: Ambiente, locais: dict) -> U.Grandeza:
    """Σ e Π: sum(i; início; fim; corpo) (os limites podem ser ±∞), sum(i; faixa ou vetor; corpo) e sum(v), a
    soma dos elementos."""
    corpo = no.args[-1]
    if len(no.args) == 1:
        v = avaliar_grandeza(corpo, amb, locais)
        if isinstance(v, M.Matriz):
            return _acumular(no, v.elementos(), amb, locais)
        return _acumular(no, [v], amb, locais)
    if len(no.args) not in (3, 4) or not isinstance(no.args[0], L.Nome):
        raise ErroDeCalculo(diz("calculo.pede_indice_inicio_fim_expressao", f"{no.nome} pede (índice; início; fim; expressão), (índice; faixa; expressão) ou "
                            "(vetor)", nome=no.nome))
    indice = no.args[0].nome
    if len(no.args) == 3:
        if isinstance(no.args[1], L.Faixa):
            valores, dims = _valores_faixa(no.args[1], amb, locais)
            percurso = (U.Grandeza(v, dims) for v in valores)
        else:
            v = avaliar_grandeza(no.args[1], amb, locais)
            if (isinstance(v, M.Matriz) and _pode_reavaliar() and any(e.valor.has(sp.Float) for e in v.elementos())
                    and _Funcao((indice,), corpo, amb).usa_dominio):
                # Ligado ao índice, o elemento perderia a origem que o corpo pode precisar.
                try:
                    v = _operando(no.args[1], amb, locais)
                except DominioIncerto:
                    pass
            if not isinstance(v, M.Matriz):
                raise ErroDeCalculo(diz("calculo.faixa_corpo_percorre_faixa_1", f"{no.nome}(i; faixa; corpo): o i percorre uma faixa (1..10) ou um vetor", nome=no.nome))
            percurso = v.elementos()
        termos = (avaliar_grandeza(corpo, amb, {**locais, indice: x}) for x in percurso)
        return _acumular(no, termos, amb, locais)
    si, sf = _infinito(no.args[1]), _infinito(no.args[2])
    if si or sf:
        achado = curto.guardado(no, locais)
        return achado if achado is not None else curto.encaixar(no, locais, _serie(no, amb, locais, si, sf), lambda: _serie(no, amb, locais, si, sf), uma_conta=True)
    ini = _sem_unidade(_inteiro_de(no.args[1], amb, locais), diz("calculo.limite_somatorio", "o limite do somatório"))
    fim = _sem_unidade(_inteiro_de(no.args[2], amb, locais), diz("calculo.limite_somatorio", "o limite do somatório"))
    if not (ini.is_Integer and fim.is_Integer):
        raise ErroDeCalculo(diz("calculo.limites_somatorio_produtorio_numeros_inteiros", "os limites do somatório e do produtório são números inteiros"))
    if fim - ini + 1 > MAX_TERMOS:
        raise ErroDeCalculo(diz("calculo.termos_demais", f"termos demais (mais de {MAX_TERMOS})", MAX_TERMOS=MAX_TERMOS))
    indices = range(int(ini), int(fim) + 1)
    termos = (avaliar_grandeza(corpo, amb, {**locais, indice: U.pura(sp.Integer(k))}) for k in indices)
    return _acumular(no, termos, amb, locais)


# ---------- faixas ----------

def _valores_faixa(no, amb: Ambiente, locais: dict) -> tuple:
    """Os valores (exatos quando dá) e a dimensão de uma faixa: a..b vai de 1 em 1 (ou de −1 em −1, se b < a);
    a; s..b vai de (s − a) em (s − a), como nos programas de base. O último valor não passa de b."""
    partes_ = []
    for x in (no.inicio, no.segundo, no.fim):
        if x is None:
            partes_.append(None)
            continue
        q = confirmar.inteiro(x, _num(avaliar_grandeza(x, amb, locais)), amb, locais)
        if isinstance(q, M.Matriz):
            raise ErroDeCalculo(diz("calculo.limites_faixa_numeros_vetores", "os limites da faixa são números, não vetores"))
        if q.absoluta:
            raise U.ErroDeUnidade(diz("calculo.faixa_temperatura_use", "faixa de temperatura em °C ou °F: use K ou Δ°C"))
        if eh_complexo(q.valor):
            raise ErroDeCalculo(diz("calculo.faixa_vai_numero_real_outro", "a faixa vai de um número real a outro, sem complexo"))
        partes_.append(q)
    dims = {q.dims for q in partes_ if q is not None and not (q.sem_dimensao and q.valor.is_zero)}
    if len(dims) > 1:
        raise U.ErroDeUnidade(diz("calculo.valores_faixa_unidades_combinam", "os valores da faixa têm unidades que não combinam"))
    dims = next(iter(dims)) if dims else U.SEM
    a, s, b = (None if q is None else q.valor for q in partes_)
    if s is None:
        if dims != U.SEM:
            raise U.ErroDeUnidade(diz("calculo.faixa_unidade_pede_passo_0", "faixa com unidade pede o passo: 0 [m]; 0,5 [m]..2 [m]"))
        passo = sp.Integer(1) if sp.N(b - a, precisao()) >= 0 else sp.Integer(-1)
    else:
        passo = compactar(s - a)
        if passo.is_zero or sp.N(passo, precisao()) == 0:
            raise ErroDeCalculo(diz("calculo.passo_faixa_pode_zero_segundo", "o passo da faixa não pode ser zero (o segundo valor é igual ao primeiro)"))
    razao = compactar((b - a) / passo)
    if razao.is_Rational:
        n = int(sp.floor(razao)) + 1
    else:
        r = sp.N(razao, precisao())
        n = int(sp.floor(r + sp.Float("1e-20", precisao()))) + 1
    if n < 1:
        raise ErroDeCalculo(diz("calculo.passo_faixa_vai_lado_errado", "o passo da faixa vai para o lado errado: do início, ele se afasta do fim"))
    if n > MAX_TERMOS:
        raise ErroDeCalculo(diz("calculo.faixa_valores_demais", f"faixa com valores demais (mais de {MAX_TERMOS})", MAX_TERMOS=MAX_TERMOS))
    return [compactar(a + k * passo) for k in range(n)], dims


def _faixa(no, amb: Ambiente, locais: dict):
    valores, dims = _valores_faixa(no, amb, locais)
    return M.marcar(M.criar([[U.Grandeza(v, dims)] for v in valores]), "faixa")


# ---------- ∞ nos limites ----------

def _infinito(no) -> int:
    """+1 para ∞, −1 para −∞, 0 para o resto."""
    while isinstance(no, L.Parenteses):
        no = no.expr
    if isinstance(no, L.Nome) and no.nome == "∞":
        return 1
    if isinstance(no, L.Oposto):
        return -_infinito(no.arg)
    return 0


def _so_potencias(expr, x) -> bool:
    """O SymPy só tenta a série exata quando o termo é feito de soma, produto, potência e fatorial (é rápido)."""
    if expr.has(sp.Float):
        return False
    return all(f.func in (sp.factorial, sp.binomial) or not f.free_symbols for f in expr.atoms(sp.Function))  # e^−2 é só um número


def _amostra_da_serie(a, b) -> list:
    if mpmath.isinf(a) and mpmath.isinf(b):
        return [s * t for t in (0, 1, 2, 5, 10, 30, 100) for s in (1, -1)]
    return [a + t for t in (0, 1, 2, 5, 10, 30, 100)] if mpmath.isinf(b) else [b - t for t in (0, 1, 2, 5, 10, 30, 100)]


@lru_cache(maxsize=256)
def _fechada_com_fatorial(termo, k, limites: tuple, produto: bool):
    """Σ 2^k/k! é e², e não um número de 30 algarismos. None se o SymPy não chega a uma função que a folha conhece."""
    from . import serie
    if not termo.has(sp.factorial, sp.binomial) or serie.tem_onda(termo, k) or not _so_potencias(serie.sem_modulo(termo, k), k):
        return None
    parcelas = sp.Add.make_args(sp.expand(termo)) if not produto else ()
    if 1 < len(parcelas) <= 8:  # a variância de Poisson, (k − λ)²·λ^k/k!: três somas curtas levam 0,1 s, e a inteira, 3 s
        partes = [_fechada_com_fatorial(p, k, limites, False) for p in parcelas]
        if None not in partes:
            return sp.Add(*partes)
    try:
        r = serie.fechada(termo, k, *limites, produto)
    except (TypeError, ValueError, AttributeError, NotImplementedError, ArithmeticError):
        return None
    conhecida = r is not None and r.is_number and r.is_real and not r.has(sp.Sum, sp.Product, sp.Piecewise, k) and r.is_finite is not False
    return r if conhecida and all(isinstance(f, _TRANSCENDENTES) for f in r.atoms(sp.Function)) else None


def _serie(no, amb: Ambiente, locais: dict, si: int, sf: int) -> U.Grandeza:
    """Σ e Π com limite infinito: primeiro o SymPy exato (Σ 1/n² = π²/6), depois o mpmath (nsum e nprod)."""
    nome, indice, corpo = no.nome, no.args[0].nome, no.args[3]
    if si == 1 or sf == -1:
        raise ErroDeCalculo(diz("calculo.limites_ao_contrario." + ("somatorio" if nome == "sum" else "produtorio"),
                                f"o {'somatório' if nome == 'sum' else 'produtório'} vai de um limite menor a um maior: "
                                "de −∞ ou de um número, até um número ou ∞"))
    limites = []
    for sinal, arg in ((si, no.args[1]), (sf, no.args[2])):
        if sinal:
            limites.append(sinal * sp.oo)
            continue
        v = _sem_unidade(_inteiro_de(arg, amb, locais), diz("calculo.limite_somatorio", "o limite do somatório"))
        if not v.is_Integer:
            raise ErroDeCalculo(diz("calculo.limites_somatorio_produtorio_numeros_inteiros", "os limites do somatório e do produtório são números inteiros"))
        limites.append(v)
    amostra = next((v for v in limites if v.is_finite), sp.Integer(0))

    def termo(k) -> U.Grandeza:
        q = _num(avaliar_grandeza(corpo, amb, {**locais, indice: U.pura(k)}))
        if isinstance(q, M.Matriz):
            raise ErroDeCalculo(diz("calculo.serie_infinita_soma_numeros_vetores", "a série infinita soma números, não vetores"))
        return q
    dims = termo(amostra).dims
    if nome == "prod" and dims != U.SEM:
        raise U.ErroDeUnidade(diz("calculo.produtorio_infinito_pede_termos_sem", "o produtório infinito pede termos sem unidade"))
    k = sp.Symbol(indice, integer=True)
    from . import serie
    serie.conferir_termos(corpo, k, lambda no: _num(avaliar_grandeza(no, amb, {**locais, indice: U.pura(k)})).valor, lambda n: termo(sp.Integer(n)),
                          *(int(v) if v.is_finite else None for v in limites), indice)
    exato = simbolico = onda = None
    try:
        simbolico = termo(k)
        onda = serie.tem_onda(simbolico.valor, k)  # seno, cosseno e (−1)^k: a conta provada vem antes, que o SymPy leva até um minuto
        if simbolico.dims == dims and not onda and _so_potencias(serie.sem_modulo(simbolico.valor, k), k):
            exato = serie.fechada(simbolico.valor, k, limites[0], limites[1], nome == "prod")
    except (ErroDeCalculo, U.ErroDeUnidade, TypeError, ValueError, AttributeError, NotImplementedError,
            ArithmeticError):
        exato = None
    if exato is not None and not exato.has(sp.Sum, sp.Product, sp.Piecewise, k):
        if exato.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
            raise ErroDeCalculo(serie.NAO_CONVERGE)
    if exato is not None and not (exato.is_number and exato.is_real):
        exato = None
    a = mpmath.mpf(int(limites[0])) if limites[0].is_finite else -mpmath.inf
    b = mpmath.mpf(int(limites[1])) if limites[1].is_finite else mpmath.inf

    def f(x):
        return _para_mp(termo(sp.Integer(int(x))).valor, diz("calculo.serie", "a série"))
    from . import serie
    if simbolico is None and dims == U.SEM:  # o fatorial do motor só aceita número; o da seta fica em letras
        from .simbolico import _Conversor, grandeza_para_sympy
        try:
            simbolico = U.pura(_Conversor("numerico").expr(corpo, amb, {**{n: grandeza_para_sympy(v) for n, v in locais.items()}, indice: k}))
        except (Aviso, ErroDeCalculo, U.ErroDeUnidade, TypeError, ValueError, AttributeError, ArithmeticError):
            simbolico = None
        if exato is None and simbolico is not None:
            exato = _fechada_com_fatorial(simbolico.valor, k, tuple(limites), nome == "prod")
    if simbolico is not None and D.nivel.get() is not None:
        simbolico = dataclasses.replace(simbolico, valor=serie.sem_ruido(simbolico.valor, k, D.nivel.get()))
    if simbolico is not None and simbolico.dims == dims:
        lados = [(0, 1), (-1, -1)] if si and sf else [(int(limites[0]), 1)] if sf else [(int(limites[1]), -1)]
        with mpmath.workdps(dps_numerico() + 15):
            nula = mpmath.mpf(0) if len(lados) == 1 and exato is not None and exato.is_zero else None
            pedidos = 14 if exato is not None else precisao() + 2  # com a forma fechada, a soma direta só confere
            provada = serie.provar(simbolico.valor, k, lados, f, nome == "prod", nula, pedidos)
            if provada is not None:
                total, erro = provada
                if not total and not erro:  # o zero que se provou, e não um que o arredondamento deu
                    return U.Grandeza(sp.S.Zero, dims)
                if D.nivel.get() is not None:  # como na integral: o que o erro alcança muda de um nível para o outro, e não se confirma
                    total += erro * (-1 if confirmar.NIVEIS.index(D.nivel.get()) % 2 else 1)
                # a forma fechada só vale se bate com a soma direta: um erro do SymPy não passa calado
                return U.Grandeza(compactar(exato) if exato is not None and serie.bate(exato, total) else _de_mp(total), dims)
    try:
        lados = [(int(limites[0]) if limites[0].is_finite else 0, 1)] * bool(sf) + [(int(limites[1]) if limites[1].is_finite else -1, -1)] * bool(si)
        # o nsum para por um erro fixo: os termos vão divididos pelo maior dos primeiros, e o produto, que é sempre perto de 1, vai como está
        with mpmath.workdps(dps_numerico() + 15):
            primeiros = []
            logo = nome == "sum" and all(serie.some_logo(f, *lado) for lado in lados)  # 1/2^(2^k): daqui em diante, ninguém pede um termo de longe
            for x in _amostra_da_serie(a, b)[:4 if logo else None] if nome == "sum" else []:
                primeiros.append(abs(f(x)))
                if 0 < primeiros[-1] < mpmath.mpf(10) ** -200:  # 1/2^(2^k): o termo 100 nem cabe na memória
                    break
                if primeiros[-1] > mpmath.mpf(10) ** 5000:  # 2^(2^k)
                    raise ValueError(diz("calculo.termos_crescem_sem_limite", "os termos crescem sem limite"))
        e = mpmath.frexp(max(primeiros))[1] if primeiros and max(primeiros) else 0

        def g(x):
            return mpmath.ldexp(f(x), -e)
        if nome == "sum" and not logo and any(serie.ainda_cresce(f, de, sentido) or serie.nao_vai_a_zero(f, de, sentido) for de, sentido in lados):
            raise ValueError
        with mpmath.workdps(dps_numerico()):
            pontas = [int(v) if v.is_finite else None for v in limites]
            extrapola = nome == "prod" or logo or not (simbolico is not None and serie.oscila_sempre(simbolico.valor, k)) and all(serie.regular(f, *lado) for lado in lados)
            valor = serie.aproximar(g, *pontas, nome == "prod", extrapola, logo)
        with mpmath.workdps(dps_numerico() + 15):  # a mesma conta com mais algarismos: se mudar, não convergiu
            conferido = serie.aproximar(g, *pontas, nome == "prod", extrapola, logo)
        ruim = abs(valor - conferido) > min(mpmath.mpf("1e-20") * max(1, abs(valor)), mpmath.mpf("1e-12") * abs(valor))
        valor = mpmath.ldexp(valor, e)
        if exato is not None and not ruim and mpmath.isfinite(valor):
            if serie.bate(exato, valor):
                return U.Grandeza(compactar(exato), dims)
            raise ErroDeCalculo(diz("calculo.forma_fechada_soma_direta_desta", "a forma fechada e a soma direta desta série deram valores diferentes: confira à mão"))
        confirmar.ressalva(serie.SEM_PROVA)
    except (ValueError, ZeroDivisionError, ArithmeticError):
        ruim, valor = True, None
    if exato is not None:  # a soma direta não alcançou: a forma fechada sai com o aviso
        confirmar.ressalva(serie.SEM_PROVA)
        return U.Grandeza(compactar(exato), dims)
    if ruim or valor is None or not mpmath.isfinite(valor):
        raise ErroDeCalculo(diz("calculo.nao_serie_convergiu_converge_devagar", "a série não convergiu (ou converge devagar demais para o cálculo numérico)"))
    return U.Grandeza(_de_mp(valor), dims)


# ---------- derivada no ponto, integral definida e resolver, numéricos ----------

ORCAMENTO_NUMERICO = 25.0  # segundos de processador por derivada ou integral numérica (a de fora; as de dentro usam o mesmo)
NA_PAREDE = 28.0  # e segundos de relógio: com o computador muito ocupado, a resposta ainda sai antes do prazo da linha (prazo.PRAZO_PADRAO)
TEMPO_ESGOTADO = Molde("calculo.inconclusivo_tempo_esgotado_tempo_calculo", "inconclusivo (tempo esgotado). O tempo de cálculo e conferência é de até {:g} s. Divida o "
                  "intervalo em partes ou simplifique a expressão", "valor")
_relogio = threading.local()  # o fim do orçamento da conta numérica em andamento, por linha de execução
_releitura = threading.local()  # o fim do prazo da releitura sem arredondar, por linha de execução


class _TempoEsgotado(Exception):
    """Fora de ErroDeCalculo de propósito: as tentativas internas (quinas, laterais) não podem engolir o fim do
    orçamento e seguir tentando."""


def _olhar_relogio() -> None:
    fim = getattr(_relogio, "fim", None)
    if fim is not None and (time.process_time() > fim or time.monotonic() > _relogio.parede):
        raise _TempoEsgotado


DPS_NUMERICO = PRECISAO + 10  # algarismos de trabalho do mpmath; o resultado fica com 30


def dps_numerico() -> int:
    """Os de DPS_NUMERICO, ou os do nível em que a conta está sendo confirmada."""
    return precisao() + DPS_NUMERICO - PRECISAO


_USO = {"derivada": diz("calculo.uso.derivada", "derivada(expressão; x; x0)"), "integral": diz("calculo.uso.integral", "integral(expressão; x; a; b)"),
        "resolver": diz("calculo.uso.resolver", "resolver(f(x) = g(x); x; chute)")}


def _dps() -> int:
    return max(mpmath.mp.dps, dps_numerico())  # a derivada sobe a precisão por dentro: o ponto não pode perder casas


def _para_mp(valor, onde: str):
    v = sp.N(valor, _dps())
    if v.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        raise ErroDeCalculo(diz("calculo.nao_expressao_valor_finito_num", f"{onde}: a expressão não tem valor finito num dos pontos", onde=onde))
    if not v.is_real:
        raise ErroDeCalculo(diz("calculo.nao_expressao_numero_real_num", f"{onde}: a expressão não dá número real num dos pontos", onde=onde))
    return mpmath.mpf(sp.Float(v, _dps())._mpf_)


def _de_mp(x) -> sp.Expr:
    return sp.Float(mpmath.nstr(x, precisao() + 5, strip_zeros=False), precisao())


class _FuncaoNumerica:
    """A expressão como função de uma variável (local, como o índice do Σ) com a dimensão dada; guarda a dimensão do
    resultado e reclama se ela mudar de um ponto para outro."""

    def __init__(self, corpo, variavel: str, dims_x: tuple, amb, locais: dict, onde: str):
        self.corpo, self.variavel, self.dims_x, self.amb, self.locais, self.onde = corpo, variavel, dims_x, amb, locais, onde
        self.dims = None
        self.avisos = frozenset()
        self.maior = mpmath.mpf(0)  # o maior |valor| visto nos pontos: a escala do zero na conferência da integral
        self.rapida = None  # a mesma expressão como função do mpmath, já conferida (_forma_rapida)
        self.origem = 0  # translação usada só na conferência da integral
        self.limites = ()  # as duas pontas do trecho da integral
        self.aberto = corpo, amb  # o mesmo corpo com as funções da folha abertas (_abrir_funcoes): só para achar os cortes e montar a forma rápida
        self.pontas = ()  # as da integral deslocada: ali um ponto da quadratura pode arredondar para cima da ponta

    def grandeza(self, valor) -> U.Grandeza:
        if self.origem:
            # no zero do eixo deslocado sobrava a fração exata, e (1/2)^(10^7) exato toma minutos
            valor = sp.Float(valor + self.origem, _dps()) if isinstance(valor, sp.Number) else valor + self.origem
        q = _num(avaliar_grandeza(self.corpo, self.amb, {**self.locais, self.variavel: U.Grandeza(valor, self.dims_x, papel=U.VARIAVEL)}))
        if isinstance(q, M.Matriz):
            raise ErroDeCalculo(diz("calculo.expressao_vetor_matriz_aqui_vale", f"{self.onde}: a expressão dá um vetor ou uma matriz, e aqui vale só número", onde=self.onde))
        if self.dims is None:
            self.dims = q.dims
        elif q.dims != self.dims:
            raise U.ErroDeUnidade(diz("calculo.unidade_expressao_muda_ponto_outro", f"{self.onde}: a unidade da expressão muda de um ponto para outro", onde=self.onde))
        self.avisos |= q.avisos
        return q

    def __call__(self, t):
        if t in self.pontas:  # em 1/sqrt(x), a ponta não tem valor, e o peso dela na área é nada
            try:
                return self._em(t)
            except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
                return mpmath.mpf(0)
        try:
            return self._em(t)
        except (ErroDeCalculo, ArithmeticError):
            if not self._encostado(t):
                raise
            return mpmath.mpf(0)

    def _encostado(self, t) -> bool:
        """t não se distingue de uma ponta do trecho? Em sqrt(0,3² − x²) de 0 a 0,3, a ponta arredondada para cima cai fora do domínio, e o peso dela na área é nada."""
        if len(self.limites) != 2 or not all(map(mpmath.isfinite, self.limites)):
            return False
        a, b = self.limites
        return min(abs(t - a), abs(t - b)) <= mpmath.mpf(10) ** (6 - _dps()) * abs(b - a)

    def _em(self, t):
        _olhar_relogio()
        v = None
        if self.rapida is not None:
            try:
                v = self.rapida(t)
            except Exception:  # noqa: BLE001 - o ponto volta à avaliação de sempre, que dá o erro certo
                v = None
            v = v if isinstance(v, mpmath.mpf) and mpmath.isfinite(v) else None
        if v is None:
            v = _para_mp(self.grandeza(sp.Float(t, _dps())).valor, self.onde)
        if abs(v) > self.maior:
            self.maior = abs(v)
        return v


def _derivada_simbolica(corpo, variavel: str, q0: U.Grandeza, amb, locais: dict):
    """A derivada pela regra de derivação do SymPy, no ponto, como número do mpmath; None se a expressão não tiver
    forma simbólica (Σ, integral interna, se), se a regra não der um número real e finito no ponto (x·|x|^(1/100) em
    0 dá 0·∞) ou se sobrar algo que não é número (DiracDelta de sign em 0, derivada de floor). Ela não decide
    sozinha: abs(x) em 0 dá sign(0) = 0, e por isso a conferência das laterais vem antes."""
    if _tem_especial(corpo):
        return None
    t = sp.Dummy("x", real=True)
    try:
        expr = _FuncaoNumerica(corpo, variavel, q0.dims, amb, locais, "derivada").grandeza(t).valor
        if not isinstance(expr, sp.Expr) or not expr.free_symbols <= {t}:
            return None
        with mpmath.workdps(2 * dps_numerico()):
            v = sp.N(sp.diff(expr, t).subs(t, q0.valor), 2 * dps_numerico())
            if not isinstance(v, (sp.Float, sp.Integer, sp.Rational)) or not v.is_finite:
                return None
            return mpmath.mpf(sp.Float(v, 2 * dps_numerico())._mpf_)
    except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError,
            NotImplementedError, RecursionError):
        return None


def _digitos_exatos() -> int:
    """Algarismos certos de cada valor da regra exata."""
    return precisao() + 10


_MAX_DIGITOS_EXATOS = 2000  # precisão de trabalho máxima do SymPy para tirar a diferença de valores quase iguais
_PASSO_EXATO = 60  # δ = s·10^-60, s·10^-120, s·10^-180, s·10^-240
_PARADO = mpmath.mpf("1e-25")  # mudança relativa que já é arredondamento: a sequência parou
_ENCOLHE = mpmath.mpf("1e-3")  # a cada passo 10^60 vezes menor, uma potência de δ cai pelo menos isto
_CONCORDA = mpmath.mpf("1e-12")  # a regra de derivação e o quociente exato, um contra o outro


class _SemDecisao(Exception):
    """A regra exata não decide (expressão sem forma simbólica, valor que não é real, sequência que não para): a
    derivada segue pelo cálculo numérico."""


def _limite_da_sequencia(vals: list):
    """O limite de três valores tomados em passos cada um 10^60 vezes menores: o número em que eles param (iguais
    até o arredondamento, ou com mudanças que encolhem como uma potência do passo e um resto desprezível), ou zero
    quando eles caem para zero como uma potência do passo. Qualquer outra coisa (|x|^(1+ε), que anda devagar; uma
    oscilação) não decide."""
    a, b, c = vals
    m1, m2 = abs(b - a), abs(c - b)
    if m2 <= _PARADO * abs(c) and (m1 <= _PARADO * abs(c) or m2 <= _ENCOLHE * m1):
        return c
    if abs(b) <= _ENCOLHE * abs(a) and abs(c) <= _ENCOLHE * abs(b):
        return mpmath.mpf(0)
    if m1 != 0 and m2 <= _ENCOLHE * m1:
        q = m2 / m1
        if m2 * q / (1 - q) <= _CONCORDA * abs(c):
            return c
    raise _SemDecisao


def _ramo_regular(expr, h) -> bool:
    """Pode derivar o ramo por substituição em h = 0? Só operações regulares numa vizinhança
    de zero. Em particular, nenhum denominador pode zerar ali, e abs e sign não podem virar."""
    if not isinstance(expr, sp.Expr) or expr.has(sp.Float) or not expr.free_symbols <= {h}:
        return False
    for p in sp.preorder_traversal(expr):
        if p == h or not p.has(h) or p.func in (sp.Add, sp.Mul, sp.sin, sp.cos, sp.exp):
            continue
        if p.func in (sp.tanh, sp.atan) and p.args[0].is_real:
            continue
        if p.is_Pow:
            # Mesmo uma raiz com radicando muito pequeno é regular se ele for estritamente positivo.
            if p.exp.is_Rational and p.base.subs(h, 0).is_positive:
                continue
            if p.exp.is_Integer and (p.exp > 0 or p.base.subs(h, 0).is_zero is False):
                continue
            # Para h^(1+ε), se 10^(-60ε) > 0,1 o quociente não perde sequer uma casa
            # por passo. O arredondamento pode fazê-lo parecer parado em 1 (falso bico).
            if p.exp.is_Rational and 0 < p.exp - 1 < sp.Rational(1, _PASSO_EXATO) and p.base.subs(h, 0).is_zero:
                raise _Inconclusivo(diz("calculo.resultado_derivada_inconclusivo_neste_ponto", "o resultado da derivada é inconclusivo neste ponto porque o quociente varia "
                                    "devagar demais"))
        if p.func in (sp.Abs, sp.sign) and p.args[0].subs(h, 0).is_zero is False:
            continue
        return False
    return True


def _tratar_oscilacao(expr, h):
    """Um passo decimal pode cair sempre na mesma fase. Para um polo racional da fase,
    seno e cosseno atingem ±1 arbitrariamente perto de zero. Só uma amplitude o(h)
    pode ser retirada do quociente sem mudar a derivada."""
    for onda in expr.atoms(sp.sin, sp.cos):
        fase = onda.args[0]
        if not fase.has(h):
            continue
        num, den = fase.as_numer_denom()
        if not den.subs(h, 0).is_zero:
            continue
        amplitude = expr.coeff(onda)
        resto = expr - amplitude * onda
        if not resto.has(onda) and _ramo_regular(amplitude, h) and _ramo_regular(resto, h):
            constante = amplitude.subs(h, 0).is_zero
            linear = sp.diff(amplitude, h).subs(h, 0).is_zero
            if constante and linear and fase.is_real:
                return resto
            if (constante is False or linear is False) and fase.is_real and den.is_polynomial(h) \
                    and num.is_polynomial(h) and num.subs(h, 0).is_zero is False:
                raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto", "a derivada não existe neste ponto: o quociente oscila sem limite"))
        raise _Inconclusivo(diz("calculo.resultado_derivada_inconclusivo_porque_ha", "o resultado da derivada é inconclusivo porque há oscilação perto do ponto"))
    return expr


def _derivada_exata(corpo, variavel: str, q0: U.Grandeza, amb, locais: dict):
    """A derivada no ponto pela regra de derivação do SymPy, avaliada dos dois lados com aritmética exata (o ponto
    como foi escrito, 1/3 e não o binário mais perto; os passos δ racionais), e conferida pela definição.

    Com δ = s·10^-60 a s·10^-240, olha quatro sequências, cada uma calculada como uma só expressão (a diferença
    de valores quase iguais sai com os algarismos certos, seja qual for a constante somada, 10^50 + x):
      J = f(x0 + δ) − f(x0 − δ)                (a função salta?)
      j = f'(x0 + δ) − f'(x0 − δ)              (as inclinações dos dois lados diferem?)
      V = (f'(x0 + δ) + f'(x0 − δ))/2          (a inclinação, pela regra)
      D = Q+ − Q−,  M = (Q+ + Q−)/2            (os quocientes da definição, Q± = ±(f(x0 ± δ) − f(x0))/δ)
    J parado num número que não é zero: a função salta e a derivada não existe. Com J indo a zero, j e D parados
    no mesmo número que não é zero: as inclinações dos dois lados diferem, e a derivada não existe (bico). j e D
    indo a zero, e V e M no mesmo número: é a derivada. Assim cada conclusão vem de duas contas, a regra de
    derivação e a definição, e nenhuma depende do arredondamento do ponto nem da precisão do mpmath.

    Devolve o número (mpmath) ou levanta ErroDeCalculo quando a derivada não existe; _SemDecisao quando a regra
    exata não decide; _Inconclusivo quando a regra e a definição dão coisas diferentes."""
    if _tem_especial(corpo):
        raise _SemDecisao
    x0 = q0.valor
    if not isinstance(x0, sp.Expr) or x0.has(sp.Float) or not x0.is_number:
        raise _SemDecisao  # ponto já arredondado: perto dele, a regra exata veria outro ponto
    t = sp.Dummy("x", real=True)
    try:
        funcao = _FuncaoNumerica(corpo, variavel, q0.dims, amb, locais, "derivada")
        # Para ramos regulares dos dois lados, o termo constante prova a continuidade e o linear dá
        # a derivada pela definição, sem extrapolar passos finitos. Mesmo 10^250·x² não esconde |x|.
        h = _H_LATERAL
        dir_ = _tratar_oscilacao(funcao.grandeza(x0 + h).valor, h)
        esq = _tratar_oscilacao(funcao.grandeza(x0 - h).valor, h)
        no_ponto = funcao.grandeza(x0).valor
        if not no_ponto.has(sp.Float) and all(_ramo_regular(p, h) for p in (dir_, esq)):
            continuos = [(p.subs(h, 0) - no_ponto).is_zero for p in (dir_, esq)]
            if False in continuos:
                raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_2", "a derivada não existe neste ponto: a expressão salta nele"))
            direita = sp.diff(dir_, h).subs(h, 0)
            esquerda = -sp.diff(esq, h).subs(h, 0)
            iguais = (direita - esquerda).is_zero
            if iguais is False:
                raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_3", "a derivada não existe neste ponto: pela esquerda e pela direita dá valores "
                                    "diferentes"))
            if all(continuos) and iguais:
                with mpmath.workdps(_digitos_exatos()):
                    return _para_mp(direita, "derivada")
        expr = funcao.grandeza(t).valor
        if not isinstance(expr, sp.Expr) or not expr.free_symbols <= {t} or expr.has(sp.Float, sp.Piecewise):
            raise _SemDecisao
        df = sp.diff(expr, t)
        if df.has(sp.Derivative, sp.Subs):
            raise _SemDecisao
        x0m = abs(_para_mp(x0, "derivada"))
        s = sp.Integer(10) ** int(mpmath.floor(mpmath.log10(x0m))) if x0m != 0 else sp.Integer(1)
        deltas = [s / sp.Integer(10) ** (_PASSO_EXATO * k) for k in range(1, 5)]

        def valor(e):
            _olhar_relogio()
            v = sp.sympify(e).evalf(_digitos_exatos(), maxn=_MAX_DIGITOS_EXATOS, strict=True)
            if not isinstance(v, (sp.Float, sp.Rational)) or not v.is_finite:
                raise _SemDecisao
            return mpmath.mpf(sp.Float(v, _digitos_exatos())._mpf_)

        def f(x):
            return expr.subs(t, x)

        def df_em(x):
            return df.subs(t, x)

        f0 = f(x0)
        valor(f0)  # a expressão vale no próprio ponto, como número real
        with mpmath.workdps(_digitos_exatos()):
            saltos = _limite_da_sequencia([valor(f(x0 + d) - f(x0 - d)) for d in deltas[:3]])
            if saltos != 0:
                raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_4", "a derivada não existe neste ponto: a expressão salta ou fica vertical nele"))
            lados = _limite_da_sequencia([valor(df_em(x0 + d) - df_em(x0 - d)) for d in deltas[:3]])
            quocientes = _limite_da_sequencia([valor((f(x0 + d) - 2 * f0 + f(x0 - d)) / d) for d in deltas[:3]])
            if lados != 0 or quocientes != 0:
                if lados != 0 and quocientes != 0 and abs(lados - quocientes) <= _CONCORDA * abs(lados):
                    raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_3", "a derivada não existe neste ponto: pela esquerda e pela direita dá valores "
                                        "diferentes"))
                raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto", "a derivada não se confirmou neste ponto: a regra de derivação e a definição "
                                    "não concordam dos dois lados, e o resultado é inconclusivo"))
            pela_regra = _limite_da_sequencia([valor((df_em(x0 + d) + df_em(x0 - d)) / 2) for d in deltas[1:]])
            pela_definicao = _limite_da_sequencia([valor((f(x0 + d) - f(x0 - d)) / (2 * d)) for d in deltas[1:]])
            if pela_regra == pela_definicao or \
                    abs(pela_regra - pela_definicao) <= _CONCORDA * max(abs(pela_regra), abs(pela_definicao)):
                return pela_regra
        raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto_2", "a derivada não se confirmou neste ponto: a regra de derivação e a definição não "
                            "concordam, e o resultado é inconclusivo"))
    except (ErroDeCalculo, _SemDecisao):
        raise
    except (U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError,
            RecursionError):
        raise _SemDecisao from None


_PASSOS_LATERAIS = 10  # h = s·10^-2, s·10^-5, ..., s·10^-29 (s = |x0|, ou 1 em x0 = 0)


def _conferir_laterais(f, x0, d, simbolica):
    """A derivada existe só se os quocientes pela direita e pela esquerda tendem ao mesmo número (reauditoria, achado 9).

    Olha a diferença D(h) = Q+(h) − Q−(h) numa sequência de passos (cada um mil vezes menor), com o dobro da
    precisão de trabalho. Numa quina D tende a um número que não é zero (abs(x): 2; 10^15·x + abs(x): 2;
    10^-32·abs(x): 2·10^-32), e a razão entre dois D seguidos vai a 1: não existe. Numa função lisa, ou em
    abs(x)^(3/2), D tende a zero como uma potência de h (razão constante e menor que 1): existe. A escala é
    relativa ao próprio D, e não a uma tolerância fixa. D que cresce (salto, inclinação infinita): não existe. O
    resto não vira certeza de inexistência: inconclusivo.

    Quina só quando D para num número que não é zero (_bico_demonstrado). Uma potência que some devagar, como
    abs(x)^1,0001 (D cai 0,07% a cada passo mil vezes menor), não é quina: os passos não decidem e o motor diz que
    não concluiu (auditoria 3, achado 3; auditoria 5, C05, com abs(x)^1,0000001).

    Devolve o número a mostrar: d, ou o zero exato quando a derivada confirmada é zero (a regra simbólica dá 0, ou
    sem ela os dois cálculos não se distinguem de zero). O ruído da diferença central (1,1·10^-44 em x·|x| no 0)
    saía como 0 só porque a tela trocava todo número minúsculo por zero, e isso escondia 10^-35 de verdade (N01).

    O ruído de arredondamento tem de ficar abaixo da inclinação (auditoria 6, D01). Em 10^50 + x, com 80
    algarismos, o passo 10^-29 some no 10^50: o ruído dos últimos quocientes passava de 10^8, a tolerância crescia
    junto, e a conferência aceitava 0 no lugar de 1; em 10^45 + x + abs(x), o ruído cobria a diferença 2 entre as
    laterais e o bico virava 1. Agora o ruído dos últimos passos é medido contra a inclinação vista nos passos
    largos (e contra a regra simbólica): se ele não fica 10^15 vezes menor, a conta inteira se repete com os
    algarismos que faltam, a diferença central também; se nem com _DPS_MAXIMO algarismos der, inconclusivo.
    Uma diferença entre as laterais parada num número nos passos limpos e que depois cai no ruído também pede mais
    algarismos: pode ser um bico pequeno perto da inclinação (10^50·x + abs(x))."""
    dps = 2 * dps_numerico()
    for tentativa in range(_TENTATIVAS_PRECISAO):
        if tentativa:
            with mpmath.workdps(dps):
                d = mpmath.diff(f, x0)
        difs, medias, escala = _amostrar_laterais(f, x0, dps)
        # Sem regra simbólica, o arredondamento pode apagar TODOS os quocientes (10^80 + se(...)).
        # Antes de afirmar que é constante, repete na precisão máxima permitida.
        if not tentativa and simbolica is None and escala == 0 and any(r > 0 for _, r in difs):
            dps = _DPS_MAXIMO
            continue
        falta = _algarismos_que_faltam(difs, escala, simbolica)
        if not falta:
            return _julgar_laterais(difs, medias, d, simbolica, dps)
        dps += falta
        if dps > _DPS_MAXIMO:
            break
    raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto_3", "a derivada não se confirmou neste ponto: o arredondamento cobre a inclinação mesmo com mais "
                        "algarismos, e o resultado é inconclusivo"))


_TENTATIVAS_PRECISAO = 4
_DPS_MAXIMO = 1200  # algarismos de trabalho da derivada: 10^1000 + x ainda se confere
_RUIDO_ACEITO = mpmath.mpf("1e-15")  # o ruído dos últimos quocientes, relativo à inclinação


def _amostrar_laterais(f, x0, dps: int) -> tuple:
    """Os quocientes pela direita e pela esquerda em passos cada um mil vezes menor, com dps algarismos. Devolve as
    diferenças e as médias, cada uma com o ruído de arredondamento dela, e a escala da inclinação: o maior quociente
    que fica bem acima do próprio ruído (nos passos largos, onde o arredondamento quase não pesa)."""
    with mpmath.workdps(dps):
        x0 = mpmath.mpf(x0)
        s = abs(x0) if x0 != 0 else mpmath.mpf(1)
        ruido_rel = mpmath.mpf(10) ** (8 - mpmath.mp.dps)
        f0 = f(x0)
        difs, medias = [], []
        escala = mpmath.mpf(0)
        for k in range(_PASSOS_LATERAIS):
            h = s * mpmath.mpf(10) ** (-2 - 3 * k)
            try:
                fp, fm = f(x0 + h), f(x0 - h)
            except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
                difs, medias = [], []  # perto do ponto a expressão ainda não vale: conta só daqui para baixo
                escala = mpmath.mpf(0)
                continue
            qp, qm = (fp - f0) / h, (f0 - fm) / h
            # o arredondamento de f e o de x0 ± h (este pesa quando a inclinação é grande e x0 não é zero)
            ruido = ruido_rel * ((abs(f0) + abs(fp) + abs(fm)) / h + (abs(qp) + abs(qm)) * s / h)
            difs.append((qp - qm, ruido))
            medias.append(((qp + qm) / 2, ruido))
            for q in (qp, qm):
                if abs(q) > 100 * ruido and abs(q) > escala:
                    escala = abs(q)
    return difs, medias, escala


def _algarismos_que_faltam(difs: list, escala, simbolica) -> int:
    """Quantos algarismos a mais a conta das laterais pede para que o ruído dos últimos passos fique _RUIDO_ACEITO
    abaixo da inclinação (a dos passos largos ou a da regra simbólica). Zero: o ruído já está longe. Sem inclinação
    nenhuma à vista (constante, ou todos os quocientes no ruído e sem regra simbólica), não há com o que comparar e
    o julgamento de sempre decide."""
    if len(difs) < 4:
        return 0
    ultimos = difs[-4:]
    ruido = max(r for _, r in ultimos)
    falta = 0
    referencia = max(escala, abs(simbolica) if simbolica is not None else mpmath.mpf(0))
    if referencia != 0 and ruido > _RUIDO_ACEITO * referencia:
        falta = int(mpmath.ceil(mpmath.log10(ruido / (_RUIDO_ACEITO * referencia)))) + 5
    # a diferença entre as laterais parada num número que não é zero nos passos limpos (bem acima do ruído) e que
    # depois cai no ruído estimado: pode ser um bico pequeno perto da inclinação (10^50·x + abs(x): D = 2 contra
    # 10^50), e não uma função lisa, em que D encolhe a cada passo; a conta se repete até o ruído dos últimos passos
    # ficar mil vezes abaixo de D, e aí o julgamento de sempre vê o bico
    limpos = [abs(dd) for dd, r in difs if abs(dd) > 100 * r]
    if len(limpos) >= 2 and limpos[-1] > 0 and abs(limpos[-1] - limpos[-2]) <= mpmath.mpf("1e-6") * limpos[-1] \
            and ruido > mpmath.mpf("1e-3") * limpos[-1]:
        falta = max(falta, int(mpmath.ceil(mpmath.log10(ruido / (mpmath.mpf("1e-3") * limpos[-1])))) + 5)
    return falta


def _julgar_laterais(difs: list, medias: list, d, simbolica, dps: int):
    with mpmath.workdps(dps):
        tol_simbolica = None if simbolica is None else _FOLGA_EXIBIDA * max(abs(simbolica), abs(d))
        if len(difs) < 4:
            # passos de menos para julgar: só a forma simbólica, conferida com a diferença central, confirma
            if simbolica is not None and abs(simbolica - d) <= tol_simbolica + _RUIDO_DERIVADA:
                return mpmath.mpf(0) if simbolica == 0 else d
            raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto_4", "a derivada não se confirmou neste ponto: a expressão não vale perto dele dos dois "
                                "lados, e o resultado é inconclusivo"))
        ultimos = difs[-4:]
        no_ruido = [abs(dd) <= 10 * ruido for dd, ruido in ultimos]
        # D some no ruído: nos dois últimos passos, ou no último depois de cair depressa (sin em 3,141592653589793)
        chegou = no_ruido[-1] and not any(no_ruido[:-1]) and all(
            abs(ultimos[k][0]) <= mpmath.mpf("0.97") * abs(ultimos[k - 1][0]) for k in (1, 2))
        if not (all(no_ruido[-2:]) or chegou):
            if any(no_ruido):
                raise _Inconclusivo(diz("calculo.nao_derivada_convergiu_neste_ponto", "a derivada não convergiu neste ponto: pela esquerda e pela direita o resultado é "
                                    "inconclusivo"))
            razoes = [abs(ultimos[k][0] / ultimos[k - 1][0]) for k in range(1, 4)]
            if _bico_demonstrado(ultimos):
                raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_3", "a derivada não existe neste ponto: pela esquerda e pela direita dá valores "
                                    "diferentes"))
            if all(r >= mpmath.mpf("1.5") for r in razoes):
                raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_4", "a derivada não existe neste ponto: a expressão salta ou fica vertical nele"))
            if not all(r <= mpmath.mpf("0.97") for r in razoes):
                raise _Inconclusivo(diz("calculo.nao_derivada_convergiu_neste_ponto", "a derivada não convergiu neste ponto: pela esquerda e pela direita o resultado é "
                                    "inconclusivo"))
        # as laterais batem: a média delas tem de chegar a um número, e esse número tem de ser confirmado
        m, incerteza, folga = _media_das_laterais(medias)
        tol = _FOLGA_EXIBIDA * max(abs(m), abs(d)) + 2 * incerteza
        if simbolica is not None:
            # a regra simbólica, conferida pelos dois cálculos numéricos (a sequência das médias e a diferença
            # central do mpmath), que podem estar ainda chegando ao limite, desde que depressa
            if folga > _FOLGA_SIMBOLICA:
                raise _Inconclusivo(diz("calculo.nao_derivada_convergiu_neste_ponto_2", "a derivada não convergiu neste ponto: o quociente chega devagar demais ao limite "
                                    "e o resultado é inconclusivo"))
            if abs(simbolica - m) <= tol + tol_simbolica and abs(simbolica - d) <= tol + tol_simbolica:
                return mpmath.mpf(0) if simbolica == 0 else d
            raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto_5", "a derivada não se confirmou neste ponto: a regra de derivação e o cálculo numérico "
                                "não concordam, e o resultado é inconclusivo"))
        # sem forma simbólica: dois cálculos numéricos independentes, a sequência das médias (já parada na precisão
        # exibida) e a diferença central do mpmath, têm de concordar (auditoria 5, C01)
        if folga <= _FOLGA_EXIBIDA and abs(d - m) <= tol:
            return mpmath.mpf(0) if max(abs(d), abs(m)) <= 2 * incerteza else d
        raise _Inconclusivo(diz("calculo.nao_derivada_convergiu_neste_ponto_2", "a derivada não convergiu neste ponto: o quociente chega devagar demais ao limite e o "
                            "resultado é inconclusivo"))


def _bico_demonstrado(ultimos: list) -> bool:
    """A diferença D entre as laterais para num número que não é zero (auditoria 5, C05). Duas provas valem: D fica
    parado no ruído da conta de um passo para o outro (abs(x): D = 2 em todo passo), ou as mudanças de D encolhem
    depressa, como uma potência de h, e o que ainda falta andar é desprezível perto de D (abs(x) + abs(x)^(3/2):
    D = 2 + 2·|h|^(1/2)). Uma queda lenta, como a de |x|^(1+ε) (D = 2·|h|^ε cai 0,00007% a cada passo mil vezes
    menor e vai a 0), não prova bico: D estar perto de 1 na razão não basta."""
    mudancas = [(abs(ultimos[k][0] - ultimos[k - 1][0]), ultimos[k][1] + ultimos[k - 1][1]) for k in range(1, 4)]
    if mudancas[-1][0] <= 10 * mudancas[-1][1]:
        return True  # D parou no ruído (e não é zero: o ruído de D já foi conferido antes)
    if any(m <= 10 * r for m, r in mudancas):
        return False  # parou e voltou a andar: não prova nada
    q = max(b / a for (a, _), (b, _) in zip(mudancas, mudancas[1:]))
    if q > mpmath.mpf("0.97"):
        return False
    return mudancas[-1][0] * q / (1 - q) <= mpmath.mpf("1e-6") * abs(ultimos[-1][0])


def _media_das_laterais(medias: list) -> tuple:
    """Laterais iguais: a média delas é a derivada, e tem de parar num número. Se ela cresce na mesma proporção a
    cada passo (sign(x)·sqrt(abs(x)) em 0: ×31,6 a cada passo mil vezes menor), a inclinação fica infinita dos dois
    lados: não existe. Se ela segue mudando sem que a mudança encolha, os passos não decidem: inconclusivo
    (auditoria 3, achado 3).

    Devolve (última média, incerteza dela, folga): a incerteza é o que ainda falta andar, somando as mudanças
    seguintes como se encolhessem na pior razão vista (|Δ|·q/(1 − q)), mais o ruído da conta; a folga é essa
    distância medida na escala das últimas médias, e não na sequência inteira (auditoria 5, C01: em
    x·|x|^(1/100) + 10^16·x^3 a primeira média é 10^12 e escondia um resto de 0,5)."""
    ultimas = medias[-4:]
    valores = [abs(m) for m, _ in ultimas]
    if valores[0] > 0 and all(b >= mpmath.mpf("1.5") * a for a, b in zip(valores, valores[1:])):
        raise ErroDeCalculo(diz("calculo.nao_derivada_existe_neste_ponto_5", "a derivada não existe neste ponto: a inclinação fica infinita"))
    m = ultimas[-1][0]
    # O ruído é o da média que se usa, a última. O dos passos largos não serve: em exp(exp(x)), no 50, a função muda de tamanho de um passo para o outro,
    # o ruído do passo largo passava do próprio valor, e a derivada saía 0.
    ruido = 10 * ultimas[-1][1]
    mudancas = [(abs(b - a), max(ra, rb)) for (a, ra), (b, rb) in zip(ultimas, ultimas[1:])]
    if any(d <= 10 * r for d, r in mudancas):
        return m, ruido + mudancas[-1][0], mpmath.mpf(0)  # a média parou no ruído da conta
    q = max(b / a for (a, _), (b, _) in zip(mudancas, mudancas[1:]))
    if q > mpmath.mpf("0.97"):
        raise _Inconclusivo(diz("calculo.nao_derivada_convergiu_neste_ponto", "a derivada não convergiu neste ponto: pela esquerda e pela direita o resultado é "
                            "inconclusivo"))
    resto = mudancas[-1][0] * q / (1 - q)
    escala = max(valores)
    return m, resto + ruido, resto / escala


_FOLGA_EXIBIDA = mpmath.mpf("1e-12")  # o resultado mostra 10 algarismos: o erro que resta fica duas casas abaixo
_FOLGA_SIMBOLICA = mpmath.mpf("1e-6")  # com a regra simbólica, a sequência só precisa estar chegando depressa
_RUIDO_DERIVADA = mpmath.mpf(10) ** -(PRECISAO + 5)


def _limite(no, amb, locais) -> U.Grandeza:
    q = _em_kelvin(_num(avaliar_grandeza(no, amb, locais)))
    if isinstance(q, M.Matriz):
        raise ErroDeCalculo(diz("calculo.limite_numero_vetor_nem_matriz", "o limite é um número, não um vetor nem uma matriz"))
    _para_mp(q.valor, diz("calculo.limite", "o limite"))  # tem de ser número real e finito
    return q


DPS_DE_PARTIDA = 15  # a precisão padrão do mpmath: a conta numérica de fora parte dela, seja qual for a global
_erro_integral = threading.local()  # quanto as duas contas da última integral diferiram, para confirmar.integral
_partida = threading.local()  # se a conta numérica de fora já fixou a precisão, por linha de execução


def _degraus_fixos(no, amb, locais):
    """Fixar decisões racionais antes de a integral entrar na precisão de amostragem.

    Só desce por operações aritméticas. Ramos, comparações e chamadas da
    folha continuam decidindo quais argumentos usar no ponto de avaliação.
    """
    if len(no.args) != 4 or not isinstance(no.args[1], L.Nome):
        return no
    livres = set(locais) | {no.args[1].nome}

    def ler(n):
        if isinstance(n, L.Chamada) and n.nome not in amb.nomes and nome_oficial(n.nome) in confirmar.DEGRAUS:
            if not _nomes_em(n, set()).isdisjoint(livres):
                return n
            q = confirmar.fixa(n, amb)
            if isinstance(q, U.Grandeza) and q.sem_dimensao and not q.avisos and q.valor.is_Rational:
                return L.Numero(str(q.valor), Fraction(int(q.valor.p), int(q.valor.q)))
        if isinstance(n, L.Operacao) and n.op in ("+", "-", "*", "×", "/", "^"):
            a, b = ler(n.esq), ler(n.dir)
            if a is not n.esq or b is not n.dir:
                return L.Operacao(n.op, a, b)
        if isinstance(n, L.Parenteses):
            v = ler(n.expr)
            if v is not n.expr:
                return L.Parenteses(v)
        if isinstance(n, L.Oposto):
            v = ler(n.arg)
            if v is not n.arg:
                return L.Oposto(v)
        return n

    corpo = ler(no.args[0])
    return no if corpo is no.args[0] else L.Chamada(no.nome, (corpo, *no.args[1:]))


def _numerica(no, amb: Ambiente, locais: dict) -> U.Grandeza:
    """A conta numérica de fora fixa a precisão de partida do mpmath (DPS_DE_PARTIDA) e as de dentro herdam a do
    ponto onde estão: o número não depende do mp.dps global do processo (com 30 ou 50, a integral com um pico
    estreito saía outra)."""
    if getattr(_partida, "fixada", False):
        return _numerica_no_relogio(no, amb, locais)
    _partida.fixada = True
    try:
        if no.nome == "integral":
            no = _degraus_fixos(no, amb, locais)
        with mpmath.workdps(DPS_DE_PARTIDA):
            return _numerica_no_relogio(no, amb, locais)
    finally:
        _partida.fixada = False


def _numerica_no_relogio(no, amb: Ambiente, locais: dict) -> U.Grandeza:
    """Derivada e integral numéricas com orçamento de tempo (ORCAMENTO_NUMERICO): a conta de fora abre o relógio,
    as de dentro (integral dentro de derivada) correm no mesmo. Passou do orçamento, "inconclusivo (tempo
    esgotado)", e a folha segue (a serra x − floor(7·x)/7 em [0; 1] levava mais de 10 s na busca de quinas)."""
    if no.nome not in ("derivada", "integral") or getattr(_relogio, "fim", None) is not None:
        return _numerica_sem_relogio(no, amb, locais)
    orcamento = confirmar.tempo_que_resta(ORCAMENTO_NUMERICO)
    inicio = time.process_time()  # o do processador: com outro programa ocupando o computador, a mesma conta dá a mesma resposta
    _relogio.fim, _relogio.parede = inicio + orcamento, time.monotonic() + confirmar.tempo_que_resta(max(NA_PAREDE, orcamento))
    if no.nome == "integral":
        # Reservar 35% para conferir. Uma conta aninhada não abre prazo novo.
        _relogio.reserva = (no, _relogio.fim)
        _relogio.fim = inicio + 0.65 * orcamento
    try:
        return _numerica_sem_relogio(no, amb, locais)
    except _TempoEsgotado:
        raise _Inconclusivo(TEMPO_ESGOTADO.format(orcamento)) from None
    except ErroDeCalculo as motivo:
        from . import segunda
        if no.nome == "derivada" and tem(motivo, *DERIVADA_NAO_EXISTE) and segunda._aninhada(no.args[0], amb):
            raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto_6", "a derivada não se confirmou neste ponto, e o resultado é inconclusivo")) from None  # em 1/sqrt(x − t) o ruído da área parece um salto
        raise
    finally:
        _relogio.fim = None
        _relogio.reserva = _relogio.picos = _relogio.dentro = None


# ---------- a escala da variável ----------
# Os cortes, as caudas e as tolerâncias da integral supõem um x perto de 1. Com o x em 10^-80, os cortes caíam uns em cima dos outros, a cauda sumia, e as duas
# quadraturas erravam igual. Longe disso, a conta é feita com x = s·u, s uma potência de 10: ∫f(x)dx = s·∫f(s·u)du, com os limites divididos por s.

CONHECIDA = mpmath.mpf("0.99e-2"), mpmath.mpf("1.01e2")  # fora daqui a conta vai para a escala de x. Com 10⁻²⁰, uma área que quase se cancela em x de 10⁻⁷ saía errada
_RELIGAM = ("sum", "prod", "integral", "derivada", "resolver", "lim", "raizes", "matriz")


def _trocar_variavel(no, variavel: str, novo):
    if isinstance(no, L.Nome):
        return novo if no.nome == variavel else no
    if isinstance(no, tuple):
        return tuple(_trocar_variavel(x, variavel, novo) for x in no)
    if dataclasses.is_dataclass(no):
        return dataclasses.replace(no, **{c.name: _trocar_variavel(getattr(no, c.name), variavel, novo) for c in dataclasses.fields(no)})
    return no


def _na_escala(no, amb, locais, variavel: str) -> tuple | None:
    """(a integral em u, s, os pontos a mais em u), ou None se a integral de sempre enxerga x."""
    if any(isinstance(n, L.Chamada) and n.nome in _RELIGAM and variavel in _nomes_em(n, set()) for n in _nos(no.args[0])):
        return None
    ia, ib = _infinito(no.args[2]), _infinito(no.args[3])
    qa, qb = (None if i else _limite(x, amb, locais) for i, x in ((ia, no.args[2]), (ib, no.args[3])))
    dims_x = next((q.dims for q in (qa, qb) if q is not None and not (q.sem_dimensao and q.valor.is_zero)), U.SEM)
    with mpmath.workdps(dps_numerico()):
        a, b = (sinal * mpmath.inf if q is None else _para_mp(q.valor, "integral") for q, sinal in ((qa, ia), (qb, ib)))
        lo, hi = min(a, b), max(a, b)
        if lo == hi:  # ∫ de y² a y, com y = 0 ou 1: a área é zero, e a largura não tem escala
            return None
        try:
            lidos = _ler_picos(no.args[0], variavel, dims_x, amb, locais)
            _relogio.picos = (no.args[0], amb, locais, dims_x), lidos
        except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
            lidos = None
        picos = {c: e for c, e in (lidos[0] if lidos else {}).items() if mpmath.isfinite(c) and mpmath.isfinite(e) and e}
        # num trecho finito, o tamanho é a largura: entre 10^12 − 1 e 10^12 + 1, x varia em 2
        tamanhos = [hi - lo] if mpmath.isfinite(hi - lo) else [abs(x) for x in (lo, hi, *picos) if x and mpmath.isfinite(x)]
        tamanhos += picos.values()
        # o pico pode estar fora do intervalo, encostado na ponta: em 1/(x + k)^2 de 0 a 1, quem conta é a distância k
        tamanhos += [abs(c - x) for c in picos for x in (lo, hi) if mpmath.isfinite(x) and c != x]
        if mpmath.isinf(hi - lo) or not picos:
            soltas = [v for v in _constantes_da_expressao(no.args[0], variavel, amb, locais) if v]
            tamanhos += [x for v in soltas for x in (v, 1 / v)]
        if not tamanhos or (min(tamanhos) >= CONHECIDA[0] and max(tamanhos) <= CONHECIDA[1]):
            return None
        fatia = _onde_esta_a_area(_FuncaoNumerica(no.args[0], variavel, dims_x, amb, locais, "integral"), lo, hi, picos, tamanhos)
        if fatia is None:
            return None
        d, pontos = fatia
        return _trocar_escala(no, variavel, d, pontos)


def _trocar_escala(no, variavel: str, d: int, pontos=()) -> tuple:
    """A mesma integral com x = 10^d·u: (ela, 10^d, os pontos em u)."""
    fator = Fraction(10) ** d
    numero = L.Numero(f"10^{d}", fator)
    corpo = _trocar_variavel(no.args[0], variavel, L.Parenteses(L.Operacao("*", numero, L.Nome(variavel))))
    limites = [x if _infinito(x) else L.Operacao("/", L.Parenteses(x), numero) for x in no.args[2:4]]
    return dataclasses.replace(no, args=(corpo, no.args[1], *limites)), fator, [p / mpmath.mpf(10) ** d for p in pontos]


def _onde_esta_a_area(f, lo, hi, picos: dict, tamanhos: list) -> tuple | None:
    """(a potência de 10 da distância em que a função tem mais área, os pontos de 3 em 3 décadas entre as outras distâncias que contam). A distância é medida
    a partir dos limites, dos centros dos picos e do zero."""
    centros = [c for c in dict.fromkeys([*(x for x in (lo, hi) if mpmath.isfinite(x)), mpmath.mpf(0), *sorted(picos, key=picos.get)]) if lo <= c <= hi][:8]
    baixo, alto = int(mpmath.floor(mpmath.log10(min(tamanhos)))) - 3, int(mpmath.ceil(mpmath.log10(max(tamanhos)))) + 3
    if alto - baixo > 900 or not centros:
        return None
    pesos = []
    for c in centros:
        for lado in (-1, 1):
            for d in range(baixo, alto + 1):
                x = c + lado * mpmath.mpf(10) ** d
                if not lo < x < hi or x == c:
                    continue
                try:
                    peso = abs(f(x)) * mpmath.mpf(10) ** d
                except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
                    continue
                if mpmath.isfinite(peso):
                    pesos.append((peso, d, c, lado))
    if not pesos or not (maior := max(pesos, key=lambda p: p[0]))[0] or (maior[1] == alto and mpmath.isinf(hi - lo)):
        return None  # nada se viu, ou a área cresce até o fim: a integral de sempre dá o aviso dela
    contam, pesos = {}, {(c, lado, d): peso for peso, d, c, lado in pesos}
    for (c, lado, d), peso in pesos.items():
        if peso >= maior[0] * mpmath.mpf("1e-14"):
            contam.setdefault((c, lado), []).append(d)
    if CONHECIDA[0] <= mpmath.mpf(10) ** maior[1] <= CONHECIDA[1]:
        d0 = 0
    else:
        d0 = maior[1]
    pontos = []
    for (c, lado), ds in contam.items():
        # uma cauda que só cai a quadratura segue; um segundo pico, muito mais perto ou mais longe, pede os pontos do caminho
        picos_de_area = [d for d in ds if all(pesos[c, lado, d] >= pesos.get((c, lado, d + v), 0) for v in (-1, 1))]
        if any(abs(d - d0) > 6 for d in picos_de_area) or abs(c) > mpmath.mpf(10) ** (d0 + 6):
            pontos += [c, *(c + lado * mpmath.mpf(10) ** d for d in range(min(ds) - 1, max(ds) + 2, 3))]
    pontos = sorted({p for p in pontos if lo < p < hi})
    return (d0, pontos) if d0 or pontos else None


def _constantes_da_expressao(corpo, variavel, amb, locais) -> list:
    saida = []
    for no in _nos(corpo):
        if not isinstance(no, (L.Numero, L.Nome, L.Operacao)) or variavel in _nomes_em(no, set()):
            continue
        if isinstance(no, L.Operacao) and (no.op not in ("+", "-", "*", "/", "^") or _tem_especial(no)):
            continue
        _olhar_relogio()
        try:
            saida.append(abs(_para_mp(_limite(no, amb, locais).valor, "integral")))
        except (ErroDeCalculo, U.ErroDeUnidade, Aviso, ArithmeticError, ValueError, TypeError, AttributeError):
            continue
    return saida


def _usar_reserva(no):
    _olhar_relogio()
    reserva = getattr(_relogio, "reserva", None)
    if reserva and reserva[0] is no:
        _relogio.fim = reserva[1]


# ---------- onde a função explode ----------
# A quadratura não vê um polo: devolve o número dos pontos em que ela caiu, por maior que seja, e o gráfico o desenhava. O `=` se salvava na segunda conferência.
# Aqui a prova vem antes: os zeros dos denominadores, exatos, e o tamanho de |f|·h quando h vai a zero ao lado de cada um.

_COM_POLO = {"tan", "cot", "sec", "csc", "coth", "csch", "gamma"}


def _pode_explodir(no, variavel: str, amb) -> bool:
    """Há na escrita um denominador, um expoente que não é número positivo, ou uma função com polo, com a variável dentro? Leitura barata, antes da conta."""
    for n in _nos(no):
        if isinstance(n, L.Operacao) and n.op == "/" and variavel in _nomes_em(n.dir, set()):
            return True
        if isinstance(n, L.Operacao) and n.op == "^" and variavel in _nomes_em(n, set()) and ((e := _fracao(n.dir)) is None or e < 0):
            return True
        if isinstance(n, L.Chamada) and variavel in _nomes_em(n, set()) and (n.nome in amb.nomes or nome_oficial(n.nome) in _COM_POLO):
            return True
    return False


# O que fica limitado enquanto o argumento é limitado: aqui, só um denominador ou um ln pode levar ao infinito.
_SEM_POLO = (sp.sin, sp.cos, sp.exp, sp.log, sp.atan, sp.asin, sp.acos, sp.sinh, sp.cosh, sp.tanh, sp.erf, sp.Abs, sp.sign, sp.Max, sp.Min, sp.floor, sp.ceiling, sp.tan, sp.sec, sp.cot, sp.csc, sp.gamma)


def _recusar_polo(corpo, variavel: str, dims_x: tuple, amb, locais: dict, a, b) -> tuple:
    """Recusa a integral que não existe porque a expressão cresce sem limite num ponto do trecho [a; b] (exatos, ou ±∞). Só recusa com prova.

    Devolve (falta, provado). `falta` é a área que a quadratura deixa de ver ao lado dos pontos em que a expressão cresce, mas a integral existe: em x^(-0,97) de 0 a
    1, ela perde 5%. `provado` diz que não sobrou lugar para um polo: ou todos os zeros dos denominadores são conhecidos, ou os intervalos cobrem o trecho (polos.py)."""
    if not _pode_explodir(corpo, variavel, amb):
        return mpmath.mpf(0), True
    t = sp.Dummy("t", real=True)
    falta, tratados, exato = mpmath.mpf(0), [], False
    expr, bases = None, []
    lo, hi = (a, b) if a.is_infinite and a < 0 or b.is_infinite and b > 0 or _decidir_sinal(b - a) > 0 else (b, a)

    def tratar(c, casas: int):
        """O ponto c é um zero de denominador: mede os dois lados. Recusa, ou anota que ele está explicado."""
        nonlocal falta
        for lado in (1, -1):
            if (c - hi if lado > 0 else lo - c).is_infinite or _decidir_sinal(hi - c if lado > 0 else c - lo) > 0:
                perdida = _area_perdida(expr, t, c, lado, casas)
                if perdida is None:
                    raise ErroDeCalculo(diz("calculo.nao_integral_existe_expressao_cresce", f"a integral não existe: a expressão cresce sem limite em {variavel} = {(onde := formatar(sp.N(c, PRECISAO))[0])}", variavel=variavel, valor=onde))
                if perdida < 0:
                    return  # não deu para medir: continua sem explicação
                falta += perdida
        tratados.append(_para_mp(c, "integral"))
    falhas = U.ErroDeUnidade, Aviso, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError, sp.PolynomialError
    try:
        expr = _FuncaoNumerica(corpo, variavel, dims_x, amb, locais, "integral").grandeza(t).valor
        if isinstance(expr, sp.Expr) and not expr.free_symbols - {t} and sp.count_ops(expr) <= 400:
            bases, exato = _denominadores(expr, t)
            for base in bases[:8]:
                zeros, todos = _zeros_exatos(base, t, lo, hi)
                exato = exato and todos
                for c, casas in zeros:
                    antes = len(tratados)
                    tratar(c, casas)
                    exato = exato and len(tratados) > antes
        else:
            expr = None
    except ErroDeCalculo as e:
        if tem(e, *INTEGRAL_NAO_EXISTE):
            raise
        expr = None
    except falhas:
        expr = None
    if expr is not None and exato and len(bases) <= 8:
        return falta, True
    # nem todo zero se conhece pela escrita: os intervalos dizem onde pode haver um polo
    try:
        with mpmath.workdps(dps_numerico()):
            p0, p1 = (mpmath.inf * int(sp.sign(x)) if x.is_infinite else _para_mp(x, "integral") for x in (lo, hi))
            lugares = _polos.suspeitos(_conta_de_intervalos(amb, locais), corpo, variavel, p0, p1, _olhar_relogio)
            if lugares is None:
                return falta, False
            folga = max((q - p for p, q in lugares), default=mpmath.mpf(0)) * 16
            for p, q in lugares:
                if any(p - folga <= c <= q + folga for c in tratados):
                    continue
                c = _zero_no_pedaco(bases, t, max(p0, p - folga), min(p1, q + folga)) if expr is not None else None
                if c is None:
                    return falta, False
                antes = len(tratados)
                tratar(c, dps_numerico())
                if len(tratados) == antes:
                    return falta, False
        return falta, True
    except ErroDeCalculo as e:
        if tem(e, *INTEGRAL_NAO_EXISTE):
            raise
        return falta, False
    except falhas:
        return falta, False


def _denominadores(expr, t) -> tuple:
    """(as expressões que, no zero, podem levar `expr` ao infinito, se a lista está completa)."""
    bases, completa = {}, True
    for p in sp.preorder_traversal(expr):
        if not p.has(t) or p == t or isinstance(p, (sp.Add, sp.Mul)):
            continue
        if isinstance(p, sp.Pow):
            if not p.exp.is_number or p.exp.is_real is False:
                completa = False
            elif p.exp.is_negative:
                bases[p.base.args[0] if isinstance(p.base, sp.Abs) else p.base] = None
        elif isinstance(p, (sp.tan, sp.sec)):
            bases[sp.cos(p.args[0])] = None
        elif isinstance(p, (sp.cot, sp.csc)):
            bases[sp.sin(p.args[0])] = None
        elif isinstance(p, sp.gamma):
            bases[sp.sin(sp.pi * p.args[0])] = None  # os inteiros; quem decide se é polo é o tamanho ao lado
        elif isinstance(p, sp.log):
            bases[p.args[0].args[0] if isinstance(p.args[0], sp.Abs) else p.args[0]] = None  # integrável sozinho, mas não dentro de uma exponencial
        elif not isinstance(p, _SEM_POLO):
            completa = False
    return list(bases), completa


def _zeros_exatos(base, t, lo, hi) -> tuple:
    """([(c, algarismos certos de c)], se são todos): os zeros da expressão em [lo; hi] que se conhecem pela escrita."""
    dentro = lambda c: c.is_real is not False and (lo.is_infinite or _decidir_sinal(c - lo) >= 0) and (hi.is_infinite or _decidir_sinal(hi - c) >= 0)  # noqa: E731
    if not base.has(sp.Float) and (raizes := _raizes_do_corte(base, t)) is not None:
        # a raiz de grau 3 em diante vem de um intervalo de 10^-30, e não é exata
        return [(c, 700 if not c.is_Rational or base.subs(t, c).is_zero else PRECISAO) for c in raizes if dentro(c)][:_MAX_DIVISAS], len(raizes) <= _MAX_DIVISAS
    return [(c, 700) for c in (lo, hi) if not c.is_infinite and not c.has(sp.Float) and base.subs(t, c).is_zero], False


def _zero_no_pedaco(bases: list, t, p, q):
    """O zero de um denominador que troca de sinal entre p e q, ou None."""
    for base in bases:
        g = sp.lambdify(t, base, "mpmath")
        u, v = g(p), g(q)
        if not isinstance(u, mpmath.mpf) or not isinstance(v, mpmath.mpf) or u * v >= 0:
            continue
        for _ in range(int(3.4 * dps_numerico())):
            m = (p + q) / 2
            p, q = (m, q) if g(m) * u > 0 else (p, m)
        return sp.Float((p + q) / 2, dps_numerico())
    return None


def _conta_de_intervalos(amb, locais: dict):
    def constante(no):
        try:
            return _para_mp(avaliar_grandeza(no, amb, locais).valor, "integral")
        except (ErroDeCalculo, U.ErroDeUnidade, Aviso, ArithmeticError, ValueError, TypeError, AttributeError):
            raise _polos.SemProva from None

    def funcao(nome):
        alvo = amb.nomes.get(nome)
        if alvo is None:
            return None
        if not isinstance(alvo[1], _Funcao):
            raise _polos.SemProva
        return alvo[1].params, alvo[1].expr, _conta_de_intervalos(alvo[1].ambiente, {})
    return _polos.Conta(constante, funcao, nome_oficial, 30)


def _no_numero(v):
    return v if isinstance(v, (mpmath.mpf, int)) and mpmath.isfinite(v) else mpmath.inf


def _area_perdida(expr, t, c, lado: int, casas: int):
    """None se |f(c ± h)|·h não encolhe quando h vai a zero: a área ali não tem fim. x^(-p) encolhe se p < 1, e a área de 0 até o ponto mais perto que a quadratura
    olha, a 10^-dps da ponta, é |f(h)|·h/(1 − p)."""
    passos = (100, 200, 300) if casas > 300 else (casas // 5, casas * 3 // 10, casas * 2 // 5)
    with mpmath.workdps(casas):
        g, centro = sp.lambdify(t, expr, "mpmath"), mpmath.mpf(c.p) / c.q if c.is_Rational else mpmath.mpf(sp.N(c, casas)._mpf_)

        def tamanho(n):
            h = mpmath.mpf(10) ** -n
            v = g(centro + lado * h)
            return abs(v) * h if isinstance(v, (mpmath.mpf, int)) and mpmath.isfinite(v) else None
        tamanhos = [tamanho(n) for n in passos]
        if any(x is None for x in tamanhos):
            return mpmath.mpf(-1)  # não deu para medir
        if not tamanhos[0]:
            return mpmath.mpf(0)
        # x^(-0,9999) quase não encolhe, e a integral existe: só o que não encolhe nada é prova. E onde há seno de algo sem limite, três tamanhos são sorteio
        nada = 1 - (mpmath.mpf("1e-25") if casas > 300 else mpmath.mpf("1e-6"))
        if any(abs(_no_numero(sp.lambdify(t, p.args[0], "mpmath")(centro + lado * mpmath.mpf(10) ** -passos[-1]))) > 1e6 for p in expr.atoms(sp.sin, sp.cos, sp.tan) if p.has(t)):
            return mpmath.mpf(-1)
        if all(q >= nada * p for p, q in zip(tamanhos, tamanhos[1:])):
            return None
        encolhe = mpmath.log10(tamanhos[0] / tamanhos[1]) / (passos[1] - passos[0]) if tamanhos[1] else 1  # 1 − p
        # sem algarismos para chegar tão perto, o encolhimento medido diz quanto resta
        perto = tamanho(dps_numerico() - 2) if casas > 300 else tamanhos[-1] * mpmath.mpf(10) ** (-encolhe * (dps_numerico() - 2 - passos[-1]))
        return mpmath.mpf(-1) if perto is None or encolhe <= 0 else perto / encolhe


# As funções lisas onde estão definidas. Qualquer outra (abs, max, se, floor, tg...) na integral de dentro segue o caminho de sempre.
_LISAS = {"sin", "cos", "exp", "sqrt", "ln", "sinh", "cosh", "tanh", "atan"}
_LISOS = (L.Numero, L.Nome, L.Operacao, L.Oposto, L.Parenteses, L.Medida, L.Unidade, L.Chamada)


@lru_cache(maxsize=16)
def _legendre(n: int, dps: int) -> tuple:
    """Os pontos e os pesos de Gauss-Legendre em [-1; 1], por Newton: n pontos."""
    with mpmath.workdps(dps + 10):
        saida = []
        for k in range(1, n // 2 + 1):
            x = mpmath.cos(mpmath.pi * (k - mpmath.mpf("0.25")) / (n + mpmath.mpf("0.5")))
            for _ in range(100):
                p0, p1 = mpmath.mpf(1), x
                for j in range(2, n + 1):
                    p0, p1 = p1, ((2 * j - 1) * x * p1 - (j - 1) * p0) / j
                d = n * (x * p1 - p0) / (x * x - 1)
                passo = p1 / d
                x -= passo
                if abs(passo) < mpmath.mpf(10) ** (-dps - 5):
                    break
            peso = 2 / ((1 - x * x) * d * d)
            saida += [(x, peso), (-x, peso)]  # iguais dos dois lados: a área de uma função ímpar dá zero, e não ruído
        if n % 2:
            p0, p1 = mpmath.mpf(1), mpmath.mpf(0)
            for j in range(2, n + 1):
                p0, p1 = p1, -(j - 1) * p0 / j
            saida.append((mpmath.mpf(0), 2 / (n * p0) ** 2))
        return tuple(saida)


def _grau(no, variavel: str) -> int | None:
    """O grau de um polinômio na variável, lido da escrita (um teto: x − x conta como 1); None se não for polinômio."""
    if variavel not in _nomes_em(no, set()):
        return 0
    if isinstance(no, L.Nome):
        return 1
    if isinstance(no, (L.Parenteses, L.Oposto)):
        return _grau(no.expr if isinstance(no, L.Parenteses) else no.arg, variavel)
    if isinstance(no, L.Operacao) and no.op in ("+", "-", "*", "/", "^"):
        esq = _grau(no.esq, variavel)
        if esq is None:
            return None
        if no.op == "^":
            n = _fracao(no.dir)
            return int(esq * n) if n is not None and n.denominator == 1 and 0 <= n and esq * n <= 40 else None
        dir_ = _grau(no.dir, variavel)
        if dir_ is None or no.op == "/" and dir_:
            return None
        return esq + dir_ if no.op == "*" else max(esq, dir_)
    return None


def _varia_demais(corpo, variavel: str, amb, locais: dict, a, b) -> bool:
    """Se, de a a b, o argumento de uma exponencial ou de um seno anda tanto que as duas regras de Gauss podem passar por cima do mesmo pico: em
    exp(−10^8·cos(3x)^2) as duas davam 0. Medido por intervalos; na dúvida, sim."""
    conta = _conta_de_intervalos(amb, locais)
    trecho = {variavel: conta.iv.mpf([min(a, b), max(a, b)])}
    try:
        for n in _nos(corpo):
            if isinstance(n, L.Chamada) and nome_oficial(n.nome) in _LISAS - {"sqrt", "ln"}:
                if conta.de(n.args[0], trecho).delta > 60:
                    return True
            elif isinstance(n, L.Operacao) and n.op == "^" and variavel in _nomes_em(n, set()):
                p = conta.de(n.dir, trecho)
                if max(abs(p.a), abs(p.b)) > 60 or variavel in _nomes_em(n.dir, set()) and (p * conta.iv.log(conta.de(n.esq, trecho))).delta > 60:
                    return True
    except (_polos.SemProva, ValueError, ArithmeticError):
        return True
    return False


def _fatores(no) -> list:
    no = _sem_parenteses(no)
    return [*_fatores(no.esq), *_fatores(no.dir)] if isinstance(no, L.Operacao) and no.op in ("*", "×") else [no]


def _uma_vez_so(no, amb: Ambiente, locais: dict, variavel: str) -> U.Grandeza | None:
    """Em ∫∫ r·e^(−r²)·cos(θ)² dr dθ, a parte de r é a mesma em cada θ: ela se calcula uma vez, e os fatores de θ multiplicam por fora. Refeita em 400 pontos, levava de 10 a 28 s.
    None: a integral de dentro depende da variável de fora (nos limites, ou misturada), e segue o caminho de sempre."""
    de_fora = locais.keys() - {variavel}
    if not de_fora or any(de_fora & _nomes_em(x, set()) for x in no.args[2:4]):
        return None
    fatores = [(f, _nomes_em(f, set())) for f in _fatores(no.args[0])]
    if any(variavel in nomes and de_fora & nomes for _f, nomes in fatores):
        return None
    dentro = [f for f, nomes in fatores if not de_fora & nomes]
    guardadas = getattr(_relogio, "dentro", None)
    if guardadas is None:
        guardadas = _relogio.dentro = {}
    chave = id(no), D.nivel.get(), mpmath.mp.dps, precisao()
    if chave not in guardadas:
        corpo = dentro[0] if dentro else L.Numero("1", L._numero_exato("1"))
        for f in dentro[1:]:
            corpo = L.Operacao("*", corpo if isinstance(corpo, L.Operacao) and corpo.op == "*" else L.Parenteses(corpo), L.Parenteses(f))
        so = L.Chamada("integral", (corpo, *no.args[1:]))
        _erro_integral.valor = None
        guardadas[chave] = no, _numerica_sem_relogio(so, amb, {}, visto=False), getattr(_erro_integral, "valor", None)
    _no, q, erro = guardadas[chave]
    _erro_integral.valor = erro
    for f, nomes in fatores:
        if de_fora & nomes:
            q = _aplicar("*", q, _num(avaliar_grandeza(f, amb, locais)))
    return q


def _integral_de_dentro(no, amb: Ambiente, locais: dict, variavel: str) -> U.Grandeza | None:
    """A integral dentro de outra conta numérica é refeita a cada ponto da de fora. Quando a expressão é lisa e sem pico no trecho, duas regras de
    Gauss com pontos diferentes (o trecho inteiro, e ele partido na razão áurea) resolvem com um sétimo das avaliações. No polinômio, a regra com metade do grau mais um ponto é exata. Só valem se coincidirem quase até o último
    algarismo; None, e segue o caminho de sempre, em qualquer dúvida."""
    corpo = no.args[0]
    if any(dataclasses.is_dataclass(n) and not isinstance(n, _LISOS) or isinstance(n, L.Chamada) and nome_oficial(n.nome) not in _LISAS or isinstance(n, L.Operacao) and n.op not in ("+", "-", "*", "/", "^")
           for n in _nos(corpo)):
        return None
    qa, qb = _limite(no.args[2], amb, locais), _limite(no.args[3], amb, locais)
    if qa.dims != qb.dims:
        return None
    f = _FuncaoNumerica(corpo, variavel, qa.dims, amb, locais, "integral")
    with mpmath.workdps(dps_numerico()):
        a, b = _para_mp(qa.valor, "integral"), _para_mp(qb.valor, "integral")
        if not mpmath.isfinite(b - a) or max(abs(a), abs(b)) > MUITAS_DECADAS:
            return None
        if abs(b - a) <= mpmath.mpf(10) ** (12 - dps_numerico()) * max(abs(a), abs(b)):
            return _fatia_fina(no, amb, locais, f, qa, qb)
        grau = _grau(corpo, variavel)
        if grau is None and (_varia_demais(corpo, variavel, amb, locais, a, b) or _centros_de_picos(corpo, variavel, qa.dims, amb, locais, a, b)):
            return None
        f.grandeza(sp.N((qa.valor + qb.valor) / 2, _dps()))
        if grau is None or grau > 12:  # com poucos pontos, montar a forma rápida custa mais do que ela poupa
            _forma_rapida(f, a, b)
            if f.rapida is None and grau is None:
                return None
        regra = _legendre(int(dps_numerico() * 1.1) if grau is None else grau // 2 + 1, dps_numerico())

        def gauss(p, q):
            c, h = (p + q) / 2, (q - p) / 2
            return h * mpmath.fsum(w * f(c + h * x) for x, w in regra)
        meio = a + (b - a) * _AUREA
        inteiro, partido = gauss(a, b), gauss(a, meio) + gauss(meio, b)
        if not f.maior or abs(inteiro - partido) > mpmath.mpf(10) ** (8 - dps_numerico()) * f.maior * abs(b - a):
            return None
        _erro_integral.valor = mpmath.nstr(abs(inteiro - partido), 5)
        return U.Grandeza(_de_mp(inteiro), tuple(x + y for x, y in zip(f.dims, qa.dims)), avisos=f.avisos)


def _fatia_fina(no, amb, locais: dict, f, qa, qb) -> U.Grandeza | None:
    """∫ de y² a y com y a 10⁻⁴⁰ de 1: a regra de fora passa por ali, e a largura do trecho some nos algarismos dos limites. O ponto de fora é um número
    exato, então a largura se calcula exata; e a área é ela vezes o valor da função, se ele é o mesmo no trecho todo. None, em qualquer dúvida."""
    exatos = {k: dataclasses.replace(q, valor=sp.Rational(q.valor)) if isinstance(q, U.Grandeza) and q.valor.is_Float else q for k, q in locais.items()}
    with D.durante(D.preservar):  # 1 − sen y fica escrito, em vez de arredondado
        largura = _limite(no.args[3], amb, exatos).valor - _limite(no.args[2], amb, exatos).valor
    if largura.has(sp.Float) or not largura.is_number:
        return None
    if largura.is_zero:
        return U.Grandeza(sp.S.Zero, tuple(x + y for x, y in zip(f.dims or f.grandeza(qa.valor).dims, qa.dims)), avisos=f.avisos)
    valores = [f(_para_mp(v, "integral")) for v in (qa.valor, (qa.valor + qb.valor) / 2, qb.valor)]
    if max(abs(v - valores[1]) for v in valores) > mpmath.mpf("1e-9") * abs(valores[1]):
        return None
    _erro_integral.valor = mpmath.nstr(abs(valores[1]) * abs(_para_mp(largura, "integral")) * mpmath.mpf("1e-9"), 5)
    return U.Grandeza(_de_mp(valores[1] * _para_mp(largura, "integral")), tuple(x + y for x, y in zip(f.dims, qa.dims)), avisos=f.avisos)


def _numerica_sem_relogio(no, amb: Ambiente, locais: dict, degraus=None, visto=False) -> U.Grandeza:
    """`degraus`: a integral já está na escala dela (_na_escala), e estes são os pontos a mais, quando ela tem mais de uma."""
    nome = no.nome
    if nome == "resolver" and no.args and isinstance(no.args[0], L.MatrizLiteral):
        return _resolver_sistema(no, amb, locais)
    aridade = {"derivada": 3, "integral": 4, "resolver": 3}[nome]
    if nome in ("derivada", "integral") and len(no.args) == 2:  # a forma simbólica, sem o ponto ou os limites
        raise ErroDeCalculo(diz(f"calculo.simbolica.{nome}", f"{nome} sem {'o ponto' if nome == 'derivada' else 'os limites'} é simbólica: use → "
                                f"(Ctrl+.); para o número, {_USO[nome]}"))
    if len(no.args) != aridade or not isinstance(no.args[1], L.Nome):
        raise ErroDeCalculo(diz("calculo.pede_uso", f"{nome} pede {_USO[nome]}", nome=nome, uso=_USO[nome]))
    variavel = no.args[1].nome
    if nome == "integral" and degraus is None and not visto and (getattr(_relogio, "reserva", None) or (no,))[0] is not no and (q := _uma_vez_so(no, amb, locais, variavel)) is not None:
        return q
    if nome == "integral" and degraus is None and not (_infinito(no.args[2]) or _infinito(no.args[3])):
        from . import pedacos
        if (q := pedacos.integral(no, amb, locais)) is not None:
            return q
        from . import derivar
        if not visto and (letras := derivar.na_integral(no, amb, locais)) is not None:
            reserva = getattr(_relogio, "reserva", None)
            if reserva and reserva[0] is no:
                _relogio.reserva = letras[0], reserva[1]
            return _numerica_sem_relogio(*letras, locais)
    if nome == "derivada":
        _recusar_na_borda(no, variavel, amb, locais)
        from . import segunda
        if (q := segunda.derivada(no, amb, locais)) is not None:
            return q
        q0 = _limite(no.args[2], amb, locais)
        f = _FuncaoNumerica(no.args[0], variavel, q0.dims, amb, locais, "derivada")
        f.grandeza(q0.valor)  # unidade da expressão e os erros dela no próprio ponto
        dims = tuple(a - b for a, b in zip(f.dims, q0.dims))
        from . import derivar
        # A função comprovadamente lisa no ponto tem a derivada da regra, e o valor sai da expressão exata. Isso vem antes da conta dos dois lados: com x0 + h em letra, o SymPy
        # procura as raízes de cada polinômio de grau 3 para saber o sinal dele, e com cos(40°) nos coeficientes leva meio minuto; e com a constante arredondada, a conta mede esse resto.
        if (provada := derivar.no_ponto(f, q0, no.args[2])) is not None:
            return U.Grandeza(provada, dims, avisos=f.avisos)
        try:
            # a regra de derivação dos dois lados, com o ponto exato, decide primeiro: bico, salto ou o número
            return U.Grandeza(_de_mp(_derivada_exata(no.args[0], variavel, q0, amb, locais)), dims, avisos=f.avisos)
        except _SemDecisao:
            pass
        except DominioIncerto:
            if (provada := derivar.por_ramos(f, q0, no.args[2])) is None:
                raise
            return U.Grandeza(provada, dims, avisos=f.avisos)
        with mpmath.workdps(dps_numerico()):
            x0 = _para_mp(q0.valor, "derivada")
            d = mpmath.diff(f, x0)
            # a diferença central dá número até numa quina (abs(x) em 0 dá 0): confere pela esquerda e pela direita,
            # e o número só sai confirmado pela regra simbólica ou por um segundo cálculo (auditoria 5, C01)
            simbolica = _derivada_simbolica(no.args[0], variavel, q0, amb, locais)
            try:
                d = _conferir_laterais(f, x0, d, simbolica)
            except _Inconclusivo:
                raise
            except ErroDeCalculo:
                # No nível, a constante sai arredondada: com o passo 10^-29, esse resto dividido por ele cresce como num salto. Só a prova desmente a conta dos dois lados:
                # a da derivada, em sqrt(3)*abs(x) + 1 longe do bico, ou a de que não há salto nem bico, em k*x + 1 com o k que veio de um resolver.
                if D.nivel.get() is None:
                    raise
                if (provada := derivar.por_ramos(f, q0, no.args[2])) is not None:
                    return U.Grandeza(provada, dims, avisos=f.avisos)
                if not derivar.sem_salto(f, q0):
                    raise
                raise _Inconclusivo(diz("calculo.nao_derivada_confirmou_neste_ponto_7", "a derivada não se confirmou neste ponto: o arredondamento das constantes cobre a diferença entre os dois lados, "
                                    "e o resultado é inconclusivo")) from None
        dims = tuple(a - b for a, b in zip(f.dims, q0.dims))
        return U.Grandeza(_de_mp(d), dims, avisos=f.avisos)
    if nome == "integral" and degraus is None and not visto and D.nivel.get() is None:  # no nível, a conta já passou por aqui
        pontas = [sp.oo * _infinito(x) if _infinito(x) else _limite(x, amb, locais) for x in no.args[2:4]]
        dims_x = next((q.dims for q in pontas if isinstance(q, U.Grandeza) and not (q.sem_dimensao and q.valor.is_zero)), U.SEM)
        aberto, amb_aberto = _abrir_funcoes(no.args[0], variavel, amb, locais)  # o polo dentro de um ramo de v(t) também conta
        falta, provado = _recusar_polo(aberto, variavel, dims_x, amb_aberto, locais, *(q.valor if isinstance(q, U.Grandeza) else q for q in pontas))
        if not provado:
            _relogio.sem_prova = True  # o ponto do gráfico passa então pela decisão do `=` (_regiao_grafico)
        if falta and D.grafico.get():  # no `=`, quem mede isso é a conferência com mais algarismos, que o ponto do gráfico não faz
            q = _numerica_sem_relogio(no, amb, locais, visto=True)
            if falta > mpmath.mpf("1e-7") * abs(_para_mp(q.valor, "integral")):
                raise ErroDeCalculo(diz("calculo.expressao_cresce_depressa_demais_numa", "a expressão cresce depressa demais numa ponta para confirmar a integral"))
            return q
    if nome == "integral" and degraus is None and (getattr(_relogio, "reserva", None) or (no,))[0] is not no and not (_infinito(no.args[2]) or _infinito(no.args[3])):
        try:
            rapida = _integral_de_dentro(no, amb, locais, variavel)
        except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError) as motivo:
            if isinstance(motivo, _TempoEsgotado):
                raise
            rapida = None  # o caminho de sempre dá a explicação
        if rapida is not None:
            return rapida
    if nome == "integral" and degraus is None and (na_escala := _na_escala(no, amb, locais, variavel)):
        outro, fator, degraus = na_escala
        reserva = getattr(_relogio, "reserva", None)
        if reserva and reserva[0] is no:
            _relogio.reserva = outro, reserva[1]
        try:
            q = _numerica_sem_relogio(outro, amb, locais, degraus)
        except ErroDeCalculo as motivo:
            # uma cauda que oscila muito mais depressa do que cai pede a escala da oscilação, uma década para baixo ou para cima
            if degraus or fator == 1 or not (_infinito(no.args[2]) or _infinito(no.args[3])):
                raise
            for v in (1, -1):
                _olhar_relogio()
                vizinha, dez, _p = _trocar_escala(outro, variavel, v)
                if reserva and reserva[0] is no:
                    _relogio.reserva = vizinha, reserva[1]
                try:
                    q, fator = _numerica_sem_relogio(vizinha, amb, locais, []), fator * dez
                    break
                except ErroDeCalculo:
                    continue
            else:
                raise motivo from None
        erro = getattr(_erro_integral, "valor", None)
        if erro is not None:
            _erro_integral.valor = mpmath.nstr(mpmath.mpf(erro) * mpmath.mpf(fator.numerator) / fator.denominator, 5)
        return dataclasses.replace(q, valor=sp.N(q.valor * sp.Rational(fator.numerator, fator.denominator), _dps()))
    if nome == "integral" and (_infinito(no.args[2]) or _infinito(no.args[3])):
        return _integral_infinita(no, amb, locais, variavel, degraus)
    if nome == "integral":
        qa, qb = _limite(no.args[2], amb, locais), _limite(no.args[3], amb, locais)
        # o zero sem unidade serve para qualquer unidade: integral(v; t; 0; 2 [s])
        if qa.dims != qb.dims and qa.sem_dimensao and qa.valor.is_zero:
            qa = U.Grandeza(qa.valor, qb.dims)
        elif qa.dims != qb.dims and qb.sem_dimensao and qb.valor.is_zero:
            qb = U.Grandeza(qb.valor, qa.dims)
        if qa.dims != qb.dims:
            raise U.ErroDeUnidade(diz("calculo.limites_integral_unidades_combinam", "os limites da integral têm unidades que não combinam"))
        f = _FuncaoNumerica(no.args[0], variavel, qa.dims, amb, locais, "integral")
        f.aberto = _abrir_funcoes(no.args[0], variavel, amb, locais)
        f.grandeza(sp.N((qa.valor + qb.valor) / 2, _dps()))
        with mpmath.workdps(dps_numerico()):
            # A conversão usa a precisão ativa. Com 15 algarismos, 10^12 + 1/3
            # deslocava o corte em 0,41 largura do pico e 10^18 + 1 virava 10^18.
            a, b = _para_mp(qa.valor, "integral"), _para_mp(qb.valor, "integral")
            largura = _para_mp(qb.valor - qa.valor, "integral")
            if abs(b - a - largura) > _FOLGA_EXIBIDA * abs(largura):
                raise _Inconclusivo(diz("calculo.distancia_entre_limites_perdeu_precisao", "a distância entre os limites perdeu precisão e o resultado é inconclusivo"))
            f.caudas_longas = bool(degraus)
            f.limites = a, b
            f.escalada = degraus is not None
            _forma_rapida(f, a, b)
            # a troca de ramo de abs, max, min, sign e das comparações entra como divisa antes de aceitar a
            # quadratura: um pico estreito entre os pontos dela dava 0 "convergido" (reauditoria, achado 10)
            divisas = _divisas_de_ramos(f.aberto[0], variavel, qa.dims, f.aberto[1], locais, a, b,
                                        limites=(qa.valor, qb.valor))
            # um pico liso e estreito (exp(−((x − 1/3)/0,001)^2)) também passa entre os pontos da quadratura: o
            # centro e a escala dele, lidos da própria expressão, entram como divisas (auditoria 4, B03)
            centros = [*_centros_de_picos(f.aberto[0], variavel, qa.dims, f.aberto[1], locais, a, b), *(p for p in degraus or () if min(a, b) < p < max(a, b))]
            if centros:
                lo, hi = (a, b) if a < b else (b, a)
                juntas = []
                for x in sorted([*divisas, *centros]):
                    if all(abs(x - y) > mpmath.eps * 16 * (abs(y) + (degraus is None)) for y in [lo, hi, *juntas]):
                        juntas.append(x)
                divisas = juntas if a < b else juntas[::-1]
            pontos = [a, *divisas, b]
            valor, erro = _quad(f, pontos)
            em_partes = False
            if not mpmath.isfinite(valor) or erro > max(_piso(f), mpmath.mpf("1e-13") * abs(valor)):
                # quina no meio (abs, max): caso 30 da auditoria
                valor, pontos = _integral_em_partes(f, a, b, valor) or (None, None)
                em_partes = True
            if valor is None:
                raise ErroDeCalculo(diz("calculo.nao_integral_convergiu_confira_expressao", "a integral não convergiu: confira se a expressão é finita entre os limites, "
                                    "ou divida o intervalo em partes"))
            # só com ramo: o polo escrito direto na expressão é de _recusar_polo, que prova; aqui, 1/x³ a partir de 5·10⁻¹⁵ parece crescer sem limite, e a área existe
            if degraus is None and any(_eh_se(n) for n in _nos(f.aberto[0])) and _pode_explodir(f.aberto[0], variavel, f.aberto[1]):
                _conferir_ao_lado(f, pontos)
            _usar_reserva(no)
            try:
                _confirmar_integral(f, pontos, valor)
            except _Inconclusivo:
                # o primeiro número não se confirmou: um salto que a quadratura não viu (x − floor(7·x)/7 em [0; 1])
                # ainda pode ser achado pela busca de quinas, e o número dela também tem de se confirmar
                partes = None if em_partes else _integral_em_partes(f, a, b, valor)
                if partes is None:
                    raise
                valor, pontos = partes
                _confirmar_integral(f, pontos, valor)
            valor = _apurar(f, pontos, _distinguir_de_zero(no, f, pontos, valor, (qa.valor, qb.valor)))
        dims = tuple(x + y for x, y in zip(f.dims, qa.dims))
        return U.Grandeza(_de_mp(valor), dims, avisos=f.avisos)
    # resolver
    equacao = no.args[0]
    if not (isinstance(equacao, L.Operacao) and equacao.op in ("=", "==")):
        raise ErroDeCalculo(diz("calculo.resolver_pede_equacao", f"resolver pede uma equação: {_USO[nome]}", nome=_USO[nome]))
    q0 = _limite(no.args[2], amb, locais)
    diferenca = L.Operacao("-", L.Parenteses(equacao.esq), L.Parenteses(equacao.dir))
    if _fracao(equacao.dir) == 0 and _tem_unidade(equacao.esq, variavel, q0, amb, locais):
        diferenca = L.Parenteses(equacao.esq)  # o zero sem unidade serve para qualquer unidade, como nos limites da integral
    f = _FuncaoNumerica(diferenca, variavel, q0.dims, amb, locais, "resolver")
    from . import derivar
    from . import raiz as R
    if (raiz := derivar.raiz(f, q0)) is not None:
        return U.Grandeza(raiz if isinstance(raiz, sp.Expr) else _de_mp(raiz), q0.dims, avisos=f.avisos)
    f.grandeza(q0.valor)  # unidades dos dois lados e erros da expressão, no chute
    with mpmath.workdps(dps_numerico()):
        raiz, aviso = R.achar(diferenca, variavel, f, _para_mp(q0.valor, "resolver"), amb, locais)
        if aviso:
            confirmar.ressalva(aviso, sempre=aviso == R.OUTRO_SINAL)
        return U.Grandeza(raiz if isinstance(raiz, sp.Expr) else _de_mp(raiz), q0.dims, avisos=f.avisos)


def _tem_unidade(no, variavel: str, q0, amb, locais: dict) -> bool:
    for x in (q0.valor, q0.valor * sp.Rational(1025, 1024)):  # bem na raiz, a derivada pode se recusar
        try:
            q = _num(avaliar_grandeza(no, amb, {**locais, variavel: U.Grandeza(x, q0.dims, papel=U.VARIAVEL)}))
            return isinstance(q, U.Grandeza) and not q.sem_dimensao and not q.absoluta
        except (ErroDeCalculo, Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
            continue
    return False


_RAMOS = {"abs", "sign", "max", "min"}
_AMOSTRAS_RAMO = 64  # pontos por trecho na busca da troca de ramo
_MAX_DIVISAS = 32


def _sem_parenteses(no):
    while isinstance(no, L.Parenteses):
        no = no.expr
    return no


def _fracao(no):
    """O número escrito (2, 0,5, 1/2, -3), como fração; None se não for um número escrito."""
    no = _sem_parenteses(no)
    if isinstance(no, L.Numero):
        return no.valor
    if isinstance(no, L.Oposto):
        v = _fracao(no.arg)
        return None if v is None else -v
    if isinstance(no, L.Operacao) and no.op == "/":
        p, q = _fracao(no.esq), _fracao(no.dir)
        return None if p is None or q is None or q == 0 else p / q
    return None


def _base_de_potencia_par(no):
    """g quando o nó é g^2 (ou g^4, g^6...): a raiz dele troca de ramo onde g troca de sinal."""
    no = _sem_parenteses(no)
    if isinstance(no, L.Operacao) and no.op == "^":
        e = _fracao(no.dir)
        if e is not None and e.denominator == 1 and e > 0 and e % 2 == 0:
            return no.esq
    return None


def _trocas_de_ramo(no, saida: list, degraus: list) -> list:
    """As expressões cujo sinal escolhe o ramo: o argumento de abs e sign, a diferença dos argumentos de max e min, os
    dois lados de uma comparação."""
    if isinstance(no, L.Chamada):
        oficial = nome_oficial(no.nome)
        if oficial in ("abs", "sign") and len(no.args) == 1:
            saida.append(no.args[0])
        elif oficial in ("floor", "ceil") and len(no.args) == 1:
            degraus.append(no.args[0])
        elif oficial in ("max", "min") and len(no.args) >= 2:
            for k in range(len(no.args)):
                for j in range(k + 1, len(no.args)):
                    saida.append(L.Operacao("-", L.Parenteses(no.args[k]), L.Parenteses(no.args[j])))
        elif oficial in ("sqrt", "root") and no.args and (base := _base_de_potencia_par(no.args[0])) is not None:
            saida.append(base)  # sqrt(g^2) = |g| para g real (auditoria 4, B03)
        if oficial in FUNCOES_ESPECIAIS - {"se", "if"}:
            return saida  # Σ, integral interna e companhia: as variáveis delas não são a da integral
    if isinstance(no, L.Operacao) and no.op == "^" and (e := _fracao(no.dir)) is not None and e.denominator != 1 \
            and (base := _base_de_potencia_par(no.esq)) is not None:
        saida.append(base)  # (g^2)^(1/2) = |g|
    if isinstance(no, L.Operacao) and no.op in L.COMPARACOES:
        saida.append(L.Operacao("-", L.Parenteses(no.esq), L.Parenteses(no.dir)))
    if dataclasses.is_dataclass(no):
        for campo in dataclasses.fields(no):
            valor = getattr(no, campo.name)
            for filho in (valor if isinstance(valor, tuple) else (valor,)):
                if dataclasses.is_dataclass(filho):
                    _trocas_de_ramo(filho, saida, degraus)
    return saida


def _extremos_que_trocam(fg, xs: list, ys: list) -> list:
    """Os extremos de g entre amostras do mesmo sinal que passam para o outro sinal. Candidata é a amostra que chega
    mais perto de trocar do que as vizinhas (máximo local de g onde g < 0, mínimo onde g > 0); a busca ternária
    pelo extremo corre entre as vizinhas. Devolve o ponto do extremo quando ele troca de sinal (ou zera)."""
    n = len(xs) - 1
    candidatas = []
    for k in range(n + 1):
        y = ys[k]
        if y == 0:
            continue
        t = 1 if y < 0 else -1  # t·g > 0 é o outro lado
        viz = [ys[j] for j in (k - 1, k + 1) if 0 <= j <= n]
        if any(v == 0 or (v > 0) != (y > 0) for v in viz):
            continue  # troca já vista pela bisseção
        if all(t * y >= t * v for v in viz) and any(t * y > t * v for v in viz):
            candidatas.append((k, t))
    if len(candidatas) > _MAX_DIVISAS:
        return []
    achados = []
    for k, t in candidatas:
        e, d = xs[max(k - 1, 0)], xs[min(k + 1, n)]
        melhor, valor = xs[k], t * ys[k]
        ve, vd = t * ys[max(k - 1, 0)], t * ys[min(k + 1, n)]
        for volta in range(100):  # cada volta guarda 2/3 do trecho
            if volta >= 20 and valor < 0 and (valor - min(ve, vd)) * 10**6 < -valor:
                break  # no trecho que resta a função já quase não muda, e o zero está um milhão de vezes mais longe
            m1, m2 = e + (d - e) / 3, d - (d - e) / 3
            v1, v2 = t * fg(m1), t * fg(m2)
            for m, v in ((m1, v1), (m2, v2)):
                if v > valor:
                    melhor, valor = m, v
            if v1 >= v2:
                d, vd = m2, v2
            else:
                e, ve = m1, v1
        if valor >= 0:
            achados.append(melhor)
    return achados


def _divisas_de_degrau(fg, t, lo, hi):
    """floor e ceil mudam nos mesmos pontos. Em cada inteiro k entre os valores nas
    pontas, resolvemos m·t + c = k antes de converter o corte para ponto flutuante."""
    try:
        p = sp.Poly(fg.grandeza(t).valor, t)
        if p.degree() < 1:
            return []
        if p.degree() == 1 and lo.is_finite and hi.is_finite:
            m, c = p.nth(1), p.nth(0)
            if abs(_para_mp(c, "integral")) * mpmath.eps >= _FOLGA_EXIBIDA:
                raise _Inconclusivo(diz("calculo.resultado_integral_inconclusivo_porque_parte", "o resultado da integral é inconclusivo porque a parte inteira "
                                    "pode encobrir os degraus"))
            inicio, fim = sorted((m * lo + c, m * hi + c))
            primeiro, ultimo = int(sp.floor(inicio)) + 1, int(sp.ceiling(fim)) - 1
            if ultimo - primeiro < _MAX_DIVISAS:
                return [(k - c) / m for k in range(primeiro, ultimo + 1)]
    except _Inconclusivo:
        raise
    except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, sp.PolynomialError):
        pass
    raise _Inconclusivo(diz("calculo.resultado_integral_inconclusivo_porque_possivel", "o resultado da integral é inconclusivo porque não foi possível separar os degraus. "
                        "Divida o intervalo em partes"))


def _raizes_do_corte(expr, t):
    """Zerou o numerador ou o denominador, pode mudar o sinal. Para a·ln(g)+b,
    importa também a borda do domínio de g. Nada disso exige avaliar a ponta
    que o se excluiu. None reserva a busca numérica para as outras expressões."""
    equacoes = [expr]
    logs = [p for p in expr.atoms(sp.log) if p.has(t)]
    if len(logs) == 1:
        log = logs[0]
        a = expr.coeff(log)
        b = expr - a * log
        if a.is_zero is False and not a.has(t) and not b.has(t):
            g = log.args[0]
            equacoes = [g, g - sp.exp(-b / a)]
    modulos = [m for m in expr.atoms(sp.Abs) if m.has(t)]
    if len(modulos) == 1 and not modulos[0].args[0].has(sp.Abs):
        # Os dois sinais do módulo. Uma raiz do lado que não vale só acrescenta um corte.
        m = modulos[0]
        equacoes = [expr.xreplace({m: sinal * m.args[0]}) for sinal in (1, -1)]
    raizes = []
    for eq in equacoes:
        if not eq.is_rational_function(t):
            return None
        for parte in eq.as_numer_denom():
            if not parte.has(t):
                continue
            p = sp.Poly(parte, t)
            if p.degree() < 1:
                continue
            if p.degree() == 1:
                raizes.append(-p.nth(0) / p.nth(1))
            elif p.degree() == 2 and p.discriminant().is_real:
                d = p.discriminant()
                if d >= 0:
                    raizes.extend((-p.nth(1) + s * sp.sqrt(d)) / (2 * p.nth(2)) for s in (-1, 1))
            elif p.degree() <= _GRAU_MAXIMO_LIDO and (p.domain.is_ZZ or p.domain.is_QQ):
                intervalos = p.intervals(eps=sp.Rational(1, 10 ** _dps()))
                raizes.extend((e + d) / 2 for (e, d), _ in intervalos)
            else:
                return None
    return raizes


def _zeros_da_onda(expr, t, lo, hi):
    """Os zeros de a·sen(w·t + c) + b, ou do cosseno, entre lo e hi: saem exatos. A busca por amostras gastava com eles 6,5 s no valor médio de um retificador.
    None: não é essa a forma, ou são zeros demais."""
    ondas = [f for f in expr.atoms(sp.Function) if f.has(t)]
    if len(ondas) != 1 or not isinstance(ondas[0], (sp.sin, sp.cos)) or not (mpmath.isfinite(lo) and mpmath.isfinite(hi)):
        return None
    onda, s = ondas[0], sp.Dummy("s")
    linear, angulo = sp.expand(expr.xreplace({onda: s})), sp.expand(onda.args[0])
    a, w = linear.coeff(s), angulo.coeff(t)
    b, c = linear - a * s, angulo - w * t
    if any(v.free_symbols or not v.is_real for v in (a, b, c, w)) or a.is_zero is not False or w.is_zero is not False:
        return None
    r = -b / a
    if abs(sp.N(r, 30)) > 1 + sp.Float("1e-20"):
        return []
    if abs(sp.N(r, 30)) > 1 - sp.Float("1e-20"):
        return None  # encosta e volta: quem decide é a busca de sempre
    base = (sp.asin(r), sp.pi - sp.asin(r)) if isinstance(onda, sp.sin) else (sp.acos(r), -sp.acos(r))
    voltas = sorted(_para_mp(w * _de_mp(x) + c, "integral") / (2 * mpmath.pi) for x in (lo, hi))
    k0, k1 = int(mpmath.floor(voltas[0])) - 1, int(mpmath.ceil(voltas[1])) + 1
    if 2 * (k1 - k0) > _MAX_DIVISAS + 8:
        return None
    return [(u + 2 * k * sp.pi - c) / w for k in range(k0, k1 + 1) for u in base]


def _divisas_de_ramos(corpo, variavel: str, dims_x: tuple, amb, locais: dict, a, b, origem=0, limites=None) -> list:
    """Os pontos entre a e b onde abs, sign, max, min ou uma comparação trocam de ramo (reauditoria, achado 10). Cada troca
    é uma expressão g; o sinal de g é amostrado em cada trecho entre as divisas já achadas (as pontas do trecho
    contam), e a bisseção acha o ponto onde ele muda. Repete enquanto acha pontos novos: no triângulo
    max(1 − 1000·abs(x − 1/3); 0), o abs dá 1/3, e o max, olhando a partir de 1/3, dá as duas pontas da base.

    Entre duas amostras do mesmo sinal g pode passar para o outro lado e voltar (max(1 − 10^6·(x − 1/3)^2; 0), ou
    o mesmo triângulo escrito com sqrt((x − 1/3)^2)): onde as amostras chegam mais perto de trocar de sinal, o
    extremo é procurado, e se ele troca vira divisa; a rodada seguinte acha as duas raízes a partir dele
    (auditoria 3, achado 4)."""
    degraus = []
    trocas = _trocas_de_ramo(corpo, [], degraus)
    if not trocas and not degraus:
        return []
    lo, hi = (a, b) if a < b else (b, a)
    funcoes = []
    cortes = set()
    t = sp.Dummy("t", real=True)
    bordas = set()
    if degraus:
        pontas = sorted(limites) if limites else [sp.Float(x, _dps()) for x in (lo, hi)]
        for g in degraus:
            fg = _FuncaoNumerica(g, variavel, dims_x, amb, locais, "integral")
            fg.origem = origem
            bordas.update(_divisas_de_degrau(fg, t, *pontas))
        cortes.update(x for x in (_para_mp(v, "integral") for v in bordas) if lo < x < hi)
    for g in trocas:
        fg = _FuncaoNumerica(g, variavel, dims_x, amb, locais, "integral")
        fg.origem = origem
        # As raízes da diferença dão os cortes diretamente, mesmo na reta inteira,
        # sem centro de pico ou amostra de um lado e do outro.
        try:
            expr = fg.grandeza(t).valor
            raizes = _raizes_do_corte(expr, t)
            if raizes is None:
                raizes = _zeros_da_onda(expr, t, lo, hi)
            if raizes is not None:
                for raiz in raizes:
                    x = _para_mp(raiz, "integral")
                    if lo <= x <= hi:
                        bordas.add(raiz)
                    if lo < x < hi:
                        cortes.add(x)
                continue
        except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError,
                NotImplementedError, sp.PolynomialError):
            pass
        _forma_rapida(fg, lo, hi)  # a busca pede centenas de pontos por trecho
        funcoes.append(fg)
    if len(cortes) > _MAX_DIVISAS:
        raise _Inconclusivo(diz("calculo.ha_trocas_ramo_demais_resultado", "há trocas de ramo demais e o resultado é inconclusivo. Divida o intervalo em partes"))
    if limites and bordas:
        # Comparar antes de arredondar. Dois cortes distintos podem cair no mesmo
        # número de máquina. Repetir a quadratura não recupera essa largura.
        pontos = sorted(bordas | {p for p in limites if p.is_finite})
        for e, d in zip(pontos, pontos[1:]):
            if (d - e).is_zero:
                continue
            escala = max(1, abs(_para_mp(e, "integral")), abs(_para_mp(d, "integral")))
            if _para_mp(d - e, "integral") <= mpmath.eps * escala / _FOLGA_EXIBIDA:
                raise _Inconclusivo(diz("calculo.resultado_integral_inconclusivo_porque_cortes", "o resultado da integral é inconclusivo porque os cortes estão próximos demais"))
    if not funcoes:
        return sorted(cortes, reverse=a > b)
    if mpmath.isinf(lo) or mpmath.isinf(hi):
        raio = max(_raio_da_reta(corpo, variavel, amb, locais),
                   2 * max((abs(x) for x in [lo, hi, *cortes] if mpmath.isfinite(x)), default=0) + 10)
        lo, hi = max(lo, -raio), min(hi, raio)
    pontos = [lo, *sorted(cortes), hi]
    try:
        for _ in range(4):
            novos = []
            for fg in funcoes:
                for p, q in zip(pontos, pontos[1:]):
                    xs = [p + (q - p) * k / _AMOSTRAS_RAMO for k in range(_AMOSTRAS_RAMO + 1)]
                    ys = [fg(x) for x in xs]
                    novos.extend(_extremos_que_trocam(fg, xs, ys))
                    for k in range(_AMOSTRAS_RAMO):
                        e, d, ye, yd = xs[k], xs[k + 1], ys[k], ys[k + 1]
                        if ye == 0 or yd == 0 or (ye > 0) == (yd > 0):
                            if ye == 0 and 0 < k and (yd != 0 or ys[k - 1] != 0):  # no meio de um trecho todo zero (a meia onda cortada) não há troca
                                novos.append(e)
                            continue
                        for _ in range(140):  # bisseção até o fim da precisão de trabalho
                            m = (e + d) / 2
                            if m in (e, d):
                                break
                            ym = fg(m)
                            if ym == 0:
                                e = d = m
                                break
                            if (ym > 0) == (ye > 0):
                                e, ye = m, ym
                            else:
                                d = m
                        novos.append((e + d) / 2)
            aceitos = []
            for x in sorted(novos):
                if lo < x < hi and all(abs(x - y) > mpmath.eps * 16 * (abs(y) + 1) for y in pontos + aceitos):
                    aceitos.append(x)
            if not aceitos:
                break
            pontos = sorted(pontos + aceitos)
            if len(pontos) > _MAX_DIVISAS + 2:
                raise _Inconclusivo(diz("calculo.ha_trocas_ramo_demais_resultado", "há trocas de ramo demais e o resultado é inconclusivo. Divida o intervalo em partes"))
    except _Inconclusivo:
        raise
    except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        raise _Inconclusivo(diz("calculo.resultado_integral_inconclusivo_porque_possivel_2", "o resultado da integral é inconclusivo porque não foi possível conferir uma "
                            "mudança de ramo")) from None
    internos = pontos[1:-1]
    return internos if a < b else internos[::-1]


_MAX_CENTROS = 48
_MAX_NOS_CENTROS = 2000
_MAX_SOMAS_LIDAS = 16
_ESTREITO = 100  # pico estreito: a escala dele cabe 100 vezes no intervalo


def _tem_especial(no) -> bool:
    if isinstance(no, L.Chamada) and nome_oficial(no.nome) in FUNCOES_ESPECIAIS - {"se", "if"}:
        return True
    if dataclasses.is_dataclass(no):
        for campo in dataclasses.fields(no):
            valor = getattr(no, campo.name)
            for filho in (valor if isinstance(valor, tuple) else (valor,)):
                if dataclasses.is_dataclass(filho) and _tem_especial(filho):
                    return True
    return False


def _pedacos_simbolicos(no, avaliar, t, saida: list) -> None:
    """Os pedaços da expressão que têm forma simbólica em x (auditoria 5, C02). A expressão inteira vem primeiro; se
    ela não tem forma simbólica (um se, cuja condição não se decide com x simbólico), cada ramo e cada lado da
    condição é lido em separado. Σ, integral interna e companhia ficam de fora: as variáveis delas não são a da
    integral."""
    if isinstance(no, L.Chamada) and nome_oficial(no.nome) in FUNCOES_ESPECIAIS - {"se", "if"}:
        return
    if not (isinstance(no, L.Chamada) and nome_oficial(no.nome) in ("se", "if")):
        try:
            v = avaliar(no)
        except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError,
                NotImplementedError, RecursionError):
            v = None
        if isinstance(v, sp.Expr):
            if v.has(t):
                saida.append(v)
            return
    if dataclasses.is_dataclass(no):
        for campo in dataclasses.fields(no):
            valor = getattr(no, campo.name)
            for filho in (valor if isinstance(valor, tuple) else (valor,)):
                if dataclasses.is_dataclass(filho):
                    _pedacos_simbolicos(filho, avaliar, t, saida)


def _centros_de_picos(corpo, variavel: str, dims_x: tuple, amb, locais: dict, a, b, origem=0) -> list:
    """Onde um pico estreito pode morar, lido da expressão (auditoria 4, B03). A expressão é montada com x simbólico;
    cada pedaço dela que é polinômio de grau 1 ou 2 em x dá um centro e uma escala: k·(x − c) dá c e 1/|k|, e
    k·(x − c)^2 + m dá o vértice c e 1/sqrt(|k|). Em exp(−((x − 1/3)/0,001)^2) sai c = 1/3 e escala 0,001. Voltam
    o centro e os pontos a 1, 10, 100 e 1000 escalas dele que caem entre os limites: a quadratura de cada trecho
    aperta os pontos nas pontas e enxerga o pico. Os ramos de um se são lidos um a um (auditoria 5, C02).

    O teto de pontos é dividido por prioridade (auditoria 5, C03): primeiro os centros, do pico mais estreito ao mais
    largo, depois os pontos a 1, 10, 100 e 1000 escalas, até encher. Se só os centros dos picos estreitos já passam
    do teto, a integral não se confirma e é recusada como inconclusiva; antes, o excesso descartava todos os pontos
    e sete picos juntos davam 0."""
    lo, hi = (a, b) if a < b else (b, a)
    chave, guardado = (corpo, amb, locais, dims_x), getattr(_relogio, "picos", None)
    if guardado and not origem and all(x is y for x, y in zip(chave[:3], guardado[0])) and dims_x == guardado[0][3]:
        lidos = guardado[1]  # _na_escala acabou de ler esta mesma expressão
    else:
        lidos = _ler_picos(corpo, variavel, dims_x, amb, locais, origem)
    if lidos is None:
        return []
    picos, outras, t = lidos
    ordem = sorted(picos.items(), key=lambda par: par[1])  # do mais estreito ao mais largo
    estreitos = [c for c, e in ordem if lo < c < hi and e * _ESTREITO < hi - lo]
    if len(estreitos) > _MAX_CENTROS:
        raise _Inconclusivo(diz("calculo.nao_integral_confirmou_ha_picos", "a integral não se confirmou: há picos estreitos demais para conferir de uma vez, e o "
                            "resultado é inconclusivo; divida o intervalo em partes"))
    escolhidos: list = []

    def por(p):
        if lo < p < hi and len(escolhidos) < _MAX_CENTROS \
                and all(abs(p - y) > mpmath.eps * 16 * (abs(p) + 1) for y in escolhidos):
            escolhidos.append(p)

    for c, _ in ordem:
        por(c)
    for c in _raizes_das_somas(outras, t, lo, hi):
        por(c)  # o centro de um pico como 1/cosh((x^3 − 0,2)/0,0001): a soma de dentro passa por zero ali
    for m in (1, 10, 100, 1000):
        for c, e in ordem:
            if e * _ESTREITO < hi - lo:  # um pico largo a quadratura já enxerga: os pontos ao lado só custam
                por(c - m * e)
                por(c + m * e)
    return sorted(escolhidos)


def _ler_picos(corpo, variavel: str, dims_x: tuple, amb, locais: dict, origem=0) -> tuple | None:
    """({centro: escala}, as somas que não são polinômio de grau 1 ou 2, o x simbólico), ou None se a expressão não se deixa ler."""
    t = sp.Dummy("x", real=True)

    def avaliar(no):
        return _FuncaoNumerica(no, variavel, dims_x, amb, locais, "integral").grandeza(t + origem).valor

    exprs: list = []
    _pedacos_simbolicos(corpo, avaliar, t, exprs)
    picos = {}
    outras: list = []  # somas com x que não são polinômio de grau 1 ou 2: x^3 − 0,1, exp(x) − 1,5
    try:
        nos = 0
        for expr in exprs:
            for s in sp.preorder_traversal(expr):
                nos += 1
                if nos > _MAX_NOS_CENTROS:
                    break
                if not isinstance(s, sp.Expr) or s == t or not s.has(t):
                    continue
                if not s.is_polynomial(t) or any(p.exp.is_Integer and p.exp > 200 and isinstance(p.base, sp.Add) and p.base.has(t) for p in s.atoms(sp.Pow)):
                    # (4x(1−x))^(10^5) é polinômio, mas aberto teria cem mil termos: encheria a memória
                    if isinstance(s, sp.Add) and s not in outras and len(outras) < _MAX_SOMAS_LIDAS:
                        outras.append(s)
                    continue
                coefs = sp.Poly(s, t).all_coeffs()
                reais = len(coefs) >= 2 and all(c.is_number and c.is_real for c in coefs)
                if len(coefs) not in (2, 3) or not reais:
                    if isinstance(s, sp.Add) and s not in outras and len(outras) < _MAX_SOMAS_LIDAS:
                        outras.append(s)
                    if reais and len(coefs) - 1 <= _GRAU_MAXIMO_LIDO:
                        for centro, escala in _pontos_do_polinomio(coefs):
                            _guardar_pico(picos, centro, escala)
                    continue
                ca, cb = (mpmath.mpf(sp.Float(c, _dps())._mpf_) for c in coefs[:2])
                if ca == 0:
                    continue
                if len(coefs) == 2:
                    centro, escala = -cb / ca, 1 / abs(ca)
                else:
                    centro, escala = -cb / (2 * ca), 1 / mpmath.sqrt(abs(ca))
                _guardar_pico(picos, centro, escala)
                # Na raiz dupla, já guardamos o vértice. Testar o discriminante
                # antes de arredondar evita criar duas raízes fictícias longe da origem.
                if len(coefs) == 3 and (coefs[1] ** 2 - 4 * coefs[0] * coefs[2]).is_zero is not True:
                    # as raízes da quadrática também: em exp(−((x^2 − 1/3)/0,0001)^2) o pico mora em x = √(1/3), e o
                    # vértice, em 0, fica fora do intervalo (auditoria 6, D02)
                    for raiz, escala_raiz in _pontos_do_polinomio(coefs):
                        _guardar_pico(picos, raiz, escala_raiz)
    except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError,
            NotImplementedError, sp.PolynomialError, RecursionError):
        return None
    return picos, outras, t


_GRAU_MAXIMO_LIDO = 12  # polinômios de grau maior só entram pela amostragem das somas


def _guardar_pico(picos: dict, centro, escala) -> None:
    """Junta o ponto aos já lidos; um ponto que coincide com outro (a raiz dupla de (x − c)^2 e o vértice c) fica
    com a menor escala dos dois e com a posição que chegou primeiro."""
    for c in picos:
        # A distância relevante é local. Mudar a origem não aproxima dois picos.
        if abs(c - centro) <= _FOLGA_EXIBIDA * min(1, escala, picos[c]):
            picos[c] = min(picos[c], escala)
            return
    picos[centro] = escala


def _pontos_do_polinomio(coefs: list) -> list:
    """As raízes reais e os pontos críticos de um polinômio p de coeficientes numéricos (auditoria 6, D02), cada um
    com a escala do pico que ele pode carregar quando p está dentro de uma função que concentra valores perto de
    zero (exp(−p^2), 1/cosh(p)): numa raiz simples, 1/|p'|; num ponto crítico, 1/sqrt(|p''|/2). Leitura de apoio:
    qualquer falha só deixa de dar pontos."""
    try:
        cs = [mpmath.mpf(sp.Float(c, _dps())._mpf_) for c in coefs]
        while cs and cs[0] == 0:
            cs = cs[1:]
        if len(cs) < 2:
            return []
        grau = len(cs) - 1
        d1 = [c * (grau - k) for k, c in enumerate(cs[:-1])]
        d2 = [c * (grau - 1 - k) for k, c in enumerate(d1[:-1])]

        def reais(p):
            if len(p) < 2:
                return []
            if len(p) == 2:
                return [-p[1] / p[0]]
            try:
                raizes = mpmath.polyroots(p, maxsteps=200, extraprec=2 * mpmath.mp.prec)
            except Exception:  # noqa: BLE001 - raiz múltipla pode não convergir: o ponto crítico ainda a acha
                return []
            return [mpmath.re(r) for r in raizes if abs(mpmath.im(r)) <= mpmath.mpf(10) ** -15 * (1 + abs(r))]

        pontos = []
        for r in reais(cs):
            inclinacao = abs(mpmath.polyval(d1, r))
            if inclinacao > 0:
                pontos.append((r, 1 / inclinacao))
        for c in reais(d1):
            curvatura = abs(mpmath.polyval(d2, c)) if d2 else mpmath.mpf(0)
            if curvatura > 0:
                pontos.append((c, 1 / mpmath.sqrt(curvatura / 2)))
        return pontos
    except Exception:  # noqa: BLE001 - leitura de apoio: o polyroots falha de muitos jeitos (sem convergir)
        return []


def _raizes_das_somas(somas: list, t, lo, hi) -> list:
    """Onde cada soma com x troca de sinal entre lo e hi (auditoria 5, princípio): num pico estreito, a conta de
    dentro passa por zero no centro dele, mesmo quando não é polinômio (x^3 − 0,2 em 1/cosh((x^3 − 0,2)/0,0001), ou
    exp(x) − 1,5). A soma vira função do mpmath, é amostrada em 65 pontos e a bisseção acha cada troca. Uma divisa no
    centro basta: a quadratura aperta os pontos nas pontas de cada trecho e enxerga o pico dos dois lados. Leitura de
    apoio: qualquer falha da soma (não real, não converte) só deixa de dar pontos."""
    raizes = []
    for g in somas:
        try:
            fg = sp.lambdify(t, g, "mpmath")
            xs = [lo + (hi - lo) * k / _AMOSTRAS_RAMO for k in range(_AMOSTRAS_RAMO + 1)]
            ys = [mpmath.mpf(fg(x)) for x in xs]
            if not all(mpmath.isfinite(y) for y in ys):
                continue
            for k in range(_AMOSTRAS_RAMO):
                e, d, ye, yd = xs[k], xs[k + 1], ys[k], ys[k + 1]
                if ye == 0 or yd == 0 or (ye > 0) == (yd > 0):
                    if ye == 0 and k > 0:
                        raizes.append(e)
                    continue
                for _ in range(140):
                    m = (e + d) / 2
                    if m in (e, d):
                        break
                    ym = mpmath.mpf(fg(m))
                    if ym == 0:
                        e = d = m
                        break
                    if (ym > 0) == (ye > 0):
                        e, ye = m, ym
                    else:
                        d = m
                raizes.append((e + d) / 2)
        except Exception:  # noqa: BLE001 - leitura de apoio: o lambdify e o mpmath falham de muitos jeitos
            continue
    return raizes


_AMOSTRAS_QUINA = 256  # pontos da busca por quina ou salto no intervalo
_MAX_QUINAS = 8


_PONTOS_DE_CONFERIR = ("0.0731", "0.2113", "0.3779", "0.5", "0.618", "0.7887", "0.9269")


class _SemFormaRapida(Exception):
    """A expressão, ou este ponto dela, fica com o avaliador da folha."""


def _eh_se(no) -> bool:
    return isinstance(no, L.Chamada) and no.nome in ("se", "if")


MAX_NOS_ABERTOS = 3000
SO_RUIDO = mpmath.mpf(10) ** -25  # diante do maior valor da função


def _tem_ramo(no, amb, fundo=0) -> bool:
    """Há um se, um abs, um max, uma parte inteira... dentro de alguma função da folha usada aqui?"""
    for n in _nos(no):
        if isinstance(n, L.Chamada):
            definida = amb.nomes.get(n.nome)
            if definida is None:
                if fundo and nome_oficial(n.nome) in _RAMOS | {"se", "if", "floor", "ceil", "sqrt", "root"}:
                    return True
            elif isinstance(definida[1], _Funcao) and fundo < 20 and _tem_ramo(definida[1].expr, definida[1].ambiente, fundo + 1):
                return True
    return False


_ARCOS = {"asin", "acos", "asec", "acsc"}


def _recusar_na_borda(no, variavel: str, amb, locais: dict) -> None:
    """Dois pontos em que a regra de derivar dá um número que não é o da derivada: a borda do arco seno e do arco cosseno, onde a função só existe de um lado e a regra faz 0 vezes
    infinito, e a potência de base zero dentro da integral, que vale 1 num ponto só e não muda a área."""
    try:
        aberto, amb_aberto = _abrir_funcoes(no.args[0], variavel, amb, locais, com_derivada=True)
    except _SemFormaRapida:  # com uma integral ou um somatório dentro, olha-se o que está escrito
        aberto, amb_aberto = no.args[0], amb
    nos = list(_nos(aberto))
    if any(isinstance(n, L.Chamada) and n.nome == "integral" and any(isinstance(p, L.Operacao) and p.op == "^" and _e_zero(p.esq) and not isinstance(p.dir, L.Numero) for p in _nos(n.args[:1]))
           for n in nos):
        raise ErroDeCalculo(diz("calculo.base_zero_na_integral", "a integral tem uma potência de base zero, e a derivada dela não se confirma. Tire essa potência da integral"))
    arcos = [n for n in nos if isinstance(n, L.Chamada) and nome_oficial(n.nome) in _ARCOS and len(n.args) == 1 and L.Nome(variavel) in list(_nos(n.args[0]))]
    if not arcos:
        return
    x0 = _limite(no.args[2], amb, locais)
    for n in arcos:
        try:
            v = avaliar_grandeza(n.args[0], amb_aberto, {**locais, variavel: x0}).valor
        except (Aviso, ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
            continue
        if abs(v) == 1:
            raise ErroDeCalculo(diz("calculo.derivada_na_borda", "o ponto está na borda do arco seno ou do arco cosseno, que só existe de um lado dele. Peça a derivada num ponto de dentro"))


def _e_zero(no) -> bool:
    while isinstance(no, L.Parenteses):
        no = no.expr
    return isinstance(no, L.Numero) and no.valor == 0


def _abrir_funcoes(corpo, variavel: str, amb, locais: dict, com_derivada: bool = False) -> tuple:
    """(corpo, ambiente) com cada v(t) trocado pela conta de v. Os cortes e a forma rápida só enxergavam o `se` escrito na própria integral: com
    v(t) := se(t < 3; 12; 0), a conta ia ponto a ponto pelo avaliador, e levava dez vezes mais. Os nomes que a função guardou ganham um apelido, porque a
    folha pode ter mudado o valor deles depois. Na dúvida, o corpo fica como está. O valor continua sendo o do corpo escrito, que confere a forma rápida."""
    if not com_derivada and not _tem_ramo(corpo, amb):
        return corpo, amb
    novo, restam, apelidos, ligadas = amb.copia(), MAX_NOS_ABERTOS, {}, 0

    def abrir(no, de, trocas: dict, dentro: bool, fundo: int):
        nonlocal restam, ligadas
        if isinstance(no, tuple):
            return tuple(abrir(x, de, trocas, dentro, fundo) for x in no)
        if not dataclasses.is_dataclass(no):
            return no
        restam -= 1
        if restam < 0 or fundo > 20:
            raise _SemFormaRapida
        if isinstance(no, L.Nome):
            return trocas[no.nome] if no.nome in trocas else dataclasses.replace(no, nome=apelido(no.nome, de)) if dentro else no
        if isinstance(no, L.Chamada):
            definida = de.nomes.get(no.nome)
            if com_derivada and definida is None and no.nome == "derivada" and len(no.args) == 3 and isinstance(no.args[1], L.Nome):  # a variável dela é só dela
                ligadas += 1
                y = L.Nome(f"{no.args[1].nome}\x02{ligadas}")
                return L.Chamada("derivada", (abrir(no.args[0], de, {**trocas, no.args[1].nome: y}, dentro, fundo), y, abrir(no.args[2], de, trocas, dentro, fundo)))
            if definida is None and nome_oficial(no.nome) in FUNCOES_ESPECIAIS - {"se", "if"}:
                raise _SemFormaRapida  # a variável do Σ e a da integral de dentro podem ter o mesmo nome
            args = tuple(abrir(x, de, trocas, dentro, fundo) for x in no.args)
            if definida is not None and isinstance(definida[1], _Funcao):
                g = definida[1]
                if g.forma is not None or len(args) != len(g.params):
                    raise _SemFormaRapida
                return L.Parenteses(abrir(g.expr, g.ambiente, dict(zip(g.params, map(L.Parenteses, args))), True, fundo + 1))
            return L.Chamada(apelido(no.nome, de) if dentro else no.nome, args)
        return dataclasses.replace(no, **{c.name: abrir(getattr(no, c.name), de, trocas, dentro, fundo) for c in dataclasses.fields(no)})

    def apelido(nome: str, de) -> str:
        if nome not in de.nomes:
            if nome in amb.nomes or nome in (locais or {}) or nome == variavel:
                raise _SemFormaRapida  # π dentro da função, e um π que a folha definiu depois
            return nome
        chave = id(de), nome
        if chave not in apelidos:
            apelidos[chave] = f"{nome}\x01{len(apelidos)}"
            for onde in ("nomes", "exprs", "originais"):
                if nome in getattr(de, onde):
                    getattr(novo, onde)[apelidos[chave]] = getattr(de, onde)[nome]
        return apelidos[chave]
    try:
        return abrir(corpo, amb, {}, False, 0), novo
    except (_SemFormaRapida, RecursionError):
        return corpo, amb


def _folha_rapida(no, f: _FuncaoNumerica) -> tuple:
    """(função do mpmath, dimensão) de uma expressão sem `se`, montada pelo próprio avaliador com x simbólico."""
    t = sp.Dummy("x", real=True)
    g = _FuncaoNumerica(no, f.variavel, f.dims_x, f.aberto[1], f.locais, f.onde)
    q = g.grandeza(t + f.origem)
    if not isinstance(q.valor, sp.Expr) or not q.valor.free_symbols <= {t} or q.valor.has(sp.Piecewise):
        raise _SemFormaRapida
    fn = sp.lambdify(t, q.valor, "mpmath")
    if not q.valor.has(sp.Max, sp.Min):
        return fn, q

    def com_int(x):
        v = fn(x)
        return mpmath.mpf(v) if isinstance(v, int) else v  # max(sen; 0) devolve o 0 do Python na meia onda em que nada passa
    return com_int, q


class _PorRamos:
    """O `se` como escolha entre formas rápidas. Só avalia o ramo que vale, como a folha. Perto da troca de ramo quem
    decide é o avaliador da folha, com o limite exato, e cada caminho novo pela árvore é conferido com ele em três
    pontos antes de ser aceito: um ramo estreito não aparece nos pontos de conferência gerais."""
    PERTO = mpmath.mpf(10) ** -20  # a mesma concordância das outras formas rápidas
    BORDA = mpmath.mpf(10) ** -32  # relativa: mais perto que isto da troca de ramo, decide o avaliador
    BORDA_APROXIMADA = mpmath.mpf(10) ** -27  # o mesmo, quando a condição leva um valor de 30 algarismos
    CONFERIR = 3

    def __init__(self, f: _FuncaoNumerica):
        if "se" in f.amb.nomes or "if" in f.amb.nomes:
            raise _SemFormaRapida
        self.f, self.caminho, self.conferidos = f, [], {}
        self.aproximada = False
        self.valor = self._valor(f.aberto[0])[0]

    def __call__(self, t):
        self.caminho.clear()
        v = self.valor(t)
        chave = tuple(self.caminho)
        vezes = self.conferidos.get(chave, 0)
        if vezes < self.CONFERIR:
            certo = _para_mp(self.f.grandeza(sp.Float(t, _dps())).valor, self.f.onde)
            if isinstance(v, mpmath.mpf) and max(abs(v), abs(certo)) < SO_RUIDO * self.f.maior:
                return certo
            if not isinstance(v, mpmath.mpf) or abs(v - certo) > self.PERTO * abs(certo):
                self.valor = self._recusar
                raise _SemFormaRapida
            self.conferidos[chave] = vezes + 1
        return v

    @staticmethod
    def _recusar(_t):
        raise _SemFormaRapida

    def _valor(self, no) -> tuple:
        if not any(_eh_se(n) for n in _nos(no)):
            fn, q = _folha_rapida(no, self.f)
            self.aproximada = self.aproximada or q.valor.has(sp.Float)
            if q.avisos or q.absoluta:  # o aviso da região e a temperatura escrita em °C ficam com o avaliador
                raise _SemFormaRapida
            if not q.valor.free_symbols:  # o lambdify devolve int para um ramo constante
                with mpmath.workdps(2 * dps_numerico()):
                    constante = _para_mp(q.valor, self.f.onde)
                return lambda t: +constante, q.dims
            return fn, q.dims
        if isinstance(no, L.Parenteses):
            return self._valor(no.expr)
        if isinstance(no, L.Oposto):
            fn, dims = self._valor(no.arg)
            return lambda t: -fn(t), dims
        if _eh_se(no) and len(no.args) == 3:
            condicao = self._condicao(no.args[0])
            (sim, dims), (nao, outras) = self._valor(no.args[1]), self._valor(no.args[2])
            if dims != outras:  # a folha reclama só quando a unidade muda de fato de um ponto para outro
                raise _SemFormaRapida

            def escolher(t):
                vale = condicao(t)
                self.caminho.append(vale)
                return sim(t) if vale else nao(t)
            return escolher, dims
        if isinstance(no, L.Operacao) and no.op in ("+", "-", "*", "/"):
            (a, da), (b, db) = self._valor(no.esq), self._valor(no.dir)
            if no.op in ("+", "-"):
                if da != db:
                    raise _SemFormaRapida
                return (lambda t: a(t) + b(t)) if no.op == "+" else (lambda t: a(t) - b(t)), da
            if no.op == "*":
                return lambda t: a(t) * b(t), tuple(x + y for x, y in zip(da, db))
            return lambda t: a(t) / b(t), tuple(x - y for x, y in zip(da, db))
        if isinstance(no, L.Operacao) and no.op == "^" and (n := _fracao(no.dir)) is not None and n.denominator == 1 and 0 < n <= 12:
            (a, da), n = self._valor(no.esq), int(n)
            return lambda t: a(t) ** n, tuple(x * n for x in da)
        if isinstance(no, L.Chamada) and no.nome not in self.f.aberto[1].nomes and (oficial := nome_oficial(no.nome)) in ("abs", "max", "min") and no.args:
            partes = [self._valor(x) for x in no.args]
            if any(d != partes[0][1] for _fn, d in partes) or oficial == "abs" and len(partes) != 1 or oficial != "abs" and len(partes) < 2:
                raise _SemFormaRapida
            escolha, fns = {"abs": lambda v: abs(v[0]), "max": max, "min": min}[oficial], [fn for fn, _d in partes]
            return lambda t: escolha([fn(t) for fn in fns]), partes[0][1]
        raise _SemFormaRapida

    def _condicao(self, no):
        if isinstance(no, L.Parenteses):
            return self._condicao(no.expr)
        if isinstance(no, L.Nao):
            c = self._condicao(no.arg)
            return lambda t: not c(t)
        if isinstance(no, L.Operacao) and no.op in L.LOGICOS:
            a, b = self._condicao(no.esq), self._condicao(no.dir)
            return {"e": lambda t: a(t) and b(t), "ou": lambda t: a(t) or b(t), "xor": lambda t: a(t) != b(t)}[no.op]
        if not (isinstance(no, L.Operacao) and no.op in ("<", ">", "<=", ">=")):
            raise _SemFormaRapida
        self.aproximada = False
        (a, da), (b, db) = self._valor(no.esq), self._valor(no.dir)
        if da != db:
            raise _SemFormaRapida
        maior = no.op in (">", ">=")
        borda = self.BORDA_APROXIMADA if self.aproximada else self.BORDA

        def comparar(t):
            x, y = a(t), b(t)
            if not (isinstance(x, mpmath.mpf) and isinstance(y, mpmath.mpf)):
                raise _SemFormaRapida
            if not abs(x - y) > borda * max(abs(x), abs(y)):
                raise _SemFormaRapida
            return x > y if maior else x < y
        return comparar


def _forma_rapida(f: _FuncaoNumerica, a, b) -> None:
    """Acelera a integral (auditoria 5, custo da conferência): a expressão montada com x simbólico vira função do
    mpmath (sp.lambdify), que custa uma fração da avaliação de sempre. Ela só é usada se der o mesmo número que a
    avaliação de sempre, a 10^-20 (a forma simbólica guarda as frações com 30 algarismos), em 7 pontos entre os
    limites; e cada ponto em que ela não dá número real e finito volta à avaliação de sempre, que dá o erro certo.
    O `se` vira uma escolha de ramo entre formas rápidas (_PorRamos). Σ, integral interna e o resto sem forma
    simbólica seguem pelo caminho de sempre."""
    if _tem_especial(f.corpo) or not (mpmath.isfinite(a) and mpmath.isfinite(b)) or a == b:
        return
    try:
        rapida = _PorRamos(f) if any(_eh_se(no) for no in _nos(f.aberto[0])) else _folha_rapida(f.aberto[0], f)[0]
        pares = []
        for fracao in _PONTOS_DE_CONFERIR:
            x = a + (b - a) * mpmath.mpf(fracao)
            try:
                lenta = f(x)
            except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
                continue
            try:
                r = rapida(x)
            except _SemFormaRapida:  # o meio do período é o próprio corte do se: ali quem responde é o avaliador
                continue
            if not isinstance(r, mpmath.mpf):
                return
            pares.append((r, lenta))
        # num zero da função os dois lados são só ruído, e o ponto não diz nada
        nada = SO_RUIDO * max((abs(lenta) for _r, lenta in pares), default=0)
        # num pico estreito quase todo ponto é pequeno, e o pequeno em que as duas concordam conta
        iguais = [abs(r - lenta) <= mpmath.mpf(10) ** -20 * abs(lenta) for r, lenta in pares]
        if sum(iguais) >= 4 and all(igual or max(abs(r), abs(lenta)) < nada for igual, (r, lenta) in zip(iguais, pares)):
            f.rapida = rapida
    except Exception:  # noqa: BLE001 - só acelera: qualquer falha deixa o caminho de sempre
        return


_AUREA = (3 - mpmath.sqrt(5)) / 2  # 0,381966...: o corte do segundo cálculo, longe dos pontos do primeiro


def _integral_deslocada(f, pontos):
    """Refaz a leitura em u = x − origem. Reaproveita também cortes numéricos da busca de quinas,
    mas a posição dos picos e das condições é procurada de novo. Se há infinito, separa as caudas."""
    a, b = pontos[0], pontos[-1]
    finita = mpmath.isfinite(a) and mpmath.isfinite(b)
    if finita:
        origem = (a + b) / 2 or (b - a) / 4
        if getattr(f, "escalada", False):
            # do meio de um trecho de 10^59, o x perto de 1 perde todos os algarismos: desloca-se só um pouco a partir da ponta mais perto de zero
            perto, longe = (a, b) if abs(a) <= abs(b) else (b, a)
            passo = min([mpmath.mpf(1), *(abs(p - perto) for p in pontos[1:-1] if p != perto)])  # com a área em várias escalas, na proporção da menor
            origem = perto + mpmath.sign(longe - perto) * _AUREA * passo if a * b >= 0 else _AUREA
            if a * b > 0 and abs(perto) < 1:  # de 10^-56 a 10^16 em 1/x^2: na proporção da ponta, que continua do mesmo lado do zero
                origem = perto * (1 - _AUREA)
    else:
        origem = a if mpmath.isfinite(a) else b if mpmath.isfinite(b) else mpmath.mpf(0)
    # a origem que entra na expressão é exata; a das pontas tem de ser a mesma, senão x passa um pouco da ponta, e a raiz dele vira imaginária
    exata = sp.Rational(sp.Float(origem, _dps()))
    origem = mpmath.mpf(int(exata.p)) / int(exata.q)
    # Preservar as pontas fechadas. Arredondar -1 - 2/3 para fora
    # do intervalo tornava a raiz do semicírculo imaginária na conferência.
    with mpmath.extradps(8):
        u, v = a - origem, b - origem
    args = f.corpo, f.variavel, f.dims_x, f.amb, f.locais
    g = _FuncaoNumerica(*args, "integral")
    g.aberto = f.aberto
    args = f.aberto[0], f.variavel, f.dims_x, f.aberto[1], f.locais
    g.origem = exata
    g.pontas = tuple(x for x in (+u, +v) if mpmath.isfinite(x))
    g.limites = u, v
    _forma_rapida(g, u if mpmath.isfinite(u) else -1, v if mpmath.isfinite(v) else 1)
    cortes = [p - origem for p in pontos[1:-1]]
    cortes.extend(_centros_de_picos(*args, u, v, g.origem))
    cortes.extend(_divisas_de_ramos(*args, u, v, g.origem))
    if not finita:
        raio = getattr(f, "raio", None) or _raio_da_reta(f.corpo, f.variavel, f.amb, f.locais)
        for w in (10, 1000, max(1000, raio)):
            cortes.extend((-w, w))
    lo, hi = sorted((u, v))
    unicos = [lo]
    for p in sorted(cortes):
        if lo < p < hi and p - unicos[-1] > mpmath.eps * 16 * ((0 if getattr(f, "escalada", False) else 1) + abs(p)):
            unicos.append(p)
    unicos.append(hi)
    return g, unicos if u < v else unicos[::-1]


def _apurar(f, pontos: list, valor):
    """A quadratura do mpmath para pelo erro absoluto: numa área de 10^-40, ela parava com 12 algarismos certos. Se a área já
    aceita é pequena assim, os algarismos que faltam vêm da mesma quadratura com o integrando perto de 1."""
    largura = abs(pontos[-1] - pontos[0])
    if not valor or not mpmath.isfinite(largura) or not 0 < f.maior * largura < mpmath.mpf("1e-10"):
        return valor
    e = -mpmath.frexp(f.maior)[1]
    apurado, erro = mpmath.quad(lambda x: mpmath.ldexp(f(x), e), pontos, error=True)
    apurado, erro = mpmath.ldexp(apurado, -e), mpmath.ldexp(erro, -e)
    if not (mpmath.isfinite(apurado) and erro <= _FOLGA_EXIBIDA * abs(apurado)):
        return valor
    _erro_integral.valor = mpmath.nstr(erro, 5)
    return apurado


MAIOR_ESCALA = 5000  # potência de 2


def _expoente_da_escala(f, pontos: list) -> int:
    """O tamanho da área, como potência de 2, se ela é muito menor ou muito maior que 1; senão, zero, e a quadratura é a de sempre."""
    maior = mpmath.mpf(0)
    for p, q in zip(pontos, pontos[1:]):
        for t in (mpmath.mpf("0.1127"), mpmath.mpf("0.5"), mpmath.mpf("0.8873")):
            if mpmath.isinf(p) and mpmath.isinf(q):
                x = 2 * t - 1
            elif mpmath.isinf(q):
                x = p + mpmath.sign(q) * t / (1 - t)
            elif mpmath.isinf(p):
                x = q + mpmath.sign(p) * t / (1 - t)
            else:
                x = p + (q - p) * t
            try:
                maior = max(maior, abs(f(x)))
            except (ErroDeCalculo, ArithmeticError, ValueError):
                pass
    maior = max(maior, getattr(f, "maior", 0))
    largura = abs(pontos[-1] - pontos[0])
    area = maior * (largura if mpmath.isfinite(largura) else 1)
    if not area or not mpmath.isfinite(area) or mpmath.mpf("1e-8") <= area <= mpmath.mpf("1e8"):
        return 0
    e = int(mpmath.frexp(area)[1])
    return e if abs(e) <= MAIOR_ESCALA else 0  # a cauda em 10^-40000000 não tem forma que a quadratura siga: ela só gastaria o tempo


def _quad_com_caudas(f, pontos: list) -> tuple:
    """Com pontos muito longe de 1, a cauda depois do último, q, é medida em q: x = q·v, com v de 1 a ∞. E cada trecho para pelo erro dele."""
    e = _expoente_por_trecho(f, pontos, [None] * (len(pontos) - 1))
    total, erro = mpmath.mpf(0), mpmath.mpf(0)
    for p, q in zip(pontos, pontos[1:]):
        ponta, infinita = (p, q) if mpmath.isinf(q) else (q, p)
        if mpmath.isinf(infinita) and mpmath.isfinite(ponta) and abs(ponta) > 1000 and ponta * infinita > 0:
            sentido = 1 if infinita == q else -1
            v, r = mpmath.quad(lambda u: mpmath.ldexp(f(ponta * u) * abs(ponta), -e), [1, mpmath.inf], error=True)
            v *= sentido * mpmath.sign(infinita)
        else:
            v, r = mpmath.quad(lambda x: mpmath.ldexp(f(x), -e), [p, q], error=True)
        total, erro = total + v, erro + r
    return mpmath.ldexp(total, e), mpmath.ldexp(erro, e)


MUITAS_DECADAS = mpmath.mpf("1e6")  # um trecho tantas vezes mais largo que o vizinho atravessa décadas demais para uma medida só


def _degraus_em_decadas(pontos: list) -> list | None:
    """[(centro, passo, S)] de cada trecho que atravessa décadas demais, com x = centro + passo·e^s e s de 0 a S; None nos outros. O trecho se mede a partir do
    vizinho curto, onde a função acaba de mudar: de 500 a 10^59, as décadas contam-se a partir de 500. Devolve None se não há trecho assim."""
    larguras = [q - p for p, q in zip(pontos, pontos[1:])]
    saida: list = []
    for i, (p, q, h) in enumerate(zip(pontos, pontos[1:], larguras)):
        feito = None
        if mpmath.isfinite(h):
            antes = abs(larguras[i - 1]) if i and mpmath.isfinite(larguras[i - 1]) else None
            depois = abs(larguras[i + 1]) if i + 1 < len(larguras) and mpmath.isfinite(larguras[i + 1]) else None
            # na ponta, as décadas contam-se do próprio x; a partir de zero, de 1, que é onde a escala põe a área
            if not i and p * h >= 0:
                antes = abs(p) or mpmath.mpf(1)
            if i + 1 == len(larguras) and q * h <= 0:
                depois = abs(q) or mpmath.mpf(1)
            curto = min((x for x in (antes, depois) if x is not None), default=None)
            propria = not i and p * h > 0 and curto == antes or i + 1 == len(larguras) and q * h < 0 and curto == depois
            # a escala põe a área perto de 1: só é longo o trecho que passa muito disso, e dois cortes quase iguais no pico não alongam o vizinho
            if curto and abs(h) > MUITAS_DECADAS * (curto if propria else max(curto, 1)):
                sentido = mpmath.sign(h)
                if curto == antes:
                    feito = p - sentido * antes, sentido * antes, mpmath.log((abs(h) + antes) / antes)
                else:
                    feito = q + sentido * depois, -sentido * depois, mpmath.log((abs(h) + depois) / depois)
        saida.append(feito)
    return saida if any(saida) else None


def _area_por_trecho(f, pontos: list, degraus: list):
    """O tamanho da área: a maior altura × largura entre os trechos, cada altura no lugar dela. Com a altura do pico e a largura toda, 10^59, ou com a altura
    encostada numa raiz, qualquer erro passaria por pequeno."""
    area = mpmath.mpf(0)
    for p, q, d in zip(pontos, pontos[1:], degraus):
        for t in (mpmath.mpf("0.1127"), mpmath.mpf("0.5"), mpmath.mpf("0.8873")):
            if d:
                x, w = d[0] + d[1] * (1 + t), abs(d[1])
            elif mpmath.isinf(p) and mpmath.isinf(q):
                x, w = 2 * t - 1, mpmath.mpf(1)
            elif mpmath.isinf(p) or mpmath.isinf(q):
                x, w = (q + mpmath.sign(p) * t if mpmath.isinf(p) else p + mpmath.sign(q) * t), mpmath.mpf(1)
            else:
                x, w = p + (q - p) * t, abs(q - p)
            try:
                area = max(area, abs(f(x)) * w)
            except (ErroDeCalculo, ArithmeticError, ValueError):
                pass
    return area


def _expoente_por_trecho(f, pontos: list, degraus: list) -> int:
    """O tamanho da área, como potência de 2; zero se está perto de 1."""
    area = _area_por_trecho(f, pontos, degraus)
    if getattr(f, "escalada", False):
        f.area = max(area, getattr(f, "area", 0))
    e = int(mpmath.frexp(area)[1]) if area and mpmath.isfinite(area) and not mpmath.mpf("1e-8") <= area <= mpmath.mpf("1e8") else 0
    return e if abs(e) <= MAIOR_ESCALA else 0


def _quad_em_decadas(f, pontos: list, degraus: list) -> tuple:
    e = _expoente_por_trecho(f, pontos, degraus)
    total, erro = mpmath.mpf(0), mpmath.mpf(0)
    for p, q, d in zip(pontos, pontos[1:], degraus):
        if d is None:
            v, r = mpmath.quad(lambda x: mpmath.ldexp(f(x), -e), [p, q], error=True)
        else:
            centro, passo, fim = d
            n = max(1, int(mpmath.ceil(fim / 12)))  # e^12: perto de cinco décadas por pedaço
            v, r = mpmath.mpf(0), mpmath.mpf(0)
            for k in range(n):
                w, rw = mpmath.quad(lambda s: mpmath.ldexp(f(centro + passo * mpmath.exp(s)) * abs(passo) * mpmath.exp(s), -e), [fim * k / n, fim * (k + 1) / n], error=True)
                v, r = v + w, r + rw
            v *= mpmath.sign(q - p)
        total, erro = total + v, erro + r
    return mpmath.ldexp(total, e), mpmath.ldexp(erro, e)


def _quad(f, pontos: list) -> tuple:
    """mpmath.quad, que para por um erro fixo, com a função dividida pelo tamanho da área quando ela é muito pequena ou muito grande."""
    if getattr(f, "escalada", False):
        com_zero = [pontos[0]]
        for p, q in zip(pontos, pontos[1:]):
            com_zero += [mpmath.mpf(0), q] if p * q < 0 and mpmath.isfinite(q - p) and abs(q - p) > MUITAS_DECADAS else [q]
        if degraus := _degraus_em_decadas(com_zero):
            return _quad_em_decadas(f, com_zero, degraus)
    if getattr(f, "caudas_longas", False):
        return _quad_com_caudas(f, pontos)
    # na escala de x, o tamanho é o da área: a altura encostada numa raiz é de 10^76, e a conta, reduzida por ela, parava cedo
    e = _expoente_por_trecho(f, pontos, [None] * (len(pontos) - 1)) if getattr(f, "escalada", False) else _expoente_da_escala(f, pontos)
    if not e:
        return mpmath.quad(f, pontos, error=True)
    valor, erro = mpmath.quad(lambda x: mpmath.ldexp(f(x), -e), pontos, error=True)
    return mpmath.ldexp(valor, e), mpmath.ldexp(erro, e)


def _piso(f) -> mpmath.mpf:
    """O erro que se aceita quando a área se anula: 10⁻¹⁵, numa função perto de 1, e na proporção dela nas outras."""
    maior = getattr(f, "area", None) or getattr(f, "maior", None)  # na escala de x, a área: junto de uma raiz, a altura não diz o tamanho da conta
    proprio = maior and not mpmath.mpf("1e-8") <= maior <= mpmath.mpf("1e8") and abs(mpmath.frexp(maior)[1]) <= MAIOR_ESCALA
    return mpmath.mpf("1e-15") * (maior if proprio else 1)


def _confirmar_integral(f, pontos: list, valor) -> None:
    """Após deslocar o eixo e reler as divisas, parte os trechos na razão áurea para mudar as amostras.
    Exige concordância relativa de 10^-12, com folga do arredondamento da quadratura na escala do integrando
    vezes a largura do intervalo (o zero de ∫ sin de −1 a 1 não tem escala própria)."""
    g = f
    if isinstance(f, _FuncaoNumerica):
        g, pontos = _integral_deslocada(f, pontos)
        g.caudas_longas = getattr(f, "caudas_longas", False)
        g.escalada = getattr(f, "escalada", False)
    novos = [pontos[0]]
    for p, q in zip(pontos, pontos[1:]):
        if mpmath.isinf(p) and mpmath.isinf(q):
            meio = _AUREA
        elif mpmath.isinf(q):
            meio = p + mpmath.sign(q) * (1 + _AUREA)
        elif mpmath.isinf(p):
            meio = q + mpmath.sign(p) * (1 + _AUREA)
        else:
            meio = p + (q - p) * _AUREA
        novos += [meio, q]
    try:
        outro, _ = _quad(g, novos)
        _olhar_relogio()
    except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        outro = None
    largura = abs(pontos[-1] - pontos[0])
    ruido = f.maior * (largura if mpmath.isfinite(largura) else mpmath.mpf(1))
    if getattr(f, "escalada", False):  # com 10^44 de largura, ou com a altura encostada numa raiz, a folga aceitaria qualquer diferença
        ruido = max(getattr(f, "area", None) or 0, getattr(g, "area", None) or 0) * len(pontos) or abs(valor)
    if outro is not None and mpmath.isfinite(outro):
        _erro_integral.valor = mpmath.nstr(abs(valor - outro), 5)
        if abs(valor - outro) <= _FOLGA_EXIBIDA * max(abs(valor), abs(outro)) + mpmath.eps * 100 * ruido:
            return
        # ou os dois aparecem iguais na tela, com os 10 algarismos de sempre: a cauda de uma gaussiana em [0; 0,3]
        # vale 4,2·10^-488, os dois cálculos erram nela, e os dois (como o valor exato) aparecem como 0
        if formatar(_de_mp(valor))[0] == formatar(_de_mp(outro))[0]:
            return
        if isinstance(f, _FuncaoNumerica) and max(abs(valor), abs(outro)) <= mpmath.mpf("1e-20") * f.maior * (largura if mpmath.isfinite(largura) else 1):
            # sen(2πt) num período: um número deu 10⁻⁷⁴ e o outro 10⁻³³, os dois só arredondamento. Quem decide é a expressão exata, em _distinguir_de_zero
            if max(abs(valor), abs(outro)) <= _ruido_da_area(f, pontos)[0]:
                f.no_ruido = True
                return
    raise _Inconclusivo(diz("calculo.resultado_integral_inconclusivo_porque_duas", "o resultado da integral é inconclusivo porque as duas divisões do intervalo deram áreas "
                        "diferentes. Divida o intervalo em partes"))


NAO_SE_DISTINGUE = (diz("calculo.inconclusivo_area_positiva_negativa_anulam", "inconclusivo: a área positiva e a negativa se anulam até onde a conta alcança, e não foi possível "
                    "confirmar se o resultado é zero. Divida o intervalo onde a expressão muda de sinal"))


def _ruido_da_area(f, pontos) -> tuple:
    """(o que é só arredondamento, a área em módulo). As constantes da expressão chegam com 30 algarismos: abaixo disso, menos três de guarda, o que resta é ruído."""
    modulo = mpmath.quad(lambda x: abs(f(x)), pontos)
    return mpmath.mpf(10) ** (3 - PRECISAO) * abs(modulo), modulo


def _distinguir_de_zero(no, f, pontos: list, valor, limites):
    """O número que sobra quando as áreas se anulam pode ser só arredondamento. A escala do ruído é a área em
    módulo, não um tamanho fixo: um pulso de 10^-40 tem área em módulo de 10^-40 e fica como está. Abaixo do ruído, a
    resposta vem da expressão exata: zero provado, o valor pequeno que ela tem, ou nenhum número."""
    reserva = getattr(_relogio, "reserva", None)
    no_ruido = getattr(f, "no_ruido", False)  # as duas áreas não se confirmaram: o número da quadratura não serve de resposta
    if not reserva or reserva[0] is not no or any(isinstance(n, L.Chamada) and n.nome in NUMERICAS for n in _nos(f.corpo)):
        if no_ruido:
            raise _Inconclusivo(NAO_SE_DISTINGUE)
        return valor  # dentro de outra conta numérica
    if not no_ruido and abs(valor) > mpmath.mpf("1e-20") * f.maior:
        return valor  # longe do ruído
    ruido, modulo = _ruido_da_area(f, pontos)
    if abs(valor) > ruido or not modulo:
        return valor
    trechos = _trechos_exatos(no, f, limites)
    if trechos is None:
        raise _Inconclusivo(NAO_SE_DISTINGUE)
    exato = _area_exata(trechos)
    if exato is None:
        exato = _area_com_mais_algarismos(trechos, modulo)
    # A forma exata e as duas quadraturas têm de contar a mesma história.
    if exato is None or abs(exato) > 100 * ruido:
        raise _Inconclusivo(NAO_SE_DISTINGUE)
    _erro_integral.valor = None  # daqui em diante o número é o da expressão exata, e não o da quadratura
    return exato


def _trechos_exatos(no, f, limites) -> list | None:
    """[(expressão em t, t, início, fim)] sem arredondar constantes nem limites, com um ramo só em cada trecho."""
    t = sp.Dummy("t", real=True)

    def ler(valor):
        with D.durante(D.preservar):
            v = _FuncaoNumerica(f.corpo, f.variavel, f.dims_x, f.amb, f.locais, f.onde).grandeza(valor).valor
        if not isinstance(v, sp.Expr) or v.has(sp.Float, sp.Piecewise, sp.nan, sp.zoo):
            raise _SemFormaRapida
        return v
    try:
        extremos = []
        for arg, pronto in zip(no.args[2:4], limites):
            extremos.append(pronto if pronto.is_infinite else _operando(arg, f.amb, f.locais).valor)
        if any(x.has(sp.Float) for x in extremos):
            return None
        if not any(_eh_se(n) or (isinstance(n, L.Chamada) and nome_oficial(n.nome) in _RAMOS) for n in _nos(f.aberto[0])):
            v = ler(t)
            return [(v, t, *extremos)] if v.free_symbols <= {t} else None
        if any(x.is_infinite for x in extremos):
            return None
        cortes = _cortes_exatos(f, t, *extremos)
        if cortes is None:
            return None
        h, trechos = _H_LATERAL, []
        for a, b in zip(cortes, cortes[1:]):
            menor, largura = (a, b - a) if b > a else (b, a - b)
            with D.durante(D.coletor, ([], largura / 2)):
                v = ler(menor + h)
            if not v.free_symbols <= {h}:
                return None
            trechos.append((v.subs(h, t), t, sp.Integer(0), largura) if b > a else (v.subs(h, t), t, largura, sp.Integer(0)))
        return trechos
    except (_SemFormaRapida, ErroDeCalculo, U.ErroDeUnidade, Aviso, ArithmeticError, ValueError, TypeError, AttributeError):
        return None


def _cortes_exatos(f, t, a, b) -> list | None:
    """a, as trocas de ramo entre a e b sem arredondar, e b; None se alguma troca não tem forma exata."""
    degraus: list = []
    trocas = _trocas_de_ramo(f.aberto[0], [], degraus)
    if degraus:
        return None
    dentro = []
    for g in trocas:
        with D.durante(D.preservar):
            expr = _FuncaoNumerica(g, f.variavel, f.dims_x, f.aberto[1], f.locais, f.onde).grandeza(t).valor
        raizes = None if expr.has(sp.Float) else _raizes_do_corte(expr, t)
        if raizes is None:
            return None
        for r in raizes:
            if _decidir_sinal(r - a) * _decidir_sinal(b - r) > 0 and all(_decidir_sinal(r - x) != 0 for x in dentro):
                dentro.append(r)
    dentro.sort(key=lambda r: _para_mp(r, "integral"), reverse=_decidir_sinal(b - a) < 0)
    return [a, *dentro, b]


def _area_exata(trechos: list):
    """A soma das áreas pela simetria ou pela primitiva, em mpf; None se não sair."""
    from sympy.simplify.fu import TR8

    from .simbolico import com_prazo
    if len(trechos) == 1:
        v, t, a, b = trechos[0]
        meio = sp.Integer(0) if a.is_infinite and b.is_infinite else (a + b) / 2
        if meio.is_finite and D.reduzir(sp.expand(v.subs(t, meio + t) + v.subs(t, meio - t))).is_zero:
            return mpmath.mpf(0)
    if any(sp.count_ops(v) > 60 for v, *_ in trechos):
        return None

    def somar():
        total = sp.Integer(0)
        for v, t, a, b in trechos:
            v = sp.expand(v)
            if len(v.atoms(sp.sin, sp.cos)) > 1:
                v = sp.expand(TR8(v))  # sen(a)·sen(b) vira soma de cossenos, e a primitiva sai termo a termo
            primitiva = sp.integrate(v, t, manual=True)
            if primitiva.has(sp.Integral):
                return None
            pontas = [sp.limit(primitiva, t, x) if x.is_infinite else primitiva.subs(t, x) for x in (a, b)]
            total += pontas[1] - pontas[0]
        return D.reduzir(sp.expand(total))
    _olhar_relogio()
    try:
        total = com_prazo(somar, prazo=min(2.0, max(0.1, _relogio.fim - time.process_time())))
        if total is None or total.has(sp.nan, sp.zoo, sp.oo, sp.Limit):
            return None
        if total.is_zero or sp.simplify(total).is_zero:
            return mpmath.mpf(0)
        n = D.separar(total)
        return None if n is None or n.is_real is not True else _para_mp(n, "integral")
    except (ErroDeCalculo, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError):
        return None


def _area_com_mais_algarismos(trechos: list, modulo):
    """Repete a quadratura na forma exata com o triplo de algarismos. Um valor pequeno de verdade aparece igual nas duas
    precisões; o ruído encolhe junto com elas e não vira resposta."""
    lidos = []
    for dps in (2 * dps_numerico(), 3 * dps_numerico()):
        _olhar_relogio()
        with mpmath.workdps(dps):
            try:
                total = mpmath.fsum(mpmath.quad(sp.lambdify(t, v, "mpmath"), [sp.lambdify((), x, "mpmath")() if x.is_finite
                                    else mpmath.inf * int(sp.sign(x)) for x in (a, b)]) for v, t, a, b in trechos)
            except (ArithmeticError, ValueError, TypeError, NameError):
                return None
            if not isinstance(total, mpmath.mpf) or abs(total) <= 1000 * mpmath.eps * modulo:
                return None
            lidos.append(total)
    return lidos[1] if abs(lidos[0] - lidos[1]) <= _FOLGA_EXIBIDA * abs(lidos[1]) else None


def _integral_em_partes(f, a, b, primeira):
    """A integral que não convergiu de uma vez (auditoria, caso 30: ∫ abs(x) de −1 a 2 = 2,5). Procura os pontos onde a
    expressão quebra (quina de abs e max, salto de sinal e piso): a segunda diferença numa amostra de 256 pontos
    acusa o trecho, e uma busca ternária pelo ponto mais longe da corda acha o lugar. A integral é refeita com esses
    pontos como divisas e só vale se convergir pelo mesmo critério de antes; senão (polo como 1/x, mais de 8
    quebras), None, e o aviso de não convergiu fica."""
    if not mpmath.isfinite(primeira):
        return None
    try:
        n = _AMOSTRAS_QUINA
        xs = [a + (b - a) * k / n for k in range(n + 1)]
        ys = [f(x) for x in xs]
        if not all(mpmath.isfinite(y) for y in ys):
            return None
        d2 = [abs(ys[k - 1] - 2 * ys[k] + ys[k + 1]) for k in range(1, n)]
        mediana = sorted(d2)[len(d2) // 2]
        escala = max(abs(y) for y in ys) + 1
        suspeitos = [k for k in range(1, n) if d2[k - 1] > 20 * mediana + mpmath.mpf(10) ** -25 * escala]
        grupos: list[list[int]] = []
        for k in suspeitos:
            if grupos and k - grupos[-1][-1] <= 2:
                grupos[-1].append(k)
            else:
                grupos.append([k])
        if not grupos or len(grupos) > _MAX_QUINAS:
            return None
        divisas = []
        for g in grupos:
            esq, dir_ = xs[max(g[0] - 1, 0)], xs[min(g[-1] + 1, n)]
            for _ in range(110):  # cada volta guarda 2/3 do trecho: sobra (2/3)^110 dele
                fe, fd = f(esq), f(dir_)

                def longe(x):
                    return abs(f(x) - (fe + (fd - fe) * (x - esq) / (dir_ - esq)))
                m1, m2 = esq + (dir_ - esq) / 3, dir_ - (dir_ - esq) / 3
                if longe(m1) >= longe(m2):
                    dir_ = m2
                else:
                    esq = m1
            divisas.append((esq + dir_) / 2)
        valor, erro = mpmath.quad(f, [a, *divisas, b], error=True)
    except (ErroDeCalculo, ArithmeticError, ValueError, TypeError):
        return None
    if not mpmath.isfinite(valor) or erro > max(mpmath.mpf("1e-15"), mpmath.mpf("1e-13") * abs(valor)):
        return None
    return valor, [a, *divisas, b]


def _diagnosticar_cauda(no, amb, locais, qa, ib):
    """Só declarar divergência quando a expressão escrita basta para prová-la."""
    if ib != 1 or qa is None or locais or not qa.sem_dimensao:
        return
    from . import prova_trechos as P
    n, x = P.simples(no.args[0]), no.args[1]
    if isinstance(n, L.Oposto):
        n = P.simples(n.arg)
    if isinstance(n, L.Chamada) and n.nome not in amb.nomes and nome_oficial(n.nome) in ("sin", "cos") and len(n.args) == 1:
        try:
            _, m = P.afim(n.args[0], x.nome)
        except (P.I.Fora, ArithmeticError):
            return
        if m:
            raise ErroDeCalculo(diz("calculo.cauda_primitiva_oscila", "A primitiva oscila e não existe limite para a integral."))
        return
    if not isinstance(n, L.Operacao) or n.op != "/" or qa.valor.is_positive is not True:
        return
    num, den = P.simples(n.esq), P.simples(n.dir)
    k = _fracao(num)
    if isinstance(num, L.Nome) and num.nome != x.nome:
        valor = amb.nomes.get(num.nome, (None, None))[1]
        if isinstance(valor, U.Grandeza) and valor.valor.is_Rational and not valor.avisos:
            k = valor.valor
    if not k:
        return
    p = None
    if den == x:
        p = 1
    elif isinstance(den, L.Operacao) and den.op == "^" and P.simples(den.esq) == x:
        p = _fracao(den.dir)
    elif (isinstance(den, L.Chamada) and den.nome not in amb.nomes and nome_oficial(den.nome) == "sqrt"
          and len(den.args) == 1 and P.simples(den.args[0]) == x):
        p = Fraction(1, 2)
    if p is not None and p <= 1:
        raise ErroDeCalculo(diz("calculo.cauda_potencia_diverge", "A integral diverge. O expoente do denominador é menor ou igual a 1."))
    if isinstance(den, L.Operacao) and den.op in ("*", "×") and "ln" not in amb.nomes and qa.valor > 1:
        a, b = P.simples(den.esq), P.simples(den.dir)
        log = b if a == x else a if b == x else None
        if isinstance(log, L.Chamada) and log.nome == "ln" and len(log.args) == 1 and P.simples(log.args[0]) == x:
            raise ErroDeCalculo(diz("calculo.cauda_log_diverge", "A integral diverge. A primitiva contém ln(ln(x)), que cresce sem limite."))


def _cauda_provada(no, amb, locais, qa, ib):
    """Duas classes fechadas, com domínio na árvore original e segunda conta independente."""
    if ib != 1 or qa is None or not qa.sem_dimensao or locais or qa.avisos:
        return None
    from . import prova_trechos as P
    n, x = P.simples(no.args[0]), no.args[1].nome
    if not isinstance(n, L.Operacao) or n.op != "/" or P.I._contar(n) > P.I.MAX_NOS:
        return None
    u, v = P.simples(n.esq), P.simples(n.dir)
    if (qa.valor.is_zero and v == no.args[1] and isinstance(u, L.Chamada) and u.nome in ("sin", "sen")
            and len(u.args) == 1 and u.nome not in amb.nomes and "π" not in amb.nomes):
        try:
            c, m = P.afim(u.args[0], x)
        except (P.I.Fora, ArithmeticError):
            return None
        if c or not m:
            return None
        # Si(m*x) tem limite zero na origem. Na outra ponta, Dirichlet
        # garante convergência e o limite é sign(m)*π/2. Confirmar somando ondas.
        from . import condicoes
        forma = L.ler_expressao("π/2" if m > 0 else "-π/2")
        return condicoes._provada(no, forma, amb)
    dados = P.cauda_logaritmica(n, x)
    if dados is None or "ln" in amb.nomes or not qa.valor.is_Rational or qa.valor <= 1:
        return None
    k, p = dados
    # u = 1/ln(x) transforma a integral em um polinômio em [0, 1/ln(a)].
    # A forma exata só sai quando a quadratura do trecho finito a confirma.
    h = 1/sp.log(qa.valor)
    valor = sp.Rational(k.numerator, k.denominator)*h**(p-1)/(p-1)
    with mpmath.workdps(dps_numerico()):
        numerico = mpmath.quad(lambda u: u**(p-2), [0, _para_mp(h, "integral")])*k.numerator/k.denominator
        if not confirmar._coincidem(valor, _de_mp(numerico)):
            return None
    return U.pura(valor)


def _integral_infinita(no, amb: Ambiente, locais: dict, variavel: str, degraus=None) -> U.Grandeza:
    """integral com limite ±∞, pelo quad do mpmath (∫ de 0 a ∞ de e^(−x) = 1)."""
    ia, ib = _infinito(no.args[2]), _infinito(no.args[3])
    qa = None if ia else _limite(no.args[2], amb, locais)
    qb = None if ib else _limite(no.args[3], amb, locais)
    finito = qa or qb
    dims_x = finito.dims if finito is not None else U.SEM
    if ia == 1 or ib == -1:
        raise ErroDeCalculo(diz("calculo.integral_limite_baixo_numero_cima", "na integral com ∞, o limite de baixo é −∞ ou um número e o de cima é um número ou ∞"))
    f = _FuncaoNumerica(no.args[0], variavel, dims_x, amb, locais, "integral")
    f.aberto = _abrir_funcoes(no.args[0], variavel, amb, locais)
    ponto = qa.valor + 1 if qa is not None else (qb.valor - 1 if qb is not None else sp.Integer(0))
    f.grandeza(ponto)
    _diagnosticar_cauda(no, amb, locais, qa, ib)
    if (provada := _cauda_provada(no, amb, locais, qa, ib)) is not None:
        return provada
    with mpmath.workdps(dps_numerico()):
        a = _para_mp(qa.valor, "integral") if qa is not None else -mpmath.inf
        b = _para_mp(qb.valor, "integral") if qb is not None else mpmath.inf
        f.caudas_longas = bool(degraus)
        f.escalada = degraus is not None
        _forma_rapida(f, a if qa else (b - 2 if qb else -1), b if qb else (a + 2 if qa else 1))
        limites = (qa.valor if qa else -sp.oo, qb.valor if qb else sp.oo)
        pontos = [a, *_pontos_na_reta(f.aberto[0], variavel, dims_x, f.aberto[1], locais, a, b, limites, degraus or ()), b]
        if degraus is not None:  # já na escala dela: as constantes escritas na expressão não dizem mais até onde ela vai
            f.raio = max([mpmath.mpf(10), *(abs(p) for p in pontos if mpmath.isfinite(p))])
        valor, erro = _quad(f, pontos)
        if not mpmath.isfinite(valor) or erro > max(_piso(f), mpmath.mpf("1e-13") * abs(valor)):
            raise ErroDeCalculo(NAO_CONVERGIU_NO_INFINITO)
        _conferir_caudas(f, a, b, getattr(f, "raio", None) or _raio_da_reta(no.args[0], variavel, amb, locais))
        _usar_reserva(no)
        _confirmar_integral(f, pontos, valor)
        valor = _distinguir_de_zero(no, f, pontos, valor, limites)
    return U.Grandeza(_de_mp(valor), tuple(x + y for x, y in zip(f.dims, dims_x)), avisos=f.avisos)


NAO_CONVERGIU_NO_INFINITO = (diz("calculo.integral_ate_infinito_convergiu_confira", "inconclusivo: não foi possível confirmar a convergência da integral até o infinito. Confira a cauda da função."))


def _conferir_ao_lado(f, pontos: list) -> None:
    """O mesmo de _conferir_caudas, ao lado de cada corte e de cada limite: em se(t < 1; 1/(t − 1); 0) a área até t = 1 não existe, e a quadratura, que nunca
    pisa no 1, dava um número. Para a área existir, h·f(corte ± h) tem de encolher com h."""
    for p, q in zip(pontos, pontos[1:]):
        for corte, passo in ((p, q - p), (q, p - q)):
            try:
                t = [abs(h * f(corte + h)) for h in (passo * mpmath.mpf(10) ** -k for k in (8, 11, 14, 17))]
            except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
                continue
            if t[0] and all(b >= a * (1 - mpmath.mpf(10) ** -9) for a, b in zip(t, t[1:])):
                raise ErroDeCalculo(diz("calculo.nao_integral_existe_expressao_cresce", f"a integral não existe: a expressão cresce sem limite em {f.variavel} = {(onde := formatar(_de_mp(corte))[0])}", variavel=f.variavel, valor=onde))


def _conferir_caudas(f, a, b, raio) -> None:
    """A quadratura corta o infinito num ponto muito longe e dava um número enorme para ∫ 1 dx. Para a cauda ter
    área, x·f(x) tem de encolher. Se ele não encolhe em nenhum passo, muito além das constantes da expressão, a
    integral não converge."""
    for lado, tem in ((-1, mpmath.isinf(a)), (1, mpmath.isinf(b))):
        if not tem:
            continue
        try:
            t = [abs(x * f(x)) for x in (lado * raio * mpmath.mpf(10) ** k for k in (8, 11, 14, 17))]
        except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
            continue
        if t[0] and all(q >= p * (1 - mpmath.mpf(10) ** -9) for p, q in zip(t, t[1:])):
            raise ErroDeCalculo(NAO_CONVERGIU_NO_INFINITO)


def _raio_da_reta(corpo, variavel, amb, locais):
    """Escala da última janela, pelas constantes da expressão. Não percorre contas internas."""
    return 2 * max(_constantes_da_expressao(corpo, variavel, amb, locais), default=mpmath.mpf(0)) + 10


def _pontos_na_reta(corpo, variavel: str, dims_x: tuple, amb, locais: dict, a, b, limites=None, degraus=()) -> list:
    """Trocas de ramo e centros são fontes independentes de cortes. Um retângulo
    definido por duas comparações tem duas divisas mesmo sem um único pico."""
    lidos = _divisas_de_ramos(corpo, variavel, dims_x, amb, locais, a, b, limites=limites)
    lidos += _centros_de_picos(corpo, variavel, dims_x, amb, locais, a, b)
    lidos += degraus
    pontos: list = []
    for p in sorted(lidos):
        if a < p < b and all(abs(p - y) > mpmath.eps * 16 * (abs(y) + 1) for y in pontos):
            pontos.append(p)
    return pontos


def _resolver_sistema(no, amb: Ambiente, locais: dict):
    """resolver([eq1 | eq2]; [x | y]; [x0 | y0]), pelo findroot do mpmath com várias variáveis. Cada incógnita
    sai na unidade do seu chute; uma expressão sem "=" vale "= 0"."""
    uso = diz("calculo.resolver_equacao_1_equacao_2", "resolver([equação 1 | equação 2]; [x | y]; [chute de x | chute de y])")
    if len(no.args) != 3:
        raise ErroDeCalculo(diz("calculo.resolver_pede", f"resolver pede {uso}", uso=uso))
    equacoes = [e for linha in no.args[0].linhas for e in linha]
    alvo = no.args[1]
    if isinstance(alvo, L.Nome):
        nomes = [alvo.nome]
    elif isinstance(alvo, L.MatrizLiteral) and all(isinstance(e, L.Nome) for linha in alvo.linhas for e in linha):
        nomes = [e.nome for linha in alvo.linhas for e in linha]
    else:
        raise ErroDeCalculo(diz("calculo.resolver_incognitas_nomes_num_vetor", f"resolver: as incógnitas são nomes num vetor, {uso}", uso=uso))
    if len(set(nomes)) != len(nomes):
        raise ErroDeCalculo(diz("calculo.resolver_incognita_repetida", "resolver: incógnita repetida"))
    chutes = _num(avaliar_grandeza(no.args[2], amb, locais))
    chutes = list(chutes.elementos()) if isinstance(chutes, M.Matriz) else [chutes]
    if not (len(equacoes) == len(nomes) == len(chutes)):
        raise ErroDeCalculo(diz("calculo.resolver_numero_equacoes_incognitas_chutes", f"resolver: o número de equações ({len(equacoes)}), de incógnitas ({len(nomes)}) e de "
                            f"chutes ({len(chutes)}) tem de ser o mesmo", n=len(equacoes), n2=len(nomes), n3=len(chutes)))
    for c in chutes:
        _para_mp(_em_kelvin(c).valor, diz("calculo.chute", "o chute"))
    dims_x = [_em_kelvin(c).dims for c in chutes]
    diferencas = [L.Operacao("-", L.Parenteses(e.esq), L.Parenteses(e.dir))
                  if isinstance(e, L.Operacao) and e.op in ("=", "==") else e for e in equacoes]
    dims_eq: list = [None] * len(diferencas)
    avisos: set = set()

    def valores(xs) -> list:
        dentro = {**locais, **{n: U.Grandeza(x, d, papel=U.VARIAVEL) for n, x, d in zip(nomes, xs, dims_x)}}
        saida = []
        for k, d in enumerate(diferencas):
            q = _num(avaliar_grandeza(d, amb, dentro))
            if isinstance(q, M.Matriz):
                raise ErroDeCalculo(diz("calculo.resolver_cada_equacao_numero_vetor", "resolver: cada equação dá um número, não um vetor"))
            if dims_eq[k] is None:
                dims_eq[k] = q.dims
            elif q.dims != dims_eq[k]:
                raise U.ErroDeUnidade(diz("calculo.resolver_unidade_equacao_muda_ponto", "resolver: a unidade de uma equação muda de um ponto para outro"))
            avisos.update(q.avisos)
            saida.append(q.valor)
        return saida
    valores([_em_kelvin(c).valor for c in chutes])  # unidades dos dois lados e erros, nos chutes

    def F(*xs):
        return [_para_mp(v, "resolver") for v in valores([sp.Float(x, _dps()) for x in xs])]
    from . import raiz as R
    with mpmath.workdps(dps_numerico()):
        raizes, aviso = R.achar_sistema(diferencas, nomes, F, [_para_mp(_em_kelvin(c).valor, diz("calculo.chute", "o chute")) for c in chutes], amb, locais)
        if aviso:
            confirmar.ressalva(aviso)
        return M.criar([[U.Grandeza(_de_mp(x), d, avisos=frozenset(avisos))] for x, d in zip(raizes, dims_x)])


RAIZES_SEM_PROVA = diz("calculo.nao_raizes_saber_raizes_real", "raizes: não dá para saber se uma das raízes é real ou complexa.")


def _raiz_em_comum(poli, base, x) -> bool:
    """Uma raiz do polinômio zera a base que está elevada a 0? Sem como saber, sim: ali a conta escrita pode não existir."""
    base = sp.expand(base)
    if base == x:
        return poli.eval(0) == 0  # x^0, como no somatório que monta o polinômio
    if poli.has(sp.Float) or base.has(sp.Float):
        return True
    try:
        return sp.gcd(poli, sp.Poly(base, x)).degree() > 0
    except sp.PolynomialError:
        return True


def _raizes(no, amb: Ambiente, locais: dict):
    """raizes(p; x), as raízes reais e complexas do polinômio p em x, num vetor coluna (com as repetidas): as
    reais primeiro, da menor para a maior, depois as complexas pela parte real e pela imaginária. Exatas até o grau 4
    quando a forma é curta; senão, a 30 algarismos (nroots do SymPy)."""
    if len(no.args) != 2 or not isinstance(no.args[1], L.Nome):
        raise ErroDeCalculo(diz("calculo.raizes_pede_polinomio_raizes_2", "raizes pede (polinômio; x): raizes(x^2 - 5 * x + 6; x)"))
    x = _X_DAS_RAIZES
    nome = no.args[1].nome
    q, dims_x, erro_unidade = None, U.SEM, None
    for dims in _dims_candidatas(no.args[0], nome, amb, locais):  # falta 1.0: o x pode ter unidade
        try:
            _relogio.bases_a_zero = bases = []  # (x - 3)^0*(x - 3) é o polinômio x - 3, mas em 3 a conta escrita tem 0^0
            q = _num(avaliar_grandeza(no.args[0], amb, {**locais, nome: U.Grandeza(x, dims, papel=U.VARIAVEL)}))
        except U.ErroDeUnidade as e:
            erro_unidade = erro_unidade or e
            continue
        except _NaoPolinomio:
            raise ErroDeCalculo(diz("calculo.raizes_pede_polinomio", f"raizes pede um polinômio em {nome}", nome=nome)) from None
        finally:
            _relogio.bases_a_zero = None
        dims_x = dims
        break
    if q is None:
        raise U.ErroDeUnidade(diz("calculo.raizes_nenhuma_unidade_deixa_termos", f"raizes: nenhuma unidade de {nome} deixa os termos do polinômio com a mesma unidade "
                              f"({erro_unidade})", nome=nome, erro_unidade=erro_unidade))
    if isinstance(q, M.Matriz):
        raise ErroDeCalculo(diz("calculo.raizes_pede_polinomio_vetor", "raizes pede um polinômio, não um vetor"))
    expr = sp.expand(q.valor)
    if expr.free_symbols - {x}:
        raise ErroDeCalculo(diz("calculo.raizes_polinomio_nomes_sem_valor", "raizes: o polinômio tem nomes sem valor"))
    try:
        poli = sp.Poly(expr, x)
    except sp.PolynomialError:
        raise ErroDeCalculo(diz("calculo.raizes_pede_polinomio", f"raizes pede um polinômio em {no.args[1].nome}", nome=no.args[1].nome)) from None
    grau = poli.degree()
    if grau < 1:
        raise ErroDeCalculo(diz("calculo.polinomio_grau_0_ha_raizes", "o polinômio tem grau 0: não há raízes"))
    if any(_raiz_em_comum(poli, b, x) for b in bases):
        raise ErroDeCalculo(diz("calculo.nao_0_0_valor_definido", "0^0 não tem valor definido"))
    if grau > 100:
        raise ErroDeCalculo(diz("calculo.raizes_polinomio_grau_maior_100", "raizes: polinômio de grau maior que 100"))
    exatas = None
    if not expr.has(sp.Float) and grau <= 4:
        r = sp.roots(poli, multiple=True)
        if len(r) == grau and all(sp.count_ops(v) <= 30 and v.is_real is not None for v in r):
            exatas = [compactar(v) for v in r]
    if exatas is None:
        from . import escala
        achadas, decidido = escala.raizes(poli, dps_numerico())
        exatas = [compactar(M._de_mp(v)) for v in achadas]
        if not decidido:
            confirmar.ressalva(RAIZES_SEM_PROVA)
    reais = sorted((v for v in exatas if not eh_complexo(v)), key=lambda v: float(sp.N(partes(v)[0], 20)))
    complexas = sorted((v for v in exatas if eh_complexo(v)),
                       key=lambda v: tuple(float(sp.N(p, 20)) for p in partes(v)))
    return M.criar([[U.Grandeza(v, dims_x)] for v in reais + complexas])


def _dims_candidatas(corpo, nome: str, amb: Ambiente, locais: dict):
    """Falta 1.0: as unidades que o x do raizes pode ter, da mais provável para a menos: sem unidade, a do x definido
    acima e as que fazem os termos combinarem (a diferença entre as unidades dos nomes e das unidades escritas no
    polinômio, dividida por 1 a 4: em a·x² + b·x + c, o x tem a unidade de c/b)."""
    vistas: list = []

    def por(d):
        if d not in vistas:
            vistas.append(d)
    por(U.SEM)
    def de(valor):
        return valor.dims if isinstance(valor, U.Grandeza) else None
    if nome in locais and de(locais[nome]) is not None:
        por(de(locais[nome]))
    elif nome in amb.nomes and de(amb.nomes[nome][1]) is not None:
        por(de(amb.nomes[nome][1]))
    folhas = [U.SEM]
    for n in _nos(corpo):
        d = None
        if isinstance(n, L.Nome) and n.nome != nome:
            d = de(locais[n.nome]) if n.nome in locais else (de(amb.nomes[n.nome][1]) if n.nome in amb.nomes else None)
        elif isinstance(n, L.Unidade):
            try:
                d = U.grandeza_da_unidade(n.expr).dims
            except (U.ErroDeUnidade, L.ErroDeLeitura):
                d = None
        if d is not None and d not in folhas:
            folhas.append(d)
    for k in (1, 2, 3, 4):
        for a in folhas:
            for b in folhas:
                if a != b:
                    por(tuple(sp.Rational(x - y, k) for x, y in zip(a, b)))
    return vistas


# ---------- mostrar a substituição ----------

def _valor_posto(q: U.Grandeza, opcoes: dict):
    """O valor de uma variável em LaTeX, no formato de números da região, com os parênteses que ele pede: negativo,
    unidade composta ou notação com potência de 10."""
    from .cli import valor_latex
    from .escrita import ValorPosto
    if _eh_matriz(q):
        raise ErroDeCalculo(diz("calculo.nao_matriz_entra_substituicao", "matriz não entra na substituição"))
    valor, unidade = U.valor_na_unidade(q, None)
    re_, im_ = partes(valor)
    if not im_.is_zero:  # (3+4i) V, sempre entre parênteses
        texto, latex, _p = formatar_complexo(re_, im_, opcoes, None, _letra_imaginaria())
        return ValorPosto(latex_com_unidade(latex, unidade or None, envolver=" " in texto)), True
    texto, _n, unidade, _e = formatar_com_unidade(re_, unidade or None, opcoes.get("casas"), opcoes.get("notacao"))
    composta = bool(unidade) and any(c in unidade for c in "*/")
    no = ValorPosto(valor_latex(texto, unidade))
    return no, texto.startswith("-") or composta or "e" in texto


def latex_substituida(expr, amb: Ambiente, opcoes: dict | None = None) -> str | None:
    """A expressão com cada variável trocada pelo seu valor com unidade (`12 V·2 A`). Funções, constantes e as
    variáveis locais (índice do Σ, x da derivada e da integral) ficam como estão. None quando não há variável, quando
    a expressão é só um nome (a substituição seria o próprio resultado) ou quando sairia igual à expressão."""
    from .escrita import ValorPosto, expr_latex
    opcoes = opcoes or {}
    trocou = []

    def troca(no, locais: frozenset, base: bool = False):
        if isinstance(no, L.Nome):
            definido = amb.nomes.get(no.nome)
            if no.nome in locais or definido is None or not isinstance(definido[1], U.Grandeza):
                return no
            posto, pede = _valor_posto(_num(definido[1]), opcoes)
            trocou.append(no.nome)
            return L.Parenteses(posto) if pede or base else posto
        if isinstance(no, L.Parenteses):
            return L.Parenteses(troca(no.expr, locais))
        if isinstance(no, L.Medida):
            return L.Medida(troca(no.arg, locais, True), no.unidade, no.direta)
        if isinstance(no, (L.Fatorial, L.Graus)):
            return type(no)(troca(no.arg, locais, True))
        if isinstance(no, (L.Oposto, L.Nao)):
            return type(no)(troca(no.arg, locais))
        if isinstance(no, L.Operacao):
            return L.Operacao(no.op, troca(no.esq, locais, no.op == "^"), troca(no.dir, locais))
        if isinstance(no, L.Chamada):
            a = no.args
            if no.nome in ("sum", "prod") and len(a) == 4 and isinstance(a[0], L.Nome):
                return L.Chamada(no.nome, (a[0], troca(a[1], locais), troca(a[2], locais),
                                           troca(a[3], locais | {a[0].nome})))
            if no.nome in NUMERICAS and len(a) >= 3 and isinstance(a[1], L.Nome):
                dentro = locais | {a[1].nome}
                corpo = troca(a[0], dentro)
                if L.derivada_2d(no):  # d/dx no ponto: o valor de x vai embaixo da barra
                    ponto = troca(a[2], locais)
                    if ponto == a[2]:
                        return L.Chamada(no.nome, (corpo, a[1], a[2]))
                    desenho = expr_latex(L.Chamada(no.nome, (corpo, a[1], a[1])))
                    ponto = ponto.expr if isinstance(ponto, L.Parenteses) else ponto
                    return ValorPosto(f"\\left.{desenho}\\right|_{{{expr_latex(a[1])}={expr_latex(ponto)}}}")
                return L.Chamada(no.nome, (corpo, a[1], *(troca(x, locais) for x in a[2:])))
            return L.Chamada(no.nome, tuple(troca(x, locais) for x in a))
        return no

    alvo = expr.expr if isinstance(expr, L.Parenteses) else expr
    if isinstance(alvo, L.Nome):
        return None
    try:
        nova = troca(expr, frozenset())
        if not trocou:
            return None
        texto = expr_latex(nova)
    except (ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        return None
    return None if texto == expr_latex(expr) else texto


def _conferir_finito(q: U.Grandeza) -> U.Grandeza:
    q = _num(q)  # a comparação solta dá 1 ou 0
    if isinstance(q, T.Texto):
        return q
    if isinstance(q, M.Matriz):
        for e in q.elementos():
            _sem_texto(e, diz("calculo.vetor_matriz", "o vetor e a matriz"))
        return M.finito(q)
    if q.valor.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        raise ErroDeCalculo(diz("calculo.nao_resultado_numero_finito", "o resultado não é um número finito"))
    if q.valor.has(sp.Float):
        for f in q.valor.atoms(sp.Float):
            _exigir_algarismos(f)
    return q


def _unidade_da_faixa(q, amb) -> str | None:
    """h := 40 [h]; 44 [h]..56 [h]: a coluna do h sai em horas, a unidade em que a pessoa escreveu a faixa. Com duas unidades na definição, ou nenhuma, a do SI."""
    from .escrita import unidade_linear
    if not isinstance(q, M.Matriz) or q.origem is None or (no := amb.exprs.get(q.origem[0])) is None:
        return None
    escritas = {unidade_linear(n.unidade.expr) for n in _nos(no) if isinstance(n, L.Medida)}
    if len(escritas) != 1:
        return None
    try:
        U.valor_na_unidade(_num(next(iter(q.origem[1].elementos()))), escrita := escritas.pop())
    except (Aviso, ErroDeCalculo, U.ErroDeUnidade, ValueError):
        return None  # a unidade se cancela na conta: x := (1..3)*2 [m]/(1 [m])
    return escrita


def _tabela(r: "Resultado", q, textos: list, latexes: list, opcoes: dict, titulo: tuple | None, da_faixa: str | None = None) -> dict:
    """a tabela da faixa. A primeira coluna é a variável da faixa de onde os valores vieram (quando é outra); a
    última, o resultado, com o nome definido ou a expressão perguntada no título."""
    from .matrizes import mostrar_matriz
    from .escrita import _nome_latex
    titulo_texto, titulo_latex = titulo or (r.nome or "", _nome_latex(r.nome) if r.nome else "")
    colunas = []
    if q.origem is not None and q.origem[0] != r.nome:
        nome, vetor = q.origem
        aux = Resultado("", "")
        t, lt = mostrar_matriz(aux, vetor, da_faixa, opcoes, _letra_imaginaria())
        colunas.append({"titulo": nome, "titulo_latex": _nome_latex(nome), "unidade": aux.unidade,
                        "valores": t, "valores_latex": lt})
    colunas.append({"titulo": titulo_texto, "titulo_latex": titulo_latex, "unidade": r.unidade, "valores": textos,
                    "valores_latex": latexes})
    return {"linhas": q.m * q.n, "colunas": colunas}


def _mostrar(r: "Resultado", q, unidade_pedida, opcoes: dict | None = None, forma: str | None = None,
             titulo: tuple | None = None, da_faixa: str | None = None) -> None:
    """Valor, unidade e avisos da conta (T1) no resultado da região, no formato de números da região. O tipo
    do valor (real, complexo ou matriz) e o LaTeX pronto também vão no resultado. `forma` (polar ou retangular) vem
    de polar(z) ou ret(z) na fórmula e vence a opção da região."""
    from .cli import valor_latex
    from .escrita import unidade_linear
    opcoes = opcoes or {}
    pedida = unidade_linear(unidade_pedida.expr) if unidade_pedida is not None else None
    if isinstance(q, T.Texto):  # o texto como valor
        if pedida is not None:
            raise U.ErroDeUnidade(diz("calculo.nao_texto_unidade", "texto não tem unidade"))
        from .escrita import texto_latex
        r.tipo_valor, r.valor, r.valor_latex = "texto", q.texto, texto_latex(q.texto)
        if q.virgulas:
            r.texto_com_ponto = [q.com_ponto(), texto_latex(q.com_ponto())]
        return
    if _eh_matriz(q):
        from .matrizes import mostrar_matriz
        textos, latexes = mostrar_matriz(r, q, pedida, opcoes, _letra_imaginaria())
        if q.lista == "±":  # a tela mostra "x = 2 e x = −3"
            r.mais_menos = True
            r.valores_latex = latexes
        elif q.lista == "faixa":  # a tela desenha a tabela
            r.tabela = _tabela(r, q, textos, latexes, opcoes, titulo, da_faixa)
        return
    valor, unidade = U.valor_na_unidade(q, pedida)
    re_, im_ = partes(valor)
    if not im_.is_zero:
        texto, latex, preciso = formatar_complexo(re_, im_, opcoes, forma, _letra_imaginaria())
        r.tipo_valor, r.valor, r.preciso, r.unidade = "complexo", texto, preciso, unidade or None
        r.partes = [em_float(_aproximar_real(re_)), em_float(_aproximar_real(im_))]
        if None in r.partes:
            r.partes = None
        r.valor_latex = latex_com_unidade(latex, unidade or None, envolver=" " in texto)
    else:
        r.valor, r.numero, unidade, escala = formatar_com_unidade(re_, unidade or None, opcoes.get("casas"),
                                                                  opcoes.get("notacao"))
        r.preciso = str(_aproximar_real(re_ / escala))
        r.unidade = unidade or None
        r.tipo_valor, r.valor_latex = "real", valor_latex(r.valor, r.unidade)
    if q.avisos:
        r.aviso = juntar("; ", sorted(q.avisos))


def _letra_imaginaria() -> str:
    """i, ou j quando a fórmula usou o j (e não o i) como unidade imaginária."""
    return "j" if "j" in _usadas and "i" not in _usadas else "i"


HZ_DE_RAD = diz("calculo.hz_de_rad", "Hz aqui é 1/s, sem o 2π. Se for velocidade angular, em rad/s, falta dividir por 2π; se já é frequência, está certo")


def _hz_de_rad(no, q, amb) -> bool:
    """A resposta foi pedida em Hz, e a conta tem a forma de uma velocidade angular: 2·π vezes alguma coisa, ou uma raiz sem número nenhum na frente, como √(k/m). Com outro número, como o
    1/(2·L) da corda e o π/(2·L²) da viga, a fórmula já é de frequência, e nada se diz."""
    from .escrita import unidade_linear
    if "Hz" not in unidade_linear(no.unidade.expr) or _eh_matriz(q) or not isinstance(q.valor, sp.Basic) or q.valor.is_zero:
        return False
    numero, raiz = _numero_e_raiz(no.expr, amb)
    return numero == 2 * sp.pi or (raiz and numero == 1)


def _numero_e_raiz(no, amb, fundo: int = 0) -> tuple:
    """(o produto dos números escritos na conta, com o π; há uma raiz entre os fatores?). Um nome vale o que a definição dele diz, menos o que é só um número: n := 4 é um dado."""
    while isinstance(no, L.Parenteses):
        no = no.expr
    if isinstance(no, L.Numero):
        return sp.Rational(no.valor.numerator, no.valor.denominator), False
    if isinstance(no, L.Operacao) and no.op in ("*", "×", "/"):
        (a, r), (b, t) = _numero_e_raiz(no.esq, amb, fundo), _numero_e_raiz(no.dir, amb, fundo)
        return (a / b if no.op == "/" and b != 0 else a * b), r or t
    if isinstance(no, L.Operacao) and no.op == "^":
        meio = no.dir.expr if isinstance(no.dir, L.Parenteses) else no.dir
        if isinstance(meio, L.Operacao) and meio.op == "/" or isinstance(meio, L.Numero) and meio.valor.denominator == 2:
            return sp.S.One, True
        base, _ = _numero_e_raiz(no.esq, amb, fundo)
        return (base ** sp.Rational(no.dir.valor.numerator, no.dir.valor.denominator) if isinstance(no.dir, L.Numero) and base > 0 else sp.S.One), False
    if isinstance(no, L.Chamada) and nome_oficial(no.nome) in ("sqrt", "raiz"):
        return sp.S.One, True
    if isinstance(no, L.Nome):
        if no.nome == "π" and "π" not in amb.nomes:
            return sp.pi, False
        dele = amb.exprs.get(no.nome) if fundo < 8 else None
        if dele is not None and not isinstance(dele, L.Numero):
            return _numero_e_raiz(dele, amb, fundo + 1)
    return sp.S.One, False


def _eh_matriz(q) -> bool:
    from .matrizes import Matriz
    return isinstance(q, Matriz)


def latex_com_unidade(latex: str, unidade: str | None, envolver: bool = False) -> str:
    """O LaTeX de um valor já formatado, com a unidade depois (e parênteses quando o valor tem soma: (3+4i) V)."""
    if not unidade:
        return latex
    from .escrita import unidade_latex
    from .linear import ler_unidade
    if envolver:
        latex = f"\\left({latex}\\right)"
    return f"{latex}\\,{unidade_latex(ler_unidade(unidade))}"


def _numero_latex(texto: str) -> str:
    from .cli import valor_latex
    return valor_latex(texto) or ""


def formatar_complexo(re_, im_, opcoes: dict, forma: str | None = None, letra: str = "i") -> tuple:
    """texto, LaTeX e os 30 algarismos de um número complexo, na forma retangular (3 + 4i, de fábrica) ou polar
    (5∠53,13°, com o ângulo em grau ou radiano). Recebe as mesmas partes usadas para classificar o valor."""
    casas, notacao = opcoes.get("casas"), opcoes.get("notacao")
    if notacao == "engenharia":
        notacao = "cientifica"  # o prefixo vai na unidade só para número real
    forma = forma or opcoes.get("complexo") or "retangular"
    if forma == "polar":
        modulo = compactar(sp.sqrt(re_ ** 2 + im_ ** 2))
        angulo = compactar(sp.atan2(im_, re_))
        grau = opcoes.get("angulo", "grau") != "radiano"
        if grau:
            angulo = compactar(angulo * 180 / sp.pi)
        tm, _ = formatar(modulo, casas, notacao)
        ta, _ = formatar(angulo, casas, None)
        texto = f"{tm}∠{ta}" + ("°" if grau else "")
        latex = f"{_numero_latex(tm)}\\angle {_numero_latex(ta)}" + ("\\degree " if grau else "")
        preciso = f"{_aproximar_real(modulo)}∠{_aproximar_real(angulo)}" + ("°" if grau else "")
        return texto, latex.strip(), preciso
    tr, _ = formatar(re_, casas, notacao) if not re_.is_zero else ("", None)
    ti, _ = formatar(abs(im_), casas, notacao)
    nre, nim = _aproximar_real(re_), _aproximar_real(im_)
    negativo = nim < 0
    ti_texto = letra if ti == "1" else f"{ti}{letra}"
    ti_latex = f"\\mathrm{{{letra}}}" if ti == "1" else f"{_numero_latex(ti)}\\,\\mathrm{{{letra}}}" \
        if "e" in ti else f"{_numero_latex(ti)}\\mathrm{{{letra}}}"
    if not tr:
        texto = ("-" if negativo else "") + ti_texto
        latex = ("-" if negativo else "") + ti_latex
    else:
        texto = f"{tr} {'-' if negativo else '+'} {ti_texto}"
        latex = f"{_numero_latex(tr)}{'-' if negativo else '+'}{ti_latex}"
    preciso = f"{nre} {'-' if nim < 0 else '+'} {abs(nim)}i"
    return texto, latex, preciso


# ---------- casas decimais e notação ----------

NOTACOES = ("automatica", "fixa", "cientifica", "engenharia")
CASAS_FIXA = 2  # notação fixa sem casas escolhidas
PREFIXOS_ENGENHARIA = {-12: "p", -9: "n", -6: "μ", -3: "m", 3: "k", 6: "M", 9: "G", 12: "T"}


def _contexto_decimal(algarismos: int = 60):
    """60 algarismos, ou os que o número escrito por extenso pedir, e expoente sem limite prático: a cauda de uma gaussiana estreita (10^-14081399) passa do
    expoente de fábrica do decimal (10^±999999)."""
    return localcontext(prec=algarismos, Emin=MIN_EMIN, Emax=MAX_EMAX)


def _exigir_algarismos(v):
    if v.is_Float and v._prec < 2:
        raise DominioIncerto(diz("calculo.nao_possivel_confirmar_valor_precisao", "Não foi possível confirmar o valor com precisão. Simplifique a expressão."))


def _aproximar_real(v):
    """Tentar outra vez pela origem, sem atribuir casas novas a um Float esgotado."""
    _exigir_algarismos(v)
    n = sp.N(v, PRECISAO)
    if n.is_real is not True or (n.is_Float and n._prec < 2):
        original = D.reduzir(v)
        if original.is_zero is True:
            return sp.S.Zero
        if not original.has(sp.Float):
            outra = D.separar(original)
            if outra is not None and outra.is_real is True:
                return sp.N(outra, PRECISAO)
    _exigir_algarismos(n)
    if n.is_real is not True:
        raise DominioIncerto(diz("calculo.nao_possivel_confirmar_componente_real", "Não foi possível confirmar a componente real. Confira a expressão."))
    return n


def _decimal(valor) -> Decimal:
    """O valor em decimal (contexto de 60 algarismos já aberto): exato se é racional, senão com 30 algarismos."""
    if valor.is_Rational:
        return Decimal(int(valor.p)) / Decimal(int(valor.q))
    return _decimal_real(_aproximar_real(valor))


def _decimal_real(aproximado) -> Decimal:
    """A conversão decimal só recebe uma componente real finita."""
    _exigir_algarismos(aproximado)
    if aproximado.is_real is not True or aproximado.is_finite is not True:
        raise DominioIncerto(diz("calculo.nao_possivel_confirmar_componente_real", "Não foi possível confirmar a componente real. Confira a expressão."))
    try:
        return Decimal(str(aproximado))
    except InvalidOperation:
        raise DominioIncerto(diz("calculo.nao_possivel_representar_numero_confira", "Não foi possível representar o número. Confira a expressão.")) from None


def _aparar(texto: str) -> str:
    return texto.rstrip("0").rstrip(".") if "." in texto else texto


def _sem_menos_zero(texto: str) -> str:
    return texto[1:] if texto.startswith("-") and not texto.strip("-0.,") else texto


def _mantissa(d: Decimal, casas: int | None, passo: int) -> tuple[str, int]:
    """Mantissa e expoente (múltiplo de `passo`: 1 na científica, 3 na de engenharia), com o empate para longe do
    zero. Sem casas, 10 algarismos significativos e sem zeros sobrando."""
    e = (d.adjusted() // passo) * passo
    for _ in range(2):
        m = d.scaleb(-e)
        if casas is None:
            m = m.quantize(Decimal(1).scaleb(m.adjusted() - CASAS_SIGNIFICATIVAS + 1), rounding=ROUND_HALF_UP)
        else:
            m = m.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
        if abs(m) < Decimal(10) ** passo:
            break
        e += passo  # 9,996 com duas casas vira 10,00: sobe o expoente
    texto = format(m, "f")
    return (_aparar(texto) if casas is None else texto), e


def formatar_com_unidade(valor, unidade: str | None, casas: int | None = None,
                         notacao: str | None = None) -> tuple[str, float | None, str | None, object]:
    """Como formatar, e na notação de engenharia põe o prefixo na unidade quando dá (4,7 kΩ; sem unidade, 4,7 k).
    Devolve (texto, número, unidade, escala), com valor = número · escala."""
    if notacao != "engenharia":
        texto, numero = formatar(valor, casas, notacao)
        return texto, numero, unidade, 1
    valor = _real_para_mostrar(valor)
    if valor.is_zero:
        return formatar(valor, casas, notacao) + (unidade, 1)
    with _contexto_decimal():
        mant, e = _mantissa(_decimal(valor), None if casas is None else max(casas, 0), 3)
    prefixavel = unidade is None or (unidade in U.UNIDADES and U.UNIDADES[unidade][2])
    if e and e in PREFIXOS_ENGENHARIA and prefixavel:
        prefixo = PREFIXOS_ENGENHARIA[e]
        escala = sp.Integer(10) ** e
        numero = em_float(sp.N(valor / escala, 17))
        if unidade is None:
            return f"{_sem_menos_zero(mant)} {prefixo}".replace(".", ","), numero, None, escala
        return _sem_menos_zero(mant).replace(".", ","), numero, prefixo + unidade, escala
    texto = _sem_menos_zero(mant) + (f"e{e}" if e else "")
    return texto.replace(".", ","), em_float(_aproximar_real(valor)), unidade, 1


_ULPS_DA_FORMA_SIMPLES = 16  # a forma simples (1/3, 107/40) só entra a até 16 unidades do último bit do número
_EXPOENTE_DA_FORMA_SIMPLES = 1000  # só procura forma simples entre 2^-1000 e 2^1000 (cerca de 10^±301)


def _forma_simples(valor: sp.Float):
    """A fração ou forma simples do número (0,5 -> 1/2; o float de 2,675 -> 107/40) só quando é igual a ele em toda a
    precisão dele; senão, fica o decimal. O nsimplify sozinho trocava 0,3333333343 por 1/3 (N01). Fora da faixa de
    expoente, fica o decimal sem procurar: com 9,8·10^-14081399 (a cauda de uma gaussiana estreita) o nsimplify
    passava de minutos."""
    _exigir_algarismos(valor)
    _sinal, mantissa, expoente, bits = valor._mpf_
    if mantissa and abs(expoente + bits) > _EXPOENTE_DA_FORMA_SIMPLES:
        return valor
    return _procurar_forma_simples(valor._mpf_, valor._prec)


@lru_cache(maxsize=4096)
def _procurar_forma_simples(mpf, prec):
    """Guardada pelos bits do número: o mesmo valor é mostrado na linha dele, na substituição e nas de baixo."""
    valor = sp.Float._new(mpf, prec, zero=False)
    candidato = sp.nsimplify(valor)
    if candidato == valor:
        return candidato
    exato = sp.Rational(valor)  # o valor binário do float, sem perda
    folga = abs(exato) * sp.Rational(2) ** (_ULPS_DA_FORMA_SIMPLES.bit_length() - 1 - valor._prec)
    try:
        diferenca = abs(sp.N(candidato - exato, 60))
        return candidato if diferenca.is_number and diferenca <= folga else valor
    except TypeError:
        return valor


def _real_para_mostrar(valor):
    if isinstance(valor, sp.logic.boolalg.Boolean):
        raise ErroDeCalculo(diz("calculo.comparacao_so_dentro", "comparação só dentro de se(...)"))
    valor = _forma_simples(valor) if isinstance(valor, sp.Float) else valor
    if not valor.is_number:
        raise ErroDeCalculo(diz("calculo.resultado_ainda_nomes_sem_valor", "o resultado ainda tem nomes sem valor"))
    if valor.is_real is False:
        raise ErroDeCalculo(COMPLEXO)
    return valor


def formatar(valor, casas: int | None = None, notacao: str | None = None) -> tuple[str, float | None]:
    """Texto do resultado em pt-BR (vírgula decimal), com o empate arredondado para longe do zero. Notação
    automática (padrão: 10 algarismos significativos; com `casas`, no máximo essas casas, sem zeros sobrando), fixa
    (sempre `casas` casas; 2 se não escolheu), científica ou de engenharia (mantissa com `casas` casas)."""
    notacao = notacao if notacao in NOTACOES else "automatica"
    if notacao in ("cientifica", "engenharia"):
        valor = _real_para_mostrar(valor)
        if valor.is_zero:
            return ("0" if casas is None or casas <= 0 else "0," + "0" * casas), 0.0
        with _contexto_decimal():
            mant, e = _mantissa(_decimal(valor), None if casas is None else max(casas, 0),
                                3 if notacao == "engenharia" else 1)
        return (_sem_menos_zero(mant) + (f"e{e}" if e else "")).replace(".", ","), em_float(_aproximar_real(valor))
    if notacao == "fixa" and casas is None:
        casas = CASAS_FIXA
    if notacao == "automatica" and casas is not None:
        valor = _real_para_mostrar(valor)
        exato = _round(valor, sp.Integer(casas))
        if not valor.is_zero and (exato.is_zero or abs(valor) >= 10**15):
            return _automatica_cientifica(valor, casas)
        texto, numero = formatar(valor, casas, "fixa")
        return _sem_menos_zero(_aparar(texto.replace(",", "."))).replace(".", ","), numero
    if isinstance(valor, sp.logic.boolalg.Boolean):
        raise ErroDeCalculo(diz("calculo.comparacao_so_dentro", "comparação só dentro de se(...)"))
    cortado = valor.has(sp.Float)
    valor = _forma_simples(valor) if isinstance(valor, sp.Float) else valor
    if not valor.is_number:
        raise ErroDeCalculo(diz("calculo.resultado_ainda_nomes_sem_valor", "o resultado ainda tem nomes sem valor"))
    if casas is not None:
        if valor.is_real is False:
            raise ErroDeCalculo(COMPLEXO)
        exato = _round(valor, sp.Integer(casas))
        with _contexto_decimal(max(60, len(str(abs(int(exato)))) + max(casas, 0) + 10)):
            d = Decimal(exato.p) / Decimal(exato.q)
            texto = format(d.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP), "f") if casas >= 0 \
                else str(int(exato))
        return _sem_menos_zero(texto).replace(".", ","), em_float(exato) if exato else 0.0
    if valor.is_real is False:
        raise ErroDeCalculo(COMPLEXO)
    if valor.is_Integer and abs(valor) < 10**15:
        return str(int(valor)), float(valor)
    aproximado = _aproximar_real(valor)
    with _contexto_decimal():
        d = _decimal_real(aproximado)
        if d.is_zero():
            return "0", 0.0
        expoente = d.adjusted()
        quant = Decimal(1).scaleb(expoente - CASAS_SIGNIFICATIVAS + 1)
        if CASAS_SIGNIFICATIVAS <= expoente < 15:  # 12345678901,5 virava 12345678900, e os zeros do fim pareciam exatos
            if cortado and not valor.is_Rational and expoente >= confirmar.ALGARISMOS:
                return _automatica_cientifica(valor, CASAS_SIGNIFICATIVAS - 1)  # a conferência garante 12 algarismos: a parte inteira inteira não caberia neles
            quant = Decimal(1)
        d = d.quantize(quant, rounding=ROUND_HALF_UP).normalize()
        if -6 <= d.adjusted() < 15:
            texto = format(d, "f")
        else:
            texto = format(d, "E").replace("E+", "e").replace("E", "e")
    return texto.replace(".", ","), em_float(aproximado)


def _automatica_cientifica(valor, casas: int) -> tuple[str, float | None]:
    """Notação automática com casas: o número que sumiria (0,0001 com 2 casas) ou que é grande demais vai em
    científica, com as mesmas casas e sem zeros sobrando."""
    with _contexto_decimal():
        mant, e = _mantissa(_decimal(valor), max(casas, 0), 1)
    mant = _aparar(mant)
    return (_sem_menos_zero(mant) + (f"e{e}" if e else "")).replace(".", ","), em_float(_aproximar_real(valor))


@dataclass
class Resultado:
    id: str
    formula: str
    tipo: str = "vazio"
    nome: str | None = None
    nome_interno: str | None = None
    valor: str | None = None
    numero: float | None = None
    unidade: str | None = None
    preciso: str | None = None  # o mesmo valor com 30 algarismos (ponto decimal), para conferência e para o agente
    constantes: list | None = None  # constantes embutidas usadas (a tela as marca)
    grafico: dict | None = None  # pontos calculados de uma região de gráfico
    aviso: str | None = None
    erro: str | None = None
    latex_substituida: str | None = None  # a expressão com os valores no lugar das variáveis
    substituir: bool | None = None  # a região (ou a folha) pede para mostrar a substituição
    # o tipo do valor e o desenho pronto
    tipo_valor: str | None = None  # "real", "complexo" ou "matriz" (None quando não há valor)
    valor_latex: str | None = None  # o valor com a unidade, em LaTeX (matriz em bmatrix, complexo nas duas formas)
    partes: list | None = None  # complexo: [parte real, parte imaginária] em ponto flutuante, na unidade mostrada
    dimensao: list | None = None  # matriz: [linhas, colunas]
    tabela: dict | None = None  # faixa: {"linhas": n, "colunas": [{titulo, titulo_latex, unidade, valores, valores_latex}]}
    mais_menos: bool | None = None  # ±: o vetor de dois valores, mostrado "x = 2 e x = −3"
    valores_latex: list | None = None  # ±: o LaTeX de cada valor, com a unidade quando elas diferem
    selo: str | None = None  # apenas na saída, nunca gravado no memorial
    condicoes: list | None = None  # isolar: quando a fórmula vale, em texto ("m ≠ 0")

    # as partes de `erro` e `aviso` com o código de cada mensagem, para a tela traduzir (mensagens.py)
    erro_partes: list | None = None
    aviso_partes: list | None = None
    texto_com_ponto: list | None = None  # [valor, valor_latex] de texto(2,5; 2) para a tela que escreve 2.50
    unidades_sob_fracao: list[int] | None = None  # posições entre as medidas escritas com colchetes, com numerador adimensional

    def como_dict(self) -> dict:
        opcionais = ("selo", "condicoes", "erro_partes", "aviso_partes", "texto_com_ponto", "unidades_sob_fracao")
        saida = {k: v for k, v in self.__dict__.items() if k not in opcionais or v is not None}
        for nome in ("erro", "aviso"):  # o resultado que veio pronto de outro processo já traz as partes; a mensagem trocada depois manda
            texto, prontas = saida[nome], saida.pop(nome + "_partes", None)
            partes = para_json(texto) or (prontas if prontas and em_texto(prontas) == texto else None)
            if partes:
                saida[nome + "_partes"] = partes
        return saida


DEMOROU = diz("calculo.calculo_demorou_demais", "cálculo demorou demais")

# Opções da região, gravadas no .mcl em linhas "chave: valor" depois da fórmula; a folha tem as
# mesmas no cabeçalho (docs/FORMATO.md). Vêm como texto do arquivo ou com tipo da janela.
FORMAS_COMPLEXO = ("retangular", "polar")
FORMAS_SIMBOLICO = ("exato", "decimal")
_SIM = ("sim", "s", "true", "1", "verdadeiro")
_NAO = ("nao", "não", "n", "false", "0", "falso")
_SEM_ACENTO = str.maketrans("áéíóúâêôãõç", "aeiouaeoaoc")


def _booleano(v):
    if isinstance(v, bool):
        return v
    t = str(v).strip().lower()
    return True if t in _SIM else False if t in _NAO else None


def ler_opcoes(*fontes) -> dict:
    """Junta as opções (a última fonte vence: folha, depois região) e descarta as inválidas.
    Saída: casas (int de -6 a 15), notacao (de NOTACOES), complexo (retangular ou polar), angulo (grau ou radiano),
    simbolico (exato ou decimal),
    substituir e desligada (bool)."""
    saida: dict = {}
    for fonte in fontes:
        for chave, v in (fonte or {}).items():
            if v is None:
                continue
            if chave == "casas":
                try:
                    n = int(str(v).strip())
                except ValueError:
                    continue
                if -6 <= n <= 15:
                    saida["casas"] = n
            elif chave == "notacao":
                t = str(v).strip().lower().translate(_SEM_ACENTO)
                if t in NOTACOES:
                    saida["notacao"] = t
            elif chave == "complexo":  # forma do número complexo
                t = str(v).strip().lower()
                if t in FORMAS_COMPLEXO:
                    saida["complexo"] = t
            elif chave == "angulo":  # o ângulo da forma polar
                t = str(v).strip().lower().translate(_SEM_ACENTO)
                if t in ("grau", "radiano"):
                    saida["angulo"] = t
            elif chave == "simbolico":  # o → em fração exata ou em decimal
                t = str(v).strip().lower()
                if t in FORMAS_SIMBOLICO:
                    saida["simbolico"] = t
            elif chave in ("substituir", "desligada"):
                b = _booleano(v)
                if b is not None:
                    saida[chave] = b
    return saida


SETAS = ("->", "→", "\\to", "\\rightarrow", "\\longrightarrow")


def sem_pedido(texto: str) -> bool:
    """sem := e sem =, a região é escrita livre: não define, não calcula e não leva aviso. a seta do
    fim (→, no linear `->`, no LaTeX `\\to`) também é um pedido, o do resultado simbólico."""
    return "=" not in texto and not texto.rstrip().endswith(SETAS)


def _forma_pedida(expr) -> str | None:
    """polar(z) e ret(z) por fora da conta pedem a forma do complexo no resultado."""
    alvo = expr.expr if isinstance(expr, L.Parenteses) else expr
    if isinstance(alvo, L.Chamada) and len(alvo.args) == 1 and nome_oficial(alvo.nome) in ("polar", "ret"):
        return "polar" if nome_oficial(alvo.nome) == "polar" else "retangular"
    return None


def calcular_regioes(formulas: list[tuple[str, str]], demoradas: frozenset = frozenset()):
    """Recebe (id, texto linear[, tipo[, opções]]) já na ordem de cálculo e entrega um resultado por região, uma de
    cada vez. As opções (ler_opcoes) dão o formato dos números, a substituição e a região desligada.
    As regiões em `demoradas` passaram do prazo numa rodada anterior (prazo.py): não calculam e, se definem um nome,
    quem o usar abaixo recebe aviso."""
    reuso.comecar()
    _trocadas.clear()
    try:
        yield from _calcular_regioes(formulas, demoradas)
    finally:
        reuso.parar()


def _medidas_em_ordem(no):
    """Cada medida com colchetes ocupa uma posição, mesmo em ramos inativos. As barras internas não contam."""
    if isinstance(no, L.Unidade):
        return
    if isinstance(no, L.Medida):
        yield from _medidas_em_ordem(no.arg)
        if not no.direta:
            yield id(no)
    elif isinstance(no, tuple):
        for filho in no:
            yield from _medidas_em_ordem(filho)
    elif hasattr(no, "__dataclass_fields__"):
        for campo in no.__dataclass_fields__:
            yield from _medidas_em_ordem(getattr(no, campo))


def _calcular_regioes(formulas, demoradas):
    amb = Ambiente()
    origens = selos.Origens()
    confirmar.abrir()
    for item in formulas:
        id_, texto = item[0], item[1]
        opcoes = ler_opcoes(item[3]) if len(item) > 3 else {}
        r = Resultado(id_, texto)
        _usadas.clear()
        if opcoes.get("desligada"):  # Ctrl+Shift+D; não calcula e não define nada para baixo
            r.tipo = "desligada"
            yield r
            continue
        if len(item) > 2 and item[2] == "grafico":
            yield _regiao_grafico(r, texto, amb, id_ in demoradas, opcoes, origens)
            continue
        if len(item) > 2 and item[2] == "quebrada":  # definição que o leitor do LaTeX não entendeu: `texto` é só o nome
            r.formula = None
            amb.definir(texto, _Falhou(id_))
            yield r
            continue
        if sem_pedido(texto):
            r.tipo = "livre"
            yield r
            continue
        try:
            no = L.ler_formula(texto)
        except L.ErroDeLeitura as e:
            r.erro = frase(e)
            # `m := 2+` depois de `m := 5`: o m de cima não vale mais daqui para baixo
            if (quebrado := L.nome_definido(texto)) is not None:
                amb.definir(quebrado, _Falhou(id_))
            yield r
            continue
        falta = campos.conferir(no, item[3] if len(item) > 3 else None)
        if falta:  # o campo do aluno em branco, ou com um valor que não é o da opção escolhida
            r.tipo, r.nome, r.aviso = "definicao", no.nome, falta
            r.nome_interno = amb.definir(no.nome, _Falhou(id_, motivo=diz("calculo.nome_e_motivo", f"{no.nome}: {falta}", nome=no.nome, motivo=falta)))
            selos.marcar(r, no, origens, amb.nomes, opcoes)
            yield r
            continue
        if id_ in demoradas:
            r.erro = DEMOROU
            if isinstance(no, (L.Definicao, L.DefinicaoDeFuncao, L.DefinicaoDeElemento)):
                r.tipo, r.nome = ("funcao" if isinstance(no, L.DefinicaoDeFuncao) else "definicao"), no.nome
                r.nome_interno = amb.definir(no.nome, _Falhou(id_))
            selos.marcar(r, no, origens, amb.nomes, opcoes)
            yield r
            continue
        para_selo = []  # no máximo um resultado da trava, exclusivo desta região
        try:
            # A conversão simbólica pode assumir que uma incógnita não tem unidade.
            if "[" in texto and ("/" in texto or "÷" in texto) and not isinstance(no, L.Simbolica) and not getattr(no, "simbolica", False):
                amb.medidas = dict.fromkeys(_medidas_em_ordem(no))
            if isinstance(no, (L.Definicao, L.DefinicaoDeFuncao)) and no.simbolica:
                _definicao_simbolica(r, no, amb, id_, opcoes, para_selo)
            elif isinstance(no, L.Definicao):
                r.tipo, r.nome = "definicao", no.nome
                try:
                    do_motor = _conferir_finito(avaliar_grandeza(no.expr, amb))
                    q = confirmar.regiao(no.expr, amb, do_motor, lambda: avaliar_grandeza(no.expr, amb))
                    corrigido = confirmar.corrigiu(do_motor, q)
                    q = curto.do_nome(no, q, amb)
                except (Aviso, ErroDeCalculo, U.ErroDeUnidade) as e:
                    # f := x^2 com x ainda sem valor fica com a expressão, para o → simbólico abaixo
                    r.nome_interno = amb.definir(no.nome, _Falhou(id_, no.expr, amb.copia()))
                    raise e
                r.latex_substituida = latex_substituida(no.expr, amb, opcoes)
                r.substituir = bool(opcoes.get("substituir"))
                if _eh_lista(q) and q.lista == "faixa" and q.origem is None:
                    q = M.marcar(q, "faixa", (no.nome, q))  # x := 0..10: a faixa leva o nome para as tabelas
                r.nome_interno = amb.definir(no.nome, q, no.expr, corrigido)
                amb.exprs[no.nome] = no.expr
                try:
                    _mostrar(r, q, None, opcoes, _forma_pedida(no.expr))
                except DominioIncerto:  # o que não se mostra não serve de base para as contas de baixo
                    amb.nomes[no.nome] = (r.nome_interno, _Falhou(id_))
                    amb.originais.pop(no.nome, None)
                    raise
            elif isinstance(no, L.DefinicaoDeElemento) and no.simbolica:
                _elemento_simbolico(r, no, amb, id_)
            elif isinstance(no, L.DefinicaoDeElemento):
                r.tipo, r.nome = "definicao", no.nome
                try:
                    do_motor = _conferir_finito(_atribuir_elemento(no, amb))
                    q = confirmar.regiao(no, amb, do_motor, lambda: _atribuir_elemento(no, amb))
                except (Aviso, ErroDeCalculo, U.ErroDeUnidade) as e:
                    r.nome_interno = amb.definir(no.nome, _Falhou(id_))
                    raise e
                r.nome_interno = amb.definir(no.nome, q, no, confirmar.corrigiu(do_motor, q))
                amb.exprs.pop(no.nome, None)  # a expressão guardada era a do vetor inteiro
                _mostrar(r, q, None, opcoes)
            elif isinstance(no, L.DefinicaoDeFuncao):
                r.tipo, r.nome = "funcao", no.nome
                if any(isinstance(x, L.Chamada) and x.nome == no.nome for x in _nos(no.expr)):
                    r.nome_interno = amb.definir(no.nome, _Falhou(id_))
                    raise ErroDeCalculo(diz("calculo.chama_si_mesma_recursao_vale", f"{no.nome} chama a si mesma: recursão não vale (programação fica fora do "
                                        "MC Livre)", nome=no.nome))
                # a função guarda os nomes como estavam aqui: o que for redefinido abaixo não muda ela
                r.nome_interno = amb.definir(no.nome, _Funcao(no.params, no.expr, amb.copia()))
            elif isinstance(no, L.Pergunta):
                r.tipo = "pergunta"
                if isinstance(no.expr, L.Nome):
                    r.nome = no.expr.nome
                    r.nome_interno = amb.nomes.get(no.expr.nome, (None,))[0]
                q = _conferir_finito(avaliar_grandeza(no.expr, amb))
                try:
                    q = confirmar.regiao(no.expr, amb, q, lambda: avaliar_grandeza(no.expr, amb))
                except DominioIncerto:
                    casas = confirmar.casas_coincidentes(no.expr) if no.unidade is None else None
                    if not casas:
                        raise
                    # Indicação visual, sem q numérico, valor preciso ou definição.
                    r.valor = r.valor_latex = "0"
                    raise Aviso(diz("confirmar.coincidencia_exibida", f"Os lados coincidem em {casas} algarismos. A igualdade não foi demonstrada. O zero é só para leitura.", casas=casas)) from None
                r.latex_substituida = latex_substituida(no.expr, amb, opcoes)
                r.substituir = bool(opcoes.get("substituir"))
                from .escrita import expr_latex, expr_linear
                _mostrar(r, q, no.unidade, opcoes, _forma_pedida(no.expr),
                         None if r.nome else (expr_linear(no.expr), expr_latex(no.expr)), _unidade_da_faixa(q, amb))
                if no.unidade is not None and _hz_de_rad(no, q, amb):
                    r.aviso = juntar("; ", [a for a in (r.aviso, HZ_DE_RAD) if a])
                if r.unidade in ("Δ°C", "Δ°F"):
                    elementos = q.elementos() if _eh_matriz(q) else (q,)
                    if any(e.absoluta for e in elementos):
                        escala = r.unidade[1:]
                        aviso = diz("calculo.temperatura_como_diferenca",
                                    f"[Δ{escala}] indica uma diferença. A conta partiu do zero absoluto. Para a temperatura, peça [{escala}]. "
                                    f"Para a diferença em relação a 0 {escala}, use T - 0 [{escala}] = [Δ{escala}].", escala=escala)
                        r.aviso = juntar("; ", filter(None, [r.aviso, aviso]))
            elif isinstance(no, L.Simbolica):  # o → mostra a expressão (tipo_valor "simbolico")
                r.tipo = "pergunta"
                if isinstance(no.expr, L.Nome):
                    r.nome = no.expr.nome
                    r.nome_interno = amb.nomes.get(no.expr.nome, (None,))[0]
                from . import isolar
                from .simbolico import calcular_simbolico_completo
                if isolar.eh(no.expr, amb):
                    isolar.mostrar(r, no.expr, amb, opcoes)
                else:
                    from . import condicoes
                    conds: list = []
                    linear, r.valor_latex, r.dimensao = calcular_simbolico_completo(
                        no.expr, amb, decimal=opcoes.get("simbolico") == "decimal", casas=opcoes.get("casas"), condicoes=conds)
                    exata = calcular_simbolico_completo(no.expr, amb)[0] if opcoes.get("simbolico") == "decimal" else linear  # 3,142 é o π mostrado, e não a resposta
                    r.aviso = condicoes.conferir(no.expr, L.ler_expressao(exata), conds, amb, para_selo=para_selo)
                    r.valor, r.tipo_valor = linear, "simbolico"
                    _com_condicoes(r, conds, amb)
        except (Aviso, U.ErroDeUnidade) as e:
            r.aviso = orientacao.conta(frase(e), no, amb) or dicas.da_conta(frase(e), no)
        except ErroDeCalculo as e:
            r.erro = orientacao.conta(frase(e), no, amb) or dicas.da_conta(frase(e), no)
        except Exception as e:  # noqa: BLE001 - nenhuma linha derruba as outras, qualquer que seja o erro
            grande = isinstance(e, (RecursionError, L.ErroDeLeitura)) and (isinstance(no, L.Simbolica) or getattr(no, "simbolica", False))
            r.erro = MEMORIA if isinstance(e, MemoryError) else diz("simbolico.resultado_simbolico_ficou_grande_demais_2", "o resultado simbólico ficou grande demais") if grande else dicas.da_falha(no)
            if isinstance(no, (L.Definicao, L.DefinicaoDeFuncao, L.DefinicaoDeElemento)):
                r.nome_interno = amb.definir(no.nome, _Falhou(id_))  # o valor de antes não passa calado
        if amb.medidas:
            if r.valor is not None and not r.erro:
                r.unidades_sob_fracao = [i for i, marcado in enumerate(amb.medidas.values()) if marcado] or None
            amb.medidas.clear()
        if _usadas:
            r.constantes = sorted(_usadas)
        fixo = _nome_ja_numerico(no, amb)
        if fixo:
            texto_fixo = Molde("calculo.nome_ja_numerico", "{0} já é um número, calculado com o valor de {1} que está acima, e não muda com {1} nesta conta. Se {0} depende de {1}, defina a função: "
                               "{0}({1}) := …, e use {0}({1})", "nome", "variavel").format(*fixo)
            confirmar.ressalva(texto_fixo)
            if isinstance(no, L.DefinicaoDeFuncao) and not r.erro and not r.aviso:
                r.aviso = texto_fixo  # a função não tem valor na linha dela, e é dela que a conta de baixo fala
        confirmar.avisar(r, no)
        if not r.erro and (r.valor is not None or isinstance(no, (L.Definicao, L.DefinicaoDeFuncao))) and (lido := _leitura_do_e(no, set(amb.nomes) | set(getattr(no, "params", ())))) is not None:
            r.aviso = juntar("; ", filter(None, [r.aviso, lido]))
        curto.anotar(no, bool(r.erro))
        selos.marcar(r, no, origens, amb.nomes, opcoes, *para_selo)
        orientacao.nota(r, no)
        yield r


_COM_VARIAVEL = {"derivada": (0, 1), "integral": (0, 1), "lim": (0, 1), "sum": (3, 0), "prod": (3, 0)}  # onde ficam a expressão e a variável


def _nome_ja_numerico(no, amb: Ambiente) -> tuple | None:
    """`x := 2`, `y := x^2` e `derivada(y; x; x)`: y guarda 4, e a derivada de 4 é 0. (y, x), se a conta varia x e usa um nome que veio de x e já é número."""
    def veio_de(nome: str, variavel: str) -> bool:
        pilha, vistos = [nome], set()
        while pilha:
            expr = amb.exprs.get(pilha.pop())
            soltos = [expr] if expr is not None else []
            while soltos:
                n = soltos.pop()
                if isinstance(n, L.Chamada) and any(isinstance(a, L.Nome) and a.nome == variavel for a in n.args[:2]) and nome_oficial(n.nome) in {*_COM_VARIAVEL, "resolver", "raizes", "isolar"}:
                    continue  # o x de resolver(cos(x) = x; x; 1) é da própria conta, e não o da folha
                soltos += list(n) if isinstance(n, (tuple, list)) else [getattr(n, c.name) for c in dataclasses.fields(n)] if dataclasses.is_dataclass(n) else []
                if isinstance(n, L.Nome) and n.nome not in vistos:
                    if n.nome == variavel:
                        return True
                    vistos.add(n.nome)
                    pilha.append(n.nome)
        return False

    for chamada in _nos(getattr(no, "expr", None)) if getattr(no, "expr", None) is not None else ():
        if not isinstance(chamada, L.Chamada) or chamada.nome in amb.nomes or nome_oficial(chamada.nome) not in _COM_VARIAVEL:
            continue
        onde, qual = _COM_VARIAVEL[nome_oficial(chamada.nome)]
        if len(chamada.args) <= max(onde, qual) or not isinstance(chamada.args[qual], L.Nome):
            continue
        variavel = chamada.args[qual].nome
        if variavel not in amb.nomes:  # sem definição na folha, só pode ser constante: em a := sen(40°)·π e derivada(a*π^3; π; π), o π de a é o 3,14
            continue
        for n in _nos(chamada.args[onde]):
            if isinstance(n, L.Nome) and n.nome != variavel and isinstance(amb.nomes.get(n.nome, (None, None))[1], (U.Grandeza, M.Matriz)) and veio_de(n.nome, variavel):
                return n.nome, variavel
    return None


def _com_condicoes(r: "Resultado", condicoes: list, amb: Ambiente) -> None:
    """`1/b, se b > 0`: a condição da fórmula, ao lado dela."""
    from .condicoes import a_vista
    vistas = dict.fromkeys(a_vista(condicoes, amb))
    if vistas:
        r.condicoes = [a for a, _b in vistas]
        r.valor_latex += ",\\quad\\text{se }" + ",\\ ".join(b for _a, b in vistas)


def _definicao_simbolica(r: "Resultado", no, amb: Ambiente, id_: str, opcoes: dict | None = None, para_selo=None) -> None:
    """etapa 4: `f := expr ->` e `f(x) := expr ->`. A região mostra a forma simbólica (como o → de uma pergunta) e o
    nome guarda essa forma: quando ela dá número com o que está acima, f vale o número; senão, f fica com a expressão,
    que vale no → de baixo (no =, aviso). Na função, os parâmetros ficam símbolos e o corpo é a forma simbólica."""
    from . import condicoes, isolar
    from .simbolico import calcular_simbolico_completo
    isolando, conds = isolar.eh(no.expr, amb), []
    funcao = isinstance(no, L.DefinicaoDeFuncao)
    r.tipo, r.nome = ("funcao" if funcao else "definicao"), no.nome
    if funcao and any(isinstance(x, L.Chamada) and x.nome == no.nome for x in _nos(no.expr)):
        r.nome_interno = amb.definir(no.nome, _Falhou(id_))
        raise ErroDeCalculo(diz("calculo.chama_si_mesma_recursao_vale", f"{no.nome} chama a si mesma: recursão não vale (programação fica fora do MC Livre)", nome=no.nome))
    try:
        if isolando:
            isolar.mostrar(r, no.expr, amb, opcoes or {}, no.params if funcao else ())
            linear, latex, dimensao = r.valor, r.valor_latex, r.dimensao
            conds = isolar.condicoes_de(no.expr, amb, no.params if funcao else ())
        else:
            linear, latex, dimensao = calcular_simbolico_completo(no.expr, amb, livres=no.params if funcao else (), condicoes=conds)
        forma = L.ler_expressao(linear)
        if not isolando:
            r.aviso = condicoes.conferir(no.expr, forma, conds, amb, no.params if funcao else (), para_selo=para_selo)
    except (Aviso, ErroDeCalculo, U.ErroDeUnidade, L.ErroDeLeitura) as e:
        r.nome_interno = amb.definir(no.nome, _Falhou(id_) if funcao else _Falhou(id_, no.expr, amb.copia()))
        raise ErroDeCalculo(frase(e)) if isinstance(e, L.ErroDeLeitura) else e
    r.valor, r.valor_latex, r.tipo_valor, r.dimensao = linear, latex, "simbolico", dimensao
    if (opcoes or {}).get("simbolico") == "decimal" and not isolando:  # decisão 4: só a forma de mostrar; o nome guarda a exata
        try:
            r.valor, r.valor_latex, _ = calcular_simbolico_completo(no.expr, amb, livres=no.params if funcao else (),
                                                                    decimal=True, casas=opcoes.get("casas"))
        except (Aviso, ErroDeCalculo, U.ErroDeUnidade):
            pass
    if not isolando:
        _com_condicoes(r, conds, amb)
    if funcao:
        conta = forma if condicoes.so_em_letras(no.expr, amb) else no.expr
        r.nome_interno = amb.definir(no.nome, _Funcao(no.params, conta, amb.copia(), forma, tuple(conds)))
        return
    conta = None if condicoes.so_em_letras(no.expr, amb) else no.expr
    try:
        q = condicoes.valor(no.expr, forma, conds, amb)
    except ErroDeCalculo as e:  # a fórmula aparece, e o nome fica sem número
        r.aviso = r.aviso or frase(e)
        r.nome_interno = amb.definir(no.nome, _Falhou(id_, forma, amb.copia(), False, conta, tuple(conds)))
        return
    except (Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        r.nome_interno = amb.definir(no.nome, _Falhou(id_, forma, amb.copia(), True, conta, tuple(conds)))
        return
    r.nome_interno = amb.definir(no.nome, q, forma)


def _elemento_simbolico(r: "Resultado", no, amb: Ambiente, id_: str) -> None:
    """Falta 1.0: `v_[2] := expr ->`. A região mostra a forma simbólica do elemento; o vetor (com o elemento posto,
    crescendo com zeros como no :=) vale o número quando dá número com o que está acima, e senão fica com a forma, que
    vale no → de baixo."""
    from . import condicoes
    from .simbolico import elemento_simbolico
    r.tipo, r.nome = "definicao", no.nome
    try:
        indices = []
        for x in no.indices:
            k = M._inteiro(_inteiro_de(x, amb, {}), diz("calculo.indice", "o índice"))
            if k < 1:
                raise ErroDeCalculo(diz("calculo.indice_comeca_1", "o índice começa em 1"))
            indices.append(k)
        conds: list = []
        linear, latex, forma = elemento_simbolico(no.nome, indices, no.expr, amb, condicoes=conds)
        r.aviso = condicoes.conferir(no.expr, L.ler_expressao(linear), conds, amb)
    except (Aviso, ErroDeCalculo, U.ErroDeUnidade, L.ErroDeLeitura) as e:
        r.nome_interno = amb.definir(no.nome, _Falhou(id_))
        raise ErroDeCalculo(frase(e)) if isinstance(e, L.ErroDeLeitura) else e
    r.valor, r.valor_latex, r.tipo_valor = linear, latex, "simbolico"
    _com_condicoes(r, conds, amb)
    antes = amb.nomes.get(no.nome, (None, None))[1]
    conds += antes.condicoes if isinstance(antes, _Falhou) else ()
    try:
        condicoes.valor(no.expr, L.ler_expressao(linear), conds, amb)
        q = _conferir_finito(avaliar_grandeza(forma, amb))
    except ErroDeCalculo as e:  # a fórmula aparece, e o vetor fica sem número
        r.aviso = r.aviso or frase(e)
        r.nome_interno = amb.definir(no.nome, _Falhou(id_, forma, amb.copia(), False, None, tuple(conds)))
        return
    except (Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        r.nome_interno = amb.definir(no.nome, _Falhou(id_, forma, amb.copia(), True, None, tuple(conds)))
        return
    r.nome_interno = amb.definir(no.nome, q, forma)


def _nos(no):
    """Todos os nós da árvore."""
    yield no
    if isinstance(no, tuple):
        for x in no:
            yield from _nos(x)
    elif hasattr(no, "__dataclass_fields__"):
        for campo in no.__dataclass_fields__:
            yield from _nos(getattr(no, campo))


def _atribuir_elemento(no, amb: Ambiente):
    """v_[2] := 5 e M_[i; j] := x. É uma redefinição do vetor dali para baixo: o v de cima fica como estava. Vetor ainda não definido nasce com zeros até o índice; índice fora da faixa
    faz o vetor (ou a matriz) crescer com zeros. O zero sem unidade combina com qualquer unidade, e cada elemento
    leva a sua."""
    indices = []
    for x in no.indices:
        k = M._inteiro(_inteiro_de(x, amb, {}), diz("calculo.indice", "o índice"))
        if k < 1:
            raise ErroDeCalculo(diz("calculo.indice_comeca_1", "o índice começa em 1"))
        indices.append(k)
    valor = _num(_sem_texto(avaliar_grandeza(no.expr, amb), diz("calculo.elemento_vetor", "o elemento de um vetor")))
    if isinstance(valor, M.Matriz):
        raise ErroDeCalculo(diz("calculo.elemento_recebe_numero_vetor_nem", "um elemento recebe um número, não um vetor nem uma matriz"))
    atual = amb.nomes.get(no.nome)
    base = None
    if atual is not None:
        if isinstance(atual[1], _Falhou):
            raise Aviso(diz("calculo.nao_pode_calculado_regiao", f"{no.nome} não pôde ser calculado (região {atual[1].regiao})", nome=no.nome, regiao=atual[1].regiao))
        if isinstance(atual[1], _Funcao):
            raise ErroDeCalculo(diz("calculo.nao_funcao_vetor", f"{no.nome} é uma função, não um vetor", nome=no.nome))
        if not isinstance(atual[1], M.Matriz):
            raise ErroDeCalculo(diz("calculo.nao_numero_vetor_comecar_vetor", f"{no.nome} é um número, não um vetor: para começar um vetor, use outro nome ou "
                                f"{no.nome} := [...]", nome=no.nome))
        base = amb.valor(no.nome)
    zero = U.pura(sp.Integer(0))
    if len(indices) == 1:
        k = indices[0]
        if base is not None and not base.vetor:
            raise ErroDeCalculo(diz("calculo.matriz_use_dois_indices_linha", f"{no.nome} é uma matriz {base.tamanho}: use dois índices, {no.nome}_[linha; coluna]", nome=no.nome, tamanho=base.tamanho))
        if base is not None and base.m == 1 and base.n > 1:  # vetor linha cresce para o lado
            linha = list(base.linhas[0]) + [zero] * max(0, k - base.n)
            linha[k - 1] = valor
            nova = M.criar([linha])
        else:
            coluna = [e for e in base.elementos()] if base is not None else []
            coluna += [zero] * max(0, k - len(coluna))
            coluna[k - 1] = valor
            nova = M.criar([[e] for e in coluna])
    else:
        i, j = indices
        m, n = (base.m, base.n) if base is not None else (0, 0)
        m2, n2 = max(m, i), max(n, j)
        if m2 * n2 > M.MAX_ELEMENTOS:
            raise ErroDeCalculo(diz("calculo.matriz_grande_demais_elementos", f"matriz grande demais (mais de {M.MAX_ELEMENTOS} elementos)", MAX_ELEMENTOS=M.MAX_ELEMENTOS))
        linhas = [[base.linhas[a][b] if a < m and b < n else zero for b in range(n2)] for a in range(m2)]
        linhas[i - 1][j - 1] = valor
        nova = M.criar(linhas)
    if base is not None and base.lista and (nova.m, nova.n) == (base.m, base.n):
        nova = M.marcar(nova, base.lista, base.origem)
    return nova


def _so_numero(q):
    if isinstance(q, T.Texto):
        raise ErroDeCalculo(diz("calculo.nao_grafico_desenha_texto", "o gráfico não desenha texto"))
    if isinstance(q, M.Matriz):  # vetor e faixa entram pela linha `pontos: vx; vy` ou pela variavel
        raise Aviso(diz("calculo.curva_deu_vetor_desenhar_vetores", "a curva deu um vetor: para desenhar vetores ou faixas, use pontos: vx; vy (ou a faixa como "
                    "variavel, sem de e ate)"))
    return q


def _matriz_de_funcao(no, amb: Ambiente, locais: dict):
    """matriz(m; n; f) monta a matriz m×n com o elemento ij = f(i; j); f é uma função de dois argumentos
    definida acima (i e j começam em 1)."""
    if len(no.args) != 3 or not isinstance(no.args[2], L.Nome):
        raise ErroDeCalculo(diz("calculo.matriz_pede_linhas_colunas_funcao", "matriz pede (linhas; colunas; f), com f uma função f(i; j) definida acima"))
    m = M._inteiro(_inteiro_de(no.args[0], amb, locais), "matriz(m; n; f)")
    n = M._inteiro(_inteiro_de(no.args[1], amb, locais), "matriz(m; n; f)")
    if m < 1 or n < 1 or m * n > M.MAX_ELEMENTOS:
        raise ErroDeCalculo(diz("calculo.matriz_1_diante_ate_elementos", f"matriz(m; n; f): m e n de 1 em diante, até {M.MAX_ELEMENTOS} elementos", MAX_ELEMENTOS=M.MAX_ELEMENTOS))
    nome = no.args[2].nome
    definida = amb.nomes.get(nome)
    if definida is None or not isinstance(definida[1], _Funcao) or len(definida[1].params) != 2:
        raise ErroDeCalculo(diz("calculo.matriz_funcao_dois_argumentos_definida", f"matriz(m; n; f): {nome} tem de ser uma função de dois argumentos, f(i; j), "
                            "definida acima", nome=nome))
    f = definida[1]
    return M.criar([[avaliar_grandeza(f.expr, f.ambiente, dict(zip(f.params, (U.pura(sp.Integer(i)),
                                                                              U.pura(sp.Integer(j))))))
                     for j in range(1, n + 1)] for i in range(1, m + 1)])


def _regiao_grafico(r: "Resultado", texto: str, amb: "Ambiente", demorou: bool, opcoes: dict | None = None,
                    origens=frozenset()
                    ) -> "Resultado":
    from .grafico import calcular_grafico, ler_grafico
    r.tipo = "grafico"
    if demorou:
        r.erro = DEMOROU
        return r
    try:
        especificacao = ler_grafico(texto)
        fim = time.monotonic() + confirmar.PRAZO_DO_GRAFICO

        def avaliar(n, a, l):
            return _so_numero(_num(avaliar_grandeza(n, a, l)))

        def do_ponto(n, a, l):
            _relogio.sem_prova = False
            q = avaliar(n, a, l)
            # integral em que não se provou que não há polo: o ponto passa pela mesma decisão do `=`
            return confirmar.ponto(q, lambda: avaliar(n, a, l), fim) if _relogio.sem_prova else q
        with D.durante(D.grafico):
            r.grafico = calcular_grafico(especificacao, avaliar, amb, buraco=(ErroDeCalculo,), opcoes=opcoes, avaliar_ponto=do_ponto,
                                         avaliar_bruto=lambda n, a, l: _sem_texto(_num(avaliar_grandeza(n, a, l)),
                                                                                  diz("calculo.grafico", "o gráfico")))
        if r.grafico["avisos"]:
            r.aviso = juntar("; ", r.grafico["avisos"])
        confirmar.avisar(r, especificacao)
        selos.marcar(r, especificacao, origens, amb.nomes, opcoes)
    except L.ErroDeLeitura as e:
        r.erro = frase(e)
    except (Aviso, U.ErroDeUnidade) as e:
        r.aviso = frase(e)
    except ErroDeCalculo as e:
        r.erro = frase(e)
    if _usadas:
        r.constantes = sorted(_usadas)
    return r


def calcular_formulas(formulas: list[tuple[str, str]], demoradas: frozenset = frozenset()) -> list[Resultado]:
    """Como calcular_regioes, sem prazo (no mesmo processo). Com prazo: prazo.calcular_com_prazo."""
    return list(calcular_regioes(formulas, demoradas))


MESMA_ALTURA_MM = 2.5


def outra_faixa(y: float, topo: float, limite: float = MESMA_ALTURA_MM) -> bool:
    """O arquivo usa décimos. Em mm binários 64,6 menos 62,1 ficaria abaixo de 2,5."""
    return y * 10 - topo * 10 >= limite * 10


def ordem_de_calculo(regioes: list[dict], mesma_altura: float = MESMA_ALTURA_MM) -> list[dict]:
    """Ordem da folha: página, depois de cima para baixo pelo topo; na mesma altura (topos a menos de
    2,5 mm do primeiro da faixa), da esquerda para a direita. Cada região tem 'pagina' (opcional), 'y' e 'x' em mm.
    A posição é a única fonte da ordem."""
    por_altura = sorted(regioes, key=lambda r: (r.get("pagina", 1), r["y"], r["x"]))
    saida, faixa = [], []
    for r in por_altura:
        if faixa and (r.get("pagina", 1) != faixa[0].get("pagina", 1) or outra_faixa(r["y"], faixa[0]["y"], mesma_altura)):
            saida += sorted(faixa, key=lambda q: q["x"])
            faixa = []
        faixa.append(r)
    return saida + sorted(faixa, key=lambda q: q["x"])


def ordem_com_secoes(itens: list[dict], mesma_altura: float = MESMA_ALTURA_MM) -> list[dict]:
    """Ordem da folha com seções. Cada item tem 'pagina', 'y', 'x'; a linha de uma seção traz
    'id_secao' (o id dela) e cada região de dentro traz 'secao' (o id da seção). O conteúdo de uma seção entra na
    ordem no lugar da linha dela, na ordem da própria posição: assim a seção fechada, com as regiões de baixo
    já subidas por cima do lugar do conteúdo, calcula na mesma ordem que aberta. Região que aponta para uma seção
    que não existe vale como região solta; seção dentro de seção não há (a linha de seção é sempre solta)."""
    secoes = {i["id_secao"] for i in itens if i.get("id_secao")}
    soltas, dentro = [], {}
    for i in itens:
        s = i.get("secao")
        if s in secoes and not i.get("id_secao"):
            dentro.setdefault(s, []).append(i)
        else:
            soltas.append(i)
    saida = []
    for i in ordem_de_calculo(soltas, mesma_altura):
        saida.append(i)
        if i.get("id_secao"):
            saida += ordem_de_calculo(dentro.get(i["id_secao"], []), mesma_altura)
    return saida


from . import curto  # noqa: E402 - no fim: ele usa este módulo
