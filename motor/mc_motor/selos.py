# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Selo da resposta, sem alterar nem substituir o valor do motor.

O contrato é uma lista de permissões sobre a árvore original. Reduzir antes de
examiná-la poderia apagar um salto, uma divisão por zero ou um ramo de se().

São três caminhos. As classes simples têm a conta exata e uma numérica. As outras contas suaves são
conferidas por intervalos (intervalos.py), que contêm o valor verdadeiro com certeza. A resposta em
letras passa por duas provas: a igualdade se demonstra por álgebra, e se confere por intervalos em
pontos, sobre a árvore que a pessoa escreveu.
"""
from decimal import Decimal
from fractions import Fraction as Q
from operator import add, mul, sub, truediv

import mpmath
import sympy as sp

from .mensagens import INCONCLUSIVAS, tem
from . import intervalos as I
from . import linear as L
from .composicao import Origens

ALERTA = "⚠ não conferido: divida o intervalo ou confira à mão"
_OPERACOES = {"derivada", "integral"}
_FUNCOES = {"sen": "sin", "sin": "sin", "cos": "cos", "exp": "exp", "ln": "log"}
_LIMITE = 10**9
_TOLERANCIA = 10**12


class _ForaDoContrato(ValueError):
    pass


def _exigir(condicao):
    if not condicao:
        raise _ForaDoContrato


def _classe(chamada, definidos):
    """Chaves inteiras 0 a 4 são potências de x. Chaves textuais são funções de x.
    Não apagar coeficientes nulos. A classe tem de valer mesmo antes de cancelar termos."""
    magnitudes = [Q(1)]
    variavel = chamada.args[1].nome
    restantes = 128

    def escala(v):
        _exigir(max(v.numerator.bit_length(), v.denominator.bit_length()) <= 1024)
        if v:
            _exigir(Q(1, _LIMITE) <= abs(v) <= _LIMITE)
            magnitudes.append(abs(v))
        return v

    # Para cada grau, conservar o coeficiente reduzido e o maior módulo das
    # contribuições antes de cancelar. Assim (x²-x²)*x² ainda testa x⁴.
    # Basta um máximo por grau, sem construir uma lista de produtos.
    zero = (Q(0), Q(0))
    um = (Q(1), Q(1))

    def juntar(a, b, sinal=1):
        total = escala(a[0] + sinal*b[0])
        return total, max(a[1], b[1], abs(total))

    def produto(a, b):
        saida = {}
        for i, (u, pico_u) in a.items():
            for j, (v, pico_v) in b.items():
                _exigir(not i or not j or (isinstance(i, int) and isinstance(j, int) and i+j <= 4))
                k = (i or j) if not i or not j else i+j
                termo = escala(u*v), escala(pico_u*pico_v)
                saida[k] = juntar(saida.get(k, zero), termo)
        return saida

    def ler(n, permite_x=True, *, limite=False):
        nonlocal restantes
        restantes -= 1
        _exigir(restantes >= 0)
        if isinstance(n, L.Numero):
            return {0: (escala(n.valor), abs(n.valor))}
        if isinstance(n, L.Nome):
            _exigir(permite_x and n.nome == variavel)
            return {1: um}
        if isinstance(n, L.Parenteses):
            return ler(n.expr, permite_x, limite=limite)
        if isinstance(n, L.Oposto):
            return {k: (-v, pico) for k, (v, pico) in ler(n.arg, permite_x, limite=limite).items()}
        if isinstance(n, L.Chamada):
            _exigir(permite_x and n.nome in _FUNCOES and n.nome not in definidos
                    and n.args == (L.Nome(variavel),))
            return {_FUNCOES[n.nome]: um}
        _exigir(isinstance(n, L.Operacao))
        a = ler(n.esq, permite_x, limite=limite)
        b = ler(n.dir, permite_x and n.op not in ("/", "^"), limite=limite)
        if n.op in ("+", "-"):
            sinal = 1 if n.op == "+" else -1
            return {k: juntar(a.get(k, zero), b.get(k, zero), sinal) for k in a.keys() | b.keys()}
        if n.op == "*":
            return produto(a, b)
        constante = b[0][0]
        if n.op == "/":
            _exigir(constante != 0)
            return {k: (escala(v/constante), escala(pico/abs(constante))) for k, (v, pico) in a.items()}
        # A faixa do contrato vale também nos coeficientes, divisores e expoentes
        # do corpo original. Só o ponto e os limites admitem contas racionais à parte.
        _exigir(n.op == "^" and constante.denominator == 1)
        _exigir(0 <= constante <= 12 if limite else 1 <= constante <= 4)
        _exigir(all(isinstance(k, int) for k in a) and (constante or a.keys() == {0} and a[0][0]))
        out = {0: um}
        for _ in range(int(constante)):
            out = produto(out, a)
        return out

    termos = ler(chamada.args[0])
    a = ler(chamada.args[2], False, limite=True)[0][0]
    b = a if chamada.nome == "derivada" else ler(chamada.args[3], False, limite=True)[0][0]
    escala(b - a)
    if any(isinstance(k, str) for k in termos):
        _exigir(all(not k or isinstance(k, str) for k in termos))
        _exigir(max(abs(a), abs(b)) <= 6 and ("log" not in termos or min(a, b) >= Q(1, 10)))
    else:
        raio = max(abs(a), abs(b))
        _exigir(all(pico*raio**i <= _LIMITE for i, (_, pico) in termos.items()))
    return {k: v for k, (v, _) in termos.items()}, a, b, magnitudes


def _exato(termos, a, b, derivada):
    """Coeficientes racionais por grau ou formas fechadas das quatro funções permitidas."""
    if all(isinstance(k, int) for k in termos):
        if derivada:
            return sum((c*i*a**(i-1) for i, c in termos.items() if i), Q(0))
        return sum((c*(b**(i+1) - a**(i+1))/(i+1) for i, c in termos.items()), Q(0))
    x = sp.Symbol("x", real=True)
    formas = ({0: 0, "sin": sp.cos(x), "cos": -sp.sin(x), "log": 1/x, "exp": sp.exp(x)}
              if derivada else
              {0: x, "sin": -sp.cos(x), "cos": sp.sin(x), "log": x*sp.log(x)-x, "exp": sp.exp(x)})
    expr = sum(sp.Rational(c)*formas[k] for k, c in termos.items())
    inicio = expr.subs(x, sp.Rational(a))
    valor = inicio if derivada else expr.subs(x, sp.Rational(b)) - inicio
    return Q(str(valor.evalf(65)))


def _numerico(corpo, a, b, derivada, polinomio):
    """Segunda via sobre a árvore, sem usar os coeficientes da primeira."""
    mp = mpmath.mp.clone()
    mp.dps = 75

    def real(v):
        # Em polinômios, as amostras racionais preservam cancelamentos até zero.
        return v if polinomio else mp.mpf(v.numerator) / v.denominator

    def ler(n):
        if isinstance(n, L.Numero):
            v = real(n.valor)
            return lambda t: v
        if isinstance(n, L.Nome):
            return lambda t: t
        if isinstance(n, L.Parenteses):
            return ler(n.expr)
        if isinstance(n, L.Oposto):
            f = ler(n.arg)
            return lambda t: -f(t)
        if isinstance(n, L.Chamada):
            return getattr(mp, _FUNCOES[n.nome])
        f, g = ler(n.esq), ler(n.dir)
        operacao = {"+": add, "-": sub, "*": mul, "/": truediv, "^": pow}[n.op]
        return lambda t: operacao(f(t), g(t))

    f = ler(corpo)
    p, q = real(a), real(b)
    if not polinomio:
        valor = mp.diff(f, p) if derivada else mp.quad(f, [p, q])
        return Q(str(valor))
    if derivada:
        # Diferença central de cinco pontos, exata até grau quatro.
        h = Q(1, 64)
        return (8*(f(p+h)-f(p-h)) - (f(p+2*h)-f(p-2*h))) / (12*h)
    # Regra de Boole, exata até grau cinco. As amostras vêm da expressão
    # original e não usam os coeficientes da via simbólica.
    h = (q-p)/4
    return (q-p)*sum(w*f(p+i*h) for i, w in enumerate((7, 32, 12, 32, 7)))/90


def _operacao(no, definidos):
    op = no.expr
    while isinstance(op, L.Parenteses):
        op = op.expr
    if isinstance(op, L.Chamada) and op.nome in _OPERACOES and op.nome not in definidos and len(op.args) > 1 and isinstance(op.args[1], L.Nome):
        return op
    return None


def _em_letras(no, r, definidos) -> bool:
    """A resposta do → de uma derivada, ou de uma integral sem limites: a derivada da primitiva é a função?"""
    op = _operacao(no, definidos)
    if op is None or len(op.args) != 2 or r.tipo_valor != "simbolico" or r.erro or r.aviso or r.dimensao:
        return False
    x, d = op.args[1].nome, op.nome == "derivada"
    resposta = L.ler_expressao(r.valor)
    nomes = {n for no_ in (op.args[0], resposta) for n in _nomes(no_)} - {x, "π", "pi", "e"}
    if x in definidos or nomes & set(definidos) or {"i", "j"} & nomes:
        return False  # o valor da folha já entrou na resposta
    return (I.mesma_formula(op.args[0], int(d), resposta, int(not d), x, tuple(sorted(nomes)), definidos)
            and _com_prazo(lambda: _provada(_expressao(op.args[0], nomes | {x}), _expressao(resposta, nomes | {x}), x, d)))


def _constante(v):
    """sqrt(3), 2·π/9 (que é 40°) e o que mais a folha guarda sem arredondar, de volta em árvore. O π vai como 180°, e o e como exp(1): um nome poderia ser o da variável."""
    if v.is_Rational:
        return L.Numero(str(v), Q(int(v.p), int(v.q)))
    if v is sp.pi:
        return L.Graus(L.Numero("180", Q(180)))
    if v is sp.E:
        return L.Chamada("exp", (L.Numero("1", Q(1)),))
    _exigir(v.is_real and (v.is_Add or v.is_Mul or v.is_Pow and v.exp.is_Rational))
    partes = [L.Parenteses(_constante(a)) for a in v.args]
    junta = partes[0]
    for p in partes[1:]:
        junta = L.Operacao("+" if v.is_Add else "*" if v.is_Mul else "^", junta if junta is partes[0] else L.Parenteses(junta), p)
    return L.Parenteses(junta)


def _so_numeros(op, r, definidos, origens, aproximados=None, aninhada=False, medidas=None, locais=None):
    """A mesma operação só com números, sem nome da folha nem unidade: cada valor na unidade de base, as funções da folha abertas, e o resultado na unidade
    que a tela mostra. O motor já conferiu as dimensões. _ForaDoContrato se um nome não é um número real, ou vem de um valor sem selo."""
    from . import calculo as C
    x = op.args[1].nome
    restantes = 400

    def numero(q):
        _exigir(type(q).__name__ == "Grandeza" and not q.absoluta and not q.escala and not q.avisos)
        if aninhada and not q.valor.is_Rational and not q.valor.is_Float:
            return _constante(q.valor)
        _exigir(q.valor.is_Rational or q.valor.is_Float)
        if aproximados is not None and q.valor.is_Float:
            aproximados.append(q)
        v = sp.Rational(q.valor)
        coeficiente = L.Numero(str(v), Q(int(v.p), int(v.q)))
        if medidas is not None and not q.sem_dimensao:
            # Dois fatores iguais podem ter dimensões distintas. Manter
            # a referência protege contra a reutilização do id de um argumento.
            medidas[id(coeficiente)] = coeficiente, q.dims
        return coeficiente

    def ler(n, nomes, trocas, fundo):
        nonlocal restantes
        restantes -= 1
        _exigir(restantes >= 0)
        if medidas is not None and isinstance(n, (L.Medida, L.Unidade)):
            from .composicao import unidade
            if isinstance(n, L.Unidade):
                return numero(unidade(n.expr))
            return L.Operacao("*", ler(n.arg, nomes, trocas, fundo), numero(unidade(n.unidade.expr)))
        if isinstance(n, L.Medida):
            if _nomes(n.arg) or _chamadas(n.arg):  # abs(x) [m]: a expressão vezes a unidade
                return L.Operacao("*", ler(n.arg, nomes, trocas, fundo), numero(C.avaliar_grandeza(L.Medida(L.Numero("1", Q(1)), n.unidade), C.Ambiente())))
            return numero(C.avaliar_grandeza(n, C.Ambiente()))
        if isinstance(n, L.Nome):
            if n.nome in trocas:
                return trocas[n.nome]
            if n.nome not in nomes:
                return n  # π, e
            _exigir(n.nome not in origens)
            return numero(nomes[n.nome][1])
        if isinstance(n, L.Parenteses):
            return L.Parenteses(ler(n.expr, nomes, trocas, fundo))
        if isinstance(n, L.Oposto):
            return L.Oposto(ler(n.arg, nomes, trocas, fundo))
        if isinstance(n, L.Nao):
            return L.Nao(ler(n.arg, nomes, trocas, fundo))
        if aninhada and isinstance(n, L.Graus):
            return L.Graus(L.Parenteses(ler(n.arg, nomes, trocas, fundo)))
        if isinstance(n, L.Operacao):
            return L.Operacao(n.op, ler(n.esq, nomes, trocas, fundo), ler(n.dir, nomes, trocas, fundo))
        if (aninhada or medidas is not None) and isinstance(n, L.Chamada) and (n.nome, len(n.args)) in (("derivada", 3), ("integral", 4)) and n.nome not in nomes and isinstance(n.args[1], L.Nome):
            presa = L.Nome(f"δ{restantes}")  # nome novo: em f(q) := derivada(q·x; x; 2) chamada com x, o x de fora não pode cair no de dentro
            return L.Chamada(n.nome, (ler(n.args[0], nomes, {**trocas, n.args[1].nome: presa}, fundo), presa, *(ler(a, nomes, trocas, fundo) for a in n.args[2:])))
        if isinstance(n, L.Chamada):
            args = tuple(ler(a, nomes, trocas, fundo) for a in n.args)
            if n.nome not in nomes:
                _exigir(n.nome not in _OPERACOES)
                return L.Chamada(n.nome, args)
            f = nomes[n.nome][1]
            _exigir(isinstance(f, C._Funcao) and f.forma is None and len(args) == len(f.params) and fundo < 8)
            # Uma função com derivada ainda não tem ponto na declaração.
            # Só a abrir na composição que vai provar também a derivada interna.
            _exigir(n.nome not in origens or (medidas is not None and isinstance(f.expr, L.Chamada)
                                              and f.expr.nome == "derivada" and f.expr.nome not in f.ambiente.nomes))
            return L.Parenteses(ler(f.expr, f.ambiente.nomes, {p: L.Parenteses(a) for p, a in zip(f.params, args)}, fundo + 1))
        _exigir(isinstance(n, L.Numero))
        return n

    # Em v(t) := derivada(s(t); t; t), só o t do corpo está preso.
    # O ponto e os limites leem o argumento recebido pelo chamador.
    parametros = {nome: numero(q) for nome, q in (locais or {}).items()}
    corpo = ler(op.args[0], definidos, {**parametros, x: op.args[1]}, 0)
    if r.unidade:
        corpo = L.Operacao("/", L.Parenteses(corpo), numero(C.avaliar_grandeza(L.ler_expressao(f"1 [{r.unidade}]"), C.Ambiente())))
    return L.Chamada(op.nome, (corpo, op.args[1], *(ler(a, definidos, parametros, 0) for a in op.args[2:])))


def _com_prazo(conta):
    from . import simbolico as S
    return S.com_prazo(conta, 2.0) is True


def _expressao(no, nomes):
    from . import calculo as C
    from . import simbolico as S
    return S._Conversor("simbolico").expr(no, C.Ambiente(), {n: sp.Symbol(n) for n in nomes})


def _provada(funcao, resposta, x: str, derivada: bool) -> bool:
    """A derivada de um lado é o outro, para todo x? As funções viram exponenciais, e cada peça diferente vira uma letra. Se a
    fração de polinômios que sobra se anula com as letras livres, a igualdade vale onde os dois lados existem."""
    de, para = (funcao, resposta) if derivada else (resposta, funcao)
    falta = sp.diff(de, sp.Symbol(x)) - para
    if falta.has(sp.Integral, sp.Derivative, sp.Piecewise, sp.Abs, sp.sign, sp.floor, sp.Float):
        return False
    falta = falta.rewrite((sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc, sp.sinh, sp.cosh, sp.tanh), sp.exp)
    return sp.expand(sp.fraction(sp.together(sp.expand(falta, power_base=False)))[0], power_base=False) == 0


def _nomes(no) -> set:
    if isinstance(no, L.Nome):
        return {no.nome}
    if isinstance(no, tuple):
        return set().union(*map(_nomes, no))
    if hasattr(no, "__dataclass_fields__"):
        return set().union(*(_nomes(getattr(no, c)) for c in no.__dataclass_fields__))
    return set()


def _partes(no):
    pilha = [no]
    while pilha:
        n = pilha.pop()
        yield n
        if isinstance(n, (tuple, list)):
            pilha.extend(n)
        elif hasattr(n, "__dataclass_fields__"):
            pilha.extend(getattr(n, c) for c in n.__dataclass_fields__)


def _chamadas(no) -> set:
    return {n.nome for n in _partes(no) if isinstance(n, L.Chamada)}


def _na_tela(v: Q, r, opcoes: dict) -> bool:
    """O valor `v`, escrito com as casas e a notação da região, é o texto que aparece?"""
    from .calculo import formatar_com_unidade
    return formatar_com_unidade(sp.Rational(v.numerator, v.denominator), None, opcoes.get("casas"), opcoes.get("notacao"))[0] == r.valor


def _por_intervalo(op, motor: Q, definidos, r, opcoes: dict) -> bool:
    # algarismos que a tela mostra: dez de fábrica, ou os inteiros mais as casas pedidas; e mais dois de guarda
    inteiros = max(0, len(str(int(abs(motor)))) if abs(motor) >= 1 else 0)
    mostrados = max(I.ESTREITO, inteiros + max(0, opcoes.get("casas") or 0) + 2)
    limites = I.envolver(op, definidos, float(abs(motor)) or 1.0, mostrados)
    return _confere_faixa(op, limites, motor, r, opcoes, mostrados)


def _confere_faixa(op, limites, motor, r, opcoes, mostrados):
    menor, maior = limites
    if not all(_na_tela(v, r, opcoes) for v in ((menor, maior) if motor else (motor,))):
        return False
    if motor == 0:
        # Zero exige faixa pontual ou identidade exata dentro de uma faixa estreita.
        return menor == maior == 0 or (menor <= 0 <= maior and maior - menor <= Q(1, _TOLERANCIA) and _zero_provado(op))
    folga = 2*abs(motor)/10**mostrados
    return maior - menor <= folga and menor - folga <= motor <= maior + folga


def _zero_provado(op) -> bool:
    from . import calculo as C
    from . import identidade
    from . import simbolico as S
    if op.nome == "derivada":
        def derivada():
            x = op.args[1].nome
            corpo = _expressao(op.args[0], {x})
            ponto = _expressao(op.args[2], set())
            if (corpo.has(sp.Float) or ponto.has(sp.Float) or not ponto.is_real
                    or any(not isinstance(g, (sp.sin, sp.cos, sp.exp)) for g in corpo.atoms(sp.Function))):
                return False
            # O domínio já foi verificado sobre a escrita original por I.envolver.
            v = sp.diff(corpo, sp.Symbol(x)).subs(sp.Symbol(x), ponto)
            return v == sp.S.Zero

        return S.com_prazo(derivada, 0.30) is True
    if op.nome != "integral":
        return False

    def conta():
        conversor, amb, x = S._Conversor("simbolico"), C.Ambiente(), op.args[1].nome
        corpo = conversor.expr(op.args[0], amb, {x: sp.Symbol(x)})
        a, b = (conversor.expr(n, amb, {}) for n in op.args[2:])
        f = sp.integrate(corpo, sp.Symbol(x))
        # só peças sem salto, e a derivada provada: a diferença nas pontas é mesmo a integral
        if any(not isinstance(g, (sp.sin, sp.cos, sp.exp)) for g in f.atoms(sp.Function)) or not _provada(corpo, f, x, False):
            return False
        if sp.fraction(sp.together(f))[1].has(sp.Symbol(x)):
            return False
        v = f.subs(sp.Symbol(x), b) - f.subs(sp.Symbol(x), a)
        return v.is_zero is True or identidade.zero(v)
    return _com_prazo(conta)


def _multiplo(op, definidos, r, opcoes):
    """Cercar primeiro a integral e depois o produto. O fator não entra no integrando."""
    from . import prova_trechos as P
    P.exigir(op.op in ("*", "×", "/") and not r.unidade)
    integral, fator = P.simples(op.esq), P.simples(op.dir)
    if op.op != "/" and not isinstance(integral, L.Chamada):
        fator, integral = integral, fator
    P.exigir(isinstance(integral, L.Chamada) and integral.nome == "integral" and len(integral.args) == 4)
    P.exigir(not (_nomes(op) | _chamadas(op)) & set(definidos))
    x = I._racional(fator)
    if x:
        k = P.limitado(x)
        limites = (k, k)
    else:
        P.exigir(fator in (L.Nome("π"), L.Nome("pi")))
        conta = I._Conta(None, {})
        limites = I._pontas(conta.aberto(conta.iv.pi))
    if op.op == "/":
        limites = tuple(1/v for v in limites)
    motor = Q(r.preciso)
    P.exigir(Q(1, _LIMITE) <= abs(motor) <= _LIMITE)
    casas = max(I.ESTREITO, len(str(int(abs(motor)))) + max(0, opcoes.get("casas") or 0) + 2)
    try:
        faixa = I.envolver(integral, {}, float(abs(motor/limites[0])), casas)
    except (I.Fora, ArithmeticError):
        faixa = P.envolver(integral)
    valores = [a*b for a in faixa for b in limites]
    return _confere_faixa(integral, (min(valores), max(valores)), motor, r, opcoes, casas)


def _faixa_exata(op):
    from . import calculo as C, curto, prova_trechos as P, simbolico as S
    primitiva = P.primitiva_segura(op)
    exato = curto._valor_provado(op, None, C.Ambiente(), primitiva=primitiva)
    if exato is None or not exato.is_real or not exato.is_finite or exato.has(sp.Float):
        raise I.Fora
    # O valor exato precisa caber entre limites que concordem também
    # com todos os algarismos que aparecem na tela.
    arvore = S._Escritor("i").no(exato)
    conta = I._Conta(None, {})
    return I._pontas(conta.em(arvore, conta.iv.mpf(0), 1)[0])


def _composta(op, r, definidos, opcoes, origens, pedida):
    from . import composicao, simbolico as S
    try:
        motor = Q(r.preciso)
        if motor and not Q(1, _LIMITE) <= abs(motor) <= _LIMITE:
            return False
        casas = max(I.ESTREITO, len(str(int(abs(motor)))) + max(0, opcoes.get("casas") or 0) + 2)
        limites = S.com_prazo(lambda: composicao.envolver(op, definidos, origens, casas+2, r, pedida, opcoes), 0.30)
        if not motor:
            return limites == (0, 0) and _na_tela(Q(0), r, opcoes)
        # O campo preciso é decimal. Só aceitar o arredondamento das
        # próprias pontas para essa escrita, sem ampliar o cerco por folga.
        from . import calculo as C
        baixo, alto = (Q(str(C._aproximar_real(sp.Rational(v)))) for v in limites)
        return baixo <= motor <= alto and _confere_faixa(op, limites, motor, r, opcoes, casas)
    except Exception:
        return False  # sem uma das provas ou sem tempo, preservar o aviso


def conferir(no, r, definidos, opcoes: dict | None = None, origens=frozenset()):
    """Somente a concordância das duas vias com o valor interno autoriza o selo."""
    if isinstance(no, L.Simbolica) or (isinstance(no, L.Definicao) and no.simbolica):
        try:
            return _em_letras(no, r, definidos)
        except Exception:
            return False
    if (not isinstance(no, (L.Definicao, L.Pergunta)) or getattr(no, "simbolica", False)
            or r.erro or r.aviso
            or r.tipo_valor != "real" or not r.preciso):
        return False
    op = no.expr
    from . import confirmar
    folha = confirmar.folha()
    if folha is not None and folha.zero_provado is op and not r.unidade and not Q(r.preciso):
        return _na_tela(Q(0), r, opcoes or {})
    while isinstance(op, L.Parenteses):
        op = op.expr
    if isinstance(op, L.Operacao):
        try:
            return _multiplo(op, definidos, r, opcoes or {})
        except (I.Fora, ArithmeticError, TypeError, ValueError, AttributeError):
            return _composta(op, r, definidos, opcoes or {}, origens, getattr(no, "unidade", None))
    if not isinstance(op, L.Chamada) or op.nome not in _OPERACOES or op.nome in definidos:
        return _composta(op, r, definidos, opcoes or {}, origens, getattr(no, "unidade", None))
    d = op.nome == "derivada"
    if d and op.args and "derivada" in _chamadas(op.args[0]):
        return _composta(op, r, definidos, opcoes or {}, origens, getattr(no, "unidade", None))
    if len(op.args) != (3 if d else 4) or not isinstance(op.args[1], L.Nome):
        return False
    trocada = bool(r.unidade or getattr(no, "unidade", None) or _nomes(op) & set(definidos) - {op.args[1].nome} or _chamadas(op) & set(definidos)
                   or any(isinstance(n, L.Medida) for n in _partes(op)))
    try:
        if trocada:
            op, definidos = _so_numeros(op, r, definidos, origens), {}
        if _duas_contas(op, r, definidos, opcoes or {}, d):
            return True
        # em unidade de base os números vão de 10⁻⁸ m⁴ a 10⁶ J, e as duas contas recusam escalas assim; o intervalo cerca o valor em qualquer uma
        if trocada:
            try:
                if _por_intervalo(op, Q(r.preciso), definidos, r, opcoes or {}):
                    return True
            except (I.Fora, ArithmeticError):
                pass
        from . import prova_trechos
        motor = Q(r.preciso)
        if not motor or abs(motor) > _LIMITE or abs(motor) < Q(1, _LIMITE):
            return False
        mostrados = max(I.ESTREITO, len(str(int(abs(motor)))) + max(0, (opcoes or {}).get("casas") or 0) + 2)
        try:
            limites = prova_trechos.envolver(op)
        except I.Fora:
            from . import fronteiras
            try:
                limites = fronteiras.envolver(op)
            except I.Fora:
                from . import simbolico as S
                limites = S.com_prazo(lambda: _faixa_exata(op), 0.30)
        return _confere_faixa(op, limites, motor, r, opcoes or {}, mostrados)
    except Exception:
        # Uma falha da verificação suplementar nunca invalida o número já entregue pelo motor.
        return False


def _duas_contas(op, r, definidos, opcoes: dict, d: bool) -> bool:
    """A conta exata e a numérica das classes simples; as outras vão por intervalos."""
    try:
        try:
            termos, a, b, magnitudes = _classe(op, definidos)
        except _ForaDoContrato:
            return _por_intervalo(op, Q(r.preciso), definidos, r, opcoes)
        exato = _exato(termos, a, b, d)
        if not _na_tela(exato, r, opcoes):
            return False
        if exato:
            magnitudes.append(abs(exato))
        _exigir(max(magnitudes) <= _LIMITE*min(magnitudes))
        # Não transformar notação científica de escala arbitrária numa fração gigantesca.
        if exato == 0:
            _exigir(Decimal(r.preciso).is_zero())
        else:
            _exigir(-10 <= Decimal(r.preciso).adjusted() <= 9)
        motor = Q(r.preciso)
        limite = abs(exato)/_TOLERANCIA
        _exigir(abs(motor-exato) <= limite)
        numerico = _numerico(op.args[0], a, b, d, all(isinstance(k, int) for k in termos))
        return abs(numerico-exato) <= limite and abs(motor-numerico) <= limite
    except Exception:
        return False


def _usa_calculo(no, origens):
    # Inclui argumentos de funções, ramos que a simplificação apagaria,
    # índices, matrizes e traços de gráfico. Não recorre na pilha de Python.
    pilha = [no]
    while pilha:
        n = pilha.pop()
        if isinstance(n, L.Chamada) and n.nome in _OPERACOES:
            return True
        if isinstance(n, (L.Nome, L.Chamada, L.DefinicaoDeElemento)) and n.nome in origens:
            return True
        if isinstance(n, (tuple, list)):
            pilha.extend(n)
        elif hasattr(n, "__dataclass_fields__"):
            pilha.extend(vars(n).values())
    return False


def _seta_numerica(no, r, definido, opcoes, origens, validado):
    """A trava já comparou a forma exata. Ainda falta provar o valor do =."""
    from . import calculo as C, unidades as U
    if (not isinstance(validado, U.Grandeza) or validado.avisos or r.aviso or r.erro
            or r.tipo_valor != "simbolico" or r.dimensao):
        return False
    pergunta = L.Pergunta(no.expr)
    resposta = C.Resultado(r.id, r.formula)
    C._mostrar(resposta, validado, None, opcoes or {}, C._forma_pedida(no.expr))
    return conferir(pergunta, resposta, definido, opcoes, origens)


def marcar(r, no, origens, definidos, opcoes: dict | None = None, validado=None):
    """A origem segue as definições na ordem da folha, inclusive as funções capturadas.
    Uma operação composta precisa de prova para todas as parcelas."""
    relacionado = _usa_calculo(no, origens)
    if relacionado and (r.valor is not None or r.grafico or r.tabela or r.valores_latex) and not (isinstance(no, L.Simbolica) and tem(r.aviso or "", "condicoes.seta_nao_conferida")):
        # a seta que não se conferiu já diz isso, e dividir o intervalo não muda uma resposta exata
        certo = conferir(no, r, definidos, opcoes, origens)
        if not certo and validado is not None:
            try:
                certo = _seta_numerica(no, r, definidos, opcoes, origens, validado)
            except Exception:
                certo = False  # a prova suplementar só pode mudar o selo
        r.selo = "conferido" if certo else ALERTA
    if isinstance(no, (L.Definicao, L.DefinicaoDeElemento, L.DefinicaoDeFuncao)) and r.nome_interno:
        if relacionado and isinstance(no, L.Definicao) and isinstance(origens, Origens) and no.nome in definidos:
            origens.registrar(no, r, definidos)
        if relacionado and r.selo != "conferido":
            origens.add(no.nome)
        else:
            origens.discard(no.nome)
    if not relacionado:
        return
    if r.selo is None and tem(r.erro or r.aviso or "", *INCONCLUSIVAS):
        r.selo = "inconclusivo"
