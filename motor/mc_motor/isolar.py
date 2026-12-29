# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""isolar(equação; letra): a fórmula com a letra sozinha de um lado, e a condição para ela valer.

A equação se desfaz de fora para dentro, um passo por vez (tira o termo, divide pelo fator, aplica a função inversa), e cada passo
guarda a condição dele. A letra que aparece em mais de um lugar sai pela equação de grau 1 ou 2. Todas as letras são números reais.

A condição mostrada é suficiente: onde ela vale, a resposta existe e resolve a equação. As condições da própria equação (um
denominador, o que está dentro de uma raiz) entram também. No fim a resposta volta para a equação escrita, em valores sorteados
com semente fixa que cumprem a condição; se não fecha, ou se não há como conferir, a função recusa em vez de mostrar.

Duas ou três letras de um sistema linear, `isolar([eq1 | eq2]; [x | y])`, moram em isolar_sistema.py."""
from __future__ import annotations

import random
from dataclasses import dataclass
from functools import lru_cache

import mpmath
import sympy as sp

from .mensagens import Molde, diz, frase, nem
from . import calculo as C
from . import linear as L
from . import matrizes as M
from . import simbolico as S
from . import textos as T
from . import unidades as U

USO = diz("isolar.isolar_equacao_letra_como_isolar", "isolar(equação; letra), como em isolar(F = m·a; a)")
NAO_SEI = Molde("isolar.nao_consigo_isolar_nesta_equacao", "não consigo isolar {x} nesta equação: use resolver(equação; {x}; chute), que dá o número")
SEM_SOLUCAO = diz("isolar.nao_equacao_solucao_real", "a equação não tem solução real")
FUNCOES = {"sin", "cos", "tan", "cot", "sec", "csc", "asin", "acos", "atan", "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
           "exp", "ln", "log", "sqrt", "root", "abs"}
MAX_PASSOS = 24
MAX_SOLUCOES = 8
AMOSTRAS = 8


class RaizReal(sp.Function):
    """A raiz real de índice ímpar, que existe também para número negativo: root(x; n)."""
    nargs = 2
    is_real = True

    @classmethod
    def eval(cls, u, n):
        if u.is_Rational or u.is_nonnegative:
            return sp.real_root(u, n)
        return None

    def _eval_evalf(self, prec):
        u = self.args[0].evalf(mpmath.libmp.prec_to_dps(prec))
        n = self.args[1]
        return sp.sign(u) * abs(u) ** (sp.Integer(1) / n) if u.is_number and u.is_real else None


@dataclass(frozen=True)
class Condicao:
    """`meio` tem a relação `rel` com zero; em "entre" e "dentro", fica de `de` a `ate` (com as pontas, ou sem elas)."""
    rel: str
    meio: object
    de: object = None
    ate: object = None

    def trocar(self, x, por):
        return Condicao(self.rel, self.meio.subs(x, por), self.de, self.ate)

    def partes(self) -> list:
        """[(relação, expressão)], todas contra zero."""
        if self.rel in ("entre", "dentro"):
            r = "≥" if self.rel == "entre" else ">"
            return [(r, self.meio - self.de), (r, self.ate - self.meio)]
        return [(self.rel, self.meio)]


@dataclass(frozen=True)
class Solucao:
    valor: object
    condicoes: tuple = ()


def eh(no, amb) -> bool:
    """A região pede isolar? Uma função com esse nome, definida na folha, é a da pessoa."""
    return isinstance(no, L.Chamada) and no.nome == "isolar" and no.nome not in amb.nomes


def _sem_parenteses(no):
    while isinstance(no, L.Parenteses):
        no = no.expr
    return no


# ---------- a equação ----------

def _ler(no, amb):
    """(equação, letra), conferidas. **A regra das letras mora aqui**: em isolar, um nome com valor na folha continua letra. No
    resto do → ele entra com o valor."""
    if len(no.args) != 2:
        raise C.ErroDeCalculo(diz("isolar.isolar_pede", f"isolar pede {USO}", USO=USO))
    equacao, letra = _sem_parenteses(no.args[0]), _sem_parenteses(no.args[1])
    if not (isinstance(equacao, L.Operacao) and equacao.op == "="):
        raise C.ErroDeCalculo(diz("isolar.isolar_pede_equacao_meio", f"isolar pede uma equação, com = no meio: {USO}", USO=USO))
    if not isinstance(letra, L.Nome):
        raise C.ErroDeCalculo(diz("isolar.isolar_pede_letra_segundo_lugar", f"isolar pede uma letra no segundo lugar: {USO}", USO=USO))
    if S._contar(equacao) > S.MAX_NOS:
        raise C.ErroDeCalculo(diz("isolar.equacao_grande_demais_isolar_500", "equação grande demais para o isolar (mais de 500 partes)"))
    x = letra.nome
    if x in C.CONSTANTES and x not in amb.nomes:
        raise C.ErroDeCalculo(diz("isolar.nao_constante_letra_livre_use", f"{x} é uma constante ({C.CONSTANTES_DESCRICAO.get(x, 'número pi')}), não uma letra livre: use outro nome", x=x, pi=C.CONSTANTES_DESCRICAO.get(x, 'número pi')))
    for n in C._nos(equacao):
        if isinstance(n, L.Nome) and n.nome in ("i", "j") and n.nome not in amb.nomes:
            raise C.ErroDeCalculo(diz("isolar.isolar_trabalha_numeros_reais_unidade", f"isolar trabalha com números reais, e {n.nome} é a unidade imaginária: use outro nome", nome=n.nome))
        if isinstance(n, (L.Nome, L.Chamada)) and n.nome in amb.nomes:
            valor = amb.nomes[n.nome][1]
            if isinstance(n, L.Chamada) or isinstance(valor, C._Funcao):
                raise C.ErroDeCalculo(diz("isolar.funcao_folha_isolar_escreva_conta", f"{n.nome} é uma função da folha: no isolar, escreva a conta dela na equação", nome=n.nome))
            if isinstance(valor, T.Texto) or (isinstance(valor, M.Matriz) and not valor.lista):
                raise C.ErroDeCalculo(diz("isolar.nao_e_numero." + ("texto" if isinstance(valor, T.Texto) else "matriz"), f"{n.nome} é um {'texto' if isinstance(valor, T.Texto) else 'vetor ou matriz'}: isolar trabalha "
                                      "com letras que valem um número", nome=n.nome))
        elif isinstance(n, L.Chamada) and C.nome_oficial(n.nome) not in FUNCOES:
            raise C.ErroDeCalculo(diz("isolar.nao_isolar_trabalha", f"isolar não trabalha com {n.nome}", nome=n.nome))
        elif isinstance(n, (L.MatrizLiteral, L.Indice, L.Faixa, L.MaisMenos, L.Texto, L.Nao, L.Fatorial)):
            raise C.ErroDeCalculo(diz("isolar.isolar_trabalha_contas_numeros_raiz", "isolar trabalha com contas de números: + − · / ^, raiz, exp, ln e as trigonométricas"))
        elif isinstance(n, L.Operacao) and n is not equacao and n.op not in ("+", "-", "*", "/", "^"):
            raise C.ErroDeCalculo(diz("isolar.isolar_pede_equacao_so_sem", "isolar pede uma equação só, sem comparações dentro dela"))
    if not any(isinstance(n, L.Nome) and n.nome == x for n in C._nos(equacao)):
        raise C.ErroDeCalculo(diz("isolar.nao_letra_aparece_equacao", f"a letra {x} não aparece na equação", x=x))
    return equacao, x


class _DaEquacao(S._Conversor):
    """A árvore em SymPy, com todas as letras reais, e as condições para a equação existir."""

    def __init__(self, proprios):
        super().__init__("simbolico")
        self.proprios, self.vazio, self.dominio = proprios, C.Ambiente(), []

    def nome(self, nome, amb, livres):
        if nome in C.CONSTANTES and nome not in self.proprios:
            return C.CONSTANTES[nome]
        return sp.Symbol(nome, real=True)

    def ler(self, no):
        return self.expr(no, self.vazio, {})

    def expr(self, no, amb, livres):
        if isinstance(no, L.Operacao) and no.op == "/":
            self.dominio.append(Condicao("≠", super().expr(no.dir, amb, livres)))
        if isinstance(no, L.Operacao) and no.op == "^":
            base, p = super().expr(no.esq, amb, livres), super().expr(no.dir, amb, livres)
            if not p.is_Rational:
                if base is not sp.E:
                    self.dominio.append(Condicao(">", base))
            else:
                if p < 0:
                    self.dominio.append(Condicao("≠", base))
                if p.q > 1:  # no motor, a potência fracionária de número negativo não é real
                    self.dominio.append(Condicao("≥", base))
        return super().expr(no, amb, livres)

    def chamada(self, no, amb, livres):
        nome, args = C.nome_oficial(no.nome), [self.expr(a, amb, livres) for a in no.args]
        u = args[0] if args else None
        if nome == "root" and len(args) == 2:
            n = args[1]
            if not (n.is_Integer and 2 <= n <= 60):
                raise C.ErroDeCalculo(diz("isolar.isolar_pede_raiz_indice_inteiro", "isolar pede raiz de índice inteiro, de 2 a 60"))
            if n % 2:
                return RaizReal(u, n)
            self.dominio.append(Condicao("≥", u))
            return u ** sp.Rational(1, n)
        if u is not None:
            if nome == "sqrt":
                self.dominio.append(Condicao("≥", u))
            elif nome in ("ln", "log"):
                self.dominio += [Condicao(">", a) for a in args] + [Condicao("≠", a - 1) for a in args[1:]]
            elif nome in ("asin", "acos"):
                self.dominio.append(Condicao("entre", u, sp.Integer(-1), sp.Integer(1)))
            elif nome == "atanh":
                self.dominio.append(Condicao("dentro", u, sp.Integer(-1), sp.Integer(1)))
            elif nome == "acosh":
                self.dominio.append(Condicao("≥", u - 1))
            elif nome in ("tan", "sec"):
                self.dominio.append(Condicao("≠", sp.cos(u)))
            elif nome in ("cot", "csc"):
                self.dominio.append(Condicao("≠", sp.sin(u)))
        if nome in ("ln", "log") and args:
            r = sp.log(u)
            return r if nome == "ln" else r / sp.log(args[1] if len(args) > 1 else 10)
        return super().chamada(no, amb, livres)


# ---------- as condições ----------

def _vale(rel: str, e):
    """True, False ou None (depende das letras)."""
    if e.is_number:
        v = sp.N(e, 30)
        if e.is_zero or abs(v) < sp.Float("1e-25"):
            return rel == "≥" if e.is_zero or sp.simplify(e) == 0 else None
        return bool(v > 0) if rel != "≠" else True
    if rel == "≠":
        return False if e.is_zero else True if e.is_nonzero or e.is_positive or e.is_negative else None
    if rel == ">":
        return True if e.is_positive else False if e.is_nonpositive else None
    return True if e.is_nonnegative else False if e.is_negative else None


def _arrumar(e):
    """A forma mais curta entre a escrita, a de um denominador só e a fatorada."""
    formas = [e]
    for f in (sp.together, lambda v: sp.factor(sp.together(v)), sp.cancel, sp.expand):
        try:
            formas.append(f(e))
        except (sp.PolynomialError, NotImplementedError):
            pass
    return min(formas, key=sp.count_ops)


def _sinal(c: Condicao) -> list:
    """A mesma condição de sinal, só com as partes que mandam nele: T/(2π) ≥ 0 é T ≥ 0, e 1/f² > 0 é f ≠ 0. Cada parte tirada do
    lado de baixo, ou de uma potência par, deixa a condição dela."""
    e = sp.factor(sp.together(c.meio))
    if e.is_Add:
        return [Condicao(c.rel, _arrumar(c.meio))]
    fica, saida, embaixo = sp.Integer(1), [], False
    for f in sp.Mul.make_args(e):
        base, p = f.as_base_exp()
        if f.is_number:
            fica *= sp.Integer(1 if f.is_positive else -1) if f.is_positive or f.is_negative else f
        elif not (p.is_Integer and base.is_real):
            if _vale(">", f) is not True:
                fica *= f
        else:
            if p < 0 or (p % 2 == 0 and c.rel == ">"):
                saida.append(Condicao("≠", base))
            if p % 2 and _vale(">", base) is not True:
                fica *= base if p > 0 else 1 / base
                embaixo |= p < 0
    if fica == 1:
        return saida
    if fica == -1:
        return [*saida, Condicao(c.rel, sp.Integer(-1))]
    so_embaixo = embaixo and sp.fraction(fica)[0].is_number
    return [*saida, Condicao(">" if so_embaixo else c.rel, 1 / fica if so_embaixo else fica)]


def _limpar(condicoes) -> tuple | None:
    """As condições sem as que sempre valem, sem as que saem das outras e sem repetir; None se uma delas nunca vale."""
    soltas: list = []

    def por(c):
        v = [_vale(r, sp.factor(e) if r == "≠" else _arrumar(e)) for r, e in c.partes()]
        if not all(v) and False not in v and c not in soltas:
            soltas.append(c)
        return False not in v

    for c in condicoes:
        if c.rel == "≠":  # cada fator, de cima e de baixo
            novas = [Condicao("≠", -b if b.could_extract_minus_sign() else b) for lado in sp.fraction(sp.together(c.meio))
                     for b in (f.as_base_exp()[0] for f in sp.Mul.make_args(sp.factor(lado)))]
        elif c.rel in ("entre", "dentro"):
            novas = [Condicao(c.rel, _arrumar(c.meio), c.de, c.ate)]
        else:
            novas = _sinal(c)
        if _vale("≠", c.meio) is False and c.rel == "≠" or not all([por(n) for n in novas]):
            return None
    # o sinal que uma condição já garante serve às outras: com b > 0, b·e^y > 0 não precisa aparecer
    for rel, tipo in ((">", "positive"), ("≥", "nonnegative")):
        for c in [c for c in soltas if c.rel == rel and c.meio.is_Symbol]:
            troca = sp.Symbol(c.meio.name, **{tipo: True})
            soltas = [d for d in soltas if d == c or not all(_vale(r, e) for r, e in d.trocar(c.meio, troca).partes())]
    nulas = {c.meio for c in soltas if c.rel == "≠"}
    soltas = list(dict.fromkeys(Condicao(">", c.meio) if c.rel == "≥" and {c.meio, -c.meio} & nulas else c for c in soltas))  # T ≥ 0 e T ≠ 0
    fortes = [c.meio for c in soltas if c.rel == ">"]
    soltas = [c for c in soltas if not (c.rel in (">", "≥") and c.meio.is_Pow and c.meio.base in fortes)]  # potência de positivo
    partes = {b for m in fortes for b in (f.as_base_exp()[0] for f in sp.Mul.make_args(m))} | {m * k for m in fortes for k in (1, -1)}
    return tuple(c for c in soltas if not (c.rel == "≠" and c.meio in partes or c.rel == "≥" and c.meio in fortes))


# ---------- a letra sai ----------

class _Isolador:
    def __init__(self, x, inteiro):
        self.x, self.inteiro, self.passos, self.usou = x, inteiro, 0, False

    def nao_sei(self):
        return C.ErroDeCalculo(NAO_SEI.format(x=self.x.name))

    def resolver(self, g, c) -> list:
        """Todas as soluções de g(x) = c, com c sem x: [Solucao]."""
        self.passos += 1
        if self.passos > MAX_PASSOS:
            raise self.nao_sei()
        x = self.x
        if g == x:
            return [Solucao(c)]
        if g.is_Add:
            solto, dep = g.as_independent(x, as_Add=True)
            if solto != 0:
                return self.resolver(dep, c - solto)
        elif g.is_Mul:
            solto, dep = g.as_independent(x, as_Add=False)
            if solto != 1:
                return self.com(self.resolver(dep, c / solto), Condicao("≠", solto))
        elif isinstance(g, (sp.Pow, sp.exp)):
            return self.potencia(g, c)
        elif g.is_Function:
            return self.funcao(g, c)
        return self.polinomio(g - c)

    @staticmethod
    def com(solucoes, *condicoes) -> list:
        return [Solucao(s.valor, (*condicoes, *s.condicoes)) for s in solucoes]

    def dos_dois_sinais(self, u, r, *condicoes) -> list:
        """u = r ou u = −r."""
        if isinstance(r, sp.Abs):  # ±|a| é ±a
            r = r.args[0]
        return self.com(self.cada(u, [r] if r == 0 else [r, -r]), *condicoes)

    def cada(self, u, valores) -> list:
        """u = v, para cada um dos valores: são casos separados, e o mesmo n inteiro serve a todos."""
        antes, saida = self.usou, []
        for v in valores:
            self.usou = antes
            saida += self.resolver(u, v)
        return saida

    def potencia(self, g, c) -> list:
        base, p = g.as_base_exp()
        if not p.has(self.x):
            if not p.is_Rational:  # x^k: com a base positiva, que a equação já pede
                return self.com(self.resolver(base, c ** (1 / p)), Condicao(">", c), Condicao("≠", p))
            if p < 0:
                return self.com(self.resolver(base ** -p, 1 / c), Condicao("≠", c))
            if p.q > 1:  # base ≥ 0 (o domínio) e a potência também
                return self.com(self.resolver(base, c ** (1 / p)), Condicao("≥", c))
            if p % 2:
                return self.resolver(base, RaizReal(c, p))
            return self.dos_dois_sinais(base, sp.root(c, p), Condicao("≥", c))
        if base.has(self.x):
            raise self.nao_sei()
        condicoes = [Condicao(">", c)]
        if base is sp.E:
            return self.com(self.resolver(p, sp.log(c)), *condicoes)
        return self.com(self.resolver(p, sp.log(c) / sp.log(base)), *condicoes, Condicao(">", base), Condicao("≠", base - 1))

    def giros(self, passo):
        if self.usou:
            raise self.nao_sei()
        self.usou = True
        return passo * self.inteiro

    def funcao(self, g, c) -> list:
        u, um = g.args[0], sp.Integer(1)
        if isinstance(g, RaizReal):
            return self.resolver(u, c ** g.args[1])
        if isinstance(g, sp.log):
            k, base = c.as_independent(sp.log, as_Add=False)  # log(x) = a, na base 10, é x = 10^a
            return self.resolver(u, base.args[0] ** k if isinstance(base, sp.log) and base.is_number else sp.exp(c))
        if isinstance(g, sp.Abs):
            return self.dos_dois_sinais(u, c, Condicao("≥", c))
        if isinstance(g, (sp.sec, sp.csc, sp.cot)):
            f = {sp.sec: sp.cos, sp.csc: sp.sin, sp.cot: sp.tan}[type(g)]
            if f is sp.tan:  # cot(u) = c tem solução para todo c, também para c = 0
                return self.resolver(u, sp.pi / 2 - sp.atan(c) + self.giros(sp.pi))
            return self.com(self.funcao(f(u), 1 / c), Condicao("≠", c))
        if isinstance(g, (sp.sin, sp.cos)):
            volta, faixa = self.giros(2 * sp.pi), Condicao("entre", c, -um, um)
            a, b = (sp.asin(c), sp.pi - sp.asin(c)) if isinstance(g, sp.sin) else (sp.acos(c), -sp.acos(c))
            lados = [a] if sp.simplify((a - b) / (2 * sp.pi)).is_integer else [a, b]
            return self.com([s for v in lados for s in self.resolver(u, v + volta)], faixa)
        if isinstance(g, sp.tan):
            return self.resolver(u, sp.atan(c) + self.giros(sp.pi))
        if isinstance(g, sp.asin):
            return self.com(self.resolver(u, sp.sin(c)), Condicao("entre", c, -sp.pi / 2, sp.pi / 2))
        if isinstance(g, sp.acos):
            return self.com(self.resolver(u, sp.cos(c)), Condicao("entre", c, sp.Integer(0), sp.pi))
        if isinstance(g, sp.atan):
            return self.com(self.resolver(u, sp.tan(c)), Condicao("dentro", c, -sp.pi / 2, sp.pi / 2))
        if isinstance(g, sp.sinh):
            return self.resolver(u, sp.asinh(c))
        if isinstance(g, sp.cosh):
            return self.dos_dois_sinais(u, sp.acosh(c), Condicao("≥", c - 1))
        if isinstance(g, sp.tanh):
            return self.com(self.resolver(u, sp.atanh(c)), Condicao("dentro", c, -um, um))
        if isinstance(g, sp.asinh):
            return self.resolver(u, sp.sinh(c))
        if isinstance(g, sp.acosh):
            return self.com(self.resolver(u, sp.cosh(c)), Condicao("≥", c))
        if isinstance(g, sp.atanh):
            return self.resolver(u, sp.tanh(c))
        raise self.nao_sei()

    def polinomio(self, f) -> list:
        """f(x) = 0, com x em mais de um lugar: fatores de grau 1 ou 2 em x, ou numa parte que contém todos os x."""
        numerador = sp.expand(sp.fraction(sp.together(f))[0])
        if numerador == 0:
            raise C.ErroDeCalculo(diz("isolar.equacao_vale_qualquer_valor_dois", f"a equação vale para qualquer valor de {self.x.name} em que os dois lados existem", name=self.x.name))
        if not numerador.has(self.x):
            v = _vale("≠", sp.factor(numerador))
            raise C.ErroDeCalculo(SEM_SOLUCAO if v else diz("isolar.letra_some_equacao_ha_isolar", f"a letra {self.x.name} some da equação: não há o que isolar", name=self.x.name))
        try:
            k, fatores = sp.factor_list(numerador)
        except (sp.PolynomialError, NotImplementedError):
            k, fatores = 1, [(numerador, 1)]
        soltos = [Condicao("≠", f) for f, _e in fatores if not f.has(self.x)]
        saida, antes = [], self.usou
        for fator, _e in fatores:
            if fator.has(self.x):
                self.usou = antes
                saida += self.com(self.fator(fator), *soltos)
        return saida

    def fator(self, f) -> list:
        x = self.x
        pecas = sorted((s for s in sp.preorder_traversal(f) if s != x and s.has(x) and (s.is_Function or s.is_Pow)),
                       key=lambda s: (sp.count_ops(s), sp.default_sort_key(s)))
        for peca in [x, *dict.fromkeys(pecas)]:
            t = sp.Dummy("t", real=True)
            q = f if peca == x else sp.expand(f).subs(peca, t)
            alvo = x if peca == x else t
            if (peca != x and q.has(x)) or not q.is_polynomial(alvo):
                continue
            p = sp.Poly(q, alvo)
            graus = [m[0] for m in p.monoms()]
            if p.degree() > 2:
                if peca == x and len(graus) == 2 and 0 in graus:  # a·xⁿ + b
                    n, a = p.degree(), p.LC()
                    return self.com(self.resolver(x ** n, -p.nth(0) / a), Condicao("≠", a))
                continue
            if p.degree() == 2:
                a, b, c = (p.nth(k) for k in (2, 1, 0))
                if b == 0:
                    valores = self.dos_dois_sinais_de(-c / a)
                else:
                    delta = sp.factor(b ** 2 - 4 * a * c)
                    if delta == 0:
                        valores = [Solucao(-b / (2 * a))]
                    else:
                        r = sp.sqrt(delta)
                        r = r.args[0] if isinstance(r, sp.Abs) else r
                        valores = [Solucao((-b + s * r) / (2 * a), (Condicao("≥", delta),)) for s in (1, -1)]
            else:
                a, c = p.nth(1), p.nth(0)
                valores = [Solucao(-c / a)]
            if peca == x:
                return self.com(valores, Condicao("≠", a))
            return [s for v in valores for s in self.com(self.cada(peca, [v.valor]), Condicao("≠", a), *v.condicoes)]
        raise self.nao_sei()

    @staticmethod
    def dos_dois_sinais_de(c) -> list:
        r = sp.sqrt(c)
        r = r.args[0] if isinstance(r, sp.Abs) else r
        return [Solucao(v, (Condicao("≥", c),)) for v in ([r] if r == 0 else [r, -r])]


# ---------- a conferência ----------

def _confere(esq, dir_, x, s: Solucao, inteiro) -> bool:
    """A resposta, posta na equação, fecha em valores que cumprem a condição? Só False (não fecha, ou não achei valores) recusa."""
    letras = sorted((esq.free_symbols | dir_.free_symbols | s.valor.free_symbols) - {x}, key=lambda t: t.name)
    sorte = random.Random(20)
    boas = 0
    for volta in range(400 if letras else 1):
        teto = (4, 1, 12, 40)[volta % 4]
        valores = {t: sp.Integer(sorte.randint(-3, 3)) if t == inteiro else
                   sp.Rational(sorte.randint(1 if t.is_positive else -97 * teto, 97 * teto), 97) for t in letras}
        try:
            if not all(_cumpre(r, e.subs(valores)) for c in s.condicoes for r, e in c.partes()):
                continue
            v = sp.N(s.valor.subs(valores), 60)
            if not v.is_real:
                return False
            a, b = (sp.N(lado.subs(valores).subs(x, v), 50) for lado in (esq, dir_))
            if not (a.is_real and b.is_real) or abs(a - b) > sp.Float("1e-25") * max(1, abs(a), abs(b)):
                return False
        except (ZeroDivisionError, OverflowError):
            continue
        boas += 1
        if boas >= AMOSTRAS:
            return True
    return boas >= (3 if letras else 1)


def _cumpre(rel, e) -> bool:
    v = sp.N(e, 50)
    if not v.is_real:
        return False
    perto = abs(v) < sp.Float("1e-40")
    return not perto if rel == "≠" else (v > 0 and not perto) if rel == ">" else (v > 0 or perto)


_INTEIROS = ("n", "k", *(f"n_{i}" for i in range(1, 10)))


@lru_cache(maxsize=64)
def _resolver(equacao, nome: str, proprios: frozenset, ocupados: frozenset) -> tuple:
    conversor = _DaEquacao(proprios)
    esq, dir_ = conversor.ler(equacao.esq), conversor.ler(equacao.dir)
    x = sp.Symbol(nome, real=True)
    usados = {s.name for s in esq.free_symbols | dir_.free_symbols} | proprios | ocupados
    inteiro = sp.Symbol(next((n for n in _INTEIROS if n not in usados), "n_inteiro"), integer=True)
    isolador = _Isolador(x, inteiro)
    if esq.has(x) and dir_.has(x):
        brutas = isolador.polinomio(esq - dir_)
    elif not (esq.has(x) or dir_.has(x)):  # x − x = 2
        brutas = isolador.polinomio(esq - dir_)
    else:
        brutas = isolador.resolver(*((esq, dir_) if esq.has(x) else (dir_, esq)))
    saida = []
    for b in brutas:
        condicoes = _limpar([*b.condicoes, *(c.trocar(x, b.valor) for c in conversor.dominio)])
        if condicoes is None:
            continue
        valor = _arrumar(b.valor)
        if all(valor != s.valor for s in saida):
            saida.append(Solucao(valor, condicoes))
    if not saida:
        raise C.ErroDeCalculo(SEM_SOLUCAO)
    if len(saida) > MAX_SOLUCOES:
        raise C.ErroDeCalculo(NAO_SEI.format(x=nome))
    for s in saida:
        if s.valor.has(sp.I, sp.nan, sp.zoo, sp.oo) or not _confere(esq, dir_, x, s, inteiro):
            raise C.ErroDeCalculo(diz("isolar.nao_consegui_conferir_resposta_isolar", f"não consegui conferir a resposta de isolar {nome}: use resolver(equação; {nome}; chute)", nome=nome))
    return tuple(saida), inteiro


def solucoes(no, amb, prazo: float | None = None, livres=()) -> tuple:
    """(soluções, letra do inteiro) de isolar(equação; letra), com prazo. `livres`: os parâmetros da função em que a conta está."""
    equacao, x = _ler(no, amb)
    proprios = frozenset(n for n in _nomes(equacao) if n in amb.nomes or n in livres)
    try:
        return S.com_prazo(lambda: _resolver(equacao, x, proprios, frozenset(n for n in _INTEIROS if n in amb.nomes)), prazo)
    except S.NaoSimbolico as e:
        raise C.ErroDeCalculo(frase(e)) from None
    except (RecursionError, MemoryError):
        raise C.ErroDeCalculo(diz("isolar.equacao_ficou_grande_demais_isolar", "a equação ficou grande demais para o isolar")) from None


# ---------- os valores da folha ----------

SO_REAIS = Molde("isolar.vale_numero_complexo_formula_isolar", "{} vale um número complexo, e a fórmula do isolar só vale para letras reais", "valor")


def _nomes(no) -> list:
    return list(dict.fromkeys(n.nome for n in C._nos(no) if isinstance(n, L.Nome)))


def _potencias_em_letra(no) -> list:
    """[(base, expoente)] com a letra que se isola na base e outra letra no expoente: em x^n = 9, só sai a solução com x > 0."""
    x = _sem_parenteses(no.args[1]).nome
    return [(n.esq, n.dir) for n in C._nos(no.args[0]) if isinstance(n, L.Operacao) and n.op == "^" and x in _nomes(n.esq)
            and any(e != x and e not in C.CONSTANTES for e in _nomes(n.dir))]


def _nao_reais(no, amb, locais=()) -> list:
    """As letras da equação, fora as que se isolam, com valor que não é real. Toda a conta supõe letras reais: |a|² vira a²."""
    isoladas, ruins = _nomes(no.args[1]), []
    for n in _nomes(no.args[0]):
        q = locais[n] if n in locais else amb.nomes[n][1] if n in amb.nomes else None
        if n in isoladas or q is None or isinstance(q, (C._Funcao, C._Falhou, T.Texto)):
            continue
        valores = [C._num(e).valor for e in (q.elementos() if isinstance(q, M.Matriz) else [q])]
        if any(C.eh_complexo(v) if v.is_number else not v.is_real for v in valores):
            ruins.append(n)
    return ruins


def condicoes_de(no, amb, livres=()) -> list:
    """O que tem de valer para a fórmula valer: as condições de todas as soluções, e cada letra ser real."""
    from . import isolar_sistema
    isoladas = _nomes(no.args[1])
    achar = isolar_sistema.solucoes if isolar_sistema.eh(no) else solucoes
    letras = [n for n in _nomes(no.args[0]) if n not in isoladas and (n in amb.nomes or n in livres or n not in C.CONSTANTES)]
    return [*dict.fromkeys(c for s in achar(no, amb, livres=livres)[0] for c in s.condicoes),
            *(Condicao("real", sp.Symbol(n, real=True), n) for n in letras)]


# ---------- como aparece ----------

class _Escritor(S._Escritor):
    """O da seta, com a raiz real e com a ordem de costume nas somas."""

    def __init__(self, amb, casas=None, nomes=None):
        super().__init__("i", casas, nomes, frozenset(amb.nomes))

    def _no(self, e):
        if isinstance(e, RaizReal):
            return L.Chamada("root", (self.no(e.args[0]), self.no(e.args[1])))
        if e.is_Add and not any(S._tem_unidade(t) for t in e.args):  # b² − 4ac, e não −4ac + b²; o −b ± √ fica como se escreve
            termos = list(e.as_ordered_terms())
            k = next((k for k, t in enumerate(termos) if not t.could_extract_minus_sign()), 0)
            if k and not any(f.is_Pow and f.exp == sp.Rational(1, 2) for f in sp.Mul.make_args(termos[k])):
                termos.insert(0, termos.pop(k))
            arv = self.no(termos[0])
            for t in termos[1:]:
                menos = t.could_extract_minus_sign()
                arv = L.Operacao("-" if menos else "+", arv, self._termo(-t if menos else t))
            return arv
        return super()._no(e)


_SINAL_LATEX = {"≠": "\\neq", ">": ">", "≥": "\\geq", "<": "<", "≤": "\\leq"}


def _escrever_condicao(c: Condicao, escritor) -> tuple:
    from .escrita import expr_linear
    de = lambda e: (expr_linear(n := escritor.no(e)), S._latex_do_resultado(n))  # noqa: E731
    if c.rel in ("entre", "dentro"):
        r = "≤" if c.rel == "entre" else "<"
        (a, la), (m, lm), (b, lb) = de(c.de), de(c.meio), de(c.ate)
        return f"{a} {r} {m} {r} {b}", f"{la} {_SINAL_LATEX[r]} {lm} {_SINAL_LATEX[r]} {lb}"
    meio, rel, contra = c.meio, c.rel, sp.Integer(0)
    if meio.is_Add:  # x − 1 ≠ 0 fica x ≠ 1
        numero, resto = meio.as_independent(*meio.free_symbols, as_Add=True)
        meio, contra = resto, -numero
        if rel == "≠" and contra == 0 and len(meio.args) == 2:  # a − b ≠ 0 fica a ≠ b
            um, outro = sorted(meio.args, key=lambda t: t.could_extract_minus_sign())
            if outro.could_extract_minus_sign():
                meio, contra = um, -outro
    if meio.could_extract_minus_sign() and (not meio.is_Add or all(t.could_extract_minus_sign() for t in meio.args)):
        meio, contra, rel = -meio, -contra, {">": "<", "≥": "≤"}.get(rel, rel)
    (a, la), (b, lb) = de(meio), de(contra)
    return f"{a} {rel} {b}", f"{la} {_SINAL_LATEX[rel]} {lb}"


def mostrar(r, no, amb, opcoes: dict, livres=()) -> None:
    """Põe no resultado a fórmula, o desenho `a = F/m, se m ≠ 0` e as condições; avisa se um valor da folha quebra a condição."""
    from . import isolar_sistema
    from .escrita import expr_latex, expr_linear
    if isolar_sistema.eh(no):
        return isolar_sistema.mostrar(r, no, amb, opcoes, livres)
    todas, inteiro = solucoes(no, amb, livres=livres)
    x = _sem_parenteses(no.args[1]).nome
    escritor = _Escritor(amb, opcoes.get("casas"), C.nomes_da_resposta(no.args[0]))
    forma = S.em_decimal if opcoes.get("simbolico") == "decimal" else lambda e: e
    nos = [escritor.no(forma(s.valor)) for s in todas]
    if sum(map(S._contar, nos)) > S.MAX_RESULTADO:
        raise C.ErroDeCalculo(diz("isolar.resposta_ficou_grande_demais_mostrar", "a resposta ficou grande demais para mostrar"))
    r.valor = expr_linear(nos[0]) if len(nos) == 1 else expr_linear(L.MatrizLiteral(tuple((n,) for n in nos)))
    r.dimensao = None if len(nos) == 1 else [len(nos), 1]
    comuns = [c for c in todas[0].condicoes if all(c in s.condicoes for s in todas)]
    com_n = any(s.valor.has(inteiro) for s in todas)
    letra = expr_latex(L.Nome(x))
    partes, textos = [], {}
    escrever = lambda cs: [_escrever_condicao(c, escritor) for c in cs]  # noqa: E731
    for s, n in zip(todas, nos):
        proprias = escrever([c for c in s.condicoes if c not in comuns])
        partes.append(f"{letra}={S._latex_do_resultado(n)}" + ("\\ (\\text{se }" + ",\\ ".join(b for _a, b in proprias) + ")" if proprias else ""))
        for a, _b in proprias:
            textos.setdefault(a, []).append(str(len(partes)))
    gerais = escrever(comuns)
    if com_n:
        gerais.append((f"{inteiro.name} inteiro", f"{expr_latex(L.Nome(inteiro.name))}\\text{{ inteiro}}"))
    for base in dict.fromkeys(_sem_parenteses(b) for b, _e in _potencias_em_letra(no)):  # com n par, existe também a negativa
        gerais.append((f"{expr_linear(base)} > 0", f"{expr_latex(base)} > 0"))
    complexas = [n for n in _nao_reais(no, amb) if n not in livres]
    gerais += [(f"{n} real", f"{expr_latex(L.Nome(n))}\\text{{ real}}") for n in complexas]
    r.valor_latex = "\\ \\text{ ou }\\ ".join(partes) + (",\\quad\\text{se }" + ",\\ ".join(b for _a, b in gerais) if gerais else "")
    r.condicoes = [a for a, _b in gerais] + [f"{a} ({diz("isolar.solucoes", 'soluções') if len(k) > 1 else diz("isolar.solucao", 'solução')} {' e '.join(k)})" for a, k in textos.items()] or None
    r.tipo_valor = "simbolico"
    quebradas = dict.fromkeys(q for s in todas for q in quebra(s, amb, escritor))
    if complexas:
        r.aviso = SO_REAIS.format(complexas[0])
    elif quebradas:
        r.aviso = diz("isolar.valores_folha_vale_condicao", "com os valores da folha, não vale a condição " + " nem ".join(quebradas), quebradas=nem(quebradas))


def quebra(s: Solucao, amb, escritor=None, locais=None) -> list:
    """As condições que os valores da folha contrariam, escritas. Letra sem valor não conta."""
    escritor = escritor or _Escritor(amb)
    return [_escrever_condicao(c, escritor)[0] for c in s.condicoes if any(_falsa(r, e, amb, escritor, locais) for r, e in c.partes())]


def _falsa(rel, e, amb, escritor, locais=None) -> bool:
    try:
        q = C.avaliar_grandeza(escritor.no(e), amb, locais)
    except (C.ErroDeCalculo, ArithmeticError):  # A/P > 0 com P = 0: a condição nem existe, então não vale
        return True
    except (C.Aviso, U.ErroDeUnidade, ValueError, TypeError):
        return False
    for v in q.elementos() if isinstance(q, M.Matriz) else [q]:
        v = C._num(v).valor
        if not v.is_number:  # a letra da integral, da derivada ou do gráfico: sem prova, a conta vai ponto a ponto
            certo = _vale(rel, v)
            if certo is None and v.free_symbols == {C._H_LATERAL}:  # um passo pequeno para o lado do ponto
                sinal = C._sinal_lateral(v)
                certo = None if sinal is None else sinal != 0 if rel == "≠" else sinal > 0 if rel == ">" else sinal >= 0
            if certo is None:
                raise C.ErroDeCalculo(diz("isolar.condicao_isolar_depende_ponto", "a condição do isolar depende do ponto"))
            if not certo:
                return True
            continue
        v = sp.N(v, 30)
        if v.is_real is False or (v == 0 and rel in ("≠", ">")) or (v < 0 and rel != "≠"):
            return True
    return False


def numerico(no, amb, locais):
    """No =, o valor da fórmula com os números da folha; com mais de uma solução, um vetor coluna."""
    from . import isolar_sistema
    if isolar_sistema.eh(no):
        return isolar_sistema.numerico(no, amb, locais)
    todas, inteiro = solucoes(no, amb, livres=locais or ())
    complexas = _nao_reais(no, amb, locais or {})
    if complexas:
        raise C.ErroDeCalculo(SO_REAIS.format(complexas[0]))
    for _base, expoente in _potencias_em_letra(no):
        n = C._num(C.avaliar_grandeza(expoente, amb, locais)).valor
        if n.is_integer and n.is_even:
            raise C.ErroDeCalculo(diz("isolar.expoente_par_equacao_tambem_solucao", f"com este expoente par, a equação tem também a solução negativa: escreva o número no expoente, como em x^{n}", n=n))
    if any(s.valor.has(inteiro) for s in todas):
        raise C.ErroDeCalculo(diz("isolar.ha_infinitas_solucoes_cada_inteiro", f"há infinitas soluções, uma para cada {inteiro.name} inteiro: veja a fórmula com →", name=inteiro.name))
    escritor, valores = _Escritor(amb), []
    for s in todas:
        ruins = quebra(s, amb, escritor, locais)
        if ruins:
            raise C.ErroDeCalculo(diz("isolar.valores_folha_vale_condicao_isolar", f"com os valores da folha, não vale a condição {' nem '.join(ruins)} do isolar", ruins=nem(ruins)))
        valores.append(C._num(C.avaliar_grandeza(escritor.no(s.valor), amb, locais)))
    return valores[0] if len(valores) == 1 else M.criar([[v] for v in valores])
