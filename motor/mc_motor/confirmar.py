# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A região só mostra ou guarda um valor que um segundo cálculo confirma.

O motor calcula como sempre. Antes de o valor sair, a conta inteira é refeita desde os nomes de origem, em ponto flutuante,
com 60 algarismos e, se for preciso, com 120 e 240. O último algarismo de cada arredondamento é mexido de propósito: o que é
número continua igual de um nível para o outro, e o que é só ruído de arredondamento muda (é a ideia da aritmética
estocástica, método CESTAC). Daí:

- o valor do motor e um dos níveis coincidem: vale o do motor. Se ele já tinha perdido algarismos do fim, saem os do nível;
- não coincidem, mas dois níveis seguidos coincidem: vale o do nível mais alto;
- nada coincide: não sai número;
- o prazo da região acaba antes: se algum nível terminou e desmente o motor, não sai número. Senão sai o valor do motor, com um
  aviso, que segue para tudo o que depende daquele nome. O aviso vale também quando um nível terminou e concorda: se ele bastasse,
  a conferência teria parado ali. Ela só continua porque falta conferir uma decisão, e decisão pede dois níveis.

As decisões seguem a mesma regra. Uma comparação, ou uma função de degrau (sign, floor, ceil...), leva a resposta do motor para
os níveis, e o que é conferido é a diferença, ou o argumento, em que ela se apoia. "São iguais" o motor só responde com prova.

A conferência é da região, não de cada função: função nova entra na conferência sem precisar saber dela. O que ela precisa é
calcular com a precisão pedida (`calculo.precisao`), e não com um número fixo; tests/test_confirmar.py passa cada função do
programa pelo meio de uma cadeia que perde algarismos, e reprova a que não faz isso.

Não é prova matemática: dois cálculos com precisões e ruídos diferentes podem, em tese, errar igual. E o prazo é de relógio: num
computador lento ou ocupado, a mesma folha pode sair com mais avisos."""
from __future__ import annotations

import dataclasses
import threading
import time
from functools import lru_cache

import mpmath
import sympy as sp

from .mensagens import Molde, diz, juntar, tem
from . import calculo as C
from . import dominio as D
from . import lados
from . import linear as L
from . import matrizes as M
from . import unidades as U

NIVEIS = (60, 120, 240, 480)
ALGARISMOS = 12  # quantos precisam coincidir: os 10 que a folha mostra e dois de guarda, como na integral
PRAZO = 3.0  # segundos por região. Passou disto, vale a conta do motor, com aviso, se nenhum nível a desmentiu
SEM_TEMPO = diz("confirmar.tempo_acabou_antes_conferir_valor", "O tempo acabou antes de conferir este valor.")
VEM_DE_SEM_TEMPO = diz("confirmar.tempo_acabou_antes_conferir_valor_2", "O tempo acabou antes de conferir um valor usado nesta conta.")
COINCIDEM = diz("confirmar.valor_desta_conta_numero_exato", "Um valor desta conta e um número exato coincidem em todos os algarismos conferidos, sem prova de igualdade.")
VEM_DE_COINCIDEM = diz("confirmar.conta_usa_resposta_dois_valores", "Esta conta usa uma resposta em que dois valores coincidem em todos os algarismos conferidos, sem prova de igualdade.")
VEM_DE_RESSALVA = diz("confirmar.conta_usa_moda_contada_sem", "Esta conta usa uma moda contada sem prova de igualdade.")
VEM_DE_AVISO = diz("confirmar.conta_usa_valor_saiu_aviso", "Esta conta usa um valor que saiu com aviso. Veja a linha dele.")
DEGRAUS = frozenset(("sign", "floor", "ceil", "round", "trunc", "mod", "div", "mround", "gcd", "lcm", "fact", "nCr", "nPr"))
_linha = threading.local()


class _Folha:
    """O que a conferência guarda de uma folha: as decisões e as integrais do motor, por ponto da conta."""

    def __init__(self):
        self.vivos, self.decisoes, self.saltos, self.escolhas, self.integrais = [], {}, {}, {}, {}
        self.tamanhos = {}  # nas comparações: o módulo dos dois lados no motor
        self.empates = {}  # nas comparações: o motor provou que os dois lados são iguais?
        self.curtos, self.apoiados, self.nomes_apoiados, self.parametros_apoiados = {}, set(), set(), frozenset()  # curto.py
        self.nao_curtos = set()
        self.comeco = time.monotonic()  # quando a linha corrente começou
        self.zero_provado = None
        self.residuos = []  # só a última conferência completa da linha
        self.por_um_fio = False  # uma comparação desta região ficou a menos de 10⁻¹² do empate, sem prova: sem a conferência, não há resposta
        self.diferenca_exata = None  # (nó, valor) da última diferença lida da expressão exata: zero provado, racional, ou algarismos garantidos
        self.inteiros, self.usados_no_no = {}, {}  # os números que o motor provou inteiros, ou zero
        self.niveis_dos_saltos = {}  # a distância até o salto no último nível que passou por ele
        self.nomes = []  # como refazer cada nome num nível, na ordem da folha
        self.a_fundo = False  # a integral também é refeita no nível
        self.sem_tempo = False  # o prazo desta região acabou antes da conferência
        self.ressalvas = set()  # o que mais a região precisa dizer do valor dela
        self.nao_conferidos = {}  # os nomes que guardam um valor com aviso, ou que dependem de um, e o que dizer de quem os usa
        self.soltos = frozenset()  # os nomes que mudam de ponto em ponto dentro de uma sondagem: a variável dela, e os parâmetros que a recebem
        self.caminho = ()  # as chamadas de função da folha em que a conta está agora: floor(x) dentro de f(b) e de f(c) são dois lugares
        self.motivo = None  # por que a região não se confirma, se há o que dizer
        self.sem_memoria = False  # um degrau, neste nível, ao lado de um salto e sem a resposta do motor para aquele ponto
        self.zerar()

    def zerar(self):
        self.argumentos, self.diferencas, self.calada, self.sondando, self.duvida, self.soltos = [], [], 0, 0, False, frozenset()


class _SemPrazo(Exception):
    """Fora de ErroDeCalculo de propósito, como o fim do orçamento da integral."""


def folha() -> _Folha | None:
    return getattr(_linha, "folha", None)


def abrir() -> None:
    _linha.folha = _Folha()


def abrir_como(outra: _Folha | None) -> None:
    """Uma folha nova, nesta linha de execução, que sabe dos nomes o que a outra sabe."""
    abrir()
    if outra is not None:
        f = folha()
        f.nomes, f.nomes_apoiados, f.nao_conferidos, f.integrais, f.vivos = outra.nomes, set(outra.nomes_apoiados), dict(outra.nao_conferidos), dict(outra.integrais), list(outra.vivos)


def fixa(no, amb, *, indice=False):
    """Uma conta numérica fechada na conversão simbólica, com a mesma confirmação do =.

    O conversor pode estar em outra thread, sem folha. Uma decisão fixa tem
    memória própria e não pode herdar as sondagens de uma conta externa.
    """
    anterior, fim = folha(), getattr(_linha, "fim", None)
    abrir_como(anterior)
    try:
        def avaliar():
            return C._inteiro_de(no, amb, {}) if indice else C.avaliar_grandeza(no, amb)

        with D.durante(D.nivel, None), D.durante(D.preservar, False):
            inicial = C._conferir_finito(avaliar())
            valor = regiao(no, amb, inicial, avaliar)
            if folha().sem_tempo or folha().ressalvas:
                raise C.DominioIncerto(diz("confirmar.nao_possivel_confirmar_valor_precisao", "Não foi possível confirmar o valor com precisão. Simplifique a expressão."))
            return valor
    finally:
        _linha.folha, _linha.fim = anterior, fim


def tempo_que_resta(orcamento: float) -> float:
    """O orçamento de uma conta numérica: no nível, não passa do prazo da conferência."""
    fim = getattr(_linha, "fim", None)
    return orcamento if fim is None or D.nivel.get() is None else max(0.05, min(orcamento, fim - time.monotonic()))


def olhar_prazo() -> None:
    fim = getattr(_linha, "fim", None)
    if fim is not None and time.monotonic() > fim:
        raise _SemPrazo


# ---------- o ruído e a comparação ----------

def arredondar(v):
    """v com os algarismos do nível, e o último deles mexido. O sentido sai do próprio número: a mesma conta dá sempre o mesmo
    ruído, e contas diferentes que valem o mesmo dão ruídos diferentes."""
    p = D.nivel.get()
    n = sp.N(v, p)
    if n.is_Rational or not n.has(sp.Float) or n.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
        return n
    # Milhares de passos possíveis: com poucos, o ruído do numerador e o do denominador saem iguais e se cancelam.
    marca = sum(f._mpf_[1] % 19_997 for f in n.atoms(sp.Float)) % 19_997 - 9_998
    passo = sp.Rational(marca + (100 if marca >= 0 else -100), 10 ** (p - 1))
    return sp.N(n * (1 + passo), p)


def exato(v) -> bool:
    """Um racional, ou um complexo de partes racionais: não há arredondamento nele."""
    if not isinstance(v, sp.Expr):
        return False
    return bool(v.is_Rational) or v is sp.I or (isinstance(v, (sp.Add, sp.Mul)) and len(v.args) < 4 and all(map(exato, v.args)))


def _garantido(v):
    """Uma expressão exata avaliada, ou None. O SymPy não confere a base de uma potência nem o argumento de uma função: uma
    soma que se cancela lá dentro vira ruído com cara de número. Só vale se nenhuma soma de dentro se cancela."""
    if sp.count_ops(v) > C.MAX_NOS_EXATO:
        return None
    for s in v.atoms(sp.Add):
        if s is not v:
            n = D.separar(s)
            if n is None or abs(n) < max(abs(sp.N(a, 15)) for a in s.args) * sp.Float("1e-20"):
                return None
    return D.separar(v)


@lru_cache(maxsize=64)
def _avaliado(v):
    return sp.N(v, 40)


def _numero(v) -> tuple | None:
    """(parte real, parte imaginária) em mpmath, ou None se `v` não tem algarismos."""
    n = v if v.is_Rational or v.is_Float else _avaliado(v)
    saida = []
    for t in n.as_real_imag():
        if t.is_Rational:
            saida.append(mpmath.mpf(int(t.p)) / int(t.q))
        elif t.is_Float and t._prec > 7:
            saida.append(mpmath.mpf(t._mpf_))
        else:
            return None
    return tuple(saida)


def _coincidem(x, y, algarismos=ALGARISMOS) -> bool:
    return x == y or _distancia(x, y) <= mpmath.mpf(10) ** -algarismos


def _distancia(x, y):
    """A diferença entre x e y diante do maior dos dois (infinito se um deles não tem algarismos)."""
    with mpmath.workdps(NIVEIS[-1] + 10):
        a, b = _numero(x), _numero(y)
        if a is None or b is None:
            return mpmath.inf
        maior = max(map(abs, a + b))
        return max(abs(a[0] - b[0]), abs(a[1] - b[1])) / maior if maior else mpmath.mpf(0)


def _some(d, escala, p) -> bool:
    """A diferença `d` está no nível do ruído de uma conta com `p` algarismos."""
    with mpmath.workdps(NIVEIS[-1] + 10):
        n, e = _numero(d), _numero(escala)
        if n is None or e is None:
            return True
        return max(map(abs, n)) <= max(map(abs, e)) * mpmath.mpf(10) ** (15 - p)


def some(d, escala) -> bool:
    """O mesmo, no nível corrente."""
    return bool(d == 0) or _some(d, escala, D.nivel.get())


# ---------- o que o motor conta à conferência ----------

# O que se guarda vale para um LUGAR: a parte da fórmula e o caminho de chamadas até ela. O mesmo valor noutra linha é outro lugar: uma resposta
# nunca passa de uma conta para outra por ser parecida (floor(b) − 10⁻¹¹ numa linha mudava o floor(b) da outra). No mesmo lugar, com nomes locais
# (o índice do Σ, o elemento de um vetor), há vários pontos: guardam-se todos, e o nível procura o mais perto. Se dois não se distinguem, ninguém responde.

def _chave(f: _Folha, no, locais) -> tuple:
    f.vivos.append(no)  # o endereço só identifica a parte da fórmula enquanto ela existe
    return id(no), f.caminho, _pontos(locais, 10)


def dentro_de(no, fazer, parametros=()):
    """Avalia o corpo de uma função da folha, chamada em `no`."""
    f = folha()
    if f is None:
        return fazer()
    from . import curto
    apoiados = frozenset(p for p, x in zip(parametros, no.args) if curto.apoiado(x))
    antes, f.caminho = (f.caminho, f.parametros_apoiados, f.soltos), (*f.caminho, id(no))
    f.parametros_apoiados = apoiados
    f.soltos = frozenset(p for p, x in zip(parametros, no.args) if f.soltos & _nomes_do_no(f, x))
    f.vivos.append(no)
    try:
        return fazer()
    finally:
        f.caminho, f.parametros_apoiados, f.soltos = antes


def _coordenadas(qs) -> tuple:
    """Os números que dizem em que ponto a conta está."""
    saida = []
    for q in qs:
        for e in q.elementos() if isinstance(q, M.Matriz) else (q,):
            v = getattr(e, "valor", None)
            if isinstance(v, sp.Expr) and not v.free_symbols:
                saida.append(v if v.is_Rational or v.is_Float else sp.N(v, 40))
    return tuple(saida)


def _anotar(memoria: dict, chave, ponto: tuple, resposta, iguais) -> None:
    """Guarda a resposta do motor para um ponto do lugar. O mesmo ponto, em 25 algarismos, com respostas diferentes deixa de responder."""
    rotulo = tuple(str(sp.N(v, 25)) for v in ponto)
    pontos = memoria.setdefault(chave, {})
    if rotulo in pontos and (pontos[rotulo][1] is None or not iguais(pontos[rotulo][1], resposta)):
        resposta = None
    pontos[rotulo] = ponto, resposta


def _achar(memoria: dict, chave, ponto: tuple):
    """A resposta do ponto guardado mais perto deste, ou None se não há ou se dois estão igualmente perto."""
    pontos = [(g, r) for g, r in memoria.get(chave, {}).values() if len(g) == len(ponto)]
    if not pontos:
        return None
    if len(pontos) == 1:
        return pontos[0][1]

    def distancia(g):
        return max((abs(sp.N(a - b, 15)) / max(sp.S.One, abs(sp.N(b, 15))) for a, b in zip(ponto, g)), default=sp.S.Zero)
    perto = sorted(((distancia(g), i) for i, (g, _r) in enumerate(pontos)), key=lambda t: t[0])
    return pontos[perto[0][1]][1] if perto[0][0] * 1000 < perto[1][0] else None


def _pontos(locais, algarismos) -> tuple:
    return tuple(sorted((k, _curto(v, algarismos)) for k, v in (locais or {}).items()))


def _curto(q, algarismos=10) -> str:
    if isinstance(q, M.Matriz):
        return ";".join(_curto(e, algarismos) for e in q.elementos())
    v = getattr(q, "valor", None)
    return str(sp.N(v, algarismos)) if isinstance(v, sp.Expr) and not v.is_Rational else str(v)


def _guardar(respostas: dict, chave, ponto, q):
    """Guarda a resposta do motor. Uma releitura do mesmo ponto vale mais que a primeira leitura. Mas dois pontos quase iguais
    podem ter a mesma chave: aí ela deixa de servir, e o nível responde por ele mesmo."""
    antes = respostas.get(chave, (q, ponto))
    respostas[chave] = (q, ponto) if antes[1] == ponto else (None, None)
    return q


def _lembrar(respostas: dict, chave):
    return respostas.get(chave, (None, None))[0]


IGUAIS = "iguais"  # o motor provou que a diferença é zero; no degrau, True diz só que o argumento está em cima ou ao lado de um salto


def _decidir(f, chave, d, escala, nula, fazer):
    """A resposta para uma decisão que se apoia na diferença `d`. `nula(q)`: a resposta serve a uma diferença nula? Nas
    definições dos nomes nada se registra: as decisões delas já foram conferidas onde o nome nasceu."""
    q = _lembrar(f.decisoes, chave)
    if not f.calada:
        f.diferencas.append((IGUAIS if q is not None and nula(q) else False, d, escala))
    if q is None:
        return fazer()
    # A diferença nítida decide por ela mesma. A que some no ruído fica com o motor, que só diz "são iguais" com prova.
    return q if nula(q) or f.calada or _some(d, escala, D.nivel.get()) else fazer()


def _sumiu(v, no_motor) -> bool:
    """Neste nível o lado deu zero, e no motor ele era pequeno demais para os algarismos daqui?"""
    return v == 0 and no_motor.is_finite and 0 < no_motor < sp.Float(10, 20) ** (10 - D.nivel.get())


def comparacao(no, amb, locais, a, b, fazer):
    """A comparação de a com b."""
    from . import curto
    f = folha()
    if f is None or _sonda(f, no) or not all(isinstance(x, U.Grandeza) for x in (a, b)):
        return fazer()
    chave = _chave(f, no, locais)
    if D.nivel.get() is None:
        q = fazer()
        if not isinstance(q, U.Grandeza):
            return q
        provado = _guardar(f.empates, chave, _pontos(locais, 25), _empate_provado(no, amb, q, a, b))
        x, y = C._num(a).valor, C._num(b).valor
        if not provado and isinstance(x, sp.Expr) and isinstance(y, sp.Expr) and (x.has(sp.Float) or y.has(sp.Float)) and _coincidem(x, y):
            f.por_um_fio = True
        if x == y and exato(x):
            curto.avisar(no.esq, no.dir)
        if all(isinstance(v, sp.Expr) and v.is_number for v in (x, y)):
            f.tamanhos[chave] = abs(sp.N(x, 15)), abs(sp.N(y, 15))
        return _guardar(f.decisoes, chave, _pontos(locais, 25), q)
    x, y = C._num(a).valor, C._num(b).valor
    if exato(x) and exato(y) or getattr(x, "free_symbols", None) or getattr(y, "free_symbols", None):  # com o índice da série em letra não há o que decidir
        return fazer()
    do_motor = _lembrar(f.decisoes, chave)
    if do_motor is not None and any(_sumiu(v, t) for v, t in zip((x, y), f.tamanhos.get(chave, ()))):
        f.duvida = True  # ln(1 + 10⁻³⁰⁴) com 60 algarismos é zero, e não diz nada contra o motor: quem responde é um nível que o enxerga, ou o próprio motor
        return do_motor
    return _decidir(f, chave, x - y, abs(x) + abs(y), lambda _q: bool(_lembrar(f.empates, chave)), fazer)


def firme(no, locais, q) -> None:
    """Um divisor, ou um lado do atan2, achado por aproximação e quase zero: a resposta depende de ele não ser zero, e às vezes esconde isso (d/d dá 1 em
    todo nível). Ele próprio tem de coincidir em dois níveis; o que é só ruído não coincide."""
    f = folha()
    if f is None or _sonda(f, no) or not isinstance(q, U.Grandeza) or not isinstance(q.valor, sp.Expr) or q.valor.free_symbols:
        return
    chave = "firme", *_chave(f, no, locais)
    if D.nivel.get() is None:
        if q.valor.has(sp.Float) and abs(sp.N(q.valor, 15)) < sp.Float("1e-12"):
            f.empates[chave] = False, None
            f.por_um_fio = True
    elif chave in f.empates and not f.calada:
        f.diferencas.append((False, q.valor, q.valor))


def angulo(nos, locais, args) -> None:
    """atan2(y; x) perto da origem, ou do corte dos x negativos: o ângulo salta com o sinal do que é quase zero."""
    y, x = (sp.N(q.valor, 15) for q in args)
    if x.is_real and y.is_real and x < sp.Float("1e-12"):
        firme(nos[0], locais, args[0])
        if abs(y) < sp.Float("1e-12"):
            firme(nos[1], locais, args[1])


def _empate_provado(no, amb, q, a, b) -> bool:
    """O motor provou que a = b? O "não" de a < b não diz isso: pode ser só o sinal do que falta a uma integral ou a uma série. Nem dois números já
    arredondados que coincidem: s e s + 10⁻⁴⁰ são o mesmo número de 30 algarismos. Aí a prova é os dois lados serem a mesma conta."""
    if (q.valor == sp.true) != (no.op in ("==", "<=", ">=")):
        return False
    if any(isinstance(v, sp.Expr) and v.has(sp.Float) for v in (a.valor, b.valor)):
        return _mesma_formula(no.esq, no.dir, amb)
    if no.op in ("==", "<>"):
        return True
    try:
        return C._comparar("==", a, b).valor == sp.true
    except _falhas():
        return False


def _mesma_formula(x, y, amb) -> bool:
    """As duas partes são a mesma fórmula, depois de trocar cada nome pela conta dele?"""
    for _ in range(50):
        x, y = (n.expr if isinstance(n, L.Parenteses) else n for n in (x, y))
        if x == y:
            return True
        a, b = (amb.exprs.get(n.nome) if isinstance(n, L.Nome) else None for n in (x, y))
        if a is None and b is None:
            return False
        x, y = x if a is None else a, y if b is None else b
    return False


def verdade(no, locais, valor, fazer) -> bool:
    """Um número no lugar de uma condição: zero é não, o resto é sim."""
    f = folha()
    if f is None or _sonda(f, no):
        return fazer().valor == sp.true
    chave = "verdade", *_chave(f, no, locais)
    if D.nivel.get() is None:
        if valor == 0:
            from . import curto
            curto.avisar(no)
        return _guardar(f.decisoes, chave, _pontos(locais, 25), fazer()).valor == sp.true
    if valor.is_Rational:
        return fazer().valor == sp.true
    return _decidir(f, chave, valor, abs(valor), lambda q: q.valor == sp.false, fazer).valor == sp.true


def anotar_nome(no_nivel) -> None:
    f = folha()
    if f is not None:
        f.nomes.append(no_nivel)


def _refazer_em_ordem(p) -> None:
    """Numa cadeia de centenas de nomes, refazer o último chama todos os outros, uns dentro dos outros, e não cabe na pilha.
    De cima para baixo, cada nome encontra o anterior já refeito."""
    f = folha()
    for no_nivel in f.nomes:
        olhar_prazo()
        try:
            definicao(lambda: no_nivel(p, f.a_fundo))
        except _falhas():
            pass


def definicao(fazer):
    """Refaz a definição de um nome num nível. Ela é uma linha à parte: o caminho de quem a usa não conta."""
    f = folha()
    if f is None:
        return fazer()
    antes, f.caminho = f.caminho, ()
    try:
        return _contando("calada", fazer)
    finally:
        f.caminho = antes


def _contando(estado: str, fazer):
    f = folha()
    if f is None:
        return fazer()
    setattr(f, estado, getattr(f, estado) + 1)
    try:
        return fazer()
    finally:
        setattr(f, estado, getattr(f, estado) - 1)


def _sonda(f, no) -> bool:
    """Esta parte muda de ponto em ponto numa sondagem? A que não muda, floor(ln(8)/ln(2)) no ponto de um lim, se prova e se confere como fora dela: sem isso, os níveis
    chegavam os dois a 2,999... e trocavam o 3 do motor por 2."""
    return bool(f.sondando) and (no is None or bool(f.soltos & _nomes_do_no(f, no)))


def sondagem(no, amb, locais, fazer):
    """A derivada, o limite e o resolver decidem em pontos que mudam com a precisão: não há como casar as decisões de um
    nível com as do outro, e o que se confere é o resultado. Eles já fazem a conta por dois caminhos; se o método não conclui
    com o ruído do nível, vale o valor do motor com o erro dos nomes que ele usa, como na integral."""
    f = folha()
    if f is None:
        return fazer()
    antes, f.soltos = f.soltos, f.soltos | (frozenset(C._nomes_em(no.args[1], set())) if len(no.args) > 1 else frozenset())
    try:
        return _sondar(f, no, amb, locais, fazer)
    finally:
        f.soltos = antes


def _sondar(f, no, amb, locais, fazer):
    if D.nivel.get() is None:
        q = _contando("sondando", fazer)
        _anotar_integral(f, no, locais, q, None)
        return q
    try:
        return _contando("sondando", fazer)
    except C._Inconclusivo:
        achada = _achar_integral(f, no, locais)
        if achada is None:
            raise
        return _afastado(no, amb, *achada)


def _anotar_integral(f, no, locais, q, erro) -> None:
    f.vivos.append(no)
    lugar, ponto = (id(no), f.caminho), _coordenadas(v for _k, v in sorted((locais or {}).items()))
    antiga = f.integrais.get(lugar, {}).get(tuple(str(sp.N(v, 25)) for v in ponto), (None, None))[1]
    if antiga is not None and _mesma_conta(antiga[0], q) and isinstance(q, U.Grandeza) and antiga[0].valor != q.valor:
        # a mesma conta refeita pelo motor: o que mudou no fim do número é o erro dela
        with mpmath.workdps(C.PRECISAO + 10):
            medido = max(abs(_numero(antiga[0].valor)[0] - _numero(q.valor)[0]), *(mpmath.mpf(e) for e in (erro, antiga[1]) if e is not None), mpmath.mpf(0))
        q, erro = antiga[0], mpmath.nstr(medido, 5)
        f.integrais[lugar][tuple(str(sp.N(v, 25)) for v in ponto)] = ponto, (q, erro)
        return
    _anotar(f.integrais, lugar, ponto, (q, erro), lambda a, b: _mesma_conta(a[0], b[0]))


def _mesma_conta(p, q) -> bool:
    """A mesma conta, no mesmo ponto, refeita pelo motor: num argumento de 10^8 ela muda no 21º algarismo, e isso não é outra resposta."""
    if isinstance(p, U.Grandeza) and isinstance(q, U.Grandeza) and p.dims == q.dims:
        return _coincidem(p.valor, q.valor, 15)
    return str(p) == str(q)


def _achar_integral(f, no, locais):
    return _achar(f.integrais, (id(no), f.caminho), _coordenadas(v for _k, v in sorted((locais or {}).items())))


# ---------- os saltos ----------
# Toda função de degrau salta onde uma conta t dá um número inteiro: x no floor, x/g no mod, x·10ⁿ + 1/2 no round. A pergunta é uma só: t é o
# inteiro n, ou está de que lado dele? O motor responde com prova: a igualdade pela expressão exata, o lado por intervalos (lados.py). Sem prova, a resposta
# sai com aviso. Dois níveis que concordam não provam nada: eles podem errar juntos.

SALTO_SEM_PROVA = diz("confirmar.argumento_cima_salto_funcao_perto", "Um argumento está em cima de um salto da função, ou perto demais dele, sem prova do lado. Confira à mão.")
_DO_VALOR = ("floor", "ceil", "trunc", "gcd", "lcm", "fact", "nCr", "nPr")


def _posicoes(oficial: str, vals: list) -> list:
    """[(k, t, volta)]: t salta nos inteiros, e volta(n) é o valor do argumento k que põe t em cima de n (no mod, no div e no mround, com o divisor 1)."""
    x = vals[0]
    if oficial == "sign":
        return [(0, x, None)]
    if oficial in ("mod", "div", "mround"):
        g, meio = vals[1], sp.Rational(1, 2) if oficial == "mround" else sp.S.Zero
        return [(0, x / g + meio, lambda n: n - meio)] if g != 0 else []  # com o divisor 1: n·g/g arredondado cairia de um lado
    if oficial == "round":
        casas = vals[1] if len(vals) > 1 else sp.S.Zero
        if not casas.is_Integer:
            return []
        e = sp.Integer(10) ** casas
        return [(0, abs(x) * e + sp.Rational(1, 2), lambda n: (n - sp.Rational(1, 2)) / e * (1 if sp.N(x, 15) > 0 else -1))]
    if oficial in _DO_VALOR:
        return [(k, v, lambda n: n) for k, v in enumerate(vals)]
    return []


def _longe_do_salto(oficial, args) -> bool:
    """Resposta barata para um ponto da amostragem. Na dúvida, False: quem decide é _perto_do_salto."""
    v = args[0].valor
    if not isinstance(v, sp.Float):
        return False
    if oficial in ("floor", "ceil", "trunc", "sign"):
        _s, mantissa, e, bits = v._mpf_
        if not mantissa or e >= 0 or e + bits > 60:
            return False  # zero, inteiro, ou grande demais para esta conta
        resto = mantissa & ((1 << -e) - 1)  # a parte depois da vírgula, em unidades de 2^e
        perto = min(resto, (1 << -e) - resto)
        return perto.bit_length() + e > -40 and perto.bit_length() + e > e + bits - 78
    return all(_inteiro_perto(t, C.PRECISAO - 5) is None for _k, t, _v in _posicoes(oficial, [a.valor for a in args]))


def _na_amostra() -> bool:
    return getattr(C._relogio, "fim", None) is not None or bool(D.grafico.get())


def _inteiro_perto(t, casas: int):
    """O inteiro de que t não se distingue com `casas` algarismos, ou None."""
    if t.free_symbols:  # o ponto ao lado, x + h, da derivada e do gráfico
        return None
    if isinstance(t, sp.Float):  # a mesma conta, direto no mpmath: a quadratura passa por aqui milhares de vezes
        with mpmath.workprec(max(t._prec, 120)):
            x = mpmath.mpf(t._mpf_)
            if not mpmath.isfinite(x):
                return None
            m = mpmath.floor(x + mpmath.mpf("0.5"))
            return sp.Integer(int(m)) if abs(x - m) <= mpmath.mpf(10) ** -casas * max(1, abs(m)) else None
    if t.is_Rational:
        m = sp.Integer(sp.floor(t + sp.Rational(1, 2)))
        return m if abs(t - m) * 10**casas <= max(sp.S.One, abs(m)) else None
    n = sp.N(t, casas + 15)
    if not (n.is_real and n.is_finite):
        return None
    m = sp.Integer(sp.floor(n + sp.Rational(1, 2)))
    return m if abs(n - m) <= sp.Float(10, 30) ** -casas * max(sp.S.One, abs(m)) else None


MAIS_LONGO = 20_000  # algarismos da parte inteira que ainda se provam
GRANDE = Molde("confirmar.argumento_grande_demais_faltam_algarismos", "o argumento de {} é grande demais: faltam algarismos para provar a parte inteira dele", "valor")
PRESO = Molde("confirmar.nao_provar_lado_salto_argumento", "não dá para provar de que lado do salto de {0} está o argumento: ele não se distingue de {1}. Arredonde antes, como em {0}(round(x; 10))", "valor", "valor1")


def _algarismos_inteiros(t) -> int:
    """Quantos algarismos tem a parte inteira de t."""
    n = abs(sp.N(t, 15))
    if not (n.is_real and n.is_finite) or n < 1:
        return 0
    return int(mpmath.frexp(n._to_mpmath(53))[1] * 0.30103) + 1


def _vizinho(u):
    """(o inteiro mais perto da constante exata u, de que lado dele ela está, quanto falta), com quantos algarismos a parte inteira pedir. O lado é 0 na
    igualdade provada, e None sem prova."""
    if u.is_Rational:
        n = sp.Integer(sp.floor(u + sp.Rational(1, 2)))
        return n, int(sp.sign(u - n)), u - n
    k = _algarismos_inteiros(u)
    if k > MAIS_LONGO:
        return None, None, None
    n = sp.Integer(sp.floor(sp.N(u, k + 40) + sp.Rational(1, 2)))
    if _provado_inteiro(u, n):
        return n, 0, sp.S.Zero
    lado = lados.sinal(u - n, k)
    for mais in (60, 150, 320, 540) if lado else ():
        d = sp.N(u, k + mais) - n
        if abs(d) > sp.Float(10, 20) ** (40 - mais):
            return n, lado, sp.N(d, 40)
    return n, None, None


def perto_de_inteiro(t) -> bool:
    return _inteiro_perto(t, C.PRECISAO - 5) is not None


def _provado_inteiro(t, n) -> bool:
    t = sp.sympify(t)
    if t.has(sp.Float):
        return False  # um número já arredondado pode ter perdido a parcela que o separa de n: 7 − 3·10⁻³¹ vira 7,000...
    d = t - n
    return d == 0 or (sp.count_ops(d) <= C.MAX_NOS_EXATO and D.nulo(d))


# ---------- o inteiro e o zero provados ----------
# sqrt(3)*sqrt(3) é 3, e no nível vira 2,9999... Quem pede um número inteiro (índice, fatorial, limite de Σ e Π, ordem de raiz, expoente) o recusaria, ou
# responderia por outro ramo: a raiz de ordem 2,9999... de −8 é complexa. O que o motor prova inteiro, ou zero, entra no nível como inteiro, ou zero.

# em que argumentos cada função pede um inteiro (None: em todos)
ARGUMENTOS_INTEIROS = {"root": (1,), "round": (1,), "fact": (0,), "nCr": (0, 1), "nPr": (0, 1), "gcd": None, "lcm": None, "Jn": (0,), "Yn": (0,), "gamma": (0,),
                       "identidade": (0,), "submatriz": (1, 2, 3, 4), "quartil": (-1,), "texto": (1,)}


def argumentos_inteiros(oficial: str, nos, args: list, amb, locais) -> list:
    quais = ARGUMENTOS_INTEIROS.get(oficial, ())
    quais = range(len(args)) if quais is None else {k % len(args) for k in quais if -len(args) <= k < len(args)}
    return [inteiro(no, a, amb, locais) if k in quais else a for k, (no, a) in enumerate(zip(nos, args))]


def _nomes_do_no(f, no) -> frozenset:
    chave = id(no)
    if chave not in f.usados_no_no:
        f.vivos.append(no)
        f.usados_no_no[chave] = frozenset(C._nomes_em(no, set()))
    return f.usados_no_no[chave]


def _lugar(q) -> str:
    """O valor de um nome local, igual no motor e no nível: o 4 e o 4,000... são o mesmo lugar."""
    if isinstance(q, M.Matriz):
        return ";".join(map(_lugar, q.elementos()))
    v = getattr(q, "valor", None)
    if not isinstance(v, sp.Expr) or v.free_symbols:
        return str(v)
    n = v if v.is_Integer else _inteiro_perto(v, 20)
    return str(n if n is not None else sp.N(v, 10))


def _chave_do_inteiro(f, no, locais, k) -> tuple:
    # _nomes_do_no mantém o nó vivo enquanto o id dele for chave na folha,
    # inclusive para uma expressão temporária sem variáveis locais.
    usados = _nomes_do_no(f, no)
    return id(no), f.caminho, k, tuple(sorted((n, _lugar(v)) for n, v in (locais or {}).items() if n in usados))


def _racional_relido(no, q, amb, locais):
    """O argumento racional, provado pela releitura exata, segue exato no nível."""
    f = folha()
    if f is None or getattr(C._relogio, "fim", None) is not None or not _pode_perder(f, no, amb, locais):
        return q
    v, chave = q.valor, ("argumento", *_chave_do_inteiro(f, no, locais, 0))
    if D.nivel.get() is None:
        if v.is_Rational and not v.is_Integer and _prova_na_origem(no, v, amb, locais, 0):  # o inteiro tem o caminho dele
            _guardar(f.inteiros, chave, v, v)
        return q
    if v.is_Rational or v.free_symbols:
        return q
    achado = _lembrar(f.inteiros, chave)
    return q if achado is None or not _some(v - achado, max(sp.S.One, abs(achado)), D.nivel.get()) else dataclasses.replace(q, valor=achado, perda=0)


def argumento(no, q, amb, locais):
    """O argumento de uma função da folha: lá dentro o parâmetro não tem mais origem, então o que é exato segue exato."""
    if isinstance(q, U.Grandeza) and (q.valor.is_Rational if D.nivel.get() is None else True):
        q = _racional_relido(no, q, amb, locais)
    q = inteiro(no, q, amb, locais, avisa=False)
    if (isinstance(q, U.Grandeza) and q.valor.is_Float and D.nivel.get() is None and not D.preservar.get() and not q.absoluta
            and getattr(C._relogio, "fim", None) is None and not D.grafico.get() and _perto_do_salto(q.valor, False) is not None):
        try:
            u = C._num(C._operando(no, amb, locais))
        except _falhas():
            return q
        if isinstance(u, U.Grandeza) and u.dims == q.dims and not u.valor.has(sp.Float) and sp.count_ops(u.valor) <= C.MAX_NOS_EXATO:
            return dataclasses.replace(q, valor=u.valor, perda=0)  # ao lado de um inteiro, só a expressão exata prova o lado
    return q


def inteiro(no, q, amb, locais, avisa=True):
    """`q`, o valor de `no`, como inteiro exato, se há prova de que ele é um; senão, `q` como está."""
    if isinstance(no, L.Numero):
        return q
    if avisa and isinstance(q, U.Grandeza) and D.nivel.get() is None and q.valor.is_Integer:  # v_[u], x^u: o índice exato veio de uma coincidência?
        from . import curto
        curto.avisar(no)
    if isinstance(q, M.Matriz):
        novos = [_inteiro(no, C._num(e), amb, locais, k) for k, e in enumerate(q.elementos())]
        if all(a is b for a, b in zip(novos, q.elementos())):
            return q
        novos = iter(novos)
        nova = M.criar([[next(novos) for _e in linha] for linha in q.linhas])
        return M.marcar(nova, q.lista, q.origem) if q.lista else nova
    return _inteiro(no, q, amb, locais, 0) if isinstance(q, U.Grandeza) else q


def _inteiro(no, q, amb, locais, k):
    v, f = q.valor, folha()
    if not isinstance(v, sp.Expr) or v.free_symbols or not q.sem_dimensao or (v.is_Rational and not v.is_Integer):
        return q
    if D.nivel.get() is not None:
        if v.is_Rational or f is None:
            return q
        n = _lembrar(f.inteiros, _chave_do_inteiro(f, no, locais, k))
        # o nível fala do mesmo ponto?
        return q if n is None or abs(sp.N(v - n, 15)) > sp.Float("1e-15") * max(sp.S.One, abs(n)) else dataclasses.replace(q, valor=n, perda=0)
    na_conta_numerica = getattr(C._relogio, "fim", None) is not None
    if na_conta_numerica and locais and not C._nomes_em(no, set()).isdisjoint(locais):
        return q  # um ponto da quadratura não é um número da folha
    if v.is_Integer:
        if f is not None and not _pode_perder(f, no, amb, locais or {}):
            return q  # no nível ele também é exato
        if not D.preservar.get() and not _prova_na_origem(no, v, amb, locais, k):
            return q
        n = v
    else:
        n = _inteiro_perto(v, C.PRECISAO - 5)
        if n is None or not (_provado_inteiro(v, n) or _prova_na_origem(no, n, amb, locais, k)):
            return q
    if f is not None:
        _guardar(f.inteiros, _chave_do_inteiro(f, no, locais, k), n, n)
    return q if n is v else dataclasses.replace(q, valor=n, perda=0)


def _prova_na_origem(no, n, amb, locais, k) -> bool:
    if D.preservar.get():
        return False  # `v` já é o valor sem arredondar
    try:
        q = C._operando(no, amb, locais)
    except _falhas():
        return False
    qs = list(q.elementos()) if isinstance(q, M.Matriz) else [q]
    return k < len(qs) and isinstance(C._num(qs[k]).valor, sp.Expr) and _provado_inteiro(C._num(qs[k]).valor, n)


def _pode_perder(f, no, amb, locais) -> bool:
    """No nível, esta parte pode virar um número arredondado? Não, se ela é só de números escritos, de nomes exatos e do índice de um Σ."""
    chave = "perde", id(no)
    if chave not in f.usados_no_no:
        f.vivos.append(no)
        f.usados_no_no[chave] = any(isinstance(n, (L.Chamada, L.Graus)) or (isinstance(n, L.Nome) and n.nome not in locais and not (
            n.nome in amb.nomes and exato(getattr(amb.nomes[n.nome][1], "valor", None)))) for n in C._nos(no))
    return f.usados_no_no[chave]


def diferenca_exata(no, v):
    f = folha()
    if f is not None:
        f.diferenca_exata = no, v
    return v


def _tem_float(q) -> bool:
    return any(_tem_float(e) for e in q.elementos()) if isinstance(q, M.Matriz) else isinstance(getattr(q, "valor", None), sp.Expr) and q.valor.has(sp.Float)


def _tamanho(parcelas):
    return sum((abs(C._num(x).valor) for x in parcelas), sp.S.Zero)


def racional_provado(no, q, amb, locais, parcelas, soma=True):
    """O racional que o motor achou com contas exatas, numa soma ou numa função, continua ele mesmo no nível. Ao lado de um corte (raiz, arg, atan2, floor), o
    ruído que troca de sinal troca a resposta. O que passa do ruído das `parcelas` fica como está, e desmente o motor.
    A diferença muito pequena que o motor leu da expressão exata também entra, num nível em que ela é menor que o ruído: só ele sabe o sinal dela. Mas aí o
    nível está repetindo o motor, e não conferindo: ele não confirma nada, o seguinte é que decide, e no último nível isso não se faz.
    A prova de cada um: contas exatas do começo ao fim, sem número arredondado em parcela nenhuma, ou a releitura da expressão exata (`diferenca_exata`)."""
    f = folha()
    if f is None or not isinstance(q, U.Grandeza) or getattr(C._relogio, "fim", None) is not None or not _pode_perder(f, no, amb, locais):
        return q
    p, v = D.nivel.get(), q.valor
    if p is None:
        relida = f.diferenca_exata is not None and f.diferenca_exata[0] is no and f.diferenca_exata[1] is v
        if (v.is_Rational and (relida or not any(_tem_float(x) for x in parcelas))) or (soma and relida and _some(v, _tamanho(parcelas), NIVEIS[0])):
            _guardar(f.inteiros, ("racional", *_chave_do_inteiro(f, no, locais, 0)), v if v.is_Rational else str(sp.N(v, 20)), v)
        return q
    if v.is_Rational or v.free_symbols:
        return q
    achado = _lembrar(f.inteiros, ("racional", *_chave_do_inteiro(f, no, locais, 0)))
    if achado is None:
        return q
    escala = _tamanho(parcelas) if soma else max(sp.S.One, abs(achado))
    if not _some(v - achado, escala, p):
        return q
    if not achado.is_Rational:
        if not (_some(v, escala, p) and _some(achado, escala, p)):
            return q  # o nível enxerga a diferença: o valor é o dele
        if p == NIVEIS[-1]:
            return q
        f.duvida = True
    return dataclasses.replace(q, valor=achado if achado.is_Rational else sp.N(achado, p), perda=0)


def degrau(oficial: str, args: list, fazer, reler=None, no=None):
    """Uma função de degrau, na parte `no` da fórmula. `reler()`: os argumentos sem arredondar, para a prova."""
    f = folha()
    if f is None or oficial not in DEGRAUS or _sonda(f, no):
        return fazer(args)
    p = D.nivel.get()
    # _sonda já excluiu as decisões que dependem da variável. O relógio
    # da derivada também cobre o ponto fixo, que precisa guardar a prova.
    amostra = _na_amostra() and not f.sondando
    if p is None and amostra and _longe_do_salto(oficial, args):
        return fazer(args)  # quase todo ponto da quadratura e do gráfico cai aqui: longe dos saltos não há o que provar nem o que guardar
    chave = id(no), f.caminho, oficial
    if p is None:
        return _degrau_do_motor(f, oficial, args, fazer, reler, None if amostra else chave, no)
    moles = [a.valor for a in args if not a.valor.is_Rational]
    if not moles:
        return fazer(args)
    ponto = _coordenadas(args)
    guardado = None if amostra else _achar(f.saltos, chave, ponto)
    if guardado is None:  # o motor não passou por aqui, ou passou por dois pontos que não se distinguem
        if not f.calada:
            f.argumentos += moles
        if not amostra and any(_perto_do_salto(t, False) is not None for _k, t, _v in _posicoes(oficial, [a.valor for a in args])):
            f.sem_memoria = True  # o lado que o ruído deste nível escolher não vale contra o motor
            f.ressalvas.add(SALTO_SEM_PROVA)
        _tem_casas(f, oficial, [a.valor for a in args], p, no)
        return fazer(args)
    chave = chave, tuple(str(sp.N(v, 10)) for v in ponto)
    q, em_cima, provado = guardado
    vals = [a.valor for a in args]
    if not provado:
        _tem_casas(f, oficial, vals, p, no)
    distancias = [(t - em_cima[k] if k in em_cima else None, t) for k, t, _v in _posicoes(oficial, vals)]
    if not em_cima or None in [d for d, _t in distancias]:
        if not f.calada:
            f.argumentos += moles
        return fazer(args)
    if oficial == "sign" and not provado:  # o zero sem prova é recusado, como em ==
        raise C.DominioIncerto(diz("confirmar.nao_possivel_confirmar_sinal_valor", "Não foi possível confirmar o sinal do valor. Simplifique a expressão."))
    if provado:  # e o nível fala do mesmo ponto?
        return q if all(abs(sp.N(d, 15)) < sp.Float("1e-6") * max(sp.S.One, abs(sp.N(t, 15))) for d, t in distancias) else fazer(args)
    if not f.calada:
        f.diferencas += [(True, d, max(sp.S.One, abs(t))) for d, t in distancias]
    antes, f.niveis_dos_saltos[chave] = f.niveis_dos_saltos.get(chave), (p, [d for d, _t in distancias])
    some_aqui = all(d == 0 or _some(d, max(sp.S.One, abs(t)), p) for d, t in distancias)
    encolheu = antes is not None and antes[0] < p and all(_encolhe(sp.S.Zero, a, d, antes[0], p) for a, (d, _t) in zip(antes[1], distancias))
    if not f.calada:
        f.ressalvas.add(SALTO_SEM_PROVA)
    if not (some_aqui or encolheu):
        return fazer(args)  # a distância até o salto se vê neste nível, mas isso não prova o lado
    if not f.calada:
        f.duvida = True  # o nível seguinte ainda pode ver uma distância pequena
    if oficial != "sign":
        f.motivo = PRESO.format(getattr(no, "nome", oficial), next(iter(em_cima.values())))
        if p == NIVEIS[-1]:
            raise C.DominioIncerto(f.motivo)
    return q


def _tem_casas(f, oficial, vals, p, no) -> None:
    """No nível, a parte inteira cabe nos algarismos dele? Senão, o mod seria do que sobrou do corte."""
    if oficial != "sign" and any(not sp.sympify(t).is_Rational and _algarismos_inteiros(t) > p - 15 for _k, t, _v in _posicoes(oficial, vals)):
        f.motivo, f.duvida = GRANDE.format(getattr(no, "nome", oficial)), True
        if p == NIVEIS[-1]:
            raise C.DominioIncerto(f.motivo)


def em_cima(oficial: str, nos, args: list) -> None:
    """O degrau, o fatorial ou o atan2 em cima do salto: se o número exato veio de uma coincidência conferida, a linha diz (curto.py)."""
    from . import curto
    f = folha()
    if f is None or D.nivel.get() is not None or not f.apoiados and not f.nomes_apoiados and not f.parametros_apoiados:
        return
    vals = [getattr(a, "valor", None) for a in args]
    if not all(isinstance(v, sp.Expr) and v.is_Rational for v in vals):
        return
    if oficial == "atan2":
        salta = vals[0] == 0
    elif oficial in ("fact", "nCr", "nPr", "gcd", "lcm"):
        salta = True
    else:
        salta = any(t == 0 if oficial == "sign" else sp.sympify(t).is_Integer for _k, t, _v in _posicoes(oficial, vals))
    if salta:
        curto.avisar(*nos)


def _perto_do_salto(t, na_amostra: bool):
    """O inteiro ao lado de t, se a conta de 30 algarismos, que pode ter perdido os últimos, não basta para dizer o lado."""
    n = _inteiro_perto(t, C.PRECISAO - 5)
    if n is not None or na_amostra or t.free_symbols:
        return n
    m = _inteiro_perto(t, 12)
    return m if m is not None and abs(sp.N(t - m, 15)) <= sp.Float("1e-12") else None


def _degrau_do_motor(f, oficial, args, fazer, reler, chave, no):
    """A resposta do motor. Em cima de um salto, a função é aplicada ao inteiro exato, e não ao número arredondado, que pode ter caído de um lado ou do outro.
    Ao lado dele, com o lado provado, é aplicada a um ponto daquele lado."""
    vals = [a.valor for a in args]
    em_cima, provado, novos, divisor, exatos, resto = {}, True, list(args), None, None, None
    na_amostra = chave is None
    posicoes = _posicoes(oficial, vals)
    nome = getattr(no, "nome", oficial)
    redondo = any(sp.sympify(v).has(sp.Float) for v in vals)  # num valor já cortado, o que parece exato em t pode ser só o que sobrou do corte: −0,5 + √x + 1/2
    for k, t, volta in posicoes:
        n = _perto_do_salto(t, na_amostra)
        if n is None or (oficial == "sign" and n != 0):
            continue
        exato_ = None if redondo else t
        if exato_ is None and reler is not None and not na_amostra:
            if exatos is None:
                exatos = reler() or ()
                exatos = () if any(isinstance(e, tuple) or sp.sympify(e).has(sp.Float) for e in exatos) else exatos
            exato_ = next((u for j, u, _v in (_posicoes(oficial, list(exatos)) if exatos else ()) if j == k), None)
        lado = falta = None
        if exato_ is not None:
            if oficial == "sign":
                lado = 0 if _provado_inteiro(exato_, n) else lados.sinal(exato_)
            else:
                v, lado, falta = _vizinho(exato_)
                if v is None:
                    raise C.DominioIncerto(GRANDE.format(nome))
                n = v
        if lado is None and na_amostra:
            if oficial != "sign" and _algarismos_inteiros(t) >= C.PRECISAO - 5:
                raise C.ErroDeCalculo(GRANDE.format(nome))
            return fazer(args)  # um ponto da quadratura ou do gráfico, ao lado do salto, não vai para cima dele
        if lado is None:
            f.por_um_fio = True  # sem a conferência não há resposta: o 0 do sign seria só o que não se provou
            if oficial != "sign" and exato_ is None and _algarismos_inteiros(t) >= C.PRECISAO - 5:
                continue  # não está perto: só não tem algarismos para dizer. Quem responde são os níveis
        em_cima[k] = n
        provado = provado and lado is not None
        if lado:
            ponto = n + sp.Rational(lado, 2)
            if oficial == "mod":
                resto = sp.N(vals[1] * (falta if lado > 0 else 1 + falta), C.PRECISAO + 5)
        else:
            ponto = n
        if t != ponto:
            novos[k] = dataclasses.replace(args[k], valor=sp.sympify(lado or 0) if oficial == "sign" else volta(ponto))
            if oficial in ("mod", "div", "mround"):
                divisor, novos[1] = vals[1], dataclasses.replace(args[1], valor=sp.S.One)
    if len(em_cima) < len(posicoes):
        em_cima, novos, divisor, resto = {}, args, None, None  # um dos argumentos está longe do salto: os níveis conferem o valor dele
    q = fazer(novos)
    if divisor is not None and oficial == "mround":
        q = dataclasses.replace(q, valor=q.valor * divisor)
    if resto is not None:
        q = dataclasses.replace(q, valor=resto)
    if chave is not None:
        f.vivos.append(no)
        _anotar(f.saltos, chave, _coordenadas(args), (q, em_cima, provado), lambda a, b: a[0].valor == b[0].valor)
    return q


def escolha(no, args: list, locais, fazer):
    """Uma função que devolve um dos dados (a moda): nos níveis, é o mesmo dado que o motor escolheu."""
    f = folha()
    if f is None or _sonda(f, no):
        return fazer()
    dados = [e for a in args for e in (a.elementos() if isinstance(a, M.Matriz) else (a,))]
    chave = _chave(f, no, locais)
    if D.nivel.get() is None:
        return _guardar(f.escolhas, chave, _pontos(locais, 25), fazer())
    q = _lembrar(f.escolhas, chave)
    if q is None and chave in f.escolhas:  # dois pontos que não se distinguem
        f.sem_memoria = True
        f.ressalvas.add(SALTO_SEM_PROVA)
    return fazer() if q is None else min(dados, key=lambda e: abs(sp.N(C._num(e).valor - q.valor, 20)))


def integral(no, amb, locais, fazer):
    """A integral custa caro: entra nos níveis com o valor do motor, afastado pelo erro que ela mesma mediu e pelo que falta aos
    nomes que ela usa. Só é refeita com os algarismos do nível se a conferência não se decidir assim (`a_fundo`)."""
    f = folha()
    p = D.nivel.get()
    if f is None:
        return fazer()
    if p is None:
        C._erro_integral.valor = None
        q = fazer()
        _anotar_integral(f, no, locais, q, getattr(C._erro_integral, "valor", None))
        return q
    if f.a_fundo:
        return fazer()
    achada = _achar_integral(f, no, locais)
    if achada is None:
        with D.durante(D.nivel, None):
            C._erro_integral.valor = None
            q = fazer()
            achada = q, getattr(C._erro_integral, "valor", None)
            _anotar_integral(f, no, locais, *achada)
    return _afastado(no, amb, *achada)


def _afastado(no, amb, q, erro):
    """O valor do motor no nível corrente, afastado pelo erro medido e pelo que falta aos nomes: para um lado num nível, para
    o outro no seguinte."""
    if not isinstance(q, U.Grandeza) or q.valor.is_Rational:
        return q
    p = D.nivel.get()
    lado = -1 if NIVEIS.index(p) % 2 else 1
    valor = sp.N(q.valor, p)
    falta = max((_perda(amb.nomes[n][1]) for n in C._nomes_em(no, set()) if n in amb.nomes), default=0)
    # o arredondamento do motor, ou o que falta ao nome de que ela parte: `falta` conta bits a partir do 103º (_bits)
    minimo = abs(valor) * max(sp.Float(10, p) ** (1 - C.PRECISAO), sp.Float(2, p) ** (falta - 102))
    afasta = max(sp.Float(erro, p), minimo) if erro is not None else minimo
    return dataclasses.replace(q, valor=valor + lado * afasta)


def _perda(q) -> int:
    if isinstance(q, M.Matriz):
        return max(map(_perda, q.elementos()))
    return getattr(q, "perda", 0)


# ---------- os avisos que seguem de um nome para o outro ----------

def _usa(no, nomes) -> bool:
    pilha = [no]
    while pilha:
        n = pilha.pop()
        if isinstance(n, (L.Nome, L.Chamada, L.DefinicaoDeElemento)) and n.nome in nomes:
            return True
        if isinstance(n, (tuple, list)):
            pilha.extend(n)
        elif hasattr(n, "__dataclass_fields__"):
            pilha.extend(vars(n).values())
    return False


def ressalva(texto: str, sempre: bool = False) -> None:
    """`sempre`: também nos níveis. Se o motor acha a raiz do lado do chute e o nível só a do outro, o valor mostrado é o do nível, e ele não sai calado."""
    f = folha()
    if f is not None and (sempre or D.nivel.get() is None):
        f.ressalvas.add(texto)


DA_MODA = ("estatistica.moda*", "estatistica.nao_moda*")


def _vem_de(texto: str) -> str:
    """O que dizer a quem usa um valor que saiu com este aviso."""
    return {SEM_TEMPO: VEM_DE_SEM_TEMPO, COINCIDEM: VEM_DE_COINCIDEM}.get(texto) or (VEM_DE_RESSALVA if tem(texto, *DA_MODA) else VEM_DE_AVISO)


def avisar(r, no) -> None:
    """Põe o aviso no resultado da região e lembra o nome que ela define. A dependência é lida na fórmula, e não no valor: uma
    comparação, um `se` ou um sign devolvem um número novo, que não traz nada de quem decidiu."""
    f = folha()
    proprios = ({SEM_TEMPO} if f.sem_tempo else set()) | f.ressalvas
    f.sem_tempo, f.ressalvas = False, set()
    fora = no.params if isinstance(no, L.DefinicaoDeFuncao) else ()
    herdados = {t for nome, textos in f.nao_conferidos.items() if nome not in fora and _usa(no, (nome,)) for t in textos}
    if isinstance(no, (L.Definicao, L.DefinicaoDeElemento, L.DefinicaoDeFuncao)):
        f.nao_conferidos.pop(no.nome, None)
        passa = herdados | set(map(_vem_de, proprios))
        if passa:
            f.nao_conferidos[no.nome] = passa
    herdados -= set(map(_vem_de, proprios))
    if (proprios or herdados) and not r.erro and (r.valor is not None or r.grafico or r.tabela or r.valores_latex):
        r.aviso = juntar("; ", [*filter(None, [r.aviso]), *sorted(proprios), *sorted(herdados)])


# ---------- a conferência ----------

PRAZO_DO_GRAFICO = 6.0  # segundos de conferência por gráfico: passou disto, o ponto que falta conferir fica vazio
NAO_SE_CONFIRMA = diz("confirmar.nao_integral_confirma_neste_ponto", "a integral não se confirma neste ponto")


def ponto(q, avaliar, fim: float):
    """O valor de um ponto do gráfico pela decisão do `=`: a conta inteira refeita com mais algarismos. ErroDeCalculo, e o ponto fica vazio, se os dois não
    coincidem ou se o tempo acabou."""
    f = folha()
    if f is None or not isinstance(q, U.Grandeza) or exato(q.valor) or q.valor.free_symbols:
        return q
    agora = time.monotonic()
    if agora >= fim:
        raise C.ErroDeCalculo(NAO_SE_CONFIRMA)
    antes, _linha.fim, f.a_fundo = getattr(_linha, "fim", None), min(fim, agora + PRAZO), True
    try:
        confirmado = _confirmar(q, [_Valor(q.valor)], avaliar)
        if confirmado is None or f.sem_tempo:
            raise C.ErroDeCalculo(NAO_SE_CONFIRMA)
        return confirmado
    finally:
        _linha.fim, f.a_fundo, f.sem_tempo = antes, False, False


def _valores(q) -> list:
    return [C._num(e).valor for e in q.elementos()] if isinstance(q, M.Matriz) else [q.valor]


def arredondado(q) -> bool:
    return isinstance(q, (U.Grandeza, M.Matriz)) and any(isinstance(v, sp.Expr) and v.has(sp.Float) for v in _valores(q))


def corrigiu(do_motor, q) -> bool:
    return q is not do_motor and _valores(q) != _valores(do_motor)


def _falhas() -> tuple:
    return (C.ErroDeCalculo, U.ErroDeUnidade, C.Aviso, ArithmeticError, ValueError, TypeError, AttributeError, RecursionError)


def _no_nivel(avaliar, p) -> tuple | None:
    f = folha()
    usadas = C._usadas.copy()

    def tentar():
        f.zerar()
        q = C._num(avaliar())
        return [v if v.is_Rational else sp.N(v, p) for v in _valores(q)]
    try:
        with D.durante(D.nivel, p):
            try:
                valores = tentar()
            except RecursionError:
                _refazer_em_ordem(p)
                valores = tentar()
        return valores, f.argumentos, f.diferencas, f.duvida
    except _falhas():
        return None
    finally:
        C._usadas.clear()
        C._usadas.update(usadas)


def _decisoes_confirmadas(antes, depois, niveis) -> bool:
    if len(antes[1]) != len(depois[1]) or len(antes[2]) != len(depois[2]):
        return False
    if not all(map(_coincidem, antes[1], depois[1])):
        return False
    for (nula, d1, e1), (_n, d2, e2) in zip(antes[2], depois[2]):
        some = _some(d1, e1, niveis[0]), _some(d2, e2, niveis[1])
        if nula and _encolhe(sp.S.Zero, d1, d2, *niveis):
            continue
        if nula == IGUAIS:
            return False  # o motor disse "são iguais", e a diferença não some
        if any(some) or not _coincidem(d1, d2):
            return False  # a resposta se apoia em ruído
    return True


class _Valor:
    """Um valor do motor. A prova custa caro, e só é tentada se os níveis não bastarem."""

    def __init__(self, v):
        self.v, self._prova = v, None

    def provado(self):
        """O valor, se a expressão exata traz a prova com ela (é zero, ou tem algarismos garantidos), ou None."""
        if self._prova is None:
            v, prova = self.v, None
            if not v.is_Rational and not v.has(sp.Float) and sp.count_ops(v) <= C.MAX_NOS_EXATO:
                prova = sp.S.Zero if D.nulo(v) else v if _garantido(v) is not None else None
            self._prova = (prova,)
        return self._prova[0]


def _so_exata(no, amb) -> bool:
    """Contas de números exatos com as quatro operações: não há arredondamento para conferir."""
    if isinstance(no, L.Numero):
        return True
    if isinstance(no, L.Parenteses):
        return _so_exata(no.expr, amb)
    if isinstance(no, L.Nome):
        q = amb.nomes.get(no.nome, (None, None))[1]
        return isinstance(q, U.Grandeza) and exato(q.valor)
    if isinstance(no, L.Operacao):
        return no.op in ("+", "-", "*", "×", "/") and _so_exata(no.esq, amb) and _so_exata(no.dir, amb)
    return False


def _tem_integral(no, amb) -> bool:
    """A conta passa por uma integral, uma derivada, um limite ou um resolver, aqui ou nos nomes e nas funções que usa?"""
    pilha, vistos = [no], set()
    while pilha:
        for n in C._nos(pilha.pop()):
            nome = getattr(n, "nome", None)
            if isinstance(n, L.Chamada) and nome not in amb.nomes and C.nome_oficial(nome) in ("integral", "derivada", "lim", "resolver", "raizes"):
                return True
            if isinstance(n, (L.Nome, L.Chamada, L.DefinicaoDeElemento)) and nome in amb.nomes and nome not in vistos:
                vistos.add(nome)
                if nome in amb.originais and nome not in amb.exprs:
                    return True  # o vetor montado elemento a elemento: a expressão de cada um não fica guardada
                valor = amb.nomes[nome][1]
                pilha += [e for e in (amb.exprs.get(nome), getattr(valor, "expr", None)) if e is not None]
    return False


def regiao(no, amb, q, avaliar):
    """O valor confirmado da região, ou DominioIncerto. `avaliar` refaz a conta no nível corrente."""
    f = folha()
    if f is None:
        return q
    try:
        return _regiao(f, no, amb, q, avaliar)
    finally:
        f.por_um_fio = False  # vale só para esta região


def _oficiais_da_conta(no, amb, vistos: tuple = ()) -> set:
    """As funções prontas da conta e das funções da folha que ela chama."""
    saida = set()
    for n in C._nos(no):
        if not isinstance(n, L.Chamada):
            continue
        definida = amb.nomes.get(n.nome, (None, None))[1]
        if definida is None:
            saida.add(C.nome_oficial(n.nome))
        elif isinstance(definida, C._Funcao) and n.nome not in vistos and len(vistos) < 20:
            saida |= _oficiais_da_conta(definida.expr, definida.ambiente, (*vistos, n.nome))
    return saida


def _regiao(f, no, amb, q, avaliar):
    if not isinstance(q, (U.Grandeza, M.Matriz)) or _so_exata(no, amb):
        return q
    do_motor = _valores(q)
    if any(not isinstance(v, sp.Expr) or v.free_symbols for v in do_motor):
        return q
    do_motor = [_Valor(v) for v in do_motor]
    _linha.fim, f.motivo = time.monotonic() + PRAZO, None
    try:
        confirmado = _confirmar(q, do_motor, avaliar)
        if confirmado is None and _tem_integral(no, amb):  # desta conta ou de um nome que ela usa, e não de outra linha da folha
            f.a_fundo = True
            confirmado = _confirmar(q, do_motor, avaliar)
    finally:
        _linha.fim, f.a_fundo = None, False
    if confirmado is not None and confirmado is not q:
        # A conferência pode completar algarismos, mas não escolher outro resultado para uma operação numérica: dois níveis podem cair juntos do lado errado de um salto. Vale também
        # para o parcial. Sem salto na conta, o motor que difere é o que perdeu algarismos: em integral(...) - 0,3819660112501, o que sobra é menor que o erro dele.
        diferentes = [a.v for a, b in zip(do_motor, _valores(confirmado)) if not _coincidem(a.v, b)]
        chamadas = _oficiais_da_conta(no, amb) if diferentes else set()
        if chamadas & {"lim", "derivada", "integral", "resolver", "sum", "prod"} and (
                chamadas & (DEGRAUS | {"se", "if"}) or any(not v.has(sp.Float) for v in diferentes) or isinstance(no, L.Chamada) and C.nome_oficial(no.nome) == "resolver"):
            confirmado = None
    if isinstance(q, U.Grandeza) and q.sem_dimensao and (confirmado is None or confirmado.valor.is_zero):
        from . import curto
        diferenca = curto.residuo_exato(no, amb)
        if diferenca is sp.S.Zero:
            f.zero_provado = no
            return dataclasses.replace(q, valor=sp.S.Zero, perda=0)
        if confirmado is not None and diferenca is not None:
            # O zero da primeira subtração pode esconder casas que só
            # a primitiva exata distingue de um decimal longo.
            return dataclasses.replace(q, valor=sp.N(diferenca, C.PRECISAO), perda=0)
    if confirmado is None:
        raise C.DominioIncerto(f"{f.motivo[0].upper()}{f.motivo[1:]}." if f.motivo else diz("confirmar.nao_possivel_confirmar_valor_precisao", "Não foi possível confirmar o valor com precisão. Simplifique a expressão."))
    return confirmado


def casas_coincidentes(no):
    """Só para mostrar uma diferença recusada. Nunca fornece um zero para outra conta."""
    f = folha()
    if (f is None or f.sem_tempo or f.ressalvas or not isinstance(no, L.Operacao) or no.op != "-"
            or len(f.residuos) != len(NIVEIS) or len(NIVEIS) < 2):
        return None
    chamada = no.esq
    if not isinstance(chamada, L.Chamada) or chamada.nome not in ("resolver", "integral", "derivada"):
        return None
    achada = _achar_integral(f, chamada, {})
    if not achada or not isinstance(achada[0], U.Grandeza) or not achada[0].sem_dimensao:
        return None
    medida = _numero(achada[0].valor)
    if not medida or not medida[0] or medida[1]:
        return None
    with mpmath.workdps(NIVEIS[-1] + 10):
        anterior = None
        for p, residual in zip(NIVEIS, f.residuos):
            par = _numero(residual)
            if not par or par[1] or not mpmath.isfinite(par[0]):
                return None
            distancia = abs(par[0] / medida[0])
            # Mesma reserva de 15 algarismos de _some. Um patamar
            # não nulo, mesmo minúsculo, não é evidência de coincidência.
            if distancia > mpmath.mpf(10)**(15-p) or (anterior is not None and distancia and distancia >= anterior):
                return None
            anterior = distancia
        return NIVEIS[-1] - 15


def _confirmar(q, do_motor, avaliar):
    """Sobe os níveis até o valor e as decisões coincidirem. None: não coincidem."""
    folha().residuos = []
    anterior = nivel_anterior = parcial = ultimo = None
    no_ruido = folha().por_um_fio  # no motor ou no último nível que terminou, uma decisão ficou dentro do ruído, sem prova de igualdade
    folha().niveis_dos_saltos, folha().sem_memoria = {}, False  # nada de uma região passa para a conferência da outra
    try:
        for p in NIVEIS:
            agora = _no_nivel(avaliar, p)
            if agora is None or len(agora[0]) != len(do_motor):
                anterior = None
                continue
            if folha().a_fundo and len(agora[0]) == 1 and not agora[3]:
                folha().residuos.append(agora[0][0])
            ultimo, no_ruido = agora[0], any(not nula and _some(d, e, p) for nula, d, e in agora[2])
            decidido = not agora[1] and not agora[2]
            if anterior is not None and not decidido:
                decidido = _decisoes_confirmadas(anterior, agora, (nivel_anterior, p))
            if decidido and (not agora[3] or p == NIVEIS[-1]):
                escolhidos = [_escolher(*t, nivel_anterior, p) for t in zip(
                    do_motor, agora[0], anterior[0] if anterior else [None] * len(do_motor))]
                if all(v is not None and completo for v, completo in escolhidos):
                    return _trocar(q, [_pronto(v) for v, _completo in escolhidos])
                if all(v is not None for v, _completo in escolhidos):  # o fim do número ainda pode melhorar no nível seguinte
                    parcial = [v for v, _c in escolhidos], max(_bits(v, b) for (v, _c), b in zip(escolhidos, agora[0]))
            anterior, nivel_anterior = agora, p
    except _SemPrazo:
        if parcial is None and not folha().a_fundo and not no_ruido and (
                ultimo is None or all(_coincidem(m.v, a) or m.provado() is not None for m, a in zip(do_motor, ultimo))):
            folha().sem_tempo = True  # nenhum nível terminou, ou o último que terminou diz o mesmo que o motor
            return q
    return None if parcial is None else _trocar(q, *parcial)


@lru_cache(maxsize=20_000)
def _quase_se_cancela(s) -> bool:
    """Uma vez por soma: numa folha em cadeia, a soma da primeira linha está dentro de todas as de baixo."""
    return bool(abs(sp.N(s, 15)) < sp.Float("1e-12") * max(abs(sp.N(a, 15)) for a in s.args))


def _pronto(v):
    """O valor confirmado já calculado, se ele é uma expressão exata com uma soma que quase se cancela: quem a avaliasse de novo, para comparar ou para
    mostrar, leria o resto com poucos algarismos. Os algarismos são sempre os da própria expressão: `D.separar` só responde se duas avaliações, com precisões
    diferentes e erro controlado, concordam em 30. O número do nível nunca entra aqui, porque ele pode ter perdido os dele (`v` pode ter sido aceito por
    prova, e não por coincidir). Sem essa garantia, `v` sai como está."""
    if v.is_Rational or v.has(sp.Float):
        return v
    for s in v.atoms(sp.Add):
        if _quase_se_cancela(s):
            garantido = D.separar(v)
            return v if garantido is None else sp.N(garantido, C.PRECISAO)
    return v


def _escolher(valor: _Valor, agora, antes, p1, p2) -> tuple:
    """(valor confirmado ou None, com todos os algarismos?). `antes` e `agora` são os níveis p1 e p2; `antes` pode faltar."""
    inteiro, motor = C.PRECISAO - 3, valor.v
    if _coincidem(motor, agora, inteiro):
        return motor, True
    if valor.provado() is not None:
        return valor.provado(), True
    if folha().sem_memoria:
        return motor, False  # o nível decidiu o lado de um salto pelo ruído: o valor do motor fica, com o aviso
    if agora == 0 and motor != 0:
        return None, False  # nos níveis, uma soma que se anula por inteiro pode ter perdido uma parcela pequena
    if antes is not None and _coincidem(antes, agora, inteiro):
        return sp.N(agora, C.PRECISAO), True
    if antes is not None and exato(motor) and _encolhe(motor, antes, agora, p1, p2):
        return motor, True  # o racional que o motor prova (o zero) é o centro do ruído dos níveis
    if _coincidem(motor, agora):
        return motor, False
    if antes is not None and _coincidem(antes, agora):
        return sp.N(agora, C.PRECISAO), False
    return None, False


def _bits(valor, nivel) -> int:
    """Quantos bits do fim do valor não se confirmaram."""
    d = _distancia(valor, nivel)
    return max(0, int(mpmath.log(d, 2)) + 103) if d and mpmath.isfinite(d) else 0


def _encolhe(alvo, x, y, p1, p2) -> bool:
    """x e y, com p1 e p2 algarismos, se aproximam de `alvo` como só o ruído de arredondamento se aproxima."""
    with mpmath.workdps(NIVEIS[-1] + 10):
        a, b = _numero(x - alvo), _numero(y - alvo)
        if a is None or b is None:
            return b is None
        # O ruído encolhe tanto quanto os algarismos aumentam. Uma diferença de verdade para de encolher.
        d1, d2 = max(map(abs, a)), max(map(abs, b))
        return d2 <= d1 * mpmath.mpf(10) ** (30 - (p2 - p1))


def _trocar(q, valores, perda=0):
    if isinstance(q, U.Grandeza):
        return dataclasses.replace(q, valor=valores[0], perda=perda)
    novos = iter(valores)
    nova = M.criar([[dataclasses.replace(C._num(e), valor=next(novos), perda=perda) for e in linha] for linha in q.linhas])
    return M.marcar(nova, q.lista, q.origem) if q.lista else nova
