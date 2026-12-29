# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Cálculo simbólico, o operador →, e o lim (também no =).

- O `=` continua numérico. O `→` (no linear `->`, no LaTeX `\\to`) devolve a expressão: os nomes definidos acima
  entram com o valor deles; o nome sem definição fica como símbolo; a unidade entra como símbolo (`2 [m] * x → 2x m`).
  Uma definição que não deu número (`f := x^2` com x ainda sem valor) entra com a expressão dela.
- Funções: `simplificar`, `expandir`, `fatorar`; `derivada(f; x; x)` (o d/dx do 2D) e `derivada(f; x)` derivam em
  relação ao símbolo x, mesmo com x definido acima; `integral(f; x)` é a indefinida (∫ f dx sem limites);
  `lim(f; x; a)` (o `\\lim_{x\\to a}` do 2D), com a = ∞ também; `sum` e `prod` com símbolos.
- Prazo e tamanho: cada conta simbólica roda com prazo (PRAZO segundos); quando estoura, sai "cálculo demorou
  demais" e o motor segue (a conta que passou do prazo fica numa linha de execução à parte, sem travar a região
  seguinte). Expressão de entrada com mais de MAX_NOS nós e resultado grande demais dão erro claro.
- O lim pelo `=` (limite_numerico): o SymPy, com os valores da folha; quando a expressão tem função que o SymPy não
  conhece, o mpmath (extrapolação de Richardson), que só se usa se o SymPy não puder.
- Falta 1.0: faixa e ± no →. A conta se faz uma vez para cada valor (o ± dá duas, a primeira com todos os +; a faixa,
  uma por valor, até MAX_FAIXA, e as faixas da mesma conta andam juntas, como no =), e o resultado é o vetor coluna
  das formas. Faixa e ± juntos na mesma conta não valem no →. `v_[2] := expr ->` (elemento_simbolico) põe a forma
  do elemento no vetor.
"""
from __future__ import annotations

import ctypes
import dataclasses
import threading
import time
from fractions import Fraction

import mpmath
import sympy as sp

from .mensagens import diz, frase, ou
from . import calculo as C
from . import dominio as D
from . import linear as L
from . import matrizes as M
from . import textos as T
from . import unidades as U

PRAZO = 8.0  # segundos por conta simbólica (o trabalhador tem prazo.PRAZO_PADRAO; este vem antes, com a mesma mensagem)
MAX_FAIXA = 200  # falta 1.0: valores de uma faixa no →
MAX_NOS = 500
MAX_RESULTADO = 2000  # operações no resultado (sp.count_ops)


class NaoSimbolico(C.ErroDeCalculo):
    """O → (ou o SymPy no lim) não sabe fazer esta parte; o lim pelo = tenta o mpmath."""


# ---------- prazo ----------

_abandonada: threading.Thread | None = None  # a conta que passou do prazo e ainda roda


class _Interrompida(BaseException):
    """Chega de fora à conta que passou do prazo. BaseException: o SymPy tem `except Exception` no caminho."""


def _interromper(linha: threading.Thread, espera: float = 1.0) -> None:
    """Para a conta abandonada no próximo passo dela em Python. Sem isto, uma integral difícil fazia todas as contas com seta de baixo saírem com DEMOROU.
    Uma operação única em C (uma potência enorme) não para no meio: aí ela fica para trás, como antes."""
    fim = time.monotonic() + espera
    while linha.is_alive() and time.monotonic() < fim:
        ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(linha.ident), ctypes.py_object(_Interrompida))
        linha.join(0.3)  # um `except` nu pode engolir a primeira; e o `finally` que ela atravessa precisa de tempo para devolver o que mudou


def com_prazo(fn, prazo: float | None = None):
    """Roda fn numa linha de execução à parte e espera até o prazo. Passou do prazo: ErroDeCalculo(DEMOROU), e a linha
    é interrompida. A que não para fica para trás (é daemon e morre com o processo). Nunca há duas para trás: a conta seguinte primeiro espera a abandonada terminar, dentro do próprio prazo; se ela
    não terminar, a seguinte também sai com DEMOROU, sem começar (auditoria, achado 15: no mesmo processo, sem o
    trabalhador, as contas abandonadas disputariam o processador com as novas)."""
    global _abandonada
    limite = PRAZO if prazo is None else prazo
    inicio = time.monotonic()
    if _abandonada is not None:
        _abandonada.join(limite)
        if _abandonada.is_alive():
            raise C.ErroDeCalculo(C.DEMOROU)
        _abandonada = None
    caixa: dict = {}
    precisao, orcamento = mpmath.mp.prec, C.ORCAMENTO_NUMERICO  # valem para o processo todo: a conta interrompida pode não chegar a devolver

    def rodar():
        try:
            caixa["valor"] = fn()
        except BaseException as e:  # noqa: BLE001 (a exceção volta para quem chamou)
            caixa["erro"] = e

    linha = threading.Thread(target=rodar, daemon=True)
    linha.start()
    linha.join(max(0.0, limite - (time.monotonic() - inicio)))
    if linha.is_alive():
        _interromper(linha)
        mpmath.mp.prec, C.ORCAMENTO_NUMERICO = precisao, orcamento
        _abandonada = linha if linha.is_alive() else None
        raise C.ErroDeCalculo(C.DEMOROU)
    if "erro" in caixa:
        raise caixa["erro"]
    return caixa.get("valor")


# ---------- unidades como símbolos ----------

_MARCA = "⟦"  # nunca aparece num nome da folha


def simbolo_unidade(nome: str) -> sp.Symbol:
    return sp.Symbol(f"{_MARCA}{U.normalizar(nome)}⟧", positive=True)


def nome_da_unidade(s) -> str | None:
    if isinstance(s, sp.Symbol) and s.name.startswith(_MARCA):
        return s.name[1:-1]
    return None


def unidade_para_sympy(no, dentro=False):
    """Árvore da unidade (`kg*m/s^2`) -> produto de símbolos de unidade. O °C de uma unidade composta é uma variação, e vai como K."""
    if isinstance(no, L.Nome):
        return simbolo_unidade("K" if dentro and U.normalizar(no.nome) == "°C" else no.nome)
    if isinstance(no, L.Operacao) and not dentro and U.tem_celsius(no):
        U.avaliar_unidade(no)  # recusa °C^1, como o =
    if isinstance(no, L.Numero):
        return sp.Integer(1)
    if isinstance(no, L.Parenteses):
        return unidade_para_sympy(no.expr, dentro)
    if isinstance(no, L.Operacao) and no.op == "*":
        return unidade_para_sympy(no.esq, True) * unidade_para_sympy(no.dir, True)
    if isinstance(no, L.Operacao) and no.op == "/":
        return unidade_para_sympy(no.esq, True) / unidade_para_sympy(no.dir, True)
    if isinstance(no, L.Operacao) and no.op == "^":
        return unidade_para_sympy(no.esq, True) ** U._expoente_da_unidade(no.dir)
    raise NaoSimbolico(diz("simbolico.unidade_escrita_jeito_conhece", "unidade escrita de um jeito que o → não conhece"))


def _unidades_da_dimensao(dims: tuple):
    if all(x == 0 for x in dims):
        return sp.Integer(1)
    return unidade_para_sympy(L.ler_unidade(U.nome_por_dimensao(dims)))


def grandeza_para_sympy(q):
    """Um valor da folha no →: o número exato vezes a unidade (do SI, com o nome derivado quando há: V, Ω, W)."""
    if isinstance(q, T.Texto):
        raise C.ErroDeCalculo(diz("simbolico.nao_trabalha_texto", "o → não trabalha com texto"))
    if isinstance(q, M.Matriz):  # etapa 4: vetor e matriz elemento a elemento
        if q.lista:
            raise C.ErroDeCalculo(diz("simbolico.nao_trabalha_faixa_nem", "o → não trabalha com faixa nem com ±"))
        return sp.Matrix([[grandeza_para_sympy(e) for e in linha] for linha in q.linhas])
    q = C._num(q)
    return q.valor * _unidades_da_dimensao(q.dims)


_BASES = tuple(sp.Symbol(f"{_MARCA}base{k}⟧", positive=True) for k in range(U.NUM_DIMS))


def sympy_para_grandeza(e) -> U.Grandeza:
    """O resultado do SymPy (número vezes símbolos de unidade) de volta para uma grandeza do motor."""
    trocas = {}
    for s in e.free_symbols:
        nome = nome_da_unidade(s)
        if nome is None:
            raise C.Aviso(diz("simbolico.nao_ainda_definido_acima_2", f"{s.name} ainda não foi definido acima", nome=s.name))
        if nome in U.TEMPERATURAS:
            raise U.ErroDeUnidade(diz("simbolico.so_pode_aparecer_sozinho_numa", f"{nome} só pode aparecer sozinho; numa conta use K ou Δ{nome}", nome=nome))
        fator, dims = U.resolver(nome)
        trocas[s] = fator * sp.Mul(*(b ** d for b, d in zip(_BASES, dims)))
    e = sp.expand(sp.powsimp(e.subs(trocas), force=True))
    dims = None
    for termo in sp.Add.make_args(e):
        potencias = termo.as_powers_dict()
        d = tuple(sp.Rational(potencias.get(b, 0)) for b in _BASES)
        if dims is not None and d != dims:
            raise U.ErroDeUnidade(diz("simbolico.soma_grandezas_unidades_combinam", "soma de grandezas com unidades que não combinam"))
        dims = d
    valor = e.subs({b: 1 for b in _BASES})
    return U.Grandeza(valor, dims or U.SEM)


# ---------- da árvore do MC Livre para o SymPy ----------

_SEM_SIMBOLICO = {"round", "floor", "ceil", "trunc", "mod", "fact", "gcd", "lcm", "div", "mround", "nCr", "nPr",
                  "Y0", "Y1", "Yn", "polar", "ret"}


def _matriz(e) -> bool:
    return isinstance(e, sp.MatrixBase)


_DE_MATRIZ = ("transposta", "inversa", "det", "traço")


def _funcao_de_matriz(oficial: str, A):
    if oficial == "transposta":
        return A.T
    if not A.is_square:
        raise C.ErroDeCalculo(diz("simbolico.pede_matriz_quadrada", f"{oficial} pede uma matriz quadrada (esta é {A.rows}×{A.cols})", oficial=oficial, rows=A.rows, cols=A.cols))
    if oficial == "det":
        return A.det()
    if oficial == "traço":
        return A.trace()
    if A.det() == 0:
        raise C.ErroDeCalculo(diz("simbolico.nao_matriz_inversa_determinante_zero", "a matriz não tem inversa (determinante zero)"))
    return A.inv()


def _operar_matriz(op: str, a, b):
    """+, −, ·, ×, / e ^ com vetor ou matriz no →, com as regras do =: número vezes matriz, produto de matrizes,
    produto escalar entre dois vetores da mesma forma, × vetorial de 3 elementos, potência inteira de matriz
    quadrada (^-1 é a inversa)."""
    ma, mb = _matriz(a), _matriz(b)
    if op in ("+", "-"):
        if not (ma and mb):
            raise C.ErroDeCalculo(diz("simbolico.soma_matriz_numero_vale_some", "soma de matriz com número não vale (some matrizes do mesmo tamanho)"))
        if a.shape != b.shape:
            raise C.ErroDeCalculo(diz("simbolico.soma_matrizes_tamanhos_diferentes", f"soma de matrizes de tamanhos diferentes ({a.rows}×{a.cols} e {b.rows}×{b.cols})", rows=a.rows, cols=a.cols, rows2=b.rows, cols2=b.cols))
        return a + b if op == "+" else a - b
    if op == "×":
        if not (ma and mb) or len(a) != 3 or len(b) != 3 or not (1 in a.shape and 1 in b.shape):
            raise C.ErroDeCalculo(diz("simbolico.produto_vetorial_pede_dois_vetores", "o produto vetorial × pede dois vetores de 3 elementos"))
        r = sp.Matrix(list(a)).cross(sp.Matrix(list(b)))
        return r.T if a.rows == 1 else r
    if op == "*":
        if not (ma and mb):
            return a * b
        if a.shape == b.shape and 1 in a.shape and a.cols != b.rows:  # dois vetores da mesma forma: escalar
            return sum(x * y for x, y in zip(a, b))
        if a.cols != b.rows:
            raise C.ErroDeCalculo(diz("simbolico.produto_matrizes_colunas_primeira_linhas", f"produto de matrizes {a.rows}×{a.cols} e {b.rows}×{b.cols}: as colunas da primeira "
                                  "têm de ser as linhas da segunda", rows=a.rows, cols=a.cols, rows2=b.rows, cols2=b.cols))
        r = a * b
        return r[0, 0] if r.shape == (1, 1) else r
    if op == "/":
        if mb:
            raise C.ErroDeCalculo(diz("simbolico.divisao_matriz_vale_use_inversa", "divisão por matriz não vale (use a inversa, M^-1)"))
        if b == 0:
            raise C.ErroDeCalculo(diz("simbolico.divisao_zero", "divisão por zero"))
        return a / b
    if op == "^":
        if mb or not ma:
            raise C.ErroDeCalculo(diz("simbolico.potencia_matriz_base_matriz_expoente", "potência com matriz: a base é a matriz e o expoente, um número inteiro"))
        if not a.is_square:
            raise C.ErroDeCalculo(diz("simbolico.potencia_pede_matriz_quadrada", f"potência pede uma matriz quadrada (esta é {a.rows}×{a.cols})", rows=a.rows, cols=a.cols))
        if not (isinstance(b, sp.Basic) and b.is_Integer):
            raise C.ErroDeCalculo(diz("simbolico.potencia_matriz_pede_expoente_inteiro", "a potência de matriz no → pede um expoente inteiro"))
        if b < 0:
            if a.det() == 0:
                raise C.ErroDeCalculo(diz("simbolico.nao_matriz_inversa_determinante_zero", "a matriz não tem inversa (determinante zero)"))
            return a.inv() ** int(-b)
        return a ** int(b)
    raise C.ErroDeCalculo(diz("simbolico.nao_vale_vetor_matriz", f"{op} não vale com vetor ou matriz no →", op=op))


def _ponta(e, soma: str | None = None):
    """O limite, ou o ponto, de uma integral, soma, limite ou derivada: um número, com as mensagens do =."""
    if _matriz(e):
        raise C.ErroDeCalculo(diz("calculo.pede_numero_vetor_nem_matriz", f"{soma} pede um número, não um vetor nem uma matriz", nome=soma) if soma else
                              diz("calculo.limite_numero_vetor_nem_matriz", "o limite é um número, não um vetor nem uma matriz"))
    return e


def _contar(no) -> int:
    from .simplificar import _contar as contar
    return contar(no)


def _presa(nome: str, livres: dict) -> sp.Symbol:
    """O símbolo da letra que uma integral, derivada, limite ou soma usa por dentro. Em g(x) := integral(x·t; t; 0; 1), o t de g(t) é outro t: se a letra já está no
    valor de um parâmetro, a de dentro ganha outro nome. Sem isso, derivada(g(t); t) dava 0, sem aviso."""
    x = sp.Symbol(nome)
    if any(isinstance(v, (sp.Basic, sp.MatrixBase)) and any(s.name == nome for s in v.free_symbols) for k, v in livres.items() if k != nome or v != x):
        return sp.Symbol(nome + "\u2032")
    return x


class _Conversor:
    """modo "simbolico" (o →): nome sem definição vira símbolo. modo "numerico" (o lim pelo =): só a variável do lim
    é símbolo; nome sem definição dá o aviso de sempre."""

    def __init__(self, modo: str):
        self.modo = modo
        self.condicoes: list = []  # condicoes.Condicao: quando vale a fórmula que está sendo montada
        self._na_conta = 0  # dentro de quantas contas está o nó: 20 [°C] só vale sozinho

    def nome(self, nome: str, amb, livres: dict):
        if nome in livres:
            return livres[nome]
        if nome in amb.nomes:
            valor = amb.valor(nome)
            if isinstance(valor, C._Falhou):
                if self.modo == "simbolico" and valor.expr is not None:
                    self.condicoes += valor.condicoes
                    return self.expr(valor.expr, valor.ambiente, {})
                raise C.Aviso(valor.motivo or diz("simbolico.nao_pode_calculado_regiao", f"{nome} não pôde ser calculado (região {valor.regiao})", nome=nome, regiao=valor.regiao))
            if isinstance(valor, C._Funcao):
                raise C.ErroDeCalculo(diz("simbolico.funcao_use", f"{nome} é uma função: use {nome}(...)", nome=nome))
            return grandeza_para_sympy(valor)
        if nome == "∞":
            return sp.oo
        if nome in C.CONSTANTES:
            C._usadas.add(nome)
            return C.CONSTANTES[nome]
        fisica = U.constante(nome)
        if fisica is not None:
            C._usadas.add(U.normalizar(nome))
            return grandeza_para_sympy(fisica)
        if self.modo == "simbolico":
            return sp.Symbol(nome)
        raise C.Aviso(diz("simbolico.nao_ainda_definido_acima_2", f"{nome} ainda não foi definido acima", nome=nome))

    def expr(self, no, amb, livres: dict):
        if isinstance(no, L.Medida) and self._na_conta and isinstance(no.unidade.expr, L.Nome) and U.normalizar(no.unidade.expr.nome) in U.TEMPERATURAS:
            nome = no.unidade.expr.nome  # com o °C como letra, 20 [°C] - 10 [°C] dava 10 °C, e a conta certa é em kelvin
            raise U.ErroDeUnidade(diz("simbolico.so_pode_aparecer_sozinho_numa", f"{nome} só pode aparecer sozinho; numa conta use K ou Δ{nome}", nome=nome))
        conta = isinstance(no, (L.Operacao, L.Chamada, L.Fatorial, L.Graus, L.Indice, L.Medida)) or isinstance(no, L.Oposto) and isinstance(no.arg, L.Parenteses)  # -10 [°C] é a medida; -(10 [°C]) é conta
        self._na_conta += conta
        try:
            return self._expr(no, amb, livres)
        finally:
            self._na_conta -= conta

    def _expr(self, no, amb, livres: dict):
        if isinstance(no, L.Numero):
            if "E" in no.texto or "e" in no.texto:
                C.recusar_nome_no_numero(no, amb, livres)
            return sp.Rational(no.valor.numerator, no.valor.denominator)
        if isinstance(no, L.Nome):
            return self.nome(no.nome, amb, livres)
        if isinstance(no, L.Parenteses):
            return self.expr(no.expr, amb, livres)
        if isinstance(no, L.Medida):
            return self.expr(no.arg, amb, livres) * unidade_para_sympy(no.unidade.expr)
        if isinstance(no, L.Unidade):
            return unidade_para_sympy(no.expr)
        if isinstance(no, L.Oposto):
            return -self.expr(no.arg, amb, livres)
        if isinstance(no, L.Graus):
            a = _sem_porcento(self.expr(no.arg, amb, livres))
            if not _matriz(a) and _tem_unidade(a):
                raise U.ErroDeUnidade(diz("simbolico.grau_vai_num_numero_sem", "o grau (°) vai num número sem unidade"))
            return a * sp.pi / 180
        if isinstance(no, L.Fatorial):
            if self.modo == "numerico" and C._nomes_em(no, set()).isdisjoint(livres):
                return grandeza_para_sympy(C.confirmar.fixa(no, amb))
            a = _sem_porcento(self.expr(no.arg, amb, livres))
            if _matriz(a):
                nome = diz("calculo.fatorial", "o fatorial")
                raise C.ErroDeCalculo(diz("calculo.pede_numero_vetor_nem_matriz", f"{nome} pede um número, não um vetor nem uma matriz", nome=nome))
            if _tem_unidade(a):
                raise U.ErroDeUnidade(diz("simbolico.nao_fatorial_pode_ter_unidade", "o fatorial não pode ter unidade"))
            return C._fatorial(a) if a.is_number else sp.factorial(a)
        if isinstance(no, L.Operacao) and no.op in ("+", "-", "*", "/", "^", "×", "∠"):
            if no.op in ("/", "^") and not D.preservar.get():
                with D.durante(D.preservar):
                    return self.expr(no, amb, livres)
            a = self.expr(no.esq, amb, livres)
            if _matriz(a) and no.op == "^" and isinstance(no.dir, L.Nome) and no.dir.nome == "T":
                return a.T  # M^T é sempre a transposta, como no =
            b = self.expr(no.dir, amb, livres)
            if _matriz(a) or _matriz(b):
                return _operar_matriz(no.op, a, b)
            if no.op == "+":
                return a + b
            if no.op == "-":
                return a - b
            if no.op in ("*", "×"):
                return a * b
            if no.op == "/":
                return a / C._valor_divisor(b)
            if no.op == "∠":
                return a * sp.exp(sp.I * b)
            if b.is_negative:
                a = C._valor_divisor(a)
            if a.is_zero and b.is_zero:
                raise C.ErroDeCalculo(diz("calculo.nao_0_0_valor_definido", "0^0 não tem valor definido"))
            return a ** b
        if isinstance(no, L.Operacao) or isinstance(no, L.Nao):
            if self.modo == "numerico" and C._nomes_em(no, set()).isdisjoint(livres):
                return grandeza_para_sympy(C._num(C.confirmar.fixa(no, amb)))
            raise NaoSimbolico(diz("simbolico.nao_trabalha_comparacoes_nem_logicos", "o → não trabalha com comparações nem com lógicos: use ="))
        if isinstance(no, L.Texto):
            raise C.ErroDeCalculo(diz("simbolico.nao_trabalha_texto", "o → não trabalha com texto"))
        if isinstance(no, L.MatrizLiteral):
            linhas = [[self.expr(x, amb, livres) for x in linha] for linha in no.linhas]
            if any(_matriz(x) for linha in linhas for x in linha):
                raise C.ErroDeCalculo(diz("simbolico.matriz_dentro_matriz_vale", "matriz dentro de matriz não vale no →"))
            if len({len(linha) for linha in linhas}) != 1:
                raise C.ErroDeCalculo(diz("simbolico.linhas_matriz_tamanhos_diferentes", "as linhas da matriz têm tamanhos diferentes"))
            return sp.Matrix(linhas)
        if isinstance(no, L.Indice):
            return self.indice(no, amb, livres)
        if isinstance(no, (L.Faixa, L.MaisMenos)):
            raise C.ErroDeCalculo(diz("simbolico.nao_trabalha_faixa_nem", "o → não trabalha com faixa nem com ±"))
        if isinstance(no, L.Chamada):
            if amb.proteger(no.nome) and not D.preservar.get():
                with D.durante(D.preservar):
                    return self.chamada(no, amb, livres)
            return self.chamada(no, amb, livres)
        raise NaoSimbolico(diz("simbolico.parte_formula_conhece", "parte da fórmula que o → não conhece"))

    def chamada(self, no, amb, livres: dict):
        definida = amb.nomes.get(no.nome)
        if definida is not None and isinstance(definida[1], C._Funcao):
            f = definida[1]
            if len(no.args) != len(f.params):
                raise C.ErroDeCalculo(diz("calculo.pede_argumento", f"{no.nome} pede {len(f.params)} argumento(s)", nome=no.nome, n=len(f.params)))
            args = [self.expr(a, amb, livres) for a in no.args]
            if f.condicoes:
                from .condicoes import trocar
                self.condicoes += trocar(f.condicoes, dict(zip(f.params, args)), amb)
            return self.expr(f.expr if f.forma is None else f.forma, f.ambiente, dict(zip(f.params, args)))
        if definida is not None and isinstance(definida[1], C._Falhou):
            raise C.Aviso(diz("simbolico.nao_pode_calculado_regiao", f"{no.nome} não pôde ser calculado (região {definida[1].regiao})", nome=no.nome, regiao=definida[1].regiao))
        if definida is not None:
            raise C.ErroDeCalculo(diz("simbolico.nao_funcao", f"{no.nome} não é uma função", nome=no.nome))
        oficial = C.nome_oficial(no.nome)
        a = no.args
        if oficial == "isolar" and self.modo == "numerico":  # o lim com o =: a pessoa não usou a seta
            raise C.ErroDeCalculo(diz("simbolico.lim_sem_isolar", "o lim não trabalha com o isolar dentro dele: escreva a fórmula que ele deu"))
        if oficial == "isolar":
            raise C.ErroDeCalculo(diz("simbolico.isolar_fica_sozinho_regiao_guarde", "com o →, isolar fica sozinho na região: guarde a fórmula num nome (r := isolar(...) →) e use o nome"))
        if oficial in C.SO_SIMBOLICAS:
            if len(a) != 1:
                raise C.ErroDeCalculo(diz("simbolico.pede_argumento_expressao", f"{no.nome} pede um argumento: {no.nome}(expressão)", nome=no.nome))
            e = self.expr(a[0], amb, livres)
            fn = {"simplificar": sp.simplify, "expandir": sp.expand}.get(oficial, sp.factor)
            return e.applyfunc(fn) if _matriz(e) else fn(e)
        if oficial in _DE_MATRIZ and len(a) == 1:
            e = self.expr(a[0], amb, livres)
            if _matriz(e):
                return _funcao_de_matriz(oficial, e)
            if oficial in ("transposta", "det", "traço"):
                raise C.ErroDeCalculo(diz("simbolico.pede_matriz", f"{no.nome} pede uma matriz", nome=no.nome))
        if oficial in ("derivada", "integral", "lim") and len(a) >= 2 and isinstance(a[1], L.Nome):
            return self.calculo(oficial, no, amb, livres)
        if oficial in ("derivada", "integral", "lim"):
            uso = {"derivada": diz("simbolico.derivada_expressao_derivada_expressao_x0", "derivada(expressão; x) ou derivada(expressão; x; x0)"),
                   "integral": diz("simbolico.integral_expressao_integral_expressao", "integral(expressão; x) ou integral(expressão; x; a; b)"),
                   "lim": diz("simbolico.lim_expressao", "lim(expressão; x; a)")}[oficial]
            raise C.ErroDeCalculo(diz("calculo.pede_uso", f"{no.nome} pede {uso}", nome=no.nome, uso=uso))
        if oficial in ("sum", "prod") and len(a) == 4 and isinstance(a[0], L.Nome):
            i = _presa(a[0].nome, livres)
            ini, fim = (_ponta(self.expr(p, amb, livres), diz("calculo.limite_somatorio", "o limite do somatório")) for p in a[1:3])
            corpo = self.expr(a[3], amb, {**livres, a[0].nome: i})
            return self.fechada(oficial == "prod", corpo, i, ini, fim)
        if oficial in ("se", "if") and self.modo == "numerico":  # o lim com o =: a pessoa já usou o =
            if C._nomes_em(no, set()).isdisjoint(livres):
                return grandeza_para_sympy(C.confirmar.fixa(no, amb))
            raise C.ErroDeCalculo(diz("simbolico.lim_sem_se", "o lim não trabalha com o se: calcule o limite da parte que vale perto do ponto"))
        if oficial in ("se", "if"):
            raise C.ErroDeCalculo(diz("simbolico.nao_vale_use", "o se não vale no →: use ="))
        if oficial == C.nome_oficial("fact") and len(a) == 1:  # fact(n) é n!, também em letras
            return self.expr(L.Fatorial(a[0]), amb, livres)
        # sign e abs têm forma simbólica quando o argumento varia. Quando
        # ele é fixo, decidir o lado pela expressão original, antes do SymPy.
        if (self.modo == "numerico" and oficial in ("sign", "abs")
                and C._nomes_em(no, set()).isdisjoint(livres)):
            return grandeza_para_sympy(C.confirmar.fixa(no, amb))
        if oficial in C.FUNCOES_PRONTAS and oficial not in _SEM_SIMBOLICO:
            aridade, fn = C.FUNCOES_PRONTAS[oficial]
            args = [self.expr(x, amb, livres) for x in a]
            if oficial in C.AGREGADAS:  # max(v) é o maior dos elementos, como no =
                args = [e for x in args for e in (x if _matriz(x) else (x,))]
            aceitas = None if aridade == "n" else (aridade if isinstance(aridade, tuple) else (aridade,))
            if (aceitas and len(args) not in aceitas) or not args:
                raise C.ErroDeCalculo(diz("calculo.pede_argumento", f"{no.nome} pede {' ou '.join(map(str, aceitas or ('1+',)))} argumento(s)", nome=no.nome, n=ou(aceitas or ("1+",))))
            if any(_matriz(x) for x in args):  # sin(v): elemento a elemento, como no =
                if len(args) != 1:
                    raise C.ErroDeCalculo(diz("simbolico.vetor_matriz_so_argumento", f"{no.nome} com vetor ou matriz no → só com um argumento", nome=no.nome))
                try:
                    return args[0].applyfunc(fn)
                except (C.ErroDeCalculo, TypeError, ValueError, AttributeError) as e:
                    raise NaoSimbolico(diz("simbolico.nao_vale_simbolos", f"{no.nome} não vale no → com símbolos", nome=no.nome)) from e
            try:
                return fn(*args)
            except (C.ErroDeCalculo, TypeError, ValueError, AttributeError) as e:
                raise NaoSimbolico(diz("simbolico.nao_vale_simbolos", f"{no.nome} não vale no → com símbolos", nome=no.nome)) from e
        return self.so_numero(no, amb, livres)

    def fechada(self, produto: bool, corpo, i, ini, fim):
        """Σ ou Π em letras, com a condição: a razão entre −1 e 1, e a letra do limite inteira."""
        from . import condicoes, serie
        nome = "Π" if produto else "Σ"
        if (fim - ini).is_number and (fim - ini).is_negative:
            return sp.Integer(1 if produto else 0)  # de 3 até 1 não há termo nenhum, como no =
        troca, mais = condicoes.reais([corpo, ini, fim], i)
        volta = {b: a for a, b in troca.items()}
        indice = sp.Symbol(i.name, integer=True)
        try:
            r = serie.fechada(corpo.subs({**troca, i: indice}), indice, ini.subs(troca), fim.subs(troca), produto)
        except (NotImplementedError, ValueError, TypeError, AttributeError):
            r = None
        if r is None or r.has(sp.nan, sp.zoo):
            raise C.ErroDeCalculo(diz("simbolico.nao_achei_forma_fechada", f"não achei a forma fechada do {nome}", nome=nome))
        r, conds = condicoes.escolher(r)
        if r.has(sp.Sum, sp.Product):
            raise C.ErroDeCalculo(diz("simbolico.nao_achei_forma_fechada", f"não achei a forma fechada do {nome}", nome=nome))
        if r.has(sp.oo, -sp.oo):
            raise C.ErroDeCalculo(diz("simbolico.nao_serie_converge_vai_infinito", "a série não converge (vai ao infinito ou não tem valor)"))
        for ponta in (ini, fim):
            if ponta.free_symbols:
                conds.append(condicoes.Condicao("inteiro", ponta.subs(troca)))
        if fim.free_symbols or ini.free_symbols and fim.is_finite:
            conds.append(condicoes.Condicao("≥", sp.expand((fim - ini).subs(troca))))
        conds += condicoes.em_todo(corpo.subs(troca), i, ini.subs(troca), fim.subs(troca), conds, inteiro=True)
        self.condicoes += conds + mais
        return r.subs(volta)

    def so_numero(self, no, amb, livres: dict):
        """Função que só calcula com números (resolver, estatística, matriz...): vale no → quando todos os nomes dela
        estão definidos acima."""
        nomes = C._nomes_em(no, set())
        if nomes & set(livres):
            raise NaoSimbolico(diz("simbolico.so_calcula_numeros_aqui_recebe", f"{no.nome} só calcula com números, e aqui recebe uma variável livre", nome=no.nome))
        try:
            if C.nome_oficial(no.nome) in C.confirmar.DEGRAUS:
                q = C.confirmar.fixa(no, amb)
            else:
                q = C.avaliar_grandeza(no, amb)
        except C.Aviso as e:
            if self.modo == "simbolico":
                raise C.ErroDeCalculo(diz("simbolico.so_calcula_numeros_nomes_dela", f"{no.nome} só calcula com números: no →, os nomes dela precisam estar "
                                      f"definidos acima ({e})", nome=no.nome, e=e)) from None
            raise
        return grandeza_para_sympy(q)

    def indice(self, no, amb, livres: dict):
        """v_[i] e M_[i; j] no →: o elemento (os índices são números, a partir de 1)."""
        base = self.expr(no.base, amb, livres)
        if not _matriz(base):
            raise C.ErroDeCalculo(diz("simbolico.indice_vale_so_vetor_matriz", "o índice vale só em vetor ou matriz"))
        ks = []
        for arg in no.args:
            # Só o índice é uma decisão inteira. O vetor precisa manter
            # todos os algarismos que a conta externa está usando.
            if self.modo == "numerico" and not isinstance(arg, L.Numero) and C._nomes_em(arg, set()).isdisjoint(livres):
                k = grandeza_para_sympy(C.confirmar.fixa(arg, amb, indice=True))
            else:
                k = self.expr(arg, amb, livres)
            if not (isinstance(k, sp.Basic) and k.is_Integer):
                raise C.ErroDeCalculo(diz("simbolico.indice_numero_inteiro", "no →, o índice é um número inteiro"))
            ks.append(int(k))
        if any(k < 1 for k in ks):
            raise C.ErroDeCalculo(diz("simbolico.indice_comeca_1", "o índice começa em 1"))
        if len(ks) == 1:
            if not (base.rows == 1 or base.cols == 1):
                raise C.ErroDeCalculo(diz("simbolico.matriz_pede_dois_indices_linha", "matriz pede dois índices, M_[linha; coluna]"))
            if ks[0] > len(base):
                raise C.ErroDeCalculo(diz("simbolico.indice_fora_vetor_elementos", f"índice {ks[0]} fora do vetor de {len(base)} elementos", ks=ks[0], n=len(base)))
            return base[ks[0] - 1]
        i, j = ks
        if i > base.rows or j > base.cols:
            raise C.ErroDeCalculo(diz("simbolico.indice_fora_matriz", f"índice [{i}; {j}] fora da matriz {base.rows}×{base.cols}", i=i, j=j, rows=base.rows, cols=base.cols))
        return base[i - 1, j - 1]

    def calculo(self, oficial: str, no, amb, livres: dict):
        a = no.args
        x = _presa(a[1].nome, livres)
        dentro = {**livres, a[1].nome: x}
        corpo = self.expr(a[0], amb, dentro)
        if _matriz(corpo):  # elemento a elemento
            if any(_matriz(self.expr(arg, amb, livres)) for arg in a[2:]):
                raise C.ErroDeCalculo(diz("simbolico.limites_ponto_numeros_vetores", f"{no.nome}: os limites e o ponto são números, não vetores", nome=no.nome))
            return corpo.applyfunc(lambda c: self._calculo_de(oficial, no, c, x, amb, livres))
        r = self._calculo_de(oficial, no, corpo, x, amb, livres)
        return r if x.name == a[1].nome else r.subs(x, sp.Symbol(a[1].nome))  # a primitiva e a derivada sem ponto ficam na letra que a pessoa escreveu

    def _calculo_de(self, oficial: str, no, corpo, x, amb, livres: dict):
        a = no.args
        if oficial == "derivada":
            if len(a) not in (2, 3):
                raise C.ErroDeCalculo(diz("simbolico.derivada_pede_derivada_expressao_derivada", "derivada pede derivada(expressão; x) ou derivada(expressão; x; x0)"))
            d = sp.diff(corpo, x)
            if len(a) == 3 and (a[2] != a[1] or livres.get(a[1].nome, x) != x):  # derivada no ponto x0; ou v(t) := derivada(s(t); t; t) chamada com outro valor
                ponto = self.expr(a[2], amb, livres)
                if _matriz(ponto):  # um ponto por elemento
                    return ponto.applyfunc(lambda p: _sem_meio_degrau(d, x, p).subs(x, p))
                d = _sem_meio_degrau(d, x, ponto).subs(x, ponto)
                if d.has(sp.Subs, sp.Derivative) and (real := _derivada_no_real(corpo, x, ponto)) is not None:
                    return real
            return d
        if oficial == "integral":
            if len(a) not in (2, 4):
                raise C.ErroDeCalculo(diz("simbolico.integral_pede_integral_expressao_integral", "integral pede integral(expressão; x) ou integral(expressão; x; a; b)"))
            from . import condicoes, ondas

            def integrar(f, *onde):
                try:
                    return condicoes.escolher(sp.integrate(f, *onde, conds="piecewise"))
                except (NotImplementedError, TypeError, ValueError):  # ∫ tan(b·x): o SymPy não sabe de que lado de b está
                    raise C.ErroDeCalculo(diz("simbolico.nao_achei_primitiva_desta_expressao", "não achei a primitiva desta expressão (tente a integral definida, pelo =)")) from None
            if len(a) == 2:
                troca, mais = {}, []
                r, conds = integrar(corpo, x)
            else:
                pontas = [_ponta(self.expr(p, amb, livres)) for p in a[2:]]
                troca, mais = condicoes.reais([corpo, *pontas], x)
                de, ate = (p.subs(troca) for p in pontas)
                r, conds = integrar(corpo.subs(troca), (x, de, ate))
                r = ondas.conferida(corpo.subs(troca), x, de, ate, r, conds, integrar)
                conds += condicoes.em_todo(corpo.subs(troca), x, *(p.subs(troca) for p in pontas), conds)
                conds = [c for c in conds if not (c.rel == "≠" and any(o.rel == ">" and o.meio in (c.meio, -c.meio) for o in conds))]
            if r.has(sp.Integral):
                raise C.ErroDeCalculo(diz("simbolico.nao_achei_primitiva_desta_expressao", "não achei a primitiva desta expressão (tente a integral definida, pelo =)"))
            if r.has(sp.oo, -sp.oo, sp.zoo, sp.nan) and r not in (sp.oo, -sp.oo):
                raise C.ErroDeCalculo(diz("simbolico.nao_integral_existe_neste_intervalo", "a integral não existe neste intervalo (a expressão vai ao infinito)"))
            self.condicoes += conds + mais
            return r.subs({b: a for a, b in troca.items()})
        # lim
        if len(a) != 3:
            raise C.ErroDeCalculo(diz("simbolico.lim_pede_lim_expressao", "lim pede lim(expressão; x; a)"))
        ponto = _ponta(self.expr(a[2], amb, livres))
        from . import condicoes
        troca, mais = condicoes.reais([corpo, ponto], x)
        r, conds = condicoes.escolher(_limite(corpo.subs(troca), x, ponto.subs(troca)))
        self.condicoes += conds + mais
        return r.subs({b: a for a, b in troca.items()})


def _sem_meio_degrau(d, x, ponto):
    """No bico do max e do min o SymPy dá 1/2 ao degrau. Aqui a derivada de cada lado tem de ser a mesma, como em max(x; 0)² no 0; senão, recusa."""
    no_zero = [g for g in d.atoms(sp.Heaviside, sp.DiracDelta) if g.args[0].subs(x, ponto).is_zero]
    if not no_zero:
        return d
    ritmos = {g: sp.diff(g.args[0], x).subs(x, ponto) for g in no_zero}
    if not any(isinstance(g, sp.DiracDelta) for g in no_zero) and all(r.is_positive or r.is_negative for r in ritmos.values()):
        esquerda, direita = (d.xreplace({g: sp.Integer(1 if (r > 0) == (lado > 0) else 0) for g, r in ritmos.items()}) for lado in (-1, 1))
        if sp.simplify((esquerda - direita).subs(x, ponto)) == 0:
            return direita
    raise C.ErroDeCalculo(diz("simbolico.max_min_troca_lado_bem", "o max ou o min troca de lado bem neste ponto, e a seta não decide a derivada ali: use ="))


def _derivada_no_real(corpo, x, ponto) -> sp.Expr | None:
    """root(x; 3) e abs(x) têm derivada escrita só para x real. Vale num ponto real em que nenhum módulo e nenhuma raiz se anula; None no resto."""
    if not (isinstance(ponto, sp.Expr) and ponto.is_real and ponto.is_number):
        return None
    t = sp.Dummy("t", real=True)
    f = sp.piecewise_fold(corpo.subs(x, t))
    if f.has(sp.Piecewise) or any(q.args[0].subs(t, ponto).is_zero is not False for q in f.atoms(sp.Abs, sp.sign)):
        return None
    d = sp.diff(f, t).subs(t, ponto)
    return None if d.has(sp.Subs, sp.Derivative, sp.DiracDelta, sp.zoo, sp.nan, sp.oo) else d


def _limite(corpo, x, ponto):
    try:
        return _limite_do_sympy(corpo, x, ponto)
    except NotImplementedError:  # exp(−b·x) em ∞: vai a 0 ou a ∞, conforme o sinal de b
        letras = sorted(s.name for s in corpo.free_symbols - {x} if nome_da_unidade(s) is None)
        raise C.ErroDeCalculo(diz("simbolico.limite_depende_sinal_valor_defina", "o limite depende do sinal ou do valor de " + ", ".join(letras) + ": defina acima", letras=', '.join(letras)) if letras
                              else diz("simbolico.nao_consegui_calcular_limite", "não consegui calcular este limite")) from None


def _limite_do_sympy(corpo, x, ponto):
    if ponto.has(sp.oo, -sp.oo) or ponto in (sp.oo, -sp.oo):
        r = sp.limit(corpo, x, ponto)
    else:
        for f in corpo.atoms(sp.factorial):  # fora do lim, o fatorial é só de inteiro; o SymPy usaria a função gama
            em = f.args[0].subs(x, ponto)
            if em.is_number:
                C._fatorial(em)
        try:
            r = sp.limit(corpo, x, ponto, dir="+-")
        except ValueError:
            raise C.ErroDeCalculo(diz("simbolico.nao_limite_existe_pela_esquerda", "o limite não existe: pela esquerda e pela direita dá valores diferentes")) from None
    if r.has(sp.Limit):
        raise NaoSimbolico(diz("simbolico.nao_consegui_calcular_limite", "não consegui calcular este limite"))
    if r.has(sp.oo, -sp.oo) and r.free_symbols:  # ∞^b: vai a 0, a 1 ou a ∞
        raise NotImplementedError
    if isinstance(r, sp.AccumBounds) or r.has(sp.AccumBounds) or r is sp.nan or r.has(sp.nan):
        raise C.ErroDeCalculo(diz("simbolico.nao_limite_existe_expressao_oscila", "o limite não existe (a expressão oscila)"))
    if r is sp.zoo or r.has(sp.zoo):
        # Com parâmetros livres, zoo não prova divergência nos dois sentidos.
        # A direção da aproximação pode depender do sinal de uma letra.
        if any(nome_da_unidade(s) is None for s in corpo.free_symbols - {x}):
            raise NotImplementedError
        raise C.ErroDeCalculo(diz("simbolico.nao_limite_existe_vai_infinito", "o limite não existe (vai ao infinito com sinais diferentes)"))
    return r


# ---------- do SymPy para a árvore do MC Livre ----------

_DE_FUNCAO = {sp.sin: "sin", sp.cos: "cos", sp.tan: "tan", sp.cot: "cot", sp.sec: "sec", sp.csc: "csc",
              sp.asin: "asin", sp.acos: "acos", sp.atan: "atan", sp.acot: "acot", sp.asec: "asec", sp.acsc: "acsc",
              sp.sinh: "sinh", sp.cosh: "cosh", sp.tanh: "tanh", sp.coth: "coth", sp.sech: "sech", sp.csch: "csch",
              sp.asinh: "asinh", sp.acosh: "acosh", sp.atanh: "atanh", sp.acoth: "acoth", sp.asech: "asech",
              sp.acsch: "acsch", sp.Abs: "abs", sp.sign: "sign", sp.gamma: "gamma", sp.erf: "erf", sp.erfc: "erfc",
              sp.re: "Re", sp.im: "Im", sp.arg: "arg", sp.conjugate: "conj", sp.Max: "max", sp.Min: "min",
              sp.floor: "floor", sp.ceiling: "ceil", sp.atan2: "atan2"}


def _num_no(r, casas: int | None = None) -> object:
    """Um número do SymPy (inteiro, racional ou ponto flutuante, não negativo) na árvore. `casas` vale só para o
    ponto flutuante (o → em decimal, opção `simbolico: decimal` da região)."""
    if r.is_Integer:
        return L.Numero(str(int(r)), Fraction(int(r)))
    if r.is_Rational:
        return L.Operacao("/", _num_no(sp.Integer(r.p)), _num_no(sp.Integer(r.q)))
    texto, _n = C.formatar(r, casas)
    mantissa, _, expoente = texto.partition("e")
    n = L.Numero(mantissa, Fraction(mantissa.replace(",", ".")))
    if expoente:
        e = int(expoente)
        pot = L.Operacao("^", L.Numero("10", Fraction(10)), L.Numero(str(abs(e)), Fraction(abs(e))) if e >= 0
                         else L.Oposto(L.Numero(str(-e), Fraction(-e))))
        return L.Operacao("*", n, pot)
    return n


def _tem_unidade(e) -> bool:
    return any(nome_da_unidade(s) is not None for s in e.free_symbols)


def _sem_porcento(e):
    """O % não é grandeza: antes de olhar se há unidade, ele vira 1/100."""
    return e if _matriz(e) else e.subs({s: sp.Rational(1, 100) for s in e.free_symbols if nome_da_unidade(s) == "%"})


def _base(no):
    return no if isinstance(no, (L.Numero, L.Nome, L.Chamada)) else L.Parenteses(no)


class _Escritor:
    """`ocupados`: os nomes que a pessoa definiu na folha. A resposta volta a ser lida lá, quando fica guardada num nome: com
    `e := 3` acima, e^2 seria 9, e a exponencial sai como exp(2); um π ou uma função redefinida não têm como sair certos."""

    def __init__(self, letra_i: str, casas: int | None = None, nomes: dict | None = None, ocupados=frozenset()):
        self.letra_i = letra_i
        self.ocupados = ocupados
        self.casas = casas
        self.nomes = nomes or {}  # {nome do motor: como a pessoa escreve} (calculo.nomes_da_resposta)

    def no(self, e):
        if "e" in self.ocupados and (e is sp.E or isinstance(e, sp.exp) or e.is_Pow and e.base is sp.E):
            return L.Chamada(self._livre("exp"), (self.no(e.as_base_exp()[1]),))
        if e is sp.I and self.letra_i in self.ocupados:  # com i := 3 acima, a unidade imaginária sai como j
            return L.Nome(self._livre("j" if self.letra_i == "i" else "i", diz("simbolico.unidade_imaginaria", "a unidade imaginária")))
        if e is sp.pi and "π" in self.ocupados:
            return L.Nome(self._livre("pi", "π"))
        r = self._no(e)
        if isinstance(r, L.Chamada):
            self._livre(r.nome)
        return r

    def _livre(self, nome: str, mostrar: str | None = None) -> str:
        if nome in self.ocupados:
            raise C.ErroDeCalculo(diz("simbolico.resposta_usa_outro_sentido_nesta", f"a resposta usa {mostrar or nome}, que tem outro sentido nesta folha: mude o nome definido acima", nome=mostrar or nome))
        return nome

    def _no(self, e):
        if e is sp.nan or e is sp.zoo or isinstance(e, sp.AccumBounds):
            raise C.ErroDeCalculo(diz("simbolico.nao_resultado_numero_definido", "o resultado não é um número definido"))
        if e is sp.oo:
            return L.Nome("∞")
        if e is -sp.oo:
            return L.Oposto(L.Nome("∞"))
        if e is sp.pi:
            return L.Nome("π")
        if e is sp.E:
            return L.Nome("e")
        if e is sp.I:
            return L.Nome(self.letra_i)
        if e.is_Number:
            if e.is_negative:
                return L.Oposto(self.no(-e))
            return _num_no(e, self.casas)
        if isinstance(e, sp.Symbol):
            unidade = nome_da_unidade(e)
            if unidade is not None:
                return L.Medida(L.Numero("1", Fraction(1)), L.Unidade(L.Nome(unidade)))
            return L.Nome(e.name)
        if e.is_Add and any(_tem_unidade(t) for t in e.args):
            return self.soma_com_unidade(e)
        if e.is_Add:
            termos = list(e.as_ordered_terms())
            arv = self.no(termos[0])
            for t in termos[1:]:
                if t.could_extract_minus_sign():
                    arv = L.Operacao("-", arv, self._termo(-t))
                else:
                    arv = L.Operacao("+", arv, self._termo(t))
            return arv
        if e.is_Mul:
            return self.produto(e)
        if e.is_Pow:
            return self.potencia(e)
        if isinstance(e, sp.Piecewise):
            # O SymPy guarda a raiz real ímpar por partes. Valide a expressão
            # inteira antes de recuperar root, inclusive o ramo complexo.
            base, expoente = e.args[-1].expr.as_base_exp()
            if (expoente.is_Rational and expoente.p == 1 and expoente.q > 1 and expoente.q % 2
                    and e == sp.real_root(base, expoente.q)):
                return L.Chamada("root", (self.no(base), _num_no(sp.Integer(expoente.q))))
        if isinstance(e, sp.exp):
            return L.Operacao("^", L.Nome("e"), self.no(e.args[0]))
        if isinstance(e, sp.log) and len(e.args) == 1:
            return L.Chamada("ln", (self.no(e.args[0]),))
        if isinstance(e, sp.factorial):
            return L.Fatorial(_base(self.no(e.args[0])))
        if isinstance(e, sp.besselj):
            return L.Chamada("Jn", tuple(self.no(a) for a in e.args))
        for f, nome in _DE_FUNCAO.items():
            if e.func == f:
                return L.Chamada(self.nomes.get(nome, nome), tuple(self.no(a) for a in e.args))
        raise C.ErroDeCalculo(diz("simbolico.nao_sei_escrever_resultado", "este resultado não tem como sair em letras aqui. Peça o número, com o =. Se é derivada, dê o ponto, como em derivada(f(x); x; 2) =. Com root(x; 3), escreva x^(1/3)"))

    def soma_com_unidade(self, e):
        """2x m + 3 m: a soma dos termos de mesma unidade sai com a unidade uma vez só, (2x + 3) m."""
        grupos: dict = {}
        for t in e.as_ordered_terms():
            unidade = sp.Mul(*[f for f in sp.Mul.make_args(t) if _tem_unidade(f)])
            resto = sp.Mul(*[f for f in sp.Mul.make_args(t) if not _tem_unidade(f)])
            grupos.setdefault(unidade, []).append(resto)
        partes = []
        for unidade, restos in grupos.items():
            soma = sp.Add(*restos)
            partes.append(self.no(soma * unidade) if len(restos) == 1 or unidade == 1 else
                          L.Medida(L.Parenteses(self.no(soma)), L.Unidade(_arvore_unidade(sp.Mul.make_args(unidade)))))
        arv = partes[0]
        for p in partes[1:]:
            if isinstance(p, L.Oposto):
                arv = L.Operacao("-", arv, p.arg)
            else:
                arv = L.Operacao("+", arv, p)
        return arv

    def _termo(self, t):
        no = self.no(t)
        return L.Parenteses(no) if isinstance(no, L.Operacao) and no.op in ("+", "-") else no

    def produto(self, e):
        if e.could_extract_minus_sign():
            return L.Oposto(_parenteses_oposto(self.no(-e)))
        unidades, resto = [], []
        for f in e.as_ordered_factors():
            base, exp_ = f.as_base_exp()
            (unidades if nome_da_unidade(base) is not None else resto).append(f)
        if unidades:
            corpo = self.no(sp.Mul(*resto)) if resto else L.Numero("1", Fraction(1))
            if isinstance(corpo, L.Operacao) and (corpo.op != "*" or isinstance(corpo.dir, L.Operacao)):
                corpo = L.Parenteses(corpo)  # x / 2 [m] seria x / (2 m), e 5 * e^2 [kg] seria 5 * e^(2 kg)
            return L.Medida(corpo, L.Unidade(_arvore_unidade(unidades)))
        num, den = sp.fraction(e)
        if den != 1:
            return L.Operacao("/", self.no(num), self.no(den))
        fatores = e.as_ordered_factors()
        arv = self._fator(fatores[0])
        for f in fatores[1:]:
            arv = L.Operacao("*", arv, self._fator(f))
        return arv

    def _fator(self, f):
        no = self.no(f)
        if isinstance(no, L.Operacao) and no.op in ("+", "-") or isinstance(no, L.Oposto):
            return L.Parenteses(no)
        return no

    def potencia(self, e):
        base, exp_ = e.as_base_exp()
        if nome_da_unidade(base) is not None:
            return L.Medida(L.Numero("1", Fraction(1)), L.Unidade(_arvore_unidade([e])))
        if exp_ == sp.Rational(1, 2):
            return L.Chamada("sqrt", (self.no(base),))
        # Uma letra pode ficar negativa. Nesse caso a potência de expoente
        # 1/n ímpar segue o ramo principal, diferente da raiz real do MC.
        if exp_.is_Rational and exp_.p == 1 and exp_.q > 2 and (exp_.q % 2 == 0 or base.is_nonnegative):
            return L.Chamada("root", (self.no(base), _num_no(sp.Integer(exp_.q))))
        if exp_.is_Rational and exp_ < 0:
            return L.Operacao("/", L.Numero("1", Fraction(1)), self.no(base ** -exp_))
        if base is sp.E:
            return L.Operacao("^", L.Nome("e"), self.no(exp_))
        return L.Operacao("^", _base(self.no(base)), self.no(exp_))


def _parenteses_oposto(no):
    return L.Parenteses(no) if isinstance(no, L.Operacao) and no.op in ("+", "-") else no


def _arvore_unidade(fatores):
    """Fatores de unidade (m, s**-2) -> árvore da unidade, com o de baixo depois da barra: kg*m/s^2."""
    cima, baixo = [], []
    for f in fatores:
        base, exp_ = f.as_base_exp()
        nome = L.Nome(nome_da_unidade(base))
        exp_ = sp.Rational(exp_)
        (cima if exp_ > 0 else baixo).append(_pot_unidade(nome, abs(exp_)))
    arv = None
    for t in cima:
        arv = t if arv is None else L.Operacao("*", arv, t)
    if arv is None:
        arv = L.Numero("1", Fraction(1))
    if baixo:
        den = baixo[0]
        for t in baixo[1:]:
            den = L.Operacao("*", den, t)
        arv = L.Operacao("/", arv, den)
    return arv


def _pot_unidade(nome, e):
    if e == 1:
        return nome
    if e.q == 1:
        return L.Operacao("^", nome, L.Numero(str(e.p), Fraction(e.p)))
    return L.Operacao("^", nome, L.Operacao("/", L.Numero(str(e.p), Fraction(e.p)), L.Numero(str(e.q), Fraction(e.q))))


def _latex_do_resultado(no) -> str:
    """O LaTeX do resultado: a unidade vai depois do valor, como no resultado numérico (2x m), sem colchetes."""
    from .escrita import ValorPosto, expr_latex, unidade_latex

    def troca(n):
        if isinstance(n, L.Medida):
            corpo = n.arg
            if isinstance(corpo, L.Parenteses) and isinstance(corpo.expr, L.Operacao) and corpo.expr.op in ("/", "*", "^"):
                corpo = corpo.expr  # no 2D a fração e o produto já agrupam
            if isinstance(corpo, L.Numero) and corpo.valor == 1:
                return ValorPosto(unidade_latex(n.unidade.expr))
            return ValorPosto(f"{expr_latex(troca(corpo))}\\,{unidade_latex(n.unidade.expr)}")
        if isinstance(n, L.Parenteses):
            return L.Parenteses(troca(n.expr))
        if isinstance(n, (L.Oposto, L.Fatorial)):
            return type(n)(troca(n.arg))
        if isinstance(n, L.Operacao):
            return L.Operacao(n.op, troca(n.esq), troca(n.dir))
        if isinstance(n, L.Chamada):
            return L.Chamada(n.nome, tuple(troca(a) for a in n.args))
        return n

    return expr_latex(troca(no))


# ---------- entradas ----------

def em_decimal(e):
    """Decisão 4 do professor: o → em decimal (`simbolico: decimal`). Cada parte só de números vira
    ponto flutuante (5/2 vira 2,5; π e √2 viram o número), também dentro das funções; o expoente racional fica exato
    (√x continua raiz). Só a forma de mostrar: a conta é a mesma."""
    if _matriz(e):
        return e.applyfunc(em_decimal)
    if not isinstance(e, sp.Basic):
        return e
    if e.is_number:
        if e.is_Integer or e in (sp.oo, -sp.oo, sp.nan, sp.zoo):
            return e
        n = sp.N(e, C.PRECISAO)
        return n if n.is_number else e
    if e.is_Pow:
        base, expoente = e.args
        return sp.Pow(em_decimal(base), expoente if expoente.is_Rational else em_decimal(expoente))
    if e.args:
        return e.func(*(em_decimal(a) for a in e.args))
    return e


def _resultado(e, decimal: bool = False, casas: int | None = None, nomes: dict | None = None,
               ocupados=frozenset()) -> tuple[str, str, list | None]:
    """(texto linear, LaTeX, dimensão). Vetor e matriz saem elemento a elemento: no linear `[a; b | c; d]`
    e no LaTeX um `bmatrix` com as expressões; a matriz 1×1 vira o elemento. Com `decimal`, os números saem em ponto
    flutuante (com as `casas` da região, se houver)."""
    from .escrita import expr_linear
    if decimal:
        e = em_decimal(e)
    if _matriz(e) and e.shape == (1, 1):
        e = e[0, 0]
    ocupados = frozenset(ocupados) | {s.name for s in e.free_symbols}
    if _matriz(e):
        if sum(sp.count_ops(x) for x in e) > MAX_RESULTADO:
            raise C.ErroDeCalculo(diz("simbolico.resultado_simbolico_ficou_grande_demais", "o resultado simbólico ficou grande demais para mostrar"))
        escritor = _Escritor(C._letra_imaginaria(), casas, nomes, ocupados)
        nos = [[escritor.no(e[i, j]) for j in range(e.cols)] for i in range(e.rows)]
        linear = expr_linear(L.MatrizLiteral(tuple(tuple(linha) for linha in nos)))
        latex = ("\\begin{bmatrix}" + "\\\\".join("&".join(_latex_do_resultado(x) for x in linha) for linha in nos)
                 + "\\end{bmatrix}")
        return linear, latex, [e.rows, e.cols]
    if sp.count_ops(e) > MAX_RESULTADO:
        raise C.ErroDeCalculo(diz("simbolico.resultado_simbolico_ficou_grande_demais", "o resultado simbólico ficou grande demais para mostrar"))
    no = _Escritor(C._letra_imaginaria(), casas, nomes, ocupados).no(e)
    return expr_linear(no), _latex_do_resultado(no), None


def calcular_simbolico(expr, amb, prazo: float | None = None) -> tuple[str, str]:
    """O → de uma expressão: (texto linear, LaTeX) do resultado. Com prazo e limite de tamanho."""
    return calcular_simbolico_completo(expr, amb, prazo)[:2]


def _expande_dentro(no, amb) -> bool:
    """Falta 1.0: a faixa (ou o ±) dentro desta chamada vale valor a valor? Sim nas funções do usuário, nas prontas de
    número que valem elemento a elemento (sin, sqrt...), nas só simbólicas e no cálculo (derivada, integral, lim).
    Não no Σ, no Π, nas que juntam (max, min...), na estatística e nas de matriz: ali a faixa é o argumento inteiro."""
    definida = amb.nomes.get(no.nome)
    if definida is not None:
        return isinstance(definida[1], C._Funcao)
    oficial = C.nome_oficial(no.nome)
    if oficial in C.SO_SIMBOLICAS or oficial in ("derivada", "integral", "lim"):
        return True
    return oficial in C.FUNCOES_PRONTAS and oficial not in C.AGREGADAS


def _nos_expandiveis(no, amb):
    """Os nós da árvore fora das chamadas que pegam a faixa inteira (_expande_dentro)."""
    yield no
    if isinstance(no, L.Chamada) and not _expande_dentro(no, amb):
        return
    if isinstance(no, tuple):
        for x in no:
            yield from _nos_expandiveis(x, amb)
    elif dataclasses.is_dataclass(no) and not isinstance(no, type):
        for c in dataclasses.fields(no):
            yield from _nos_expandiveis(getattr(no, c.name), amb)


def _variantes(expr, amb, livres: dict) -> list | None:
    """Falta 1.0: faixa e ± no →. Uma (expressão, livres) por valor: o ± vira + na primeira e − na segunda (também o
    nome definido com ±); cada faixa (escrita ou definida acima) entra com o k-ésimo valor. None se não há lista."""
    nos = list(_nos_expandiveis(expr, amb))
    tem_mm = any(isinstance(n, L.MaisMenos) or (isinstance(n, L.Operacao) and n.op == "±") for n in nos)
    faixas = {}  # id do nó Faixa -> (nome novo, valores)
    nomes = {}   # nome definido como lista -> valores
    for n in nos:
        if isinstance(n, L.Faixa) and id(n) not in faixas:
            q = C._num(C.avaliar_grandeza(n, amb, {}))
            faixas[id(n)] = (f"{_MARCA}faixa{len(faixas)}⟧", list(q.elementos()))
        elif isinstance(n, L.Nome) and n.nome not in livres and n.nome in amb.nomes:
            v = amb.nomes[n.nome][1]
            if isinstance(v, M.Matriz) and v.lista:
                nomes[n.nome] = (v.lista, list(v.elementos()))
    if nomes:
        todos = [n.nome for n in C._nos(expr) if isinstance(n, L.Nome)]
        soltos = [n.nome for n in nos if isinstance(n, L.Nome)]
        for nome in nomes:
            if todos.count(nome) != soltos.count(nome):
                raise C.ErroDeCalculo(diz("simbolico.faixa_pode_estar_mesmo_tempo", f"no →, {nome} (faixa ou ±) não pode estar ao mesmo tempo dentro de uma função "
                                      "que pega a lista inteira (Σ, max, média...) e fora dela", nome=nome))
    listas_faixa = [v for _, v in faixas.values()] + [v for tipo, v in nomes.values() if tipo == "faixa"]
    tem_mm = tem_mm or any(tipo == "±" for tipo, _ in nomes.values())
    if not tem_mm and not listas_faixa:
        return None
    if tem_mm and listas_faixa:
        raise C.ErroDeCalculo(diz("simbolico.nao_junta_faixa_mesma_conta", "o → não junta faixa e ± na mesma conta (faça uma de cada vez)"))
    if listas_faixa:
        tamanhos = {len(v) for v in listas_faixa}
        if len(tamanhos) > 1:
            raise C.ErroDeCalculo(diz("simbolico.faixas_tamanhos_diferentes", f"faixas de tamanhos diferentes no → ({', '.join(map(str, sorted(tamanhos)))})", tamanhos=', '.join(map(str, sorted(tamanhos)))))
        n = tamanhos.pop()
        if n > MAX_FAIXA:
            raise C.ErroDeCalculo(diz("simbolico.faixa_longa_demais_ate_valores", f"faixa longa demais para o → (até {MAX_FAIXA} valores)", MAX_FAIXA=MAX_FAIXA))
    else:
        n = 2

    def variante(no, k):
        if isinstance(no, L.Chamada) and not _expande_dentro(no, amb):
            return no  # sum(i; 1..3; ...), max(x), media(x): a faixa é o argumento inteiro, como no =
        if isinstance(no, L.Nome) and no.nome in nomes:
            return no  # o valor vem dos livres
        if isinstance(no, L.Faixa) and id(no) in faixas:
            return L.Nome(faixas[id(no)][0])
        if isinstance(no, L.MaisMenos):
            a = variante(no.arg, k)
            return a if k == 0 else L.Oposto(a)
        if isinstance(no, L.Operacao) and no.op == "±":
            return L.Operacao("+" if k == 0 else "-", variante(no.esq, k), variante(no.dir, k))
        if isinstance(no, tuple):
            return tuple(variante(x, k) for x in no)
        if dataclasses.is_dataclass(no) and not isinstance(no, type):
            return dataclasses.replace(no, **{c.name: variante(getattr(no, c.name), k) for c in dataclasses.fields(no)})
        return no
    saida = []
    for k in range(n):
        dentro = dict(livres)
        dentro.update({nome: grandeza_para_sympy(vals[k]) for nome, vals in faixas.values()})
        dentro.update({nome: grandeza_para_sympy(vals[k]) for nome, (_, vals) in nomes.items()})
        saida.append((variante(expr, k), dentro))
    return saida


def _recusar_lista_no_maximo(expr, amb, livres: dict) -> None:
    """max, min, hypot, mdc e mmc com faixa ou ±: quem faz é o =. mdc(x; 12) → dava um número só."""
    listas = {n for n, (_i, v) in amb.nomes.items() if isinstance(v, M.Matriz) and v.lista and n not in livres}

    def tem_lista(no) -> bool:
        if isinstance(no, (L.Faixa, L.MaisMenos)) or isinstance(no, L.Operacao) and no.op == "±" or isinstance(no, L.Nome) and no.nome in listas:
            return True
        if isinstance(no, L.Chamada) and C._junta_a_lista(no, amb, listas):
            return False  # max(media(x); 3): a média já é um número
        return any(map(tem_lista, no)) if isinstance(no, tuple) else hasattr(no, "__dataclass_fields__") and any(tem_lista(getattr(no, c)) for c in no.__dataclass_fields__)

    for n in C._nos(expr):
        if isinstance(n, L.Chamada) and n.nome not in amb.nomes and C.nome_oficial(n.nome) in ("sum", "prod") and len(n.args) == 4 and tem_lista(n.args[1:3]):
            raise C.ErroDeCalculo(diz("simbolico.soma_com_faixa", f"o → não faz {n.nome} com uma faixa no limite: use = e ponha a conta dentro de um se, como em se(x > 0; {n.nome}(k; 1; x; k); 0) =", nome=n.nome))
        if isinstance(n, L.Chamada) and n.nome not in amb.nomes and C.nome_oficial(n.nome) in C.AGREGADAS and tem_lista(n.args):
            raise C.ErroDeCalculo(diz("simbolico.nao_vale_com_faixa", f"{n.nome} com faixa ou ± não vale no →: use =", nome=n.nome))


def _converter(conversor, expr, amb, livres: dict):
    """A expressão no SymPy; com faixa ou ±, o vetor coluna das formas, uma por valor (falta 1.0)."""
    _recusar_lista_no_maximo(expr, amb, livres)
    variantes = _variantes(expr, amb, livres)
    if variantes is None:
        return conversor.expr(expr, amb, livres)
    formas = [conversor.expr(no, amb, dentro) for no, dentro in variantes]
    if any(_matriz(f) for f in formas):
        raise C.ErroDeCalculo(diz("simbolico.faixa_vale_so_contas_dao", "com faixa ou ±, o → vale só para contas que dão número (não vetor nem matriz)"))
    return sp.Matrix([[f] for f in formas])


def _juntar_decimais(e):
    """sin(1) - a, com a := sin(1): o nome guarda um decimal, e a conta exata não sabe que os dois se cancelam. Quando a soma fica menor que a maior parcela, os 10 algarismos escritos
    não bastam, e ela se faz aqui, com todos os algarismos guardados. O que é igual até o fim deles vale 0, e quem confirma é a conta do =."""
    if _matriz(e):
        return e.applyfunc(_juntar_decimais)
    if not e.has(sp.Float):
        return e

    def soma(a):
        grupos: dict = {}
        for t in a.args:
            c, resto = t.as_independent(*t.free_symbols, as_Add=False) if t.free_symbols else (t, sp.S.One)
            grupos.setdefault(resto, []).append(c)
        partes = []
        for resto, cs in grupos.items():
            c = sp.Add(*cs)
            if len(cs) > 1 and c.has(sp.Float):
                v, maior = sp.N(c, 30), max(abs(sp.N(x, 30)) for x in cs)
                if v.is_finite and v.is_number and bool(abs(v) < maior):
                    c = sp.S.Zero if abs(v) <= maior * sp.Float("1e-20") else v
            partes.append(c * resto)
        return sp.Add(*partes)

    r = e.replace(lambda x: x.is_Add and x.has(sp.Float), soma)
    if r.has(sp.zoo, sp.nan) and not e.has(sp.zoo, sp.nan):
        raise C.ErroDeCalculo(diz("calculo.divisao_zero_2", "divisão por zero"))
    return r


def calcular_simbolico_completo(expr, amb, prazo: float | None = None, livres: tuple = (), decimal: bool = False,
                                casas: int | None = None, condicoes: list | None = None) -> tuple[str, str, list | None]:
    """O → completo: (linear, LaTeX, dimensão da matriz ou None). `livres` são nomes que ficam símbolos mesmo
    definidos acima (os parâmetros de `f(x) := ... →`). `decimal` e `casas`: a opção `simbolico: decimal` da região
."""
    if _contar(expr) > MAX_NOS:
        raise C.ErroDeCalculo(diz("simbolico.expressao_grande_demais_500_partes", "expressão grande demais para o → (mais de 500 partes)"))
    conversor = _Conversor("simbolico")
    nomes = C.nomes_da_resposta(expr, amb)

    def conta():
        e = _juntar_decimais(_converter(conversor, expr, amb, {n: sp.Symbol(n) for n in livres}))
        if condicoes is not None:
            from .condicoes import limpar
            condicoes.extend(limpar(conversor.condicoes))
        return _resultado(e, decimal, casas, nomes, frozenset(amb.nomes) | set(livres))

    try:
        return com_prazo(conta, prazo)
    except NaoSimbolico as e:
        raise C.ErroDeCalculo(frase(e)) from None
    except (RecursionError, MemoryError):
        raise C.ErroDeCalculo(diz("simbolico.resultado_simbolico_ficou_grande_demais_2", "o resultado simbólico ficou grande demais")) from None


def elemento_simbolico(nome: str, indices: list, expr, amb, prazo: float | None = None, condicoes: list | None = None) -> tuple:
    """Falta 1.0: `v_[2] := expr ->`. (linear e LaTeX da forma do elemento, árvore do vetor novo). O vetor de cima
    (número ou forma simbólica guardada) ganha o elemento; índice além do fim faz crescer com zeros, como no :=."""
    if _contar(expr) > MAX_NOS:
        raise C.ErroDeCalculo(diz("simbolico.expressao_grande_demais_500_partes", "expressão grande demais para o → (mais de 500 partes)"))
    conversor = _Conversor("simbolico")
    nomes = C.nomes_da_resposta(expr, amb)

    def conta():
        e = _juntar_decimais(_converter(conversor, expr, amb, {}))
        if condicoes is not None:
            from .condicoes import limpar
            condicoes.extend(limpar(conversor.condicoes))
        if _matriz(e):
            raise C.ErroDeCalculo(diz("simbolico.elemento_recebe_numero_vetor_nem", "um elemento recebe um número, não um vetor nem uma matriz"))
        base = None
        if nome in amb.nomes:
            v = amb.nomes[nome][1]
            if isinstance(v, C._Funcao):
                raise C.ErroDeCalculo(diz("simbolico.nao_funcao_vetor", f"{nome} é uma função, não um vetor", nome=nome))
            base = conversor.nome(nome, amb, {})
            if not _matriz(base):
                raise C.ErroDeCalculo(diz("simbolico.nao_numero_vetor_comecar_vetor", f"{nome} é um número, não um vetor: para começar um vetor, use outro nome ou "
                                      f"{nome} := [...]", nome=nome))
        zero = sp.Integer(0)
        if len(indices) == 1:
            k = indices[0]
            if base is not None and 1 not in base.shape:
                raise C.ErroDeCalculo(diz("simbolico.matriz_use_dois_indices_linha", f"{nome} é uma matriz {base.rows}×{base.cols}: use dois índices, "
                                      f"{nome}_[linha; coluna]", nome=nome, rows=base.rows, cols=base.cols))
            if base is not None and base.rows == 1 and base.cols > 1:  # vetor linha cresce para o lado
                linha = list(base) + [zero] * max(0, k - base.cols)
                linha[k - 1] = e
                vetor = sp.Matrix([linha])
            else:
                coluna = list(base) if base is not None else []
                coluna += [zero] * max(0, k - len(coluna))
                coluna[k - 1] = e
                vetor = sp.Matrix([[x] for x in coluna])
        else:
            i, j = indices
            m, n = base.shape if base is not None else (0, 0)
            if max(m, i) * max(n, j) > M.MAX_ELEMENTOS:
                raise C.ErroDeCalculo(diz("simbolico.matriz_grande_demais_elementos", f"matriz grande demais (mais de {M.MAX_ELEMENTOS} elementos)", MAX_ELEMENTOS=M.MAX_ELEMENTOS))
            vetor = sp.Matrix([[base[a, b] if a < m and b < n else zero for b in range(max(n, j))]
                               for a in range(max(m, i))])
            vetor[i - 1, j - 1] = e
        linear, latex, _ = _resultado(e, nomes=nomes, ocupados=frozenset(amb.nomes))
        linear_v, _, dim = _resultado(vetor, nomes=nomes, ocupados=frozenset(amb.nomes))
        return linear, latex, L.ler_expressao(linear_v) if dim is not None else L.MatrizLiteral(
            ((L.ler_expressao(linear_v),),))

    try:
        return com_prazo(conta, prazo)
    except NaoSimbolico as e:
        raise C.ErroDeCalculo(frase(e)) from None
    except (RecursionError, MemoryError):
        raise C.ErroDeCalculo(diz("simbolico.resultado_simbolico_ficou_grande_demais_2", "o resultado simbólico ficou grande demais")) from None


def limite_numerico(no, amb, locais: dict, prazo: float | None = None) -> U.Grandeza:
    """lim(f; x; a) pelo =: o valor do limite, com unidade. a pode ser ∞ ou −∞."""
    if len(no.args) != 3 or not isinstance(no.args[1], L.Nome):
        raise C.ErroDeCalculo(diz("simbolico.lim_pede_lim_expressao", "lim pede lim(expressão; x; a)"))
    corpo, variavel, alvo = no.args
    inf = C._infinito(alvo)
    if inf:
        dims_x, ponto = U.SEM, sp.oo * inf
    else:
        q = C._limite(alvo, amb, locais)
        dims_x, ponto = q.dims, q.valor
    if _contar(corpo) > MAX_NOS:
        raise C.ErroDeCalculo(diz("simbolico.expressao_grande_demais_lim_500", "expressão grande demais para o lim (mais de 500 partes)"))
    x = sp.Symbol(variavel.nome)
    livres = {n: grandeza_para_sympy(v) for n, v in locais.items()}
    livres[variavel.nome] = x * _unidades_da_dimensao(dims_x)

    if not inf:  # o SymPy tira a unidade de dentro do logaritmo: ln(t) perto de 2 [m] tem de ser recusado, como ln(2 [m])
        try:
            C.avaliar_grandeza(corpo, amb, {**locais, variavel.nome: U.Grandeza(ponto + sp.Rational(1, 7), dims_x)})
        except U.ErroDeUnidade:
            raise
        except (C.Aviso, C.ErroDeCalculo, ArithmeticError, ValueError, TypeError, AttributeError):
            pass  # sem valor ali; quem decide é o limite

    def pelo_sympy():
        e = _Conversor("numerico").expr(corpo, amb, livres)
        if _matriz(e):
            raise C.ErroDeCalculo(diz("simbolico.lim_de_vetor", "com o =, o lim pede uma resposta só, e esta conta dá mais de uma: use →"))
        r = _limite(e, x, ponto)
        if r.has(sp.oo, -sp.oo):
            raise C.ErroDeCalculo(diz("simbolico.limite_infinito", "o limite é infinito"))
        return sympy_para_grandeza(r)

    try:
        q = com_prazo(pelo_sympy, prazo)
    except NaoSimbolico:
        q = _limite_mpmath(corpo, variavel.nome, dims_x, ponto, inf, amb, locais)
    if q.valor.free_symbols:
        raise C.ErroDeCalculo(diz("simbolico.limite_ficou_variavel_livre", "o limite ficou com uma variável livre"))
    return q


LIMITE_APROXIMADO = diz("simbolico.lim_valor_achado_aproximacao_sem", "lim: valor achado por aproximação, sem prova. Confira à mão.")


def _dos_dois_lados(lado, h):
    """O limite pela esquerda e pela direita, com passos cada vez menores. A diferença entre os lados e a mudança de um passo para o outro se comparam com os
    próprios valores, e não com um número fixo: um salto de 10⁻⁹ continua salto."""
    pares = [(lado(1, h / 1000 ** k), lado(-1, h / 1000 ** k)) for k in range(4)]
    vaos = [abs(d - e) for d, e in pares]
    tamanhos = [max(abs(d), abs(e)) for d, e in pares]
    cai = lambda t: all(b <= a / 5 for a, b in zip(t, t[1:]))  # noqa: E731
    if vaos[3] > mpmath.mpf("1e-8") * tamanhos[3] and not cai(vaos):  # os lados não se aproximam
        raise C.ErroDeCalculo(diz("simbolico.nao_limite_existe_pela_esquerda", "o limite não existe: pela esquerda e pela direita dá valores diferentes"))
    meios = [(d + e) / 2 for d, e in pares]
    if tamanhos[3] == 0 or cai(tamanhos):  # os dois lados caem como uma potência do passo: o limite é zero
        if tamanhos[0]:
            C.confirmar.ressalva(LIMITE_APROXIMADO)
        return mpmath.mpf(0)
    if abs(meios[2] - meios[3]) <= mpmath.mpf("1e-12") * tamanhos[3]:
        return meios[0] if abs(meios[0] - meios[3]) <= mpmath.mpf("1e-20") * tamanhos[3] else meios[3]
    # chega devagar, como uma potência do passo (2 + √x): os três últimos dizem onde para, e os três primeiros têm de dizer o mesmo
    fim = [c - (c - b) ** 2 / ((c - b) - (b - a)) if (c - b) != (b - a) else None for a, b, c in (meios[:3], meios[1:])]
    if None not in fim and cai([abs(b - a) for a, b in zip(meios, meios[1:])]) and abs(fim[0] - fim[1]) <= mpmath.mpf("1e-11") * abs(fim[1]):
        C.confirmar.ressalva(LIMITE_APROXIMADO)
        return fim[1]
    raise C.ErroDeCalculo(diz("simbolico.nao_consegui_calcular_limite_2", "não consegui calcular o limite"))


def _chega_no_infinito(f, v, inf: int) -> bool:
    """Em pontos grandes e quebrados, a função se aproxima de v? Os pontos inteiros enganam: em todos eles, mod(x; 1) vale 0."""
    vaos = []
    for k in range(4, 25, 4):
        vaos.append(max(abs(f(inf * mpmath.mpf(10) ** k * t) - v) for t in (mpmath.mpf(1), mpmath.sqrt(2), mpmath.pi / 2, mpmath.e / 2)))
    return vaos[-1] <= mpmath.mpf("1e-15") * abs(v) or all(b <= a * mpmath.mpf("0.9") or b == 0 for a, b in zip(vaos, vaos[1:]))


def _limite_mpmath(corpo, variavel: str, dims_x: tuple, ponto, inf: int, amb, locais) -> U.Grandeza:
    f = C._FuncaoNumerica(corpo, variavel, dims_x, amb, locais, "lim")
    with mpmath.workdps(C.dps_numerico()):
        try:
            if inf:
                v = mpmath.limit(f, mpmath.inf * inf)
                if mpmath.isfinite(v) and not _chega_no_infinito(f, v, inf):
                    raise C.ErroDeCalculo(diz("simbolico.nao_limite_existe_expressao_chega", "o limite não existe, ou a expressão chega devagar demais para o cálculo numérico"))
            else:
                # pelos dois lados, com passo pequeno e uma extrapolação de Richardson em cada lado (o limite de f
                # em a vale f(a ± h) mais um erro proporcional a h; o valor tem uns 20 algarismos)
                a = C._para_mp(ponto, "lim")
                h = mpmath.mpf("1e-10") * max(1, abs(a))

                def lado(s, h):  # Richardson de duas etapas: o erro cai para h³
                    return (8 * f(a + s * h / 4) - 6 * f(a + s * h / 2) + f(a + s * h)) / 3

                with mpmath.workdps(C.dps_numerico() + 45):  # em (1 − cos x)/x², o passo 10⁻¹⁹ come 38 algarismos
                    v = _dos_dois_lados(lado, h)
        except (ZeroDivisionError, ValueError, ArithmeticError):
            raise C.ErroDeCalculo(diz("simbolico.nao_consegui_calcular_limite_2", "não consegui calcular o limite")) from None
        if not mpmath.isfinite(v):
            raise C.ErroDeCalculo(diz("simbolico.nao_limite_numero_finito", "o limite não é um número finito"))
    return U.Grandeza(C._de_mp(v), f.dims or U.SEM, avisos=f.avisos)
