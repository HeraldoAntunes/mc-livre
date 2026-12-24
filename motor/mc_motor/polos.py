# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Onde uma expressão pode crescer sem limite num trecho, por intervalos.

Procurar um polo por amostras sempre deixa um resto: ele pode estar entre duas delas, ou no pedaço que ninguém olhou. Aqui a expressão inteira é avaliada sobre
pedaços do trecho, com arredondamento para fora. Onde o resultado é limitado, não há polo, e isso é prova. O pedaço que não dá para limitar é cortado ao meio, até
ficar mínimo: esses são os suspeitos. Quem chama decide o que são. Aqui o intervalo só prova que não há polo; ele nunca diz que há.

Vale para as quatro operações, potência, as funções comuns, `se`, comparação, abs, max, min, floor e as funções da folha. Do que não conhece, não afirma nada."""
from __future__ import annotations

import dataclasses

from mpmath.ctx_iv import MPIntervalContext

from . import linear as L

MAX_PEDACOS = 1500  # avaliações por trecho
FUNDO = 44  # cortes ao meio: o menor pedaço é 2^-44 do trecho
MAX_SUSPEITOS = 12


class SemProva(ValueError):
    """A expressão tem algo que os intervalos daqui não conhecem."""


class _Ilimitado(ValueError):
    """Neste pedaço não se prova que o valor é limitado."""


class Conta:
    """`constante(no, locais)` devolve o número (mpmath) de uma parte sem a variável; `funcao(nome)`, (parâmetros, corpo, conta dela) de uma função da folha."""

    def __init__(self, constante, funcao, oficial, casas: int):
        self.iv = MPIntervalContext()
        self.iv.dps = casas
        self.constante, self.funcao, self.oficial = constante, funcao, oficial
        self.guardadas: dict = {}
        self.fundo = 0
        self.cauda = False  # no pedaço que vai até ∞, um valor sem limite não é polo: só importa o divisor que se anula

    def fixo(self, v):
        v = self.iv.mpf(v)
        return v * self.iv.mpf(["0.99999999999999999999", "1.00000000000000000001"])

    def limitado(self, t):
        if not (t.a > -self.iv.inf and t.b < self.iv.inf):  # também o que não é número
            if self.cauda:
                return t if t.a <= t.b else self.iv.mpf(["-inf", "inf"])
            raise _Ilimitado
        return t

    def de(self, no, locais: dict):
        """O intervalo de `no`, com `locais` = {nome: intervalo}."""
        if not (usados := _nomes(no) & locais.keys()):
            chave = id(no)
            if chave not in self.guardadas:
                self.guardadas[chave] = no, self.fixo(self.constante(no))
            return self.guardadas[chave][1]
        if isinstance(no, L.Nome):
            return locais[no.nome]
        if isinstance(no, L.Parenteses):
            return self.de(no.expr, locais)
        if isinstance(no, L.Oposto):
            return -self.de(no.arg, locais)
        if isinstance(no, L.Operacao):
            return self.limitado(self.operacao(no, locais))
        if isinstance(no, L.Chamada):
            return self.limitado(self.chamada(no, locais, usados))
        raise SemProva

    def operacao(self, no, locais):
        if no.op == "^":
            return self.potencia(self.de(no.esq, locais), self.de(no.dir, locais))
        if no.op not in ("+", "-", "*", "×", "/"):
            raise SemProva
        a, b = self.de(no.esq, locais), self.de(no.dir, locais)
        if no.op == "/":
            if not (b.a > 0 or b.b < 0):
                raise _Ilimitado
            return a / b
        return a + b if no.op == "+" else a - b if no.op == "-" else a * b

    def potencia(self, a, p):
        iv = self.iv
        n = iv.mpf(p.mid)
        inteiro = round(float(n.mid)) if abs(n.mid) < 1000 else None
        if inteiro is not None and p.a <= inteiro <= p.b and p.delta < iv.mpf("1e-15"):  # o expoente é inteiro, ou não se distingue dele
            if inteiro < 0 and not (a.a > 0 or a.b < 0):
                raise _Ilimitado
            exata = a ** abs(inteiro)
            exata = 1 / exata if inteiro < 0 else exata
            if p.delta < iv.mpf("1e-17") or a.a <= 0:
                return exata
        if a.a > 0:
            return iv.exp(p * iv.log(a))
        if a.a >= 0 and p.a > 0:
            return iv.mpf([0, max(1, iv.exp(p * iv.log(iv.mpf(a.b))).b)]) if a.b > 0 else iv.mpf(0)
        if p.a > 0:  # base negativa: raiz ímpar ou número complexo; o módulo é o que limita
            maior = max(abs(a.a), abs(a.b), iv.mpf(1))
            m = iv.exp(p * iv.log(iv.mpf(maior))).b
            return iv.mpf([-m, m])
        raise _Ilimitado

    def verdade(self, no, locais):
        """True, False, ou None quando o pedaço tem os dois."""
        no = L.tirar_estrutura(no)
        if isinstance(no, L.Operacao) and no.op in ("<", ">", "<=", ">=", "==", "<>", "=") and _nomes(no) & locais.keys():
            d = self.de(no.esq, locais) - self.de(no.dir, locais)
            if d.b < 0:
                return no.op in ("<", "<=", "<>")
            if d.a > 0:
                return no.op in (">", ">=", "<>")
        return None

    def chamada(self, no, locais, usados):
        iv, f = self.iv, self.funcao(no.nome)
        if f is not None:
            params, corpo, conta = f
            if len(params) != len(no.args) or self.fundo > 20:
                raise SemProva
            conta.fundo, conta.cauda = self.fundo + 1, self.cauda
            return conta.de(corpo, dict(zip(params, (self.de(a, locais) for a in no.args))))
        nome = self.oficial(no.nome)
        if nome in ("se", "if") and len(no.args) == 3:
            v = self.verdade(no.args[0], locais)
            if v is not None:
                return self.de(no.args[1 if v else 2], locais)
            a, b = self.de(no.args[1], locais), self.de(no.args[2], locais)
            return iv.mpf([min(a.a, b.a), max(a.b, b.b)])
        args = [self.de(a, locais) for a in no.args]
        if nome in ("max", "min") and args:
            m = max if nome == "max" else min
            return iv.mpf([m(a.a for a in args), m(a.b for a in args)])
        if nome == "root" and len(args) == 2:
            return self.potencia(args[0], 1 / args[1])
        if len(args) != 1:
            raise SemProva
        x, = args
        if nome == "abs":
            return abs(x)
        if nome == "sqrt":
            return self.potencia(x, iv.mpf(1) / 2)
        if nome == "exp":
            return iv.exp(x)
        if nome in ("ln", "log"):
            if not x.a > 0:
                raise _Ilimitado
            return iv.log(x)
        if nome in ("sin", "cos"):
            return iv.sin(x) if nome == "sin" else iv.cos(x)
        if nome in ("tan", "cot", "sec", "csc"):
            s, c = iv.sin(x), iv.cos(x)
            cima, baixo = {"tan": (s, c), "cot": (c, s), "sec": (iv.mpf(1), c), "csc": (iv.mpf(1), s)}[nome]
            if not (baixo.a > 0 or baixo.b < 0):
                raise _Ilimitado
            return cima / baixo
        if nome in ("sinh", "cosh"):
            e, r = iv.exp(x), iv.exp(-x)
            return (e - r) / 2 if nome == "sinh" else (e + r) / 2
        if nome in ("tanh", "sign", "erf"):
            return iv.mpf([-1, 1])
        if nome == "atan":
            return iv.mpf([-2, 2])
        if nome in ("asin", "acos"):
            if x.a >= -1 and x.b <= 1:
                return iv.mpf([-4, 4])
            raise SemProva
        if nome in ("floor", "ceil", "trunc"):
            return iv.mpf([x.a - 1, x.b + 1])
        raise SemProva


def _nomes(no) -> set:
    """Os nomes usados, inclusive como função."""
    saida, pilha = set(), [no]
    while pilha:
        n = pilha.pop()
        if isinstance(n, tuple):
            pilha += n
        elif dataclasses.is_dataclass(n):
            if isinstance(n, (L.Nome, L.Chamada)):
                saida.add(n.nome)
            pilha += [getattr(n, c.name) for c in dataclasses.fields(n)]
    return saida


def suspeitos(conta: Conta, corpo, variavel: str, a, b, olhar=lambda: None) -> list | None:
    """[(p, q)]: os pedaços mínimos de [a; b] (mpmath; a ponta pode ser ±∞) em que a expressão pode não ter limite, já juntados os vizinhos. Lista vazia: provado que não há polo.
    None: não deu para concluir (algo desconhecido, ou pedaços demais)."""
    lo, hi = min(a, b), max(a, b)
    for sinal, ponta in ((1, hi), (-1, lo)):  # a cauda, de um ponto em diante, de uma vez só
        if abs(ponta) < conta.iv.inf:
            continue
        outra = lo if sinal > 0 else hi
        base = outra if abs(outra) < conta.iv.inf else type(outra)(0)
        for k in range(2, 8):
            corte = base + sinal * 10**k
            conta.cauda = True
            try:
                conta.de(corpo, {variavel: conta.iv.mpf([corte, "inf"] if sinal > 0 else ["-inf", corte])})
                break
            except (_Ilimitado, ZeroDivisionError, OverflowError):
                continue
            except SemProva:
                return None
            finally:
                conta.cauda = False
        else:
            return None
        lo, hi = (lo, corte) if sinal > 0 else (corte, hi)
    pilha, achados, feitos = [(lo, hi, 0)], [], 0
    while pilha:
        p, q, n = pilha.pop()
        feitos += 1
        if feitos > MAX_PEDACOS:
            return None
        if not feitos % 50:
            olhar()
        try:
            conta.de(corpo, {variavel: conta.iv.mpf([p, q])})
            continue
        except (_Ilimitado, ZeroDivisionError, OverflowError):
            pass
        except SemProva:
            return None
        if n >= FUNDO:
            if achados and achados[-1][0] <= q and p <= achados[-1][1]:
                achados[-1] = min(achados[-1][0], p), max(achados[-1][1], q)
            else:
                achados.append((p, q))
                if len(achados) > MAX_SUSPEITOS:
                    return None
            continue
        m = (p + q) / 2
        pilha += [(m, q, n + 1), (p, m, n + 1)]
    return achados
