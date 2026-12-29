# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""isolar([equação 1 | equação 2]; [x | y]): duas ou três letras de um sistema linear, cada uma na sua fórmula, e a condição para ela valer.

A leitura, as letras que ficam letras, o domínio das equações e a escrita são os de isolar.py. Aqui:

- cada equação tem de ser linear nas letras pedidas, com coeficientes que podem ser contas de outras letras. O que não é linear é recusado;
- a solução é a regra de Cramer, e a condição é o determinante diferente de zero. Determinante que é zero para quaisquer valores: não há o que isolar;
- a prova é a substituição: cada resposta, como vai ser mostrada, volta para cada equação, e o que sobra tem de se anular como identidade algébrica. Depois
  a conta se repete em valores sorteados que cumprem a condição. Sem as duas coisas, a função recusa."""
from __future__ import annotations

import random
from functools import lru_cache

import sympy as sp

from .mensagens import diz, frase, lista, nem
from . import calculo as C
from . import isolar as I
from . import linear as L
from . import matrizes as M
from . import simbolico as S

MAX_LETRAS = 3
USO = diz("isolar_sistema.isolar_equacao_1_equacao_2", "isolar([equação 1 | equação 2]; [x | y])")


def eh(no) -> bool:
    return len(no.args) == 2 and isinstance(I._sem_parenteses(no.args[0]), L.MatrizLiteral)


def _lista(no) -> list | None:
    """Os elementos de um vetor escrito, em pé ou deitado."""
    no = I._sem_parenteses(no)
    if isinstance(no, L.MatrizLiteral) and (len(no.linhas) == 1 or all(len(linha) == 1 for linha in no.linhas)):
        return [I._sem_parenteses(e) for linha in no.linhas for e in linha]
    return None


def _ler(no, amb) -> tuple:
    """(equações, letras), conferidas uma a uma pela mesma regra do isolar de uma letra."""
    equacoes, letras = _lista(no.args[0]), _lista(no.args[1])
    if equacoes is None or letras is None or not all(isinstance(e, L.Nome) for e in letras):
        raise C.ErroDeCalculo(diz("isolar_sistema.isolar_letra_use_dois_vetores", f"para isolar mais de uma letra, use dois vetores: {USO}", USO=USO))
    nomes = [e.nome for e in letras]
    if len(set(nomes)) != len(nomes):
        raise C.ErroDeCalculo(diz("isolar_sistema.isolar_ha_letra_repetida", "isolar: há letra repetida"))
    if len(nomes) > MAX_LETRAS:
        raise C.ErroDeCalculo(diz("isolar_sistema.isolar_trabalha_ate_letras_mesmo", f"isolar trabalha com até {MAX_LETRAS} letras ao mesmo tempo. Para mais, use resolverlin(A; b), que dá os números", MAX_LETRAS=MAX_LETRAS))
    if len(nomes) < 2:
        raise C.ErroDeCalculo(diz("isolar_sistema.isolar_letra_so_use", f"isolar: para uma letra só, use {I.USO}", USO=I.USO))
    if len(equacoes) != len(nomes):
        raise C.ErroDeCalculo(diz("isolar.uma_equacao_por_letra", f"isolar pede uma equação para cada letra: há {len(equacoes)} {'equação' if len(equacoes) == 1 else 'equações'} e {len(nomes)} letras",
                                  n=len(equacoes), letras=len(nomes)))
    if sum(map(S._contar, equacoes)) > S.MAX_NOS:
        raise C.ErroDeCalculo(diz("isolar_sistema.sistema_grande_demais_isolar_500", "sistema grande demais para o isolar (mais de 500 partes)"))
    achadas = set()
    for k, e in enumerate(equacoes, 1):
        nela = {n.nome for n in C._nos(e) if isinstance(n, L.Nome)} & set(nomes)
        if not nela and isinstance(e, L.Operacao) and e.op == "=":
            raise C.ErroDeCalculo(diz("isolar_sistema.nao_isolar_equacao_nenhuma_letras", f"isolar: a equação {k} não tem nenhuma das letras pedidas", k=k))
        for n in sorted(nela) or nomes[:1]:
            I._ler(L.Chamada("isolar", (e, L.Nome(n))), amb)
        achadas |= nela
    faltam = [n for n in nomes if n not in achadas]
    if faltam:
        raise C.ErroDeCalculo(diz("isolar_sistema.nao_letra_aparece_equacoes", f"a letra {faltam[0]} não aparece nas equações", faltam=faltam[0]))
    return tuple(equacoes), tuple(nomes)


def _coeficientes(f, xs: list) -> list | None:
    """[coeficiente de cada letra, ..., o que sobra] de uma expressão linear; None se ela não é linear."""
    try:
        p = sp.Poly(sp.expand(f), *xs)
    except (sp.PolynomialError, NotImplementedError):
        return None
    if p.total_degree() > 1:
        return None
    saida = [p.coeff_monomial(x) for x in xs] + [p.coeff_monomial(1)]
    return None if any(c.has(*xs) for c in saida) else saida


def _determinante(m: list):
    return sp.Add(*(sp.Mul(*(m[i][j] for i, j in enumerate(p)), sp.Integer(sp.combinatorics.Permutation(list(p)).signature()))
                    for p in sp.utilities.iterables.multiset_permutations(range(len(m)))))


def _nula(e) -> bool:
    """A expressão se anula para quaisquer valores das letras, por álgebra."""
    if e == 0:
        return True
    try:
        n = sp.expand(sp.fraction(sp.together(e))[0])
        return n == 0 or sp.simplify(n) == 0
    except (sp.PolynomialError, NotImplementedError):
        return False


def _bonita(num, det):
    """num/det com a divisão feita e o mesmo sinal embaixo em todas as respostas: a·d − b·c, e não b·c − a·d."""
    try:
        n, d = sp.fraction(sp.cancel(num / det))
    except (sp.PolynomialError, NotImplementedError):
        n, d = sp.fraction(sp.together(num / det))
    if d.could_extract_minus_sign():
        n, d = -n, -d
    formas = [I._arrumar(n) / d, I._arrumar(n) / sp.factor(d), I._arrumar(n / d)]
    return min(formas, key=sp.count_ops)


@lru_cache(maxsize=64)
def _resolver(equacoes: tuple, nomes: tuple, proprios: frozenset) -> tuple:
    conversor = I._DaEquacao(proprios)
    lados = [(conversor.ler(e.esq), conversor.ler(e.dir)) for e in equacoes]
    xs = [sp.Symbol(n, real=True) for n in nomes]
    linhas = []
    for k, (esq, dir_) in enumerate(lados, 1):
        coefs = _coeficientes(esq - dir_, xs)
        if coefs is None:
            raise C.ErroDeCalculo(diz("isolar.nao_linear", f"a equação {k} não é linear em {' e '.join(nomes) if len(nomes) == 2 else ', '.join(nomes[:-1]) + ' e ' + nomes[-1]}: "
                                      "o isolar com mais de uma letra só trabalha com sistema linear. Use resolver, com os chutes, que dá os números", k=k, lista=lista(nomes)))
        linhas.append(coefs)
    A, b = [linha[:-1] for linha in linhas], [-linha[-1] for linha in linhas]
    det = _determinante(A)
    if _nula(det):
        raise C.ErroDeCalculo(diz("isolar_sistema.determinante_sistema_zero_equacoes_repetem", "o determinante do sistema é zero: ou as equações se repetem, ou se contradizem. Não há uma resposta só para isolar"))
    det = sp.expand(det)
    valores = [_bonita(sp.expand(_determinante([[b[i] if j == k else A[i][j] for j in range(len(xs))] for i in range(len(xs))])), det) for k in range(len(xs))]
    troca = dict(zip(xs, valores))
    condicoes = I._limpar([I.Condicao("≠", det), *(I.Condicao(c.rel, c.meio.subs(troca, simultaneous=True), c.de, c.ate) for c in conversor.dominio)])
    if condicoes is None:
        raise C.ErroDeCalculo(I.SEM_SOLUCAO)
    if any(v.has(sp.I, sp.nan, sp.zoo, sp.oo) for v in valores) or not all(_nula((e - d).subs(troca, simultaneous=True)) for e, d in lados) \
            or not _confere(lados, troca, condicoes):
        raise C.ErroDeCalculo(diz("isolar_sistema.nao_consegui_conferir_resposta_deste", "não consegui conferir a resposta deste sistema: use resolver, com os chutes"))
    return tuple(I.Solucao(v, condicoes) for v in valores)


def _confere(lados: list, troca: dict, condicoes: tuple) -> bool:
    """A resposta fecha cada equação escrita, em valores sorteados que cumprem a condição?"""
    letras = sorted(set().union(*(e.free_symbols for par in lados for e in par), *(v.free_symbols for v in troca.values())) - set(troca), key=lambda t: t.name)
    sorte, boas = random.Random(24), 0
    for volta in range(400 if letras else 1):
        teto = (4, 1, 12, 40)[volta % 4]
        valores = {t: sp.Rational(sorte.randint(-97 * teto, 97 * teto), 97) for t in letras}
        try:
            if not all(I._cumpre(r, e.subs(valores)) for c in condicoes for r, e in c.partes()):
                continue
            pontos = {**valores, **{x: sp.N(v.subs(valores), 60) for x, v in troca.items()}}
            for par in lados:
                a, b = (sp.N(lado.subs(pontos), 50) for lado in par)
                if not (a.is_real and b.is_real) or abs(a - b) > sp.Float("1e-25") * max(1, abs(a), abs(b)):
                    return False
        except (ZeroDivisionError, OverflowError):
            continue
        boas += 1
        if boas >= I.AMOSTRAS:
            return True
    return boas >= (3 if letras else 1)


def solucoes(no, amb, prazo: float | None = None, livres=()) -> tuple:
    equacoes, nomes = _ler(no, amb)
    proprios = frozenset(n for n in I._nomes(no.args[0]) if n in amb.nomes or n in livres)
    try:
        return S.com_prazo(lambda: _resolver(equacoes, nomes, proprios), prazo), nomes
    except S.NaoSimbolico as e:
        raise C.ErroDeCalculo(frase(e)) from None
    except (RecursionError, MemoryError):
        raise C.ErroDeCalculo(diz("isolar_sistema.sistema_ficou_grande_demais_isolar", "o sistema ficou grande demais para o isolar")) from None


def mostrar(r, no, amb, opcoes: dict, livres=()) -> None:
    """Uma letra por linha, `x = ...`, e a condição embaixo, que é a mesma para todas."""
    from .escrita import expr_latex, expr_linear
    todas, nomes = solucoes(no, amb, livres=livres)
    escritor = I._Escritor(amb, opcoes.get("casas"), C.nomes_da_resposta(no.args[0]))
    forma = S.em_decimal if opcoes.get("simbolico") == "decimal" else lambda e: e
    nos = [escritor.no(forma(s.valor)) for s in todas]
    if sum(map(S._contar, nos)) > S.MAX_RESULTADO:
        raise C.ErroDeCalculo(diz("isolar_sistema.resposta_ficou_grande_demais_mostrar", "a resposta ficou grande demais para mostrar"))
    r.valor, r.dimensao = expr_linear(L.MatrizLiteral(tuple((n,) for n in nos))), [len(nos), 1]
    escritas = [I._escrever_condicao(c, escritor) for c in todas[0].condicoes]
    complexas = [n for n in I._nao_reais(no, amb) if n not in livres]
    escritas += [(f"{n} real", f"{expr_latex(L.Nome(n))}\\text{{ real}}") for n in complexas]
    linhas = [f"\\displaystyle {expr_latex(L.Nome(x))}={S._latex_do_resultado(n)}" for x, n in zip(nomes, nos)]
    if escritas:  # numa linha só dela: ao lado, passaria da margem da página
        linhas.append("\\text{se }" + ",\\ ".join(b for _a, b in escritas))
    respiro = "12pt" if any("\\frac" in linha for linha in linhas) else "4pt"  # a fração de cima não encosta na de baixo
    r.valor_latex = "\\begin{array}{l}" + f"\\\\[{respiro}]".join(linhas) + "\\end{array}"
    r.condicoes = [a for a, _b in escritas] or None
    r.tipo_valor = "simbolico"
    quebradas = I.quebra(todas[0], amb, escritor)
    if complexas:
        r.aviso = I.SO_REAIS.format(complexas[0])
    elif quebradas:
        r.aviso = diz("isolar_sistema.valores_folha_vale_condicao", "com os valores da folha, não vale a condição " + " nem ".join(quebradas), quebradas=nem(quebradas))


def numerico(no, amb, locais):
    """No =, os valores na ordem das letras, num vetor coluna, cada um com a sua unidade."""
    todas, _nomes = solucoes(no, amb, livres=locais or ())
    complexas = I._nao_reais(no, amb, locais or {})
    if complexas:
        raise C.ErroDeCalculo(I.SO_REAIS.format(complexas[0]))
    escritor = I._Escritor(amb)
    ruins = I.quebra(todas[0], amb, escritor, locais)
    if ruins:
        raise C.ErroDeCalculo(diz("isolar_sistema.valores_folha_vale_condicao_isolar", f"com os valores da folha, não vale a condição {' nem '.join(ruins)} do isolar", ruins=nem(ruins)))
    return M.criar([[C._num(C.avaliar_grandeza(escritor.no(s.valor), amb, locais))] for s in todas])
