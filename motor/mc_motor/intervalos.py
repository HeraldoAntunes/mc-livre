# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Uma derivada ou uma integral entre dois números que a contêm com certeza, para o selo (selos.py).

Cada conta é feita com intervalos: todo arredondamento abre o intervalo para fora, e o valor verdadeiro nunca sai de dentro. A
função vira uma série de Taylor em cada trecho. Os termos até a ordem N saem do meio do trecho; o que falta é limitado pelo
termo seguinte calculado sobre o trecho inteiro, e não numa amostra. Um pulso escondido, uma quina ou uma divisão por zero dentro
do trecho alarga esse limite, ou derruba a conta, e aí não há selo.

É um caminho diferente dos do motor, que soma amostras (tanh-sinh, Gauss) ou acha a primitiva. Só entram contas suaves: números, π, e,
x, as quatro operações, potência de expoente racional, sen, cos, tg, exp, ln e raiz. `se`, módulo, máximo e o resto ficam de fora."""
from __future__ import annotations

from fractions import Fraction as Q

from mpmath.ctx_iv import MPIntervalContext
from mpmath.libmp import fzero
from mpmath.libmp.libmpi import mpi_add, mpi_mul

from . import linear as L

CASAS = 32
ORDEM = 20
ESTREITO = 14  # algarismos: quanto o intervalo tem de ser menor que o valor; o selo aceita diferença de 1 em 10¹²
TRABALHO = 20_000  # multiplicações de intervalos por pedido: limite por contagem, e não por relógio
MAX_TRECHOS = 600  # pedaços do intervalo por pedido: com `se` no corpo a conta desiste antes de multiplicar, e o TRABALHO não anda
MAX_NOS = 60
MAIOR = 10**9  # o mesmo limite de escala do contrato do selo
FUNCOES = {"sen": "sin", "sin": "sin", "cos": "cos", "tg": "tan", "tan": "tan", "exp": "exp", "ln": "ln", "sqrt": "sqrt", "raiz": "sqrt",
           "atan": "atan", "arctg": "atan", "arctan": "atan"}


class Fora(ValueError):
    """A conta não é das que os intervalos conferem, ou o intervalo não ficou estreito."""


_ZERO = (fzero, fzero)


def _finito(t) -> bool:
    return all(m[1] or not m[2] for m in t)  # infinito e indefinido têm mantissa 0 e expoente diferente de 0


class _Conta:
    def __init__(self, variavel: str | None, definidos, valores: dict | None = None, iv=None):
        self.iv = iv or MPIntervalContext()
        self.iv.dps = CASAS
        self.variavel, self.definidos, self.gasto = variavel, definidos, 0
        self.valores = valores or {}  # as outras letras de uma fórmula, com o número que cada uma vale nesta amostra

    def numero(self, v: Q):
        if v and not Q(1, MAIOR) <= abs(v) <= MAIOR:
            raise Fora
        return self.iv.mpf(v.numerator) / v.denominator

    def aberto(self, t):
        """As funções da biblioteca arredondam para fora contando com casas de guarda. Este alargamento, muito maior que o último
        algarismo delas e muito menor que o que o selo precisa, tira essa confiança da prova."""
        return t * self.iv.mpf(["0.9999999999999999999999999999", "1.0000000000000000000000000001"]) + self.iv.mpf(["-1e-30", "1e-30"])

    def caber(self, t):
        """Nenhum valor intermediário passa da escala, em ponto nenhum do trecho."""
        if not (t.b < self.iv.inf and max(abs(t.a), abs(t.b)) <= MAIOR):
            raise Fora
        return t

    def soma(self, a, b, k: int, de: int = 0, ate: int | None = None):
        """Σ a[i]·b[k−i], de `de` até `ate`. É a mesma conta de intervalos da biblioteca, na mesma ordem, sem montar um objeto por passo."""
        prec, total = self.iv.prec, _ZERO
        for i in range(de, (k if ate is None else ate) + 1):
            s, t = a[i]._mpi_, b[k - i]._mpi_
            if (s == _ZERO and _finito(t)) or (t == _ZERO and _finito(s)):
                continue
            total = mpi_add(total, mpi_mul(s, t, prec), prec)
        return self.iv.make_mpf(total)

    # ---------- séries: listas de coeficientes de Taylor, do grau 0 ao N ----------

    def vezes(self, a, b):
        n = len(a)
        self.gasto += n * (n + 1) // 2
        if self.gasto > TRABALHO:
            raise Fora
        return [self.soma(a, b, k) for k in range(n)]

    def sobre(self, a, b):
        if 0 in b[0]:
            raise Fora
        n, q = len(a), []
        self.gasto += n * (n + 1) // 2
        for k in range(n):
            q.append((a[k] - self.soma(q, b, k, 0, k - 1)) / b[0])
        return q

    def exp(self, u):
        r = [self.aberto(self.iv.exp(u[0]))]
        self.gasto += len(u) ** 2 // 2
        w = [i * t for i, t in enumerate(u)]
        for k in range(1, len(u)):
            r.append(self.soma(w, r, k, 1) / k)
        return r

    def seno_e_cosseno(self, u):
        s, c = [self.aberto(self.iv.sin(u[0]))], [self.aberto(self.iv.cos(u[0]))]
        self.gasto += len(u) ** 2
        w = [i * t for i, t in enumerate(u)]
        for k in range(1, len(u)):
            s.append(self.soma(w, c, k, 1) / k)
            c.append(-self.soma(w, s, k, 1) / k)
        return s, c

    def ln(self, u):
        if not u[0].a > 0:
            raise Fora
        r = [self.aberto(self.iv.log(u[0]))]
        self.gasto += len(u) ** 2 // 2
        w = [r[0]]
        for k in range(1, len(u)):
            r.append((u[k] - self.soma(w, u, k, 1, k - 1) / k) / u[0])
            w.append(k * r[k])
        return r

    def potencia(self, u, p: Q):
        """u^p: expoente inteiro por multiplicações; fracionário só com a base positiva no trecho inteiro."""
        n = len(u)
        if p.denominator == 1 and abs(p) <= 64:
            r = [self.iv.mpf(1)] + [self.iv.mpf(0)] * (n - 1)
            for _ in range(abs(int(p))):
                r = self.vezes(r, u)
            return r if p >= 0 else self.sobre([self.iv.mpf(1)] + [self.iv.mpf(0)] * (n - 1), r)
        if not u[0].a > 0 or max(abs(p.numerator), p.denominator) > 1000:
            raise Fora
        e = self.iv.mpf(p.numerator) / p.denominator
        r = [self.aberto(self.iv.exp(e * self.aberto(self.iv.log(u[0]))))]
        self.gasto += n * n // 2
        for k in range(1, n):
            r.append(sum(((e * i - (k - i)) * u[i] * r[k - i] for i in range(1, k + 1)), self.iv.mpf(0)) / (k * u[0]))
        return r

    def serie(self, no, x):
        """Os coeficientes de Taylor de `no`, com `x` já em série."""
        r = self._serie(no, x)
        self.caber(r[0])
        return r

    def _serie(self, no, x):
        n = len(x)
        fixo = lambda v: [v] + [self.iv.mpf(0)] * (n - 1)  # noqa: E731
        if isinstance(no, L.Parenteses):
            return self.serie(no.expr, x)
        if isinstance(no, L.Numero):
            return fixo(self.numero(no.valor))
        if isinstance(no, L.Nome):
            if no.nome == self.variavel:
                return x
            if no.nome in self.valores:
                return fixo(self.numero(self.valores[no.nome]))
            if no.nome in self.definidos or no.nome not in ("π", "pi", "e"):
                raise Fora
            return fixo(self.aberto(+self.iv.e if no.nome == "e" else +self.iv.pi))
        if isinstance(no, L.Oposto):
            return [-t for t in self.serie(no.arg, x)]
        if isinstance(no, L.Operacao):
            if no.op == "^":
                p = _racional(no.dir)
                if p is not None:
                    return self.potencia(self.serie(no.esq, x), p)
                if isinstance(no.esq, L.Nome) and no.esq.nome == "e" and "e" not in self.definidos:
                    return self.exp(self.serie(no.dir, x))
                raise Fora
            a, b = self.serie(no.esq, x), self.serie(no.dir, x)
            if no.op in "+-":
                return [p + q if no.op == "+" else p - q for p, q in zip(a, b)]
            if no.op in "*/":
                return self.vezes(a, b) if no.op == "*" else self.sobre(a, b)
            raise Fora
        if isinstance(no, L.Chamada) and len(no.args) == 1 and no.nome in FUNCOES and no.nome not in self.definidos:
            u, f = self.serie(no.args[0], x), FUNCOES[no.nome]
            if f in ("sin", "cos", "tan"):
                s, c = self.seno_e_cosseno(u)
                return s if f == "sin" else c if f == "cos" else self.sobre(s, c)
            if f == "atan":
                # só a derivada importa aqui: o valor entra como toda a faixa do arco
                d = self.sobre([(k + 1) * u[k + 1] for k in range(n - 1)] + [self.iv.mpf(0)],
                               [t + (k == 0) for k, t in enumerate(self.vezes(u, u))])
                return [self.iv.mpf(["-1.58", "1.58"])] + [d[k - 1] / k for k in range(1, n)]
            return self.exp(u) if f == "exp" else self.ln(u) if f == "ln" else self.potencia(u, Q(1, 2))
        raise Fora

    def em(self, no, ponto, ordem: int):
        """A série em torno de um ponto (ou de um trecho inteiro, se `ponto` é um intervalo)."""
        return self.serie(no, [ponto, self.iv.mpf(1)] + [self.iv.mpf(0)] * (ordem - 1))

    def integral(self, corpo, a, b, largura):
        """Um intervalo que contém a integral, com largura até `largura`(valor), ou Fora."""
        total, trechos = self.iv.mpf(0), [(a, b)]
        inteiro = abs(b - a)
        if not inteiro.a > 0:
            raise Fora  # os limites não se distinguem com esta folga (10⁻⁷⁰ diante de 10⁻³⁰): cortar ao meio não acabaria
        feitos = 0
        while trechos:
            feitos += 1
            if feitos > MAX_TRECHOS:
                raise Fora
            p, q = trechos.pop()
            meio, raio = (p + q) / 2, (q - p) / 2  # também são intervalos: um limite como π já entra com a incerteza dele
            try:
                antes = self.gasto
                dentro = self.em(corpo, self.iv.mpf([meio.a - abs(raio).b, meio.b + abs(raio).b]), ORDEM)
                resto = 2 * dentro[ORDEM] * raio ** (ORDEM + 1) / (ORDEM + 1)
                bom = resto.delta <= largura * abs(q - p).b / inteiro.a
                if bom:
                    centro = self.em(corpo, meio, ORDEM)
                    v = sum((2 * centro[k] * raio ** (k + 1) / (k + 1) for k in range(0, ORDEM, 2)), self.iv.mpf(0))
                else:  # o meio de um trecho reprovado não serve para nada, mas conta no limite: o selo sai nas mesmas contas de antes
                    self.gasto += self.gasto - antes
            except (Fora, ZeroDivisionError):
                bom = False
                if self.gasto > TRABALHO:
                    raise Fora from None
            if bom:
                total += v + resto
            else:
                if abs(q - p).b < inteiro.a / 4096:
                    raise Fora
                m = self.iv.mpf(meio.mid)
                trechos += [(p, m), (m, q)]
        return total


def _racional(no) -> Q | None:
    if isinstance(no, L.Parenteses):
        return _racional(no.expr)
    if isinstance(no, L.Numero):
        return no.valor
    if isinstance(no, L.Oposto):
        v = _racional(no.arg)
        return None if v is None else -v
    if isinstance(no, L.Operacao) and no.op == "/":
        a, b = _racional(no.esq), _racional(no.dir)
        return a / b if a is not None and b else None
    return None


def _contar(no) -> int:
    if isinstance(no, tuple):
        return sum(map(_contar, no))
    return 1 + sum(_contar(getattr(no, c)) for c in no.__dataclass_fields__) if hasattr(no, "__dataclass_fields__") else 0


def envolver(chamada, definidos, escala: float = 1.0, algarismos: int = ESTREITO) -> tuple:
    """(menor, maior), frações: o valor verdadeiro da derivada no ponto, ou da integral definida, está entre eles. `escala` é o tamanho
    esperado do resultado, e `algarismos` diz quão estreito o intervalo precisa ser. Levanta Fora se a conta não é das que se conferem assim."""
    corpo, x = chamada.args[0], chamada.args[1].nome
    if _contar(chamada.args) > MAX_NOS:
        raise Fora
    fora = _Conta(None, definidos)
    conta = _Conta(x, definidos, iv=fora.iv)
    limites = [fora.em(no, fora.iv.mpf(0), 1)[0] for no in chamada.args[2:]]
    if chamada.nome == "derivada":
        r = conta.em(corpo, limites[0], 1)[1]
    else:
        a, b = limites
        if a == b:
            raise Fora
        r = conta.integral(corpo, a, b, conta.iv.mpf(escala) / 10**algarismos)
    conta.caber(r)
    return _pontas(r)


def _pontas(t) -> tuple:
    def fracao(m):
        sinal, mantissa, expoente, _bits = m
        if not mantissa and expoente:
            raise Fora  # infinito
        v = Q(int(mantissa)) * Q(2) ** int(expoente)
        return -v if sinal else v
    return tuple(map(fracao, t._mpi_))


# Pontos de amostra para comparar duas fórmulas: longe de zeros e de coincidências, com sinais dos dois lados.
PONTOS = tuple(Q(n, 97) for n in (31, -53, 71, 109, -127, 163, 211, -239, 283, 337, 401, 449))


def mesma_formula(a, grau_a: int, b, grau_b: int, x: str, livres: tuple, definidos) -> bool:
    """As duas fórmulas (ou a derivada delas em x, com o grau 1) têm o mesmo valor em pelo menos oito dos doze pontos, com 20
    algarismos, e não se separam em nenhum? Pontos fora do domínio não contam."""
    if _contar(a) + _contar(b) > 4 * MAX_NOS:
        raise Fora
    juntos = 0
    for i, ponto in enumerate(PONTOS):
        valores = {n: abs(PONTOS[(i + 3 * k + 1) % 12]) + k for k, n in enumerate(livres)}
        conta = _Conta(x, definidos, valores)
        try:
            u, v = (conta.em(no, conta.numero(ponto), 1)[grau] for no, grau in ((a, grau_a), (b, grau_b)))
        except (Fora, ZeroDivisionError):
            continue
        (a1, a2), (b1, b2) = _pontas(u), _pontas(v)
        maior = max(abs(a1), abs(a2), abs(b1), abs(b2))
        if max(a2, b2) - min(a1, b1) > maior / 10**20 + Q(1, 10**24):
            return False
        juntos += 1
    return juntos >= 8
