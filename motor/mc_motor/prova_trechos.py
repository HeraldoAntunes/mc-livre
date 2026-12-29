# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Segunda via para integrais com extremos impróprios e módulos de funções afins.

As formas aceitas são reconhecidas na árvore escrita. Uma identidade para a
primitiva só é usada depois de provar o domínio e a convergência em cada ponta.
"""
from fractions import Fraction as Q
from math import inf, factorial

from . import intervalos as I, linear as L


def exigir(condicao):
    if not condicao:
        raise I.Fora


def simples(no):
    while isinstance(no, L.Parenteses):
        no = no.expr
    return no


def limitado(v):
    exigir(not v or Q(1, I.MAIOR) <= abs(v) <= I.MAIOR)
    return v


def polinomio(no, x):
    """Coeficientes exatos até grau dois. Nenhuma divisão por letra é cancelada."""
    no = simples(no)
    zero = Q(0)
    if isinstance(no, L.Numero):
        return limitado(no.valor), zero, zero
    if isinstance(no, L.Nome) and no.nome == x:
        return zero, Q(1), zero
    if isinstance(no, L.Oposto):
        return tuple(-v for v in polinomio(no.arg, x))
    exigir(isinstance(no, L.Operacao))
    a = polinomio(no.esq, x)
    if no.op == "^":
        exigir(I._racional(no.dir) == 2)
        b = a
    else:
        b = polinomio(no.dir, x)
        if no.op in ("+", "-"):
            return tuple(limitado(u+v if no.op == "+" else u-v) for u, v in zip(a, b))
        if no.op == "/":
            exigir(b[0] and not (b[1] or b[2]))
            return tuple(limitado(v/b[0]) for v in a)
        exigir(no.op in ("*", "×"))
    exigir(not (a[2]*b[2] or a[2]*b[1] or a[1]*b[2]))
    return tuple(limitado(sum(a[j]*b[k-j] for j in range(k+1))) for k in range(3))


def afim(no, x):
    c, m, q = polinomio(no, x)
    exigir(not q)
    return c, m


def extremo(no):
    no = simples(no)
    if no == L.Nome("∞"):
        return inf
    if isinstance(no, L.Oposto) and simples(no.arg) == L.Nome("∞"):
        return -inf
    v, m = afim(no, None)
    exigir(not m)
    return v


def separar(no):
    """Extrair só fatores constantes e racionais, também os da conversão de unidade."""
    no = simples(no)
    fator = Q(1)
    while isinstance(no, L.Operacao) and no.op in ("*", "×", "/"):
        u, v = I._racional(no.esq), I._racional(no.dir)
        if v:
            fator = limitado(fator / limitado(v) if no.op == "/" else fator * limitado(v))
            no = simples(no.esq)
        elif u and no.op != "/":
            fator = limitado(fator * limitado(u))
            no = simples(no.dir)
        else:
            break
    return fator, no


def _sinc(a, b, m):
    # sen(mx)/x no primeiro trecho. Integrar a série alternada entre 0 e
    # cada extremo. Dois somatórios consecutivos limitam a primitiva.
    def faixa(t):
        z = t*m
        exigir(abs(z) <= 1)
        s = sum((-1)**k*z**(2*k+1)/((2*k+1)*factorial(2*k+1)) for k in range(15))
        v = s - z**31/(31*factorial(31))
        return min(s, v), max(s, v)
    la, ha = faixa(a)
    lb, hb = faixa(b)
    return lb-ha, hb-la


def _expoente(n, x):
    if isinstance(n, L.Chamada) and n.nome == "exp" and len(n.args) == 1:
        return n.args[0]
    if isinstance(n, L.Operacao) and n.op == "^" and simples(n.esq) == L.Nome("e") and x != "e":
        return n.dir
    return None


def cauda_logaritmica(n, x):
    """Reconhecer k/(x*ln(x)^p) sem cancelar fatores. O chamador verifica a > 1."""
    if not isinstance(n, L.Operacao) or n.op != "/":
        return None
    k, d = I._racional(n.esq), simples(n.dir)
    if not k or not isinstance(d, L.Operacao) or d.op not in ("*", "×"):
        return None
    a, b = simples(d.esq), simples(d.dir)
    if b == L.Nome(x):
        a, b = b, a
    if a != L.Nome(x) or not isinstance(b, L.Operacao) or b.op != "^":
        return None
    log, p = simples(b.esq), I._racional(b.dir)
    if (isinstance(log, L.Chamada) and log.nome == "ln" and len(log.args) == 1
            and simples(log.args[0]) == a and p and p.denominator == 1 and 2 <= p <= 32):
        return k, int(p)
    return None


def _cauda(n, x, a, b, conta):
    """Integrais em [a, ∞) para potências e momentos da exponencial."""
    if b != inf or a == -inf or not isinstance(n, L.Operacao):
        return None
    u, v = simples(n.esq), simples(n.dir)
    if n.op == "/" and isinstance(v, L.Operacao) and v.op == "^" and simples(v.esq) == L.Nome(x):
        p, k = I._racional(v.dir), I._racional(u)
        exigir(a > 0 and p and p.denominator == 1 and 2 <= p <= 32 and k)
        return conta.numero(limitado(k) / ((p-1)*a**(int(p)-1)))
    log = cauda_logaritmica(n, x)
    if log:
        k, p = log
        exigir(a > 1)
        return conta.numero(k)/((p-1)*conta.iv.log(conta.numero(a))**(p-1))
    if n.op in ("*", "×") and a == 0:
        for pol, onda in ((u, v), (v, u)):
            e = _expoente(onda, x)
            if e is not None:
                c, m = afim(e, x)
                exigir(m < 0)
                # Por partes, a integral de x^j exp(-h x) é j! / h^(j+1).
                # h positivo torna as três caudas absolutamente convergentes.
                total = sum(coef*factorial(j)/(-m)**(j+1) for j, coef in enumerate(polinomio(pol, x)))
                return conta.numero(total)*conta.iv.exp(conta.numero(c))
    return None


def _gaussiana(n, x, a, b, conta):
    """K exp(-h(x-c)²). Duas meias retas absolutamente convergentes e
    uma série alternada com resto limitado em cada ponta finita."""
    if not isinstance(n, L.Operacao) or n.op not in ("*", "×") or x in ("π", "pi", "e"):
        return None
    k, onda = simples(n.esq), simples(n.dir)
    if _expoente(onda, x) is None:
        k, onda = onda, k
    e = _expoente(onda, x)
    if e is None:
        return None
    # Só uma constante multiplicativa. Se k depende de x, deixar o
    # caminho dos momentos exponenciais avaliar a própria classe.
    from . import selos
    if x in selos._nomes(k):
        return None
    c, m, q = polinomio(e, x)
    if not q:
        return None
    exigir(q < 0 and 4*q*c == m*m)
    centro = limitado(-m/(2*q))
    iv = conta.iv
    coef = conta.em(k, iv.mpf(0), 1)[0]
    meia = iv.sqrt(iv.pi/conta.numero(-q))/2

    def ponta(y):
        if y in (-inf, inf):
            return meia if y > 0 else -meia
        z = limitado(y-centro)
        h = -q*z*z
        exigir(h <= 9 and h.denominator.bit_length() <= 128)
        # A partir do termo 80 a razão dos módulos é menor que 9/80.
        termo = z
        soma = termo
        for j in range(1, 81):
            termo *= -h/j
            soma += termo/(2*j+1)
        seguinte = soma-termo*h/(81*163)
        u, v = sorted((soma, seguinte))
        return iv.mpf([iv.mpf(u.numerator)/u.denominator, iv.mpf(v.numerator)/v.denominator])

    return coef*(ponta(b)-ponta(a))


def _impropria(n, x, a, b, conta):
    iv, numero = conta.iv, conta.numero
    normal = _gaussiana(n, x, a, b, conta)
    if normal is not None:
        return normal
    cauda = _cauda(n, x, a, b, conta)
    if cauda is not None:
        return cauda
    e = _expoente(n, x)
    if e is not None:
        c, m, q = polinomio(e, x)
        exigir(a == -inf or b == inf)
        if q:
            # Gaussiana centrada. Cada meia reta contribui sqrt(pi/(-q))/2.
            exigir(q < 0 and not m and a in (-inf, 0) and b in (0, inf))
            return iv.exp(numero(c))*iv.sqrt(iv.pi/numero(-q))*((a == -inf)+(b == inf))/2
        exigir((m < 0 and a != -inf) or (m > 0 and b != inf))
        t = a if m < 0 else b
        return iv.exp(numero(c+m*t))/numero(abs(m))

    fator = Q(1)
    if isinstance(n, L.Operacao) and n.op == "/":
        fator = I._racional(n.esq)
        exigir(fator and limitado(fator))
        n = simples(n.dir)
        if not (isinstance(n, L.Chamada) and n.nome in ("sqrt", "raiz")):
            c, m, q = polinomio(n, x)
            # 1/(c+q*x²), sem polo. O arco-tangente tende a ±π/2.
            exigir(c > 0 and q > 0 and not m)

            def angulo(t):
                if t in (-inf, inf):
                    return iv.pi/2 if t == inf else -iv.pi/2
                return iv.atan2(numero(t)*iv.sqrt(numero(q/c)), iv.mpf(1))

            return numero(fator)*(angulo(b)-angulo(a))/iv.sqrt(numero(c*q))
        inversa = True
    else:
        inversa = False
    exigir(isinstance(n, L.Chamada) and n.nome in ("sqrt", "raiz", "ln") and len(n.args) == 1)
    exigir(a != -inf and b != inf)
    c, m = afim(n.args[0], x)
    u, v = c+m*a, c+m*b
    exigir(m and min(u, v) == 0 and max(u, v) > 0)
    # u=mx+c zera só na ponta. As três primitivas abaixo tendem a 0 ali.
    h = numero(max(u, v))
    if n.nome == "ln":
        return h*(iv.log(h)-1)/numero(abs(m))
    raiz = iv.sqrt(h)
    return numero(fator)*2*raiz/numero(abs(m)) * (1 if inversa else h/3)



def primitiva_segura(op):
    """Reconhecer a classe na escrita original, antes de qualquer simplificação.

    Para os polinômios, extremos e vértice decidem o sinal em todo o
    intervalo. A função devolvida usa só ramos reais contínuos no interior.
    """
    import sympy as sp

    exigir(I._contar(op.args) <= I.MAX_NOS)
    x = op.args[1].nome
    a = extremo(op.args[2])
    corpo = simples(op.args[0])
    if op.nome == "derivada":
        # u(x)^v(x) com u e v afins. u positivo no ponto implica uma
        # vizinhança de base positiva, onde a derivada real está definida.
        exigir(isinstance(corpo, L.Operacao) and corpo.op == "^" and abs(a) <= I.MAIOR)
        u, m = afim(corpo.esq, x)
        v, n = afim(corpo.dir, x)
        exigir(n and limitado(u+m*a) > 0 and abs(v+n*a) <= 32)
        return None

    b = extremo(op.args[3])
    a, b = min(a, b), max(a, b)
    exigir(a < b)
    fator, n = separar(corpo)
    if isinstance(n, L.Oposto):
        fator, n = -fator, simples(n.arg)
    k = sp.Rational(fator.numerator, fator.denominator)

    if isinstance(n, L.Chamada) and len(n.args) == 1 and n.nome in ("ln", "sqrt", "raiz"):
        exigir(a != -inf and b != inf)
        c, m, q = polinomio(n.args[0], x)
        baixo = min(limitado(c+m*t+q*t*t) for t in (a, b))
        exigir(baixo >= 0)
        if n.nome == "ln":
            exigir(not q and m)
            def logaritmo(t):
                u = c + m*t
                return k*u*(sp.log(u)-1)/m
            return logaritmo
        if q > 0:
            # Com mínimo estritamente positivo, completar o quadrado dá
            # u²+r². A raiz é maior que |u|, logo o log é real e contínuo.
            centro = limitado(-m/(2*q))
            r2 = limitado(c/q-centro**2)
            exigir(r2 > 0 and limitado(q*r2))
            def hiperbole(t):
                u = t-centro
                raiz = sp.sqrt(u**2+r2)
                return k*sp.sqrt(q)*(u*raiz+r2*sp.log(u+raiz))/2
            return hiperbole
        # A parábola côncava está acima da corda. O argumento do
        # arco-seno fica em [-1,1], sem mudança de ramo.
        exigir(q < 0)
        centro = limitado(-m/(2*q))
        raio2 = limitado(centro**2-c/q)
        exigir(raio2 > 0 and limitado(-q*raio2))
        def arco(t):
            u = t-centro
            return k*sp.sqrt(-q)*(u*sp.sqrt(raio2-u**2)+raio2*sp.asin(u/sp.sqrt(raio2)))/2
        return arco

    exigir(isinstance(n, L.Operacao) and n.op in ("*", "×", "/"))
    p, g = simples(n.esq), simples(n.dir)
    if n.op == "/":
        exigir(a != -inf and b != inf)
        c, m, q = polinomio(g, x)
        exigir(q)
        vertice = -m/(2*q)
        pontos = (a, b, vertice) if a < vertice < b else (a, b)
        exigir(min(limitado(c+m*t+q*t*t) for t in pontos) > 0)
        funcao = sp.log
    else:
        if _expoente(g, x) is None:
            p, g = g, p
        expoente = _expoente(g, x)
        exigir(expoente is not None)
        c, m, q = polinomio(expoente, x)
        # A quadrática negativa domina o fator linear em ambas as
        # caudas. A convergência é absoluta, sem valor principal.
        exigir(q < 0 and limitado(c-m*m/(4*q)) <= 20)
        funcao = sp.exp
    u, v = afim(p, x)
    exigir(v and 2*q*u == m*v)
    razao = limitado(v/(2*q))
    return lambda t: k*razao*funcao(c+m*t+q*t*t)


def _periodo_quadrado(op):
    """Integral de (A sen(w x))² em um ou dois períodos do quadrado."""
    n, x = simples(op.args[0]), op.args[1].nome
    if (op.nome != "integral" or not isinstance(n, L.Operacao) or n.op != "^"
            or I._racional(n.dir) != 2 or x in ("π", "pi")):
        return None
    amplitude, f = separar(n.esq)
    if not isinstance(f, L.Chamada) or f.nome not in ("sin", "sen") or len(f.args) != 1:
        return None

    def produto(t):
        # Cada fator só pode ser um racional, π ou a variável. Nunca
        # cancelar uma variável no denominador.
        t = simples(t)
        if isinstance(t, L.Numero):
            return limitado(t.valor), 0, 0
        if isinstance(t, L.Nome):
            exigir(t.nome in (x, "π", "pi"))
            return Q(1), int(t.nome != x), int(t.nome == x)
        if isinstance(t, L.Oposto):
            v, p, k = produto(t.arg)
            return -v, p, k
        exigir(isinstance(t, L.Operacao) and t.op in ("*", "×", "/"))
        a, pa, ka = produto(t.esq)
        b, pb, kb = produto(t.dir)
        if t.op == "/":
            exigir(b and not kb and not pb)
            return limitado(a/b), pa, ka
        return limitado(a*b), pa+pb, ka+kb

    w, pw, k = produto(f.args[0])
    a, pa, ka = produto(op.args[2])
    b, pb, kb = produto(op.args[3])
    exigir(k == 1 and not ka and not kb and w)
    p = pa if a else pb
    exigir((not b or pb == p) and pw+p == 1 and abs(w*(b-a)) in (1, 2))
    # A primitiva de sen² é x/2 - sen(2wx)/(4w). As pontas
    # têm o mesmo seno porque a diferença de fase é múltipla de 2π.
    area = limitado(amplitude**2*(b-a)/2)
    if not p:
        return area, area
    conta = I._Conta(x, {})
    return I._pontas(conta.aberto(conta.caber(conta.numero(area)*conta.iv.pi)))


def _dupla(n, x, a, b):
    """Integrar monômios exatos. Os limites internos só podem ser afins em x."""
    import sympy as sp
    exigir(len(n.args) == 4 and isinstance(n.args[1], L.Nome) and a != -inf and b != inf)
    corpo, y, inicio, fim = n.args
    exigir(y.nome != x)
    u, v = sp.Dummy(), sp.Dummy()
    anel = sp.Poly(0, u, v, domain=sp.QQ)

    def ler(t):
        t = simples(t)
        if isinstance(t, L.Numero):
            return anel + sp.Rational(limitado(t.valor))
        if isinstance(t, L.Nome):
            exigir(t.nome in (x, y.nome))
            return sp.Poly(u if t.nome == x else v, u, v, domain=sp.QQ)
        if isinstance(t, L.Oposto):
            return -ler(t.arg)
        exigir(isinstance(t, L.Operacao))
        p = ler(t.esq)
        if t.op == "/":
            divisor = I._racional(t.dir)
            exigir(divisor and limitado(divisor))
            return p.mul_ground(1/sp.Rational(divisor))
        if t.op == "^":
            k = I._racional(t.dir)
            exigir(k in (1, 2, 3, 4) and p.total_degree()*k <= 4)
            return p**int(k)
        exigir(t.op in ("+", "-", "*", "×"))
        q = ler(t.dir)
        r = p+q if t.op == "+" else p-q if t.op == "-" else p*q
        exigir(r.total_degree() <= 4)
        return r

    def ponta(limite):
        c, m = afim(limite, x)
        limitado(c+m*a)
        limitado(c+m*b)
        return sp.Rational(c) + sp.Rational(m)*u

    # Sem denominadores variáveis, o integrando é contínuo em todo o domínio.
    interna = ler(corpo).integrate(v).as_expr()
    area = interna.subs(v, ponta(fim)) - interna.subs(v, ponta(inicio))
    primitiva = sp.Poly(area, u, domain=sp.QQ).integrate()
    return Q(primitiva.eval(sp.Rational(b)) - primitiva.eval(sp.Rational(a)))


def envolver(op):
    exigir(I._contar(op.args) <= I.MAX_NOS)
    periodo = _periodo_quadrado(op)
    if periodo is not None:
        return periodo
    x = op.args[1].nome
    fator, n = separar(op.args[0])
    a = extremo(op.args[2])
    derivada = op.nome == "derivada"
    b = a if derivada else extremo(op.args[3])
    if b < a:
        a, b, fator = b, a, -fator
    exigir(derivada or a < b)
    if not derivada and isinstance(n, L.Chamada) and n.nome == "integral":
        return (limitado(fator*_dupla(n, x, a, b)),)*2
    if not derivada and isinstance(n, L.Operacao) and n.op == "^":
        p = I._racional(n.dir)
        if p and p.denominator > 1:
            # A base afim fica entre os valores nas pontas. Com p positivo,
            # a primitiva também tem limite zero onde a base se anula.
            exigir(0 < p <= 64 and a != -inf and b != inf)
            c, m = afim(n.esq, x)
            u, v = c+m*a, c+m*b
            exigir(m and min(u, v) >= 0)
            conta = I._Conta(x, {})

            def ponta(y):
                if not y:
                    return conta.iv.mpf(0)
                return conta.caber(conta.potencia([conta.numero(y)], p+1)[0])

            area = conta.numero(fator/(m*(p+1))) * (ponta(v)-ponta(u))
            return I._pontas(conta.caber(area))
    if not derivada and isinstance(n, L.Operacao) and n.op == "^" and I._racional(n.dir) == 2:
        raiz = simples(n.esq)
        if isinstance(raiz, L.Chamada) and raiz.nome in ("sqrt", "raiz") and len(raiz.args) == 1:
            exigir(a != -inf and b != inf)
            c, m = afim(raiz.args[0], x)
            u, v = limitado(c+m*a), limitado(c+m*b)
            exigir(min(u, v) >= 0)  # só agora é válido retirar a raiz e o quadrado
            return (limitado(fator*(b-a)*(u+v)/2),)*2
    if isinstance(n, L.Chamada) and n.nome == "abs" and len(n.args) == 1:
        exigir(a != -inf and b != inf)
        c, m = afim(n.args[0], x)
        u, v = limitado(c+m*a), limitado(c+m*b)
        if derivada:
            exigir(u)
            r = m if u > 0 else -m
        elif u*v < 0:
            # Duas áreas triangulares, separadas pela única raiz -c/m.
            r = (u*u+v*v)/(2*abs(m))
        else:
            r = (abs(u)+abs(v))*(b-a)/2
        return (limitado(fator*r),)*2
    exigir(not derivada)
    if isinstance(n, L.Operacao) and n.op == "/" and simples(n.dir) == L.Nome(x):
        seno = simples(n.esq)
        exigir(isinstance(seno, L.Chamada) and seno.nome in ("sin", "sen") and len(seno.args) == 1)
        c, m = afim(seno.args[0], x)
        exigir(not c and m and (a == 0 or b == 0) and a != -inf and b != inf)
        return tuple(sorted(fator*q for q in _sinc(a, b, m)))
    conta = I._Conta(x, {})
    r = conta.numero(fator)*_impropria(n, x, a, b, conta)
    return I._pontas(conta.aberto(conta.caber(r)))
