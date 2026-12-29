# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Quando vale a fórmula que a seta mostra. ∫ e^(−b·x) dx de 0 a ∞ é 1/b só com b > 0: a condição sai ao lado da fórmula e acompanha o nome
ou a função que a guarda.

O que se guarda com a seta é a conta escrita, e não só a fórmula pronta: no =, o número vem da conta. A fórmula serve ao →. Antes de
aparecer, ela é comparada com a conta direta, com os valores da folha ou, nas letras sem valor, com alguns sorteados; se não bate, a linha recusa."""
from __future__ import annotations

import itertools
import random
import time
from contextvars import ContextVar
from dataclasses import dataclass, replace

import mpmath
import sympy as sp

from .mensagens import DERIVADA_NAO_EXISTE, DIVISAO_POR_ZERO, INTEGRAL_NAO_EXISTE, Molde, codigos, diz, tem
from . import calculo as C
from . import dominio as D
from . import linear as L
from . import matrizes as M
from . import textos as T
from . import unidades as U
from .isolar import Condicao, _Escritor, _escrever_condicao, _falsa, _vale

ESPECIAIS = {"integral", "sum", "prod", "lim"}  # contas em que o SymPy responde por casos
CASOS = diz("condicoes.resposta_depende_valor_letras_casos", "a resposta depende do valor das letras, em casos que não cabem numa fórmula: defina os valores acima")
DIFERENTE = diz("condicoes.formula_letras_conta_direta_deram", "a fórmula em letras e a conta direta deram valores diferentes: defina os valores acima e use =")
SO_REAIS = Molde("condicoes.vale_numero_complexo_formula_so", "{} vale um número complexo, e a fórmula só vale para letras reais", "valor")
guardadas = ContextVar("mc_formas_guardadas", default=False)  # um nome guardado com a seta entra pela conta dele


def _oficiais(no, amb) -> list:
    return [(C.nome_oficial(n.nome), n) for n in C._nos(no) if isinstance(n, L.Chamada) and n.nome not in amb.nomes]


def tem_especial(no, amb) -> bool:
    """Há integral, limite, soma ou produto na conta, ou nas funções e nos nomes guardados que ela usa?"""
    if any(nome in ESPECIAIS for nome, _n in _oficiais(no, amb)):
        return True
    usados = [amb.nomes[n.nome][1] for n in C._nos(no) if isinstance(n, (L.Nome, L.Chamada)) and n.nome in amb.nomes]
    return any(isinstance(v, C._Funcao) and tem_especial(v.expr, v.ambiente) or isinstance(v, C._Falhou) and v.conta is not None
               and tem_especial(v.conta, v.ambiente) for v in usados)


def so_em_letras(no, amb) -> bool:
    """A conta só existe com a seta: integral e derivada sem limites nem ponto, resolver sem chute."""
    return any(nome in ("integral", "derivada", "resolver") and len(n.args) == 2 for nome, n in _oficiais(no, amb))


# ---------- do SymPy para a condição ----------

def reais(exprs, x) -> tuple[dict, list]:
    """({letra: a mesma letra, real}, as condições "letra real") das letras de uma integral, soma ou limite."""
    from .simbolico import nome_da_unidade
    letras = {s for e in exprs for s in e.free_symbols if s != x and nome_da_unidade(s) is None}
    troca = {s: sp.Symbol(s.name, real=True) for s in letras}
    return troca, [Condicao("real", r, r.name) for r in sorted(troca.values(), key=str)]


def _com_real(rel):
    """|arg(u)| < π/2 e parecidas, com u real: o ângulo é 0 (u > 0) ou π (u < 0)."""
    angulos = rel.atoms(sp.arg)
    if len(angulos) != 1:
        return rel
    angulo = angulos.pop()
    u = angulo.args[0]
    if not u.is_real:
        return rel
    mais, menos = (sp.simplify(rel.subs(angulo, v)) for v in (sp.Integer(0), sp.pi))
    caso = {(True, True): sp.Ne(u, 0), (True, False): u > 0, (False, True): u < 0, (False, False): sp.false}
    return caso.get((bool(mais), bool(menos)), rel) if mais in (sp.true, sp.false) and menos in (sp.true, sp.false) else rel


def _simples(cond):
    if not isinstance(cond, (sp.logic.boolalg.BooleanFunction, sp.core.relational.Relational)):
        return cond
    cond = cond.xreplace({r: _com_real(r) for r in cond.atoms(sp.core.relational.Relational) if r.has(sp.arg)})
    if isinstance(cond, sp.logic.boolalg.BooleanFunction) and len(cond.atoms(sp.core.relational.Relational)) <= 8:
        cond = sp.simplify_logic(cond)
    return cond


def _traduzir(cond) -> list:
    """A condição do SymPy em Condicao; ErroDeCalculo se não se deixa escrever em português curto."""
    if cond in (True, sp.true):
        return []
    if isinstance(cond, sp.And):
        return [c for parte in cond.args for c in _traduzir(parte)]
    if isinstance(cond, sp.core.relational.Relational) and not cond.has(sp.arg, sp.re, sp.im):
        d = cond.lhs - cond.rhs
        if isinstance(cond, sp.Ne):
            return [Condicao("≠", d)]
        if d.is_real and isinstance(cond, (sp.Gt, sp.Ge)):
            return [Condicao(">" if isinstance(cond, sp.Gt) else "≥", d)]
        if d.is_real and isinstance(cond, (sp.Lt, sp.Le)):
            return [Condicao(">" if isinstance(cond, sp.Lt) else "≥", -d)]
    raise C.ErroDeCalculo(CASOS)


def escolher(r) -> tuple:
    """(fórmula, condições) da resposta por casos: o caso geral. A que só vale num ponto (n = −1) fica de fora, e a condição diz isso."""
    r = sp.piecewise_fold(r) if r.has(sp.Piecewise) else r
    if not isinstance(r, sp.Piecewise):
        return r, []
    fora = []
    for e, cond in r.args:
        cond = _simples(cond)
        if cond is sp.false:
            continue
        relacoes = cond.atoms(sp.core.relational.Relational)
        if relacoes and all(isinstance(c, sp.Eq) for c in relacoes):
            fora.append(_simples(sp.Not(cond)))
        elif e.has(sp.Integral, sp.Sum, sp.Product, sp.nan):
            break
        else:
            saida = list(dict.fromkeys(c for parte in (*fora, cond) for c in _traduzir(parte)))
            if len(saida) > 3 or any(sp.count_ops(c.meio) > 12 for c in saida):
                break
            return e, saida
    raise C.ErroDeCalculo(CASOS)


# ---------- a condição que vale no intervalo todo ----------

@dataclass(frozen=True)
class EmTodo:
    """`meio` ≠ 0 (ou ≥ 0, ou > 0) para todo x de `de` a `ate`: 1/(x + b) não pode ter o zero de baixo dentro da integral. `inteiro`: x é o índice de um Σ."""
    rel: str
    meio: object
    x: object
    de: object
    ate: object
    inteiro: bool = False

    def trocar(self, troca: dict):
        return EmTodo(self.rel, *(e.subs(troca) for e in (self.meio, self.x, self.de, self.ate)), self.inteiro)

    def vale(self):
        """True, False ou None (falta valor, ou não se sabe achar os zeros)."""
        from .simbolico import nome_da_unidade
        livres = (self.meio.free_symbols | self.de.free_symbols | self.ate.free_symbols) - {self.x}
        if any(nome_da_unidade(s) is None for s in livres):
            return None
        meio = self.meio.subs({s: 1 for s in livres})
        de, ate = (sp.N(p.subs({s: 1 for s in livres}), 30) for p in (self.de, self.ate))
        if not (de.is_extended_real and ate.is_extended_real):
            return None
        if de > ate:
            de, ate = ate, de
        if not meio.is_polynomial(self.x):
            return False if self._troca_de_sinal(meio, de, ate) else None
        p = sp.Poly(meio, self.x)
        if p.is_zero:
            return self.rel == "≥"
        reais = [] if p.degree() < 1 else [sp.re(r) for r in p.nroots(n=30, maxsteps=200) if abs(sp.im(r)) < sp.Float("1e-20")]
        dentro = [r for r in reais if de - sp.Float("1e-20") <= r <= ate + sp.Float("1e-20")]
        if self.rel != "≥" and any(not self.inteiro or abs(r - round(r)) < sp.Float("1e-20") for r in dentro):
            return False
        if self.rel == "≠":
            return True
        pontas = [de if de.is_finite else -sp.Integer(10) ** 9, *sorted(dentro), ate if ate.is_finite else sp.Integer(10) ** 9]
        return all(meio.subs(self.x, (a + b) / 2) >= -sp.Float("1e-20") for a, b in zip(pontas, pontas[1:]))


    def _troca_de_sinal(self, meio, de, ate) -> bool:
        """cos(x) de 0 a 3 zera no meio: numa grade fina, o sinal troca (ou, em "≥", fica negativo). Sem troca, nada se conclui."""
        if self.inteiro or not (de.is_finite and ate.is_finite):
            return False
        f, a, b, sinais = sp.lambdify(self.x, meio, "math"), float(de), float(ate), set()
        for k in range(401):
            try:
                v = f(a + (b - a) * k / 400)
            except (ArithmeticError, ValueError, TypeError, NameError):
                continue
            if isinstance(v, (int, float)) and abs(v) > 1e-12:
                sinais.add(v > 0)
        return len(sinais) == 2 or self.rel == "≥" and sinais == {False}


def em_todo(corpo, x, de, ate, condicoes: list, inteiro: bool = False) -> list:
    """As condições EmTodo de que a fórmula precisa: só as que um sorteio, dentro das outras condições, consegue quebrar."""
    from .simbolico import nome_da_unidade
    candidatas = []
    for e in sp.preorder_traversal(sp.together(corpo)):
        base, p = e.as_base_exp() if e.is_Pow else (None, None)
        if base is not None and p.is_Rational and p.q % 2 == 0:
            candidatas.append(EmTodo("≥", base, x, de, ate, inteiro))
        if base is not None and p.is_Rational and p < 0:
            candidatas += [EmTodo("≠", f, x, de, ate, inteiro) for f in dict.fromkeys(g.as_base_exp()[0] for g in sp.Mul.make_args(sp.factor(base)))]
        if isinstance(e, (sp.tan, sp.sec, sp.cot, sp.csc)):
            candidatas.append(EmTodo("≠", (sp.cos if isinstance(e, (sp.tan, sp.sec)) else sp.sin)(e.args[0]), x, de, ate, inteiro))
        if isinstance(e, sp.log):
            candidatas.append(EmTodo("≥", e.args[0], x, de, ate, inteiro))
    letras = sorted({s for e in (corpo, de, ate) for s in e.free_symbols if s != x and nome_da_unidade(s) is None}, key=str)
    saida = []
    for e in corpo.atoms(sp.Pow):  # ∫ x^b de 0 a 1: na base que zera dentro do intervalo, só com o expoente maior que −1
        if not inteiro and e.base.has(x) and e.exp.is_real and e.exp.free_symbols & set(letras) and EmTodo("≠", e.base, x, de, ate).vale() is False:
            saida.append(Condicao(">", e.exp + 1))
    for c in dict.fromkeys(candidatas):
        if c.meio.has(x) and (c.meio.free_symbols | de.free_symbols | ate.free_symbols) & set(letras) and any(
                c.trocar(v).vale() is False for v in _sorteios(letras, condicoes, 40)):
            saida.append(c)
    junto = {c.meio for c in saida if c.rel == "≥"} & {c.meio for c in saida if c.rel == "≠"}
    return list(dict.fromkeys(replace(c, rel=">") if c.meio in junto else c for c in saida))


def _sorteios(letras: list, condicoes, quantos: int, valores=None):
    """Valores para as letras, dentro das condições: de todos os sinais, grandes e pequenos."""
    g, valores = random.Random(len(letras) + 7), valores or _SORTEIO
    fixos = [[v] * len(letras) for v in valores] if len(letras) == 1 else []
    vistos = 0
    for k in range(6 * quantos):
        v = dict(zip(letras, fixos[k] if k < len(fixos) else [g.choice(valores) for _ in letras]))
        if len(letras) == 1 and k >= len(fixos):
            return
        if all((c.trocar(v).vale() if isinstance(c, EmTodo) else _como(Condicao(c.rel, c.meio.subs(v), *(
                None if e is None or isinstance(e, str) else e.subs(v) for e in (c.de, c.ate))))) is not False for c in condicoes):
            yield v
            vistos += 1
            if vistos == quantos:
                return


# ---------- a condição com os valores ----------

def _como(c, e=None):
    """True, False ou None (falta valor)."""
    if isinstance(c, EmTodo):
        return c.vale()
    e = c.meio if e is None else e
    if c.rel == "real":
        return not C.eh_complexo(e) if e.is_number else e.is_real
    if c.rel == "inteiro":
        return e.is_integer
    r = [_vale(rel, m) for rel, m in c.partes()]
    return False if False in r else None if None in r else True


def escrever(c, amb) -> tuple:
    if isinstance(c, EmTodo):
        from .escrita import expr_linear
        from .simbolico import _latex_do_resultado
        e = _Escritor(amb)
        meio, x, de, ate = (e.no(p) for p in (c.meio, c.x, c.de, c.ate))
        lin, tex = expr_linear, _latex_do_resultado
        return (diz("condicoes.para_intervalo", f"{lin(meio)} {c.rel} 0 para {lin(x)} de {lin(de)} a {lin(ate)}", conta=lin(meio), rel=c.rel, x=lin(x), de=lin(de), ate=lin(ate)),
                f"{tex(meio)} { {'≠': '\\neq', '≥': '\\geq', '>': '>'}[c.rel]} 0\\text{{ para }}{tex(x)}\\text{{ de }}{tex(de)}\\text{{ a }}{tex(ate)}")
    if c.rel in ("real", "inteiro"):
        from .escrita import expr_latex
        no = _Escritor(amb).no(c.meio)
        from .escrita import expr_linear
        letra = expr_linear(no)
        return diz("condicoes.numero_inteiro", f"{letra} inteiro", letra=letra) if c.rel == "inteiro" else f"{letra} real", f"{expr_latex(no)}\\text{{ {c.rel}}}"
    return _escrever_condicao(c, _Escritor(amb))


def _recusa(c, amb) -> C.ErroDeCalculo:
    return C.ErroDeCalculo(SO_REAIS.format(c.de) if c.rel == "real" else diz("condicoes.estes_valores_vale_condicao_formula", f"com estes valores, não vale a condição {escrever(c, amb)[0]} da fórmula", amb=escrever(c, amb)[0]))


def trocar(condicoes, valores: dict, amb) -> list:
    """As condições com os argumentos no lugar dos parâmetros; recusa se uma não vale."""
    from .simbolico import _matriz, nome_da_unidade
    real = lambda v: v.subs({s: sp.Symbol(s.name, real=True) for s in v.free_symbols if nome_da_unidade(s) is None and s.is_real is None})  # noqa: E731
    troca, saida = {sp.Symbol(n, real=True): v for n, v in valores.items() if not _matriz(v)}, []
    for c in condicoes:
        if isinstance(c, EmTodo):
            nova = c.trocar({s: real(v) for s, v in troca.items() if s.name != c.x.name})
            if nova.vale() is False:
                raise _recusa(c, amb)
            saida.append(nova)
            continue
        if c.rel == "real" and c.de in valores and not _matriz(valores[c.de]):
            v = valores[c.de]
            if v.is_real is False or v.is_number and C.eh_complexo(v):
                raise _recusa(c, amb)
            saida += [Condicao("real", sp.Symbol(s.name, real=True), s.name) for s in v.free_symbols if nome_da_unidade(s) is None]
            continue
        nova = Condicao(c.rel, *(None if e is None or isinstance(e, str) else real(e.subs(troca)) for e in (c.meio, c.de, c.ate)))
        if _como(nova) is False:
            raise _recusa(c, amb)
        saida.append(nova)
    return saida


def serve(f, args: dict) -> bool:
    """A fórmula guardada na função `f` vale com estes argumentos? Só com todas as condições cumpridas, sem dúvida nenhuma."""
    if not tem_especial(f.expr, f.ambiente) or not all(isinstance(q, U.Grandeza) and q.valor.is_number and not C.eh_complexo(q.valor) for q in args.values()):
        return False
    troca = {sp.Symbol(n, real=True): q.valor for n, q in args.items()}
    for c in f.condicoes:
        if isinstance(c, EmTodo):
            vale = c.trocar({s: v for s, v in troca.items() if s != c.x and s.name != c.x.name}).vale()
            if vale is False and c.rel != "≥":  # o zero está dentro: a conta não existe, e a quadratura sozinha daria um número qualquer
                raise _recusa(c, f.ambiente)
        else:
            vale = _como(Condicao(c.rel, *(None if e is None or isinstance(e, str) else e.subs(troca) for e in (c.meio, c.de, c.ate))))
        if vale is not True:
            return False
    return True


def limpar(condicoes) -> list:
    """Sem repetição e sem o que já se sabe."""
    return [c for c in dict.fromkeys(condicoes) if c.rel == "real" or _como(c) is not True]


def a_vista(condicoes, amb) -> list:
    """As que aparecem ao lado da fórmula: "letra real" só aparece onde faz diferença (isolar.mostrar)."""
    return [escrever(c, amb) for c in condicoes if c.rel != "real"]


def exigir(condicoes, amb, locais=None) -> None:
    """Recusa se os valores de agora quebram uma condição. Letra sem valor não conta."""
    escritor = _Escritor(amb)
    for c in condicoes:
        if isinstance(c, EmTodo):  # quem confere é a conta direta
            continue
        if c.rel in ("real", "inteiro"):
            q = (locais or {}).get(str(c.meio)) or amb.nomes.get(str(c.meio), (None, None))[1]
            if isinstance(q, U.Grandeza) and (C.eh_complexo(q.valor) if c.rel == "real" else q.valor.is_integer is False):
                raise _recusa(c, amb)
        elif any(_falsa(r, e, amb, escritor, locais) for r, e in c.partes()):
            raise _recusa(c, amb)


# ---------- a fórmula contra a conta ----------

def _perto(a, b, folga="1e-9", conferido=False) -> bool:
    """`conferido`: b é a resposta confirmada do =, e a folga é só relativa. No sorteio, b pode trazer um resto de arredondamento, e abaixo de 1e-24 os dois contam como iguais."""
    if isinstance(a, T.Texto) or isinstance(b, T.Texto):
        return a == b
    a, b = (C._num(next(iter(q.elementos()))) if isinstance(q, M.Matriz) and (q.m, q.n) == (1, 1) else q for q in (a, b))  # a seta mostra [3;] como 3
    if isinstance(a, M.Matriz) != isinstance(b, M.Matriz):
        return False
    if isinstance(a, M.Matriz) and (a.m, a.n) != (b.m, b.n):
        return False
    pares = zip(a.elementos(), b.elementos()) if isinstance(a, M.Matriz) else [(a, b)]
    for p, q in pares:
        p, q = C._num(p), C._num(q)
        u, v = sp.N(p.valor, 25), sp.N(q.valor, 25)
        if abs(u - v) > sp.Float(folga) * max(abs(u), abs(v), sp.Float(0 if conferido else "1e-15")) or (p.dims != q.dims and v != 0):
            return False
    return True


def direta(no, amb, locais=None):
    """A conta escrita, com os nomes guardados pela seta entrando pela conta deles."""
    with D.durante(guardadas):
        return C._conferir_finito(C.avaliar_grandeza(no, amb, locais))


def _provada(no, forma, amb):
    """∫ sen(x)/x de 0 a ∞ = π/2: a quadratura do = não chega, porque a conta oscila sem parar. Aqui o valor da fórmula só vale se uma segunda conta,
    que soma as ondas uma a uma, dá o mesmo. Só para a integral escrita na própria linha, sem função nem nome guardado; None se não se prova."""
    from .simbolico import _Conversor
    while isinstance(no, L.Parenteses):
        no = no.expr
    if not (isinstance(no, L.Chamada) and no.nome not in amb.nomes and C.nome_oficial(no.nome) == "integral" and len(no.args) == 4
            and isinstance(no.args[1], L.Nome)) or any(isinstance(amb.nomes.get(n.nome, (None, None))[1], (C._Funcao, C._Falhou))
                                                         for n in C._nos(no) if isinstance(n, (L.Nome, L.Chamada))):
        return None
    try:
        x, conversor = sp.Symbol(no.args[1].nome), _Conversor("simbolico")
        corpo = conversor.expr(no.args[0], amb, {no.args[1].nome: x})
        de, ate = (conversor.expr(p, amb, {}) for p in no.args[2:])
        ondas = [c.args[0].as_coeff_exponent(x) for c in corpo.atoms(sp.sin, sp.cos) if c.has(x)]
        if ate != sp.oo or not de.is_real or not de.is_nonnegative or corpo.free_symbols != {x} or not ondas or any(
                not (c.is_real and m.is_Rational and m > 0) for c, m in ondas):
            return None
        c, m = max(((abs(c), m) for c, m in ondas), key=lambda o: (o[1], o[0]))
        q = C._conferir_finito(C.avaliar_grandeza(forma, amb))
        certo = mpmath.mpf(str(sp.N(q.valor, 25)))
        f, k, e = sp.lambdify(x, corpo, "mpmath"), mpmath.mpf(str(sp.N(c, 25))), mpmath.mpf(int(m.p)) / int(m.q)
        with mpmath.workdps(20):
            soma = mpmath.quadosc(f, [mpmath.mpf(str(sp.N(de, 25))), mpmath.inf], zeros=lambda n: (n * mpmath.pi / k) ** (1 / e))
        return q if isinstance(soma, mpmath.mpf) and abs(soma - certo) <= 1e-9 * max(1, abs(certo)) else None
    except (C.Aviso, C.ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError):
        return None


def valor(no, forma, condicoes, amb):
    """O número do nome guardado: a forma exata, se bate com a conta direta. Aviso: falta valor. ErroDeCalculo: a fórmula não vale aqui."""
    exigir(condicoes, amb)
    if so_em_letras(no, amb):
        return C._conferir_finito(C.avaliar_grandeza(forma, amb))
    try:
        certo = direta(no, amb)
    except C.ErroDeCalculo:
        q = _provada(no, forma, amb)
        if q is None:
            raise
        return q
    q = C._conferir_finito(C.avaliar_grandeza(forma, amb))
    if not _perto(q, certo):
        raise C.ErroDeCalculo(DIFERENTE)
    return q


_SORTEIO = [sp.Rational(*p) for p in ((-1, 2), (2, 1), (1, 2), (-2, 1), (3, 1), (-1, 3), (-5, 2), (1, 3), (-1, 1), (1, 1), (5, 2), (-3, 1), (4, 1), (-7, 1), (12, 1))]
LONGE = [sp.Integer(-50), sp.Integer(-1000)]  # x + 1 só fica negativo longe do zero, e é ali que (x + 1)^(1/3) e a raiz real se separam
NAO_CONFERIDA = diz("condicoes.seta_nao_conferida", "valor não conferido pela conta do =")
TETO = 2.0  # segundos da conta direta que confere a seta
# o = recusou por uma regra, e não por falta de tempo ou de método: a seta recusa também. Vetor onde o = só aceita número fica de fora: x!, abs(v) e derivada([x | x^2]; x; 1)
# saem elemento a elemento, certos, com o aviso; e no limite de uma integral ou soma quem recusa é a própria seta
DE_REGRA = (*DIVISAO_POR_ZERO, *INTEGRAL_NAO_EXISTE, *DERIVADA_NAO_EXISTE, "calculo.nao_aceita_*", "calculo.nao_resultado_numero_finito",
            "calculo.nao_expressao_numero_real_num", "calculo.pede_argumento*", "calculo.pede_numero_sem_unidade*", "calculo.so_vale_como_limite_integral", "matrizes.pede_*", "isolar*", "condicoes.*", "calculo.fatorial_so_numero_inteiro_negativo", "calculo.nao_0_0_valor_definido",
            "calculo.limites_somatorio_produtorio_numeros_inteiros")


def _nomes_soltos(no, amb) -> bool:
    """Sobra letra sem valor na resposta? O m de 3 [m] é unidade, e não letra."""
    if isinstance(no, L.Unidade):
        return False
    if isinstance(no, L.Nome):
        if no.nome in amb.nomes:
            return isinstance(amb.nomes[no.nome][1], (C._Falhou, C._Funcao))
        return no.nome not in C.CONSTANTES and no.nome != "∞" and U.constante(no.nome) is None
    if isinstance(no, tuple):
        return any(_nomes_soltos(x, amb) for x in no)
    return hasattr(no, "__dataclass_fields__") and any(_nomes_soltos(getattr(no, c), amb) for c in no.__dataclass_fields__)


def _pela_escala(forma, amb, certo) -> bool | None:
    """A fórmula com unidade dentro de logaritmo, comparada por inteiro: com o metro, o segundo e as outras bases valendo 1 e depois outros números, ela tem de mudar como a
    unidade do valor certo muda. None se não dá para comparar."""
    from .simbolico import _Conversor, nome_da_unidade
    if not isinstance(certo, U.Grandeza):
        return None
    try:
        e = _Conversor("simbolico").expr(forma, amb, {})
        unidades = {s: U.resolver(nome) for s in e.free_symbols if (nome := nome_da_unidade(s)) is not None and nome not in U.TEMPERATURAS}
        for bases in ([1] * U.NUM_DIMS, [2, 3, 5, 7, 11, 13, 17, 19][:U.NUM_DIMS]):
            troca = {s: fator * sp.Mul(*(sp.Integer(b) ** d for b, d in zip(bases, dims))) for s, (fator, dims) in unidades.items()}
            escala = sp.Mul(*(sp.Integer(b) ** d for b, d in zip(bases, certo.dims)))
            if not _perto(U.pura(e.subs(troca)), U.pura(certo.valor * escala)):
                return False
        return True
    except (C.Aviso, C.ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError):
        return None


def travar(no, forma, amb, *, para_selo=None) -> str | None:
    """A resposta que é um número, grandeza ou matriz tem de ser a do =. Os dois diferentes, ou o = recusa a conta por uma regra (vetor num limite, °C numa conta): a seta
    recusa também. O = só não conseguiu (prazo, convergência): a resposta sai, com o aviso de que não foi conferida."""
    from . import confirmar
    from .simbolico import com_prazo
    da_folha = confirmar.folha()
    validado = None

    def conta():
        nonlocal validado
        orcamento, C.ORCAMENTO_NUMERICO = C.ORCAMENTO_NUMERICO, 1.0
        try:
            confirmar.abrir_como(da_folha)  # a resposta do = é a confirmada, e é com ela que se compara. A folha é desta linha de execução: nada passa para a de fora
            with D.durante(guardadas):
                certo = confirmar.regiao(no, amb, C._conferir_finito(C.avaliar_grandeza(no, amb)), lambda: C.avaliar_grandeza(no, amb))
            if da_folha is not None and confirmar.COINCIDEM in confirmar.folha().ressalvas:
                da_folha.ressalvas.add(confirmar.COINCIDEM)  # ceil(s), com s igual a 1 só até onde se conferiu: o aviso do = vale para a seta
            try:
                bateu = _perto(C._conferir_finito(C.avaliar_grandeza(forma, amb)), certo, conferido=True)
                if bateu and para_selo is not None:
                    local = confirmar.folha()
                    if not local.ressalvas and not local.sem_tempo:
                        validado = certo
                return bateu
            except (C.Aviso, C.ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError):
                return _pela_escala(forma, amb, certo)  # ln(2 [L]) - ln(1 [L]): a fórmula só vale inteira, e não termo a termo
        finally:
            C.ORCAMENTO_NUMERICO = orcamento

    try:
        iguais = com_prazo(conta, TETO)
    except (U.ErroDeUnidade, T.ErroDeTexto):
        raise
    except (C.Aviso, C.ErroDeCalculo, ArithmeticError, ValueError, TypeError, AttributeError, RuntimeError) as e:  # RuntimeError: os autovalores do = que não convergem
        if isinstance(e, C.Aviso) or any(n == L.Nome("∞") for n in C._nos(forma)):  # a - a é 0 com qualquer a; e ∞ não é número que se compare
            return None
        if isinstance(e, C.ForaDoDominio) or tem(e, *DE_REGRA):
            raise
        try:
            return NAO_CONFERIDA if com_prazo(lambda: _provada(no, forma, amb), TETO) is None else None
        except C.ErroDeCalculo:
            return NAO_CONFERIDA
    if iguais is None:
        return NAO_CONFERIDA
    if not iguais:
        raise C.ErroDeCalculo(DIFERENTE)
    # A entrega acontece na thread chamadora e só após a comparação.
    # Um cálculo que estourou o prazo nunca escreve na lista da região.
    if validado is not None:
        para_selo.append(validado)
    return None


SORTEIOS = 8  # quantos pontos comparam a fórmula com a conta direta


def conferir(no, forma, condicoes, amb, livres=(), *, para_selo=None) -> str | None:
    """Devolve o aviso, se houver. Compara a fórmula com a conta direta: com os valores da folha, ou com três sorteios das letras sem valor. ErroDeCalculo se não bate. O
    que a conta direta não alcança (ou não alcança a tempo) fica sem conferência."""
    if so_em_letras(no, amb):
        return None
    if not livres and not _nomes_soltos(forma, amb):
        return travar(no, forma, amb, para_selo=para_selo)
    if not tem_especial(no, amb):
        usadas = [amb.nomes[n.nome][1] for n in C._nos(no) if isinstance(n, L.Chamada) and n.nome in amb.nomes]
        if any(isinstance(f, C._Funcao) and f.forma is not None for f in usadas):  # f(0) →, com x/x guardada: a fórmula 1 não sabe do 0/0
            try:
                certo = direta(no, amb)
            except (C.Aviso, U.ErroDeUnidade):  # f(c + 1): continua em letras
                return None
            if not _perto(C.avaliar_grandeza(forma, amb), certo):
                raise C.ErroDeCalculo(DIFERENTE)
            return None
    escrita = any(nome in ESPECIAIS for nome, _n in _oficiais(no, amb))
    letras = sorted({n.nome for n in C._nos(no) if isinstance(n, L.Nome) and (n.nome in livres or n.nome not in amb.nomes
                                                                             and n.nome not in C.CONSTANTES and n.nome != "∞" and U.constante(n.nome) is None)})
    indices = {n.args[0 if nome in ("sum", "prod") else 1].nome for nome, n in _oficiais(no, amb)
               if nome in ESPECIAIS | {"derivada", "resolver"} and len(n.args) > 1 and isinstance(n.args[0 if nome in ("sum", "prod") else 1], L.Nome)}
    letras = [n for n in letras if n not in indices]
    demorada = tem_especial(no, amb)  # integral, soma, derivada: longe do zero, cada ponto pode custar segundos
    fim, simbolos = time.monotonic() + (1.5 if demorada else 0.5), [sp.Symbol(n, real=True) for n in letras]
    orcamento, C.ORCAMENTO_NUMERICO = C.ORCAMENTO_NUMERICO, 1.0  # a conferência não pode custar mais que a conta
    try:
        for v in itertools.chain(_sorteios(simbolos, condicoes, SORTEIOS if escrita else 3), () if demorada else _sorteios(simbolos, condicoes, 2, LONGE)) if letras else [{}]:
            if time.monotonic() > fim:
                return None
            locais = {s.name: U.pura(x) for s, x in v.items()}
            try:
                q = C.avaliar_grandeza(forma, amb, locais)
                if letras and escrita and isinstance(q, U.Grandeza) and C.eh_complexo(q.valor):  # conta real, resposta complexa
                    raise C.ErroDeCalculo(CASOS)
            except (C.Aviso, C.ErroDeCalculo, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError) as e:
                if tem(e, *codigos(CASOS)):
                    raise
                continue
            try:
                certo = direta(no, amb, locais)
            except C.ErroDeCalculo as e:
                if letras and escrita and tem(e, *DIVISAO_POR_ZERO):  # a conta não existe ali, e a fórmula daria número
                    raise C.ErroDeCalculo(CASOS) from None
                if not letras and not escrita:  # f(−0,5) →, com f guardada: o argumento caiu fora do que se sabe
                    return diz("condicoes.nao_conta_direta_confirma_valor", f"a conta direta não confirma este valor: {e}", e=e)
                continue
            except (C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError):
                continue
            if not _perto(q, certo, "1e-7"):
                raise C.ErroDeCalculo(DIFERENTE)
        return None
    finally:
        C.ORCAMENTO_NUMERICO = orcamento
