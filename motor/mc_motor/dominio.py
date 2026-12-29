# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Restrições antes da redução algébrica. O mesmo avaliador serve a folha e os gráficos."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache

import sympy as sp

from . import identidade


LOGS = frozenset(("log", "ln", "log2", "log10"))
preservar = ContextVar("mc_preservar", default=False)
grafico = ContextVar("mc_grafico", default=False)
nivel = ContextVar("mc_nivel", default=None)  # os algarismos do segundo cálculo (confirmar.py), ou None na conta do motor
coletor = ContextVar("mc_restricoes", default=None)


@contextmanager
def durante(chave, valor=True):
    token = chave.set(valor)
    try:
        yield
    finally:
        chave.reset(token)


def restricoes(x, base):
    """Os zeros a isolar na malha, inclusive quando o log vira uma constante."""
    yield x, "dominio"
    if base is not None:
        yield base, "dominio"
        # exp(u) = 1 equivale a u = 0 para u real. Manter as outras bases como estão.
        u = base.args[0] if base.func == sp.exp and base.args[0].is_real else base - 1
        yield u, "divisor"


@lru_cache(maxsize=512)
def reduzir(v):
    """A redução é limitada e só ocorre depois de avaliar as operações internas."""
    if v.is_Atom:
        return v
    if v.is_Add and v.has(sp.sin, sp.cos, sp.sinh, sp.cosh) and sp.count_ops(v) <= 40:
        return sp.trigsimp(v) if v.free_symbols or _trig_leve(v) else _reduzir_por_partes(v)
    return v


_TRIG = (sp.sin, sp.cos, sp.sinh, sp.cosh)
MAIOR_NUMERO = 10**9  # com 10⁻⁶⁰ na conta, o trigsimp fatora números de centenas de algarismos
MAIOR_ANGULO = 12  # sin(500) o trigsimp abre como 500 vezes o ângulo 1, e não acaba


def _trig_leve(v) -> bool:
    """Um ou dois senos e cossenos de ângulos pequenos, com números e raízes: o trigsimp responde logo."""
    funcoes = v.atoms(sp.Function, sp.exp)
    if len(funcoes) + sum(1 for r in v.atoms(sp.Pow) if not r.exp.is_Integer) > 3:
        return False
    if any(max(abs(n.p), n.q) > MAIOR_NUMERO for n in v.atoms(sp.Rational)):
        return False
    for f in funcoes:
        c, resto = f.args[0].as_coeff_Mul() if f.args else (sp.S.One, sp.S.One)
        if not isinstance(f, _TRIG) or not c.is_Rational or max(abs(c.p), c.q) > MAIOR_ANGULO or resto.has(sp.Function, sp.exp):
            return False
    return True


def _reduzir_por_partes(v):
    """sen² + cos² = 1 e cosh² − senh² = 1, ângulo por ângulo, como conta de polinômio: cada seno, cada cosseno e cada pedaço que não é um nem outro vira uma
    letra. O trabalho é limitado pelo grau e pelo número de termos, e não depende do tamanho dos números. Outras identidades são de `identidade`."""
    letras: dict = {}
    grau = 0

    def ler(e):
        nonlocal grau
        if e.is_Rational:
            return e
        if isinstance(e, (sp.Add, sp.Mul)):
            return e.func(*map(ler, e.args))
        if isinstance(e, sp.Pow) and e.exp.is_Integer and 1 < e.exp <= 4:
            grau = max(grau, 1) * int(e.exp)
            return ler(e.base) ** e.exp
        return letras.setdefault(e, sp.Dummy())

    com_letras = ler(v)
    pares = [(letras[c], letras[s_]) for c in letras if isinstance(c, (sp.cos, sp.cosh))
             for s_ in letras if isinstance(s_, sp.sin if isinstance(c, sp.cos) else sp.sinh) and s_.args == c.args]
    if not pares or len(letras) > 8 or grau > 8:
        return v
    poli = sp.Poly(com_letras, *letras.values(), domain="QQ")
    volta = {d: e for e, d in letras.items()}
    for c, s_ in pares:
        poli = poli.rem(sp.Poly(c ** 2 + s_ ** 2 - 1 if isinstance(volta[c], sp.cos) else c ** 2 - s_ ** 2 - 1, *poli.gens, domain="QQ"))
    r = poli.as_expr()
    return r.xreplace(volta) if sp.count_ops(r) < sp.count_ops(com_letras) else v


def nulo(v) -> bool:
    """Há prova de que a constante exata vale zero? A procura só começa se os algarismos não separam `v` de zero."""
    if v.is_Rational:
        return v.is_zero
    # O is_zero vem por último: com raízes de índice 12, como na taxa mensal que sai da anual, o SymPy passa pelo polinômio mínimo e leva meio minuto.
    return separar(v) is None and (identidade.zero(v) or reduzir(v).is_zero is True)


def separar(v):
    """Verificar algarismos significativos do deslocamento, não arredondar a base."""
    anterior = None
    for casas, limite in ((40, 160), (55, 360), (70, 512)):
        try:
            n = v.evalf(casas, strict=True, maxn=limite)
            if n.is_finite is not True or n.is_zero is not False:
                continue
            if anterior is not None and abs(n-anterior) <= abs(n) / 10**30:
                return n
            anterior = n
        except (ArithmeticError, TypeError, ValueError, NotImplementedError):
            continue
    return None


@lru_cache(maxsize=256)
def _faixa_constante(v, bits):
    """Envolver a constante exata uma vez por precisão da amostra numérica."""
    if not v.is_number or v.has(sp.Float) or v.is_real is not True:
        return None
    try:
        # Mais casas que as representadas pela amostra. strict recusa o
        # cancelamento que esgota a precisão. A margem é relativa a n.
        n = v.evalf(bits // 3 + 12, strict=True)
        if not n.is_Float or n._prec < bits or n.is_finite is not True:
            return None
        centro = sp.Rational(n)
        margem = abs(centro) * sp.Rational(16, 2**n._prec)
        return centro - margem, centro + margem
    except (ArithmeticError, ValueError, TypeError, NotImplementedError):
        return None


def comparar_amostra(x, v):
    """Só separar intervalos disjuntos. A faixa nunca autoriza igualdade."""
    if v.is_Rational or v.is_Float or x._prec < 2:
        return None
    faixa = _faixa_constante(v, x._prec)
    if faixa is None:
        return None
    valor = sp.Rational(x)
    if valor < faixa[0]:
        return -1
    if valor > faixa[1]:
        return 1
    return None


def trigonometrica_exata(v):
    """Só constantes. A hipótese de sinal do SymPy pode errar até numa soma com um quociente trigonométrico."""
    return v.is_number and v.has(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc) and not v.has(sp.Float)


def potencia(base, expoente):
    """Evitar simplificações como (x²)^(1/2) = -x a partir de um sinal de baixa precisão."""
    if getattr(expoente, "is_integer", None) is not True and isinstance(base, sp.Expr) and trigonometrica_exata(base):
        # Para a real, |a|^(2k) é não negativo e pode sair de qualquer
        # produto sem trocar o ramo da potência. Um Pow não avaliado sozinho
        # seria simplificado outra vez no próximo produto ou divisão.
        if expoente.is_Rational:
            fora, dentro = [], []
            for fator in sp.Mul.make_args(base):
                if fator.is_Pow and fator.exp.is_even and fator.base.is_real:
                    x = fator.base
                    s = sinal(x)
                    if s is None:
                        raise sp.PrecisionExhausted
                    fora.append(potencia(-x if s < 0 else x, fator.exp * expoente))
                else:
                    dentro.append(fator)
            if fora:
                return sp.Mul(*fora) * potencia(sp.Mul(*dentro), expoente)
        return sp.Pow(base, expoente, evaluate=False)
    return base ** expoente


def sinal(v):
    """Sinal de um real ou None se nem a precisão adaptativa o distingue de zero."""
    v = reduzir(v)
    if v.is_zero:
        return 0
    if v.is_Float and v._prec < 2:
        # O zero sem algarismos significativos de evalf não comprova um sinal.
        return None
    if not trigonometrica_exata(v):
        if v.is_positive:
            return 1
        if v.is_negative:
            return -1
    if v.free_symbols or v.has(sp.Float):
        return None
    n = separar(v)
    if n is None and identidade.zero(v):
        return 0
    if n is None or n.is_real is not True:
        return None
    return 1 if n.is_positive else -1


def admissivel(v, *, positivo=False):
    """True, False ou None. Nunca confundir falta de precisão com prova de igualdade."""
    if v.is_Rational:
        return bool(v > 0) if positivo else v != 0
    if v.is_finite is False or v.has(sp.nan, sp.zoo):
        return False
    if v.is_zero:
        return False
    if positivo and v.is_real is False:
        return False
    if positivo and trigonometrica_exata(v):
        s = sinal(v)
        return None if s is None else s > 0
    if not v.has(sp.Float):
        if positivo and v.is_positive is not None:
            return v.is_positive
        if not positivo and v.is_zero is False:
            return True
    # Repetir evalf em um Float não recupera a informação que já se perdeu.
    if v.has(sp.Float):
        bits = min(x._prec for x in v.atoms(sp.Float))
        if abs(v) <= sp.Rational(1, 2**max(1, bits-4)):
            return None
        return v.is_positive if positivo else True
    n = separar(v)
    if n is None:
        return False if identidade.zero(v) else None
    return n.is_positive if positivo else True


def ln_perto_de_um(v):
    """ln(1+d) = 2 atanh(d/(2+d)), sem arredondar 1+d antes da subtração.

    A escolha da fórmula numérica só ocorre depois da validação. Para argumentos
    comuns, o SymPy reduz logaritmos exatos como log(100, 10) diretamente a 2.
    """
    if v.is_positive and v != 1:
        d = v - 1
        if abs(d) < sp.Rational(1, 1024):
            # Float já carrega a precisão da amostra de quem chamou (inclusive
            # os dígitos de guarda). Uma prova de separação com menos casas
            # não deve substituir o operando na soma que vem depois do log.
            if not (d.is_Rational or d.is_Float) and not preservar.get():
                d = separar(d)
                if d is None:
                    raise sp.PrecisionExhausted
            return 2 * sp.atanh(d / (2 + d))
    return None
