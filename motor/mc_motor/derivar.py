# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Máximos e mínimos: resolver(derivada(A(x); x; x) = 0; x; chute).

A derivada numérica confere a regra contra a diferença central, em termos relativos. Junto da raiz ela vale zero, as duas deixam de concordar, e ela se recusa bem no ponto que o
resolver procura: x·(0,3 − 2x) não respondia, e x·(0,5 − 2x), que cai num número curto, sim.
Aqui a derivada vira a conta dela, com as regras de derivação sobre a própria árvore: nomes, unidades e frações ficam como estão, e a prova da raiz por intervalos (raiz.py) passa a
valer. A raiz achada ainda tem de servir na equação que a pessoa escreveu. Fora das funções lisas (None), segue o caminho de sempre."""
from __future__ import annotations

import dataclasses
from fractions import Fraction

import mpmath
import sympy as sp

from .mensagens import codigos, tem
from . import calculo as C
from . import confirmar
from . import dominio as D
from . import linear as L
from . import unidades as U

MAX_NOS = 4000


class _Fora(Exception):
    pass


def _n(v) -> L.Numero:
    return L.Numero(str(v), Fraction(v))


def _p(no):
    return no if isinstance(no, (L.Numero, L.Nome, L.Chamada, L.Parenteses)) else L.Parenteses(no)


def _op(op, a, b):
    return L.Operacao(op, _p(a), _p(b))


def _usa(no, x: str) -> bool:
    return any(isinstance(n, L.Nome) and n.nome == x for n in C._nos(no))


def _vezes(u, resto):
    """A regra da cadeia: resto·u', sem a parcela quando u' é 1."""
    return resto if isinstance(u, L.Numero) and u.valor == 1 else _op("*", resto, u)


def _derivar(no, x: str, amb):
    """A árvore da derivada de `no` em x, ou None se ela é zero."""
    if not _usa(no, x):
        return None
    if isinstance(no, L.Nome):
        return _n(1)
    if isinstance(no, L.Parenteses):
        return _derivar(no.expr, x, amb)
    if isinstance(no, L.Oposto):
        d = _derivar(no.arg, x, amb)
        return None if d is None else L.Oposto(_p(d))
    if isinstance(no, (L.Medida, L.Graus)):
        d = _derivar(no.arg, x, amb)
        return None if d is None else dataclasses.replace(no, arg=_p(d))
    if isinstance(no, L.Operacao):
        return _da_operacao(no, x, amb)
    if isinstance(no, L.Chamada) and no.nome not in amb.nomes:
        return _da_funcao(no, x, amb)
    raise _Fora


def _da_operacao(no, x, amb):
    a, b = no.esq, no.dir
    if no.op not in ("+", "-", "*", "×", "/", "^"):
        raise _Fora
    if no.op == "^":
        return _da_potencia(a, b, x, amb)
    da, db = _derivar(a, x, amb), _derivar(b, x, amb)
    if no.op in ("+", "-"):
        if db is None:
            return da
        if da is None:
            return db if no.op == "+" else L.Oposto(_p(db))
        return _op(no.op, da, db)
    if no.op in ("*", "×"):
        partes = [_op("*", da, b)] if da is not None else []
        if db is not None:
            partes.append(_op("*", a, db))
        return None if not partes else partes[0] if len(partes) == 1 else _op("+", *partes)
    primeira = None if da is None else _op("/", da, b)
    if db is None:
        return primeira
    segunda = _op("/", _op("*", a, db), _op("^", b, _n(2)))
    return L.Oposto(_p(segunda)) if primeira is None else _op("-", primeira, segunda)


def _da_potencia(a, b, x, amb):
    da, db = _derivar(a, x, amb), _derivar(b, x, amb)
    if db is None:
        if da is None:
            return None
        k = C._fracao(b)
        menos = _op("-", b, _n(1)) if k is None else _n(k - 1)
        if k == 1:
            return da
        return _vezes(da, _op("*", b, a if k == 2 else _op("^", a, menos)))
    ln = L.Chamada("ln", (a,))
    if da is None:
        return _vezes(db, _op("*", ln, _op("^", a, b)))
    return _op("*", _op("^", a, b), _op("+", _op("*", db, ln), _op("/", _op("*", b, da), a)))


def _da_funcao(no, x, amb):
    nome, args = C.nome_oficial(no.nome), no.args
    if any(n in amb.nomes for n in ("sin", "cos", "sinh", "cosh", "sqrt", "ln")):
        raise _Fora  # a folha deu outro sentido a um nome que a derivada usaria
    f = lambda g, u: L.Chamada(g, (u,))  # noqa: E731
    u = args[0] if args else None
    if nome == "root" and len(args) == 2 and not _usa(args[1], x):
        du = _derivar(u, x, amb)
        return None if du is None else _op("/", _op("*", no, du), _op("*", args[1], u))
    if len(args) != 1:
        raise _Fora
    du = _derivar(u, x, amb)
    if du is None:
        return None
    um, dois = _n(1), _n(2)
    quadrado = _op("^", u, dois)
    regra = {
        "sin": lambda: _vezes(du, f("cos", u)), "cos": lambda: L.Oposto(_p(_vezes(du, f("sin", u)))), "tan": lambda: _op("/", du, _op("^", f("cos", u), dois)),
        "exp": lambda: _vezes(du, no), "ln": lambda: _op("/", du, u), "log": lambda: _op("/", du, _op("*", u, f("ln", _n(10)))), "sqrt": lambda: _op("/", du, _op("*", dois, no)),
        "sinh": lambda: _vezes(du, f("cosh", u)), "cosh": lambda: _vezes(du, f("sinh", u)), "tanh": lambda: _op("/", du, _op("^", f("cosh", u), dois)),
        "asin": lambda: _op("/", du, f("sqrt", _op("-", um, quadrado))), "acos": lambda: L.Oposto(_p(_op("/", du, f("sqrt", _op("-", um, quadrado))))),
        "atan": lambda: _op("/", du, _op("+", um, quadrado))}.get(nome)
    if regra is None:
        raise _Fora
    return regra()


def _trocar(no, amb, originais: list | None = None):
    """Cada derivada(f; y; ponto) vira a conta dela, de dentro para fora."""
    if isinstance(no, tuple):
        return tuple(_trocar(n, amb, originais) for n in no)
    if not dataclasses.is_dataclass(no):
        return no
    if isinstance(no, L.Chamada) and no.nome == "derivada" and "derivada" not in amb.nomes:
        if len(no.args) != 3 or not isinstance(no.args[1], L.Nome):
            raise _Fora
        dentro, ponto, y = _trocar(no.args[0], amb, originais), _trocar(no.args[2], amb, originais), no.args[1].nome
        d = _derivar(dentro, y, amb)
        if d is None:
            raise _Fora  # derivada de uma constante: a unidade do zero é a da conta escrita
        if sum(1 for _ in C._nos(d)) > MAX_NOS:
            raise _Fora
        if originais is not None:
            originais.append(C._trocar_variavel(dentro, y, L.Parenteses(ponto)))
        return L.Parenteses(C._trocar_variavel(d, y, L.Parenteses(ponto)))
    return dataclasses.replace(no, **{c.name: _trocar(getattr(no, c.name), amb, originais) for c in dataclasses.fields(no)})


def em_letras(no, variavel: str, amb, locais: dict, originais: list | None = None) -> tuple | None:
    """(a expressão sem derivadas, o ambiente dela), ou None se não há derivada ou se alguma não é de função lisa."""
    from .segunda import _aninhada
    if not _aninhada(no, amb):
        return None
    aberto, novo = C._abrir_funcoes(no, variavel, amb, locais, True)
    if not any(isinstance(n, L.Chamada) and n.nome == "derivada" and n.nome not in novo.nomes for n in C._nos(aberto)):
        return None  # só integrais por dentro
    try:
        return _trocar(aberto, novo, originais), novo
    except (_Fora, RecursionError):
        return None


def raiz(f, q0):
    """A raiz da equação `f`, a partir do chute q0, com as derivadas dela em letras; None se não é o caso, ou se por aqui não se acha."""
    letras = em_letras(f.corpo, f.variavel, f.amb, f.locais)
    if letras is None:
        return None
    from . import raiz as R
    g = C._FuncaoNumerica(letras[0], f.variavel, f.dims_x, letras[1], f.locais, "resolver")
    try:
        f.grandeza(q0.valor * sp.Rational(1025, 1024) if q0.valor != 0 else sp.Rational(1, 1024))  # as unidades; no próprio chute a derivada pode valer zero
        g.grandeza(q0.valor)
        if f.dims != g.dims:
            return None
        with mpmath.workdps(C.dps_numerico()):
            r, aviso = R.achar(letras[0], f.variavel, g, C._para_mp(q0.valor, "resolver"), letras[1], f.locais)
            if not serve(f, C._para_mp(sp.sympify(r), "resolver")):
                return None
    except (C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError) as motivo:
        if tem(motivo, *codigos(R.NAO_CONVERGIU)):
            raise  # a mesma busca, com a derivada numérica, só repetiria a resposta, e mais devagar
        return None
    if aviso:
        confirmar.ressalva(aviso)
    return r


def serve(f, r) -> bool:
    """A raiz da conta em letras serve na equação escrita? ln(x) + x não existe em −1, e a conta da derivada dela, 1/x + 1, dá zero ali. `f`: a equação escrita. Na própria raiz ela pode
    se recusar; ao lado, tem de existir e encolher junto com a distância."""
    try:
        passo = abs(r) or mpmath.mpf(1)
        lados = [[f(r + s * passo * mpmath.mpf(h)) for h in ("1e-4", "1e-7")] for s in (1, -1)]
    except (C.ErroDeCalculo, C.Aviso, ArithmeticError, ValueError, TypeError):
        return False
    return all(abs(perto) <= abs(longe) * mpmath.mpf("1e-2") for longe, perto in lados)


NO_TRECHO = [mpmath.mpf(k) / 130 for k in range(1, 130)] + [mpmath.mpf("1e-9"), 1 - mpmath.mpf("1e-9")]


def na_integral(no, amb, locais: dict) -> tuple | None:
    """(a integral com as derivadas em letras, o ambiente dela), para o comprimento de arco. None: não há derivada, ou não se prova que é a mesma conta.
    A função derivada tem de existir no trecho todo: a derivada de ln(x) é 1/x, que vale também onde ln(x) não existe. E a conta em letras tem de dar o mesmo que a escrita."""
    if any(C._infinito(x) for x in no.args[2:4]):
        return None
    originais: list = []
    variavel = no.args[1].nome
    letras = em_letras(no.args[0], variavel, amb, locais, originais)
    if letras is None:
        return None
    corpo, novo = letras
    try:
        qa, qb = C._limite(no.args[2], amb, locais), C._limite(no.args[3], amb, locais)
        dims = qb.dims if qa.sem_dimensao and qa.valor.is_zero else qa.dims
        with mpmath.workdps(C.dps_numerico()):
            a, b = C._para_mp(qa.valor, "integral"), C._para_mp(qb.valor, "integral")
            if a == b:
                return None
            for original in originais:
                f = C._FuncaoNumerica(original, variavel, dims, novo, locais, "integral")
                C._forma_rapida(f, a, b)
                for t in NO_TRECHO:
                    f(a + (b - a) * t)
            escrita, daqui = C._FuncaoNumerica(no.args[0], variavel, dims, amb, locais, "integral"), C._FuncaoNumerica(corpo, variavel, dims, novo, locais, "integral")
            iguais = 0
            for t in ("0.113", "0.291", "0.467", "0.639", "0.877"):
                x = a + (b - a) * mpmath.mpf(t)
                try:
                    v = escrita(x)
                except C._Inconclusivo:
                    continue  # num ponto em que ela vale zero, a numérica se recusa
                if abs(v - daqui(x)) > mpmath.mpf("1e-15") * max(abs(v), daqui.maior):
                    return None
                iguais += 1
        if iguais < 3 or escrita.dims != daqui.dims or escrita.avisos:
            return None
    except (C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError):
        return None
    return L.Chamada("integral", (corpo, *no.args[1:])), novo


# ---------- a derivada num ponto em que a função é lisa ----------

_SEMPRE_LISAS = (sp.sin, sp.cos, sp.exp, sp.sinh, sp.cosh, sp.tanh, sp.atan, sp.asinh)


def _sinal(v):
    """1, −1, ou 0 com prova; None se não dá para dizer."""
    if v.is_Rational:
        return int(sp.sign(v))
    if D.nulo(v):
        return 0
    n = D.separar(v)
    return None if n is None or n.is_real is not True else 1 if n > 0 else -1


def _lisa(e, t, x0) -> bool:
    """A expressão é analítica em x0? Soma, produto e potência inteira são; o logaritmo e a raiz, onde o de dentro é positivo; a divisão e o módulo, onde o de baixo e o de dentro não são zero."""
    if not e.has(t) or e == t:
        return True
    if not all(_lisa(a, t, x0) for a in e.args):
        return False
    if e.is_Add or e.is_Mul or isinstance(e, _SEMPRE_LISAS):
        return True
    dentro = e.args[0].subs(t, x0)
    if e.is_Pow:
        if e.exp.is_Integer:
            return e.exp >= 0 or _sinal(dentro) in (1, -1)
        return e.exp.is_real is not False and _sinal(dentro) == 1
    if isinstance(e, sp.log):
        return len(e.args) == 1 and _sinal(dentro) == 1
    if isinstance(e, sp.tan):
        return _sinal(sp.cos(dentro)) in (1, -1)
    if isinstance(e, sp.Abs):  # longe do bico, o módulo é a própria expressão ou o oposto dela
        return e.args[0].is_real is True and _sinal(dentro) in (1, -1)
    if isinstance(e, (sp.asin, sp.acos)):
        return _sinal(1 - dentro**2) == 1
    return False


def _ponto_exato(f, q0, ponto):
    """O ponto da derivada sem arredondar, ou None."""
    x0 = q0.valor if not q0.valor.has(sp.Float) else C._em_kelvin(C._num(C.avaliar_grandeza(ponto, f.amb, f.locais))).valor
    return None if x0.has(sp.Float) or not x0.is_number else x0


def _ramo_que_vale(f, x0) -> tuple | None:
    """(corpo, ambiente) de `f` com o argumento que vale em x0 no lugar de cada max e min, ou None se não se prova. Com x em letra, o SymPy procura as raízes de cada
    argumento para comparar, e com cos(40°) nos coeficientes fatora números enormes. Todos os argumentos têm de ser lisos em x0, e o escolhido, estritamente o
    maior (ou o menor): por continuidade, ele também vale em volta do ponto."""
    corpo, amb = C._abrir_funcoes(f.corpo, f.variavel, f.amb, f.locais)
    if C._tem_especial(corpo):
        return None
    t = sp.Dummy("x", real=True)

    def valor(no, x):
        q = C._num(C.avaliar_grandeza(no, amb, {**f.locais, f.variavel: U.Grandeza(x, f.dims_x)}))
        if not isinstance(q, U.Grandeza) or q.absoluta or q.escala or not isinstance(q.valor, sp.Expr) or q.valor.has(sp.Float, sp.Piecewise, sp.I):
            raise _Fora
        return q.valor

    def trocar(no):
        if isinstance(no, tuple):
            return tuple(map(trocar, no))
        if not dataclasses.is_dataclass(no) or not _usa(no, f.variavel):
            return no
        no = dataclasses.replace(no, **{c.name: trocar(getattr(no, c.name)) for c in dataclasses.fields(no)})
        if not isinstance(no, L.Chamada) or no.nome in amb.nomes or C.nome_oficial(no.nome) not in ("max", "min"):
            return no
        if len(no.args) < 2 or not all(_lisa(valor(a, t), t, x0) for a in no.args):
            raise _Fora
        vals, lado = [valor(a, x0) for a in no.args], 1 if C.nome_oficial(no.nome) == "max" else -1
        for i, v in enumerate(vals):
            if all(_sinal(v - w) == lado for j, w in enumerate(vals) if j != i):
                return L.Parenteses(no.args[i])
        raise _Fora

    try:
        novo = trocar(corpo)
    except _Fora:
        return None
    return None if novo == corpo else (novo, amb)


def no_ponto(f, q0, ponto):
    """A derivada de `f` em q0 pela regra, se a função é comprovadamente lisa ali; None se não se prova. Em ln(x)² no 1 as laterais só viam ruído em volta do zero, e a conta se recusava.
    O zero sai da expressão exata, e 2·10⁻⁴⁰ continua sendo 2·10⁻⁴⁰."""
    if C._tem_especial(f.corpo):
        return None
    t = sp.Dummy("x", real=True)
    try:
        with D.durante(D.preservar):  # e⁻¹ e o 1 de ln(x) − 1 sem arredondar
            x0 = _ponto_exato(f, q0, ponto)
            if x0 is None:
                return None
            ramo = _ramo_que_vale(f, x0)
            corpo, amb = ramo or (f.corpo, f.amb)
            e = C._FuncaoNumerica(corpo, f.variavel, f.dims_x, amb, f.locais, f.onde).grandeza(t).valor
        if not isinstance(e, sp.Expr) or e.free_symbols != {t} and (ramo is None or e.free_symbols) or e.has(sp.Float, sp.Piecewise, sp.I) or not _lisa(e, t, x0):
            return None
        v = sp.diff(e, t).subs(t, x0)
        if D.nulo(v):
            return sp.S.Zero
        n = v if v.is_Rational else D.separar(v)
        if n is None or n.is_real is not True or not n.is_finite:
            return None
        # os algarismos de sempre, os do nível: com 56, a comparação tomava o valor por mais certo do que é, e 4·(1 + ln 2) saía menor que ele mesmo
        return n if n.is_Rational else sp.N(v, C._dps())
    except (C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError):
        return None


def sem_salto(f, q0) -> bool:
    """A expressão é lisa em q0 pela forma dela, com qualquer valor das constantes, mesmo as que já vieram arredondadas?"""
    if C._tem_especial(f.corpo):
        return False
    t = sp.Dummy("x", real=True)
    try:
        e = C._FuncaoNumerica(f.corpo, f.variavel, f.dims_x, f.amb, f.locais, f.onde).grandeza(t).valor
        return isinstance(e, sp.Expr) and e.free_symbols <= {t} and not e.has(sp.Piecewise, sp.I) and _lisa(e, t, q0.valor)
    except (C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError):
        return False


def por_ramos(f, q0, ponto):
    """A derivada pela regra exata dos dois lados (_derivada_exata), com as constantes sem arredondar; None se nem assim ela decide. Em se(x > 0; sqrt(3)*x + 1; 0), a constante já
    arredondada tirava a conta desse caminho, e a condição não se decide com x em letra."""
    try:
        with D.durante(D.preservar):
            x0 = _ponto_exato(f, q0, ponto)
            if x0 is None:
                return None
            return C._de_mp(C._derivada_exata(f.corpo, f.variavel, dataclasses.replace(q0, valor=x0), f.amb, f.locais))
    except (C._SemDecisao, C.ErroDeCalculo, C.Aviso, U.ErroDeUnidade, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, RecursionError):
        return None
