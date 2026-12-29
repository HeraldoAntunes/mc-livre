# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Estatística.

Arquivo separado de propósito: pode ser trocado pelo módulo compartilhado com o Estatística Livre
sem mexer no resto do motor. A entrada é a lista de argumentos já calculados (números com unidade, vetores ou
matrizes); a saída é um número com unidade ou um vetor.

Regras:
- os dados são todos os elementos dos argumentos, em ordem (media(v), media(v; w) e media(1; 2; 3) valem);
- todos têm a mesma unidade (o zero sem unidade combina com qualquer uma); a variância sai na unidade ao quadrado;
- as contas são exatas com números racionais (média, variância, regressão), como o resto do motor; o desvio é a raiz
  exata da variância, e a exibição dá os 30 algarismos (por isso os conjuntos do NIST StRD batem até o fim);
- desvio e variância amostrais dividem por n − 1 (pedem 2 dados ou mais); os populacionais (desviop, variancap),
  por n;
- quartil e percentil pela interpolação linear entre os dados ordenados, o tipo 7 de Hyndman e Fan (o mesmo do
  Estatística Livre e do QUARTIL.INC das planilhas): posição (n − 1)·p, a partir de 0;
- quartil(v; q) com q de 0 a 4 (0 é o mínimo, 2 a mediana, 4 o máximo); percentil(v; p) com p de 0 a 1 (ou de 0 a
  100 [%]);
- moda: o valor que mais se repete; no empate, o menor; sem repetição, erro claro;
- a moda conta por igualdade matemática, com o mesmo critério do ==: 1 e sin(1)^2 + cos(1)^2 são o mesmo valor, e
  1 + 10^-40 é outro. Se falta a prova de uma igualdade e isso pode mudar a resposta, a moda conta como iguais os valores que
  coincidem em 1000 algarismos, e avisa;
- correlacao(x; y) é o r de Pearson; regressao(x; y) é a reta y = a·x + b dos mínimos quadrados e devolve o vetor
  [a | b | r²] (inclinação na unidade de y por x, intercepto na de y, r² sem unidade); a parábola e a exponencial moram em
  ajuste.py.

Precisão. Os argumentos chegam com 30 algarismos. Quando as parcelas se anulam, ou quando dois valores aproximados
ficam perto demais para saber se são iguais, `Conta` levanta PerdaDePrecisao. Quem chamou (calculo._estatistica)
avalia os argumentos de novo desde a expressão original, sem arredondar, e repete a conta com `origem`.
"""
from __future__ import annotations

from functools import cmp_to_key

import sympy as sp

from .mensagens import diz
from . import calculo as C
from . import matrizes as M
from . import unidades as U

MAX_DADOS = M.MAX_VETOR
PERTO = sp.Float("1e-12")  # diferença relativa que manda conferir. Nunca prova que dois valores são iguais
PERTO_MODA = sp.Float("1e-20")  # um valor já arredondado que chega tão perto de outro pode ser o mesmo
PERTO_CHAVE = sp.Float("1e-27")  # o mesmo, entre chaves de 30 algarismos (_chave)
PERTO_EXATO = sp.Float("1e-40")  # o mesmo, entre valores avaliados com 50 algarismos confirmados
MAX_NOS_PRODUTOS = 4000  # soma de produtos que ainda se desenvolve para provar que ela se anula


class PerdaDePrecisao(Exception):
    """A conta com os valores arredondados não basta. É preciso voltar à expressão original."""


class Conta:
    """Como a conta trata a precisão.

    verificar: os valores são os arredondados e a origem está disponível. A perda levanta PerdaDePrecisao.
    origem: os valores vieram da expressão original e o resultado tem de ser confirmado.
    Sem nenhum dos dois, a conta segue como o resto do motor naquele contexto (dentro de uma reavaliação os valores
    já são exatos; dentro de uma derivada ou integral numérica são amostras)."""

    def __init__(self, verificar: bool = False, origem: bool = False):
        self.verificar, self.origem = verificar, origem

    @property
    def exata(self) -> bool:
        return self.origem or C.D.preservar.get()

    def perdeu(self, parcelas: list, resultado, folga=1) -> bool:
        """O resultado ficou muito menor que as parcelas. É o limiar do + e do sum: metade dos algarismos. `folga`
        (de 0 a 1) desconta os algarismos que uma conta anterior já gastou."""
        bits = _bits([*parcelas, resultado])
        if bits is None:
            return False
        return bool(_tamanho(resultado) * folga * 2 ** (bits // 2) <= max(map(_tamanho, parcelas)))

    def conferir(self, parcelas: list, resultado, folga=1):
        if self.verificar and self.perdeu(parcelas, resultado, folga):
            raise PerdaDePrecisao
        return resultado

    def fechar(self, parcelas: list, resultado):
        """Entrega o resultado de uma soma: conferido, confirmado desde a origem ou só reduzido."""
        if self.origem:
            return C._confirmar_parcela(resultado)
        if C.D.preservar.get():
            return C.D.reduzir(resultado)
        return self.conferir(parcelas, resultado)


def _bits(valores) -> int | None:
    return min((f._prec for v in valores if not v.is_Rational for f in v.atoms(sp.Float)), default=None)


def _tamanho(v):
    return abs(v) if v.is_Rational or v.is_Float else abs(sp.N(v, 15))


def _dados(args: list, nome: str, c: Conta) -> tuple[list, tuple, frozenset]:
    """Os valores (exatos), a dimensão comum e os avisos de todos os elementos dos argumentos."""
    elementos = []
    for a in args:
        elementos += list(a.elementos()) if isinstance(a, M.Matriz) else [C._num(a)]
    if not elementos:
        raise C.ErroDeCalculo(diz("estatistica.pede_menos_valor", f"{nome} pede ao menos um valor", nome=nome))
    if len(elementos) > MAX_DADOS:
        raise C.ErroDeCalculo(diz("estatistica.dados_demais", f"{nome}: dados demais (mais de {MAX_DADOS})", nome=nome, MAX_DADOS=MAX_DADOS))
    dims = {e.dims for e in elementos if not (e.sem_dimensao and e.valor.is_zero)}
    if len(dims) > 1:
        raise U.ErroDeUnidade(diz("estatistica.dados_unidades_combinam", f"{nome}: os dados têm unidades que não combinam", nome=nome))
    if any(e.absoluta for e in elementos):
        raise U.ErroDeUnidade(diz("estatistica.temperatura_dados_use", f"{nome}: temperatura em °C ou °F nos dados; use K", nome=nome))
    valores = []
    for e in elementos:
        if C.eh_complexo(e.valor):
            raise C.ErroDeCalculo(diz("estatistica.pede_numeros_reais_sem_complexo", f"{nome} pede números reais, sem complexo", nome=nome))
        if not e.valor.is_number:
            raise C.ErroDeCalculo(diz("estatistica.dados_valor", f"{nome}: um dos dados não tem valor", nome=nome))
        valores.append(C.D.reduzir(e.valor) if c.exata else e.valor)
    avisos = frozenset().union(*(e.avisos for e in elementos))
    return valores, (next(iter(dims)) if dims else U.SEM), avisos


def _chave(v):
    return v if v.is_Rational else sp.N(v, C.precisao())


def _g(valor, dims=U.SEM, avisos=frozenset()) -> U.Grandeza:
    return U.Grandeza(C.compactar(valor), dims, avisos=avisos)


def _somar(v: list, c: Conta):
    return c.fechar(v, sp.Add(*v))


def media(args, c):
    v, d, a = _dados(args, "media", c)
    return _g(_somar(v, c) / len(v), d, a)


FAIXA_SOLTA = diz("estatistica.faixa_solta", "a faixa entrou como outro argumento, e o número antes dela, como um valor a mais. Para a faixa com passo, ponha parênteses: soma((0; 0,5..2))")


def soma(args, c):
    v, d, a = _dados(args, "soma", c)
    return _g(_somar(v, c), d, a)


# ---------- valores perto um do outro ----------

def _ordem_exata(x, y) -> int:
    """-1, 0 ou 1 pelo critério do == e do <. Levanta DominioIncerto se não der para decidir."""
    if x == y:
        return 0
    d = C._sinal_da_diferenca(x, y)
    return 1 if d > 0 else -1 if d < 0 else 0


def _perto(p, q) -> bool:
    return bool(abs(p - q) <= PERTO_CHAVE * max(abs(p), abs(q)))


def _ordenar(v: list, c: Conta) -> list:
    """Do menor para o maior. Com os valores da origem, os que coincidem em 30 algarismos são separados pela
    diferença exata. A que não puder ser decidida fica como está: os dois valem o mesmo nos 30 algarismos."""
    pares = sorted(((_chave(x), x) for x in v), key=lambda t: t[0])
    if c.exata and any(not x.is_Rational for x in v):
        def comparar(p, q):
            if not _perto(p[0], q[0]):
                return -1 if p[0] < q[0] else 1
            try:
                return _ordem_exata(p[1], q[1])
            except C.DominioIncerto:
                return 0
        pares.sort(key=cmp_to_key(comparar))
    return [x for _k, x in pares]


def mediana(args, c):
    v, d, a = _dados(args, "mediana", c)
    return _g(_posicao(_ordenar(v, c), sp.Rational(1, 2), c), d, a)


def _aproximado(x):
    """Chave de busca da moda. Só aproxima os candidatos: quem decide a igualdade é _ordem_exata."""
    if x.is_Rational or x.is_Float:
        return x
    try:
        return x.evalf(50, strict=True, maxn=160)
    except (ArithmeticError, ValueError, TypeError, NotImplementedError):
        return sp.N(x, 50)


def _vizinhos(x, y, c: Conta) -> bool:
    """x e y (chaves) estão perto a ponto de a diferença precisar ser decidida."""
    maior = max(abs(x), abs(y))
    if x.is_Rational and y.is_Rational:
        return x == y
    arredondado = any(k.is_Float and k._prec < 150 for k in (x, y))
    if arredondado and maior <= PERTO and (c.verificar or any(k.is_Float and k._prec < 2 for k in (x, y))):
        return True  # um zero aproximado pode ter qualquer tamanho pequeno
    return bool(abs(x - y) <= (PERTO if arredondado else PERTO_EXATO) * maior)


def _representante(x):
    """Entre escritas do mesmo valor, a mais simples, para a ordem da lista não mudar o resultado."""
    return not x.is_Rational, sp.count_ops(x), sp.default_sort_key(x)


MODA_SEM_PROVA = diz("estatistica.moda_contei_como_iguais_valores", "moda: contei como iguais valores que coincidem em 1000 algarismos, sem prova de que são o mesmo.")


def _ordem_sem_prova(x, y) -> int:
    """Como _ordem_exata, mas dois valores que coincidem em 1000 algarismos contam como iguais. Levanta DominioIncerto se um deles já
    foi arredondado."""
    try:
        return _ordem_exata(x, y)
    except C.DominioIncerto:
        if x.has(sp.Float) or y.has(sp.Float):
            raise
        p, q = sp.N(x, 1030), sp.N(y, 1030)
        if not (p.is_comparable and q.is_comparable):
            raise
        return 0 if abs(p - q) <= abs(p) * sp.Float(10, 1030) ** -1000 else 1 if p > q else -1


def moda(args, c):
    """A igualdade precisa de prova. Se falta a prova de um par, e ela pode mudar a resposta, a contagem é refeita juntando os pares que
    coincidem em 1000 algarismos, e o resultado leva um aviso. Dois valores só próximos nunca se juntam."""
    try:
        return _moda(args, c)
    except C.DominioIncerto:
        return _moda(args, c, sem_prova=True)


def _moda(args, c, sem_prova=False):
    v, d, a = _dados(args, "moda", c)
    contagem: dict = {}  # a mesma escrita é o mesmo valor
    for x in v:
        contagem[x] = contagem.get(x, 0) + 1
    if c.verificar and any(n > 1 and x.has(sp.Float) for x, n in contagem.items()):
        raise PerdaDePrecisao  # duas expressões diferentes podem ter os mesmos 30 algarismos
    grupos = []  # [chave, valor, ocorrências, conjunto]: um por valor distinto
    incertos = []  # pares de grupos que não deu para separar nem juntar
    juntou = False  # algum par sem prova
    aberto = 0  # os grupos antes deste estão longe da chave atual
    for chave, x, n in sorted(((_aproximado(x), x, n) for x, n in contagem.items()), key=lambda t: t[0]):
        if grupos and not _vizinhos(grupos[-1][0], chave, c):
            aberto = len(grupos)
        duvidas = []
        for k in range(aberto, len(grupos)):
            y = grupos[k][1]
            if x.is_Rational and y.is_Rational:
                continue
            if c.verificar and (x.has(sp.Float) or y.has(sp.Float)):
                raise PerdaDePrecisao
            if (x.has(sp.Float) or y.has(sp.Float)) and abs(chave - grupos[k][0]) <= PERTO_MODA * max(abs(chave), abs(grupos[k][0])):
                duvidas.append(k)  # a integral numérica e 1 - cos(1): iguais até onde a conta foi, e daí para a frente não se sabe
                continue
            try:
                igual = _ordem_exata(x, y) == 0
            except C.DominioIncerto:
                try:
                    if not sem_prova:
                        raise
                    igual = _ordem_sem_prova(x, y) == 0
                except C.DominioIncerto:
                    duvidas.append(k)
                    continue
                juntou = juntou or igual
            if igual:
                grupos[k][1] = min(x, y, key=_representante)
                grupos[k][2] += n
                break
        else:
            incertos += [(k, len(grupos)) for k in duvidas]
            grupos.append([chave, x, n, len(grupos)])
    q = _g(_mais_frequente(grupos, incertos, c, _ordem_sem_prova if sem_prova else _ordem_exata), d, a)
    if juntou:
        C.confirmar.ressalva(MODA_SEM_PROVA)
    return q


def _mais_frequente(grupos: list, incertos: list, c: Conta, ordem):
    """O valor de maior contagem; no empate, o menor (os grupos vêm em ordem crescente das chaves). Um par incerto só impede a resposta se puder mudá-la."""
    maior = max(g[2] for g in grupos)
    melhor = None
    for g in (g for g in grupos if g[2] == maior):
        if melhor is None or _menor(g, melhor, c, ordem):
            melhor = g
    for i, j in incertos:  # juntar os conjuntos ligados por alguma dúvida
        de, para = grupos[j][3], grupos[i][3]
        for g in grupos:
            if g[3] == de:
                g[3] = para
    juntos: dict = {}
    for g in grupos:
        if g is not melhor:
            juntos.setdefault(g[3], []).append(g)
    for conjunto in juntos.values():
        total = sum(g[2] for g in conjunto)
        if len(conjunto) > 1 and (total > maior or (total == maior and _menor(conjunto[0], melhor, c, ordem))):
            raise C.DominioIncerto(MODA_INCERTA)
    if maior == 1:
        if incertos:
            raise C.DominioIncerto(MODA_INCERTA)
        raise C.ErroDeCalculo(diz("estatistica.moda_nenhum_valor_repete", "moda: nenhum valor se repete"))
    return melhor[1]


MODA_INCERTA = diz("estatistica.nao_moda_possivel_confirmar_dois", "moda: não foi possível confirmar se dois dos valores são iguais. Simplifique a expressão.")


def _menor(g, h, c: Conta, ordem) -> bool:
    if not _vizinhos(g[0], h[0], c):
        return bool(g[0] < h[0])
    try:
        return ordem(g[1], h[1]) < 0
    except C.DominioIncerto:
        raise C.DominioIncerto(MODA_INCERTA) from None


# ---------- variância, covariância e reta ----------

def _firme(v):
    """Um desvio com algarismos confirmados, para somar quadrados e produtos sem expandir a expressão."""
    if v.is_Rational or v.is_zero or v.has(sp.Float):
        return v
    n = C.D.separar(v)
    if n is None and C.D.nulo(v):
        return sp.S.Zero
    if n is None:
        raise C.DominioIncerto(diz("estatistica.diferenca_entre_dois_dados_pode", "A diferença entre dois dos dados não pôde ser confirmada. Simplifique a expressão."))
    return n


def _diferenca(x, y):
    """x − y. Só vale a pena procurar uma forma mais simples quando os dois quase se anulam."""
    d = x - y
    if d.is_Rational or d.has(sp.Float):
        return d
    n = sp.N(d, 15)
    if n.is_Float and n._prec > 1 and abs(n) > PERTO * max(_tamanho(x), _tamanho(y)):
        return d
    return sp.S.Zero if C.D.nulo(d) else C.D.reduzir(d)


def _desvios(v: list, c: Conta) -> tuple[list, list]:
    """Os desvios em torno do primeiro dado: a escrita exata e os números. Mudar a origem não muda a variância e
    tira das contas a parte que os dados têm em comum."""
    exatos = [_diferenca(x, v[0]) for x in v]
    return exatos, exatos if C.D.preservar.get() else [_firme(x) for x in exatos]


def _quadrados(d: list):
    return sp.Add(*(x ** 2 for x in d)) - sp.Add(*d) ** 2 / len(d)


def _soma_quadrados(v: list, c: Conta):
    if c.exata:
        d = _desvios(v, c)[1]
        return sp.Integer(0) if all(x.is_zero for x in d) else _quadrados(d)
    if not any(x.has(sp.Float) for x in v) and all(map(C.D.identidade.cabe, v)):
        # todos exatos e quase iguais: a prova de que são o mesmo valor vem antes da soma dos resíduos
        if all(_tamanho(x - v[0]) <= PERTO * _tamanho(v[0]) for x in v[1:]) and all(C.D.nulo(x - v[0]) for x in v[1:]):
            return sp.Integer(0)
    m = sp.Add(*v) / len(v)
    s = sp.Add(*((x - m) ** 2 for x in v))
    c.conferir(v, sp.sqrt(s / len(v)))
    return s


_DA_POPULACAO = {"variancia": "variancap", "desvio": "desviop"}


def _variancia(args, nome: str, amostral: bool, c: Conta):
    v, d, a = _dados(args, nome, c)
    n = len(v)
    if amostral and n < 2:
        raise C.ErroDeCalculo(diz("estatistica.amostra_pede_menos_2_valores", f"{nome} (da amostra) pede ao menos 2 valores; para a população, use {_DA_POPULACAO[nome]}", nome=nome, populacao=_DA_POPULACAO[nome]))
    return _soma_quadrados(v, c) / (n - 1 if amostral else n), d, a


def variancia(args, c, nome="variancia", amostral=True):
    valor, d, a = _variancia(args, nome, amostral, c)
    return _g(valor, tuple(2 * x for x in d), a)


def desvio(args, c, nome="desvio", amostral=True):
    valor, d, a = _variancia(args, nome, amostral, c)
    return _g(sp.sqrt(valor), d, a)


def _posicao(ordenados: list, p, c: Conta):
    """Tipo 7: posição (n − 1)·p, interpolando entre os vizinhos."""
    h = (len(ordenados) - 1) * p
    k = int(sp.floor(h))
    resto = h - k
    if resto == 0 or k + 1 >= len(ordenados):
        x = ordenados[k]
        if x.is_Rational and not c.exata and any(
                not y.is_Rational and _perto(_chave(y), x) for y in ordenados[max(0, k - 1):k + 2]):
            return sp.N(x, C.precisao())  # o vizinho pode ser o valor certo: não prometer um número exato
        return x
    x, y = ordenados[k], ordenados[k + 1]
    valor = c.fechar([x, y], x + resto * (y - x))
    if valor.is_Rational and not c.exata and not (x.is_Rational and y.is_Rational):
        return sp.N(valor, C.precisao())
    return valor


def _fracao(q: U.Grandeza, nome: str, maximo):
    if isinstance(q, M.Matriz):
        raise C.ErroDeCalculo(diz("estatistica.ordem_numero_vetor", f"{nome}: a ordem é um número, não um vetor", nome=nome))
    if not q.sem_dimensao:
        raise U.ErroDeUnidade(diz("estatistica.ordem_numero_sem_unidade", f"{nome}: a ordem é um número sem unidade", nome=nome))
    p = q.valor if q.valor.is_Rational else sp.Rational(str(sp.N(q.valor, C.precisao())))
    if not (0 <= p <= maximo):
        raise C.ErroDeCalculo(diz("estatistica.ordem_percentil" if maximo == 1 else "estatistica.ordem", f"{nome}: a ordem vai de 0 a {maximo}" + (" (ou de 0 a 100 [%])" if maximo == 1 else ""), nome=nome, maximo=maximo))
    return p


def quartil(args, c):
    if len(args) < 2:
        raise C.ErroDeCalculo(diz("estatistica.quartil_pede_dados_0_4", "quartil pede (dados; q), com q de 0 a 4"))
    q = _fracao(args[-1], "quartil", 4)
    if not q.is_Integer:
        raise C.ErroDeCalculo(diz("estatistica.quartil_0_1_2_3", "quartil: q é 0, 1, 2, 3 ou 4"))
    v, d, a = _dados(args[:-1], "quartil", c)
    return _g(_posicao(_ordenar(v, c), q / 4, c), d, a)


def percentil(args, c):
    if len(args) < 2:
        raise C.ErroDeCalculo(diz("estatistica.percentil_pede_dados_0_1", "percentil pede (dados; p), com p de 0 a 1"))
    p = _fracao(args[-1], "percentil", 1)
    v, d, a = _dados(args[:-1], "percentil", c)
    return _g(_posicao(_ordenar(v, c), p, c), d, a)


def _pares(args, nome: str, c: Conta):
    if len(args) != 2:
        raise C.ErroDeCalculo(diz("estatistica.pede_dois_vetores_mesmo_tamanho", f"{nome} pede (x; y), dois vetores do mesmo tamanho", nome=nome))
    x, dx, ax = _dados(args[:1], nome, c)
    y, dy, ay = _dados(args[1:], nome, c)
    if len(x) != len(y):
        raise C.ErroDeCalculo(diz("estatistica.valores_precisam_iguais", f"{nome}: x tem {len(x)} valores e y tem {len(y)}; precisam ser iguais", nome=nome, n=len(x), n2=len(y)))
    if len(x) < 2:
        raise C.ErroDeCalculo(diz("estatistica.pede_menos_2_pares", f"{nome} pede ao menos 2 pares", nome=nome))
    return x, y, (dx, dy), ax | ay


def _somas(x: list, y: list, c: Conta) -> tuple:
    """Sxx, Syy e Sxy com os valores arredondados, e as médias."""
    n = len(x)
    mx, my = sp.Add(*x) / n, sp.Add(*y) / n
    sxx, syy = _soma_quadrados(x, c), _soma_quadrados(y, c)
    sxy = sp.Add(*((a - mx) * (b - my) for a, b in zip(x, y)))
    return mx, my, sxx, syy, sxy


def _folga(v: list, s):
    """Que parte dos algarismos sobra nos desvios: o tamanho deles diante dos dados."""
    maior = max(map(_tamanho, v))
    return min(sp.Integer(1), _tamanho(sp.sqrt(s / len(v))) / maior) if maior else sp.Integer(1)


def _nulo(s, dados: list) -> bool:
    """A soma dos quadrados dos desvios é zero: os dados são todos iguais. Num nível da conferência, é zero o que some no ruído."""
    if C.D.nivel.get() is not None:
        maior = max(map(_tamanho, dados), default=0)
        return C.confirmar.some(s, maior ** 2)
    return bool(sp.N(s, C.precisao()) == 0)


def _reta(x: list, y: list, nome: str, c: Conta) -> tuple:
    """(inclinação, intercepto, r, y constante) desde a origem dos dados."""
    ex, nx = _desvios(x, c)
    ey, ny = _desvios(y, c)
    if all(d.is_zero for d in nx):
        raise C.ErroDeCalculo(diz("estatistica.valores_todos_iguais", f"{nome}: os valores de x são todos iguais", nome=nome))
    if all(d.is_zero for d in ny):
        return sp.Integer(0), y[0], None, True
    k = max(range(len(nx)), key=lambda i: _tamanho(nx[i]))
    if all(_nula(ey[i] * ex[k] - ey[k] * ex[i], ny[i] * nx[k], ny[k] * nx[i]) for i in range(len(nx))):
        inc = C.D.reduzir(sp.cancel(ey[k] / ex[k]))  # os pontos estão numa reta: ela é a resposta exata
        r = sp.Integer(1 if C._decidir_sinal(inc) > 0 else -1)
        return inc, C._confirmar_parcela(sp.expand(y[0] - inc * x[0])), r, False
    sxx, syy = _quadrados(nx), _quadrados(ny)
    produtos = [a * b for a, b in zip(nx, ny)]
    desconto = sp.Add(*nx) * sp.Add(*ny) / len(nx)
    sxy = sp.Add(*produtos) - desconto
    if not sxy.is_Rational and _tamanho(sxy) <= PERTO * sp.sqrt(_tamanho(sxx) * _tamanho(syy)):
        exata = sp.Add(*(a * b for a, b in zip(ex, ey))) - sp.Add(*ex) * sp.Add(*ey) / len(ex)
        if sp.count_ops(exata) > MAX_NOS_PRODUTOS:
            raise C.DominioIncerto(diz("estatistica.nao_possivel_confirmar_covariancia_simplifique", f"{nome}: não foi possível confirmar a covariância. Simplifique os dados.", nome=nome))
        sxy = C._confirmar_parcela(sp.expand(exata))
    inc = sxy / sxx
    inter = y[0] + (sp.Add(*ny) - inc * sp.Add(*nx)) / len(nx) - inc * x[0]
    if not C.D.preservar.get() and not inter.is_Rational:
        inter = _confirmar_intercepto(inter, [y[0], inc * x[0]], nome)
    return inc, inter, sxy / sp.sqrt(sxx * syy), False


def _nula(exata, p, q) -> bool:
    """p − q é zero? Os números descartam depressa; só a expressão exata confirma."""
    if exata.is_zero:
        return True
    if _tamanho(p - q) > PERTO * max(_tamanho(p), _tamanho(q)):
        return False
    return C.D.reduzir(sp.expand(exata)).is_zero is True or C.D.nulo(exata)


def _confirmar_intercepto(inter, parcelas: list, nome: str):
    n = sp.N(inter, 55)
    if _tamanho(n) <= sp.Float("1e-20") * max(map(_tamanho, parcelas)):
        raise C.DominioIncerto(diz("estatistica.nao_possivel_confirmar_intercepto_simplifique", f"{nome}: não foi possível confirmar o intercepto. Simplifique os dados.", nome=nome))
    return n


def correlacao(args, c):
    x, y, _d, a = _pares(args, "correlacao", c)
    if c.exata:
        _inc, _inter, r, constante = _reta(x, y, "correlacao", c)
        if constante:
            raise C.ErroDeCalculo(diz("estatistica.correlacao_valores_todos_iguais", "correlacao: os valores de y são todos iguais"))
        return _g(r, U.SEM, a)
    _mx, _my, sxx, syy, sxy = _somas(x, y, c)
    for s, nome, dados in ((sxx, "x", x), (syy, "y", y)):
        if _nulo(s, dados):
            raise C.ErroDeCalculo(diz("estatistica.correlacao_valores_todos_iguais_2", f"correlacao: os valores de {nome} são todos iguais", nome=nome))
    r = sxy / sp.sqrt(sxx * syy)
    c.conferir([sp.Integer(1)], r, min(_folga(x, sxx), _folga(y, syy)))
    return _g(r, U.SEM, a)


def regressao(args, c):
    from .ajuste import sem_r2
    x, y, (dx, dy), a = _pares(args, "regressao", c)
    if c.exata:
        inclinacao, intercepto, r, constante = _reta(x, y, "regressao", c)
        r2 = sp.Integer(1) if constante else r ** 2
        do_r2 = sem_r2("regressao") if constante else frozenset()
    else:
        mx, my, sxx, syy, sxy = _somas(x, y, c)
        if _nulo(sxx, x):
            raise C.ErroDeCalculo(diz("estatistica.regressao_valores_todos_iguais", "regressao: os valores de x são todos iguais"))
        inclinacao = sxy / sxx
        intercepto = my - inclinacao * mx
        r2 = sp.Integer(1)
        do_r2 = sem_r2("regressao") if _nulo(syy, y) else frozenset()
        if not do_r2:
            r2 = sxy ** 2 / (sxx * syy)
            folga = min(_folga(x, sxx), _folga(y, syy))
            c.conferir([sp.Integer(1)], sxy / sp.sqrt(sxx * syy), folga)
            c.conferir([my, inclinacao * mx], intercepto, folga)
    return M.criar([[_g(inclinacao, tuple(b - e for b, e in zip(dy, dx)), a)], [_g(intercepto, dy, a)],
                    [_g(r2, U.SEM, frozenset(a) | do_r2)]])


from .ajuste import ajusteexp, ajusteparabola  # noqa: E402 - o módulo usa os ajudantes daqui

FUNCOES = {
    "media": media, "mediana": mediana, "moda": moda, "soma": soma,
    "desvio": desvio, "desviop": lambda a, c: desvio(a, c, "desviop", False),
    "variancia": variancia, "variancap": lambda a, c: variancia(a, c, "variancap", False),
    "quartil": quartil, "percentil": percentil, "correlacao": correlacao, "regressao": regressao,
    "ajusteparabola": ajusteparabola, "ajusteexp": ajusteexp,
}
APELIDOS = {"média": "media", "mean": "media", "median": "mediana", "mode": "moda", "dp": "desvio",
            "stdev": "desvio", "desvpad": "desvio", "dpp": "desviop", "var": "variancia", "variância": "variancia",
            "varp": "variancap", "variânciap": "variancap", "correl": "correlacao", "correlação": "correlacao",
            "regressão": "regressao", "ajustereta": "regressao", "ajusteparábola": "ajusteparabola", "ajusteexponencial": "ajusteexp", "quartile": "quartil", "percentile": "percentil"}


def chamar(nome: str, args: list, verificar: bool = False, origem: bool = False):
    if not args:
        raise C.ErroDeCalculo(diz("estatistica.pede_menos_valor", f"{nome} pede ao menos um valor", nome=nome))
    return FUNCOES[nome](args, Conta(verificar, origem))
