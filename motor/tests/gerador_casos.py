# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Casos sintéticos com referência independente do MC Livre, por identidade.
Uma seleção reproduzível por família. A bateria de 100 é subconjunto dos 2.048 casos da candidata.
None indica bico ou salto demonstrado. Para os demais, zero exige igualdade exata.
"""
from fractions import Fraction as F
from itertools import product
from math import erf, pi, sqrt
from random import Random


def casos(amplo):
    lista = []

    def escolher(familia, curta, longa, *dimensoes):
        combinacoes = list(product(*dimensoes))
        Random(1700 + familia).shuffle(combinacoes)
        return combinacoes[:longa if amplo else curta]

    constantes = ("0", "1", "10^12", "10^30", "10^50", "-10^50", "10^80", "1/3*10^60")
    pontos = ("0", "1", "-5/2", "10^6", "1/3", "-1/7", "1/10")
    retas = (1, -3, F(1, 10**20), 10**20, F(2, 7), 10**65)
    curvas = (0, 1, 10**10, 10**25, -10**30)

    # Regra da soma. Para u = x − p, a derivada de a·x + b·(u + d)² em p é a + 2bd.
    for c, p, a, b, d in escolher(1, 16, 480, constantes, pontos, retas, curvas, (0, 1, -2)):
        corpo = f"{c}+({a})*x+({b})*(x-({p})+({d}))^2"
        lista.append(("parabola", f"derivada({corpo};x;{p}) =", F(a + 2 * b * d)))

    # Inclinações laterais diferentes ou salto preservados pela soma com um polinômio.
    bicos = ("abs({u})", "max({u};0)", "10^(-10)*abs({u})", "sign({u})", "se({u}>0;{u};-{u})")
    for c, p, a, b, termo in escolher(2, 20, 520, constantes, pontos, retas, curvas, bicos):
        u = f"(x-({p}))"
        corpo = f"{c}+({a})*x+{termo.format(u=u)}+({b})*{u}^2"
        lista.append(("bico", f"derivada({corpo};x;{p}) =", None))

    # Fora do bico, a derivada do módulo é o sinal do argumento.
    for c, p, a, d in escolher(3, 10, 240, constantes, pontos, retas, (F(1, 2), -3, F(1, 1000))):
        corpo = f"{c}+({a})*x+abs(x-({p})-({d}))"
        lista.append(("modulo", f"derivada({corpo};x;{p}) =", F(a + (1 if d < 0 else -1))))

    # Os quocientes dos termos acrescentados tendem a zero pelos dois lados.
    lisos = ("abs({u})^(3/2)", "{u}*abs({u})", "max({u};0)^2", "se({u}>0;{u}^2;0)")
    for c, p, a, termo in escolher(4, 14, 360, constantes, pontos, (0, 1, -3), lisos):
        corpo = f"{c}+({a})*x+{termo.format(u=f'(x-({p}))')}"
        lista.append(("lisa", f"derivada({corpo};x;{p}) =", F(a)))

    centros = ("0", "10", "1000", "-1000", "10^6", "10^11", "10^12", "-10^12", "10^13")
    # Primitiva de u² + k. Limites orientados para testar também a inversão.
    intervalos = ((-1, 1), (1, -1), (0, 2), (-3, 1), (3, -2))
    for c, k, (a, b) in escolher(5, 10, 110, centros, (0, 1, 10**10, -2), intervalos):
        alvo = F(b**3 - a**3, 3) + k * (b - a)
        lista.append(("polinomio", f"integral((x-({c}))^2+({k});x;({c})+({a});({c})+({b})) =", alvo))

    # A substituição z = k(u − d) dá a primitiva √π erf(z)/2. math.erf é independente da quadratura.
    for c, k, d, soma, sinal in escolher(6, 8, 80, centros, (100, 10000, 10**6),
                                        (F(1, 3), F(-7, 10), F(0)), (False, True), (1, -1)):
        base = f"(x-({c}))^2+" if soma else ""
        corpo = f"{base}{k}*exp(-({k}*(x-({c})-({d})))^2)"
        pico = sqrt(pi) / 2 * (erf(k * (1 - d)) + erf(k * (1 + d)))
        alvo = sinal * (F(pico) + (F(2, 3) if soma else 0))
        lista.append(("pico", f"integral({corpo};x;({c})-({sinal});({c})+({sinal})) =", alvo))

    # Retângulos por condição. A área é altura vezes largura, inclusive na reta e nas duas semirretas.
    for p, w, h, forma, lim in escolher(7, 12, 140, (-100000, -50, 10, 99, 1000, 100000),
                                        (1, 2, F(1, 100)), (1, 3, -2), range(4), range(4)):
        q = p + w
        corpo = (f"se(x>{p};se(x<{q};{h};0);0)", f"se(x<{q};se(x>{p};{h};0);0)",
                 f"se(x<={p};0;se(x>={q};0;{h}))", f"se(abs(x-({p + F(w, 2)}))<{F(w, 2)};{h};0)")[forma]
        a, b = ((p-10, p+20), (min(0, p-5), "∞"), ("-∞", p+5), ("-∞", "∞"))[lim]
        lista.append(("retangulo", f"integral({corpo};x;{a};{b}) =", F(h * w)))

    # Integral gaussiana e exponencial, com translação e mudança de escala.
    for c, w, gauss in escolher(8, 6, 100, centros, (1, 2, 5, 100, F(1, 2), F(1, 100)), (True, False)):
        u = f"((x-({c}))/({w}))"
        if gauss:
            lista.append(("gaussiana", f"integral(exp(-{u}^2);x;-∞;∞) =", F(w) * F(sqrt(pi))))
        else:
            lista.append(("exponencial", f"integral(exp(-{u});x;{c};∞) =", F(w)))

    # Cada um dos k·m degraus tem largura 1/k. Cada dente da serra tem área 1/(2k²).
    for k, m in list(product((1, 3, 7), (1, 2, 3)))[:9 if amplo else 2]:
        n = k * m
        lista.append(("degrau", f"integral(floor({k}*x);x;0;{m}) =", F(n * (n - 1), 2 * k)))
        lista.append(("serra", f"integral(x-floor({k}*x)/{k};x;0;{m}) =", F(m, 2 * k)))

    assert len(lista) == len({f for _, f, _ in lista}) == (2048 if amplo else 100)
    return lista
