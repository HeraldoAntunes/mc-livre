# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Catálogo para o autocompletar da folha: unidades, funções e constantes, cada uma com o nome em
português, o que é, o LaTeX que entra na fórmula e uma definição formatada em 2D.

A definição de cada unidade em unidades do SI é feita pelo próprio motor (a conversão `1 [T] = [kg/(A*s^2)]`), então
a ficha nunca diz uma coisa e a conta faz outra. Textos nossos; dados das tabelas do motor (`unidades.py`,
`calculo.py`). As variáveis da folha a página junta do último cálculo.
"""
from __future__ import annotations

from functools import lru_cache

from . import unidades as U
from .textos import FUNCOES as TEXTO

# nome da unidade em português e a grandeza (uma linha da ficha)
NOMES_UNIDADES = {
    "m": ("metro", "comprimento"), "g": ("grama", "massa"), "s": ("segundo", "tempo"), "A": ("ampère", "corrente"),
    "K": ("kelvin", "temperatura"), "mol": ("mol", "quantidade de substância"), "cd": ("candela", "intensidade luminosa"),
    "N": ("newton", "força"), "J": ("joule", "energia"), "W": ("watt", "potência"), "Pa": ("pascal", "pressão"),
    "C": ("coulomb", "carga elétrica"), "V": ("volt", "tensão elétrica"), "Ω": ("ohm", "resistência elétrica"),
    "F": ("farad", "capacitância"), "H": ("henry", "indutância"), "S": ("siemens", "condutância"),
    "Wb": ("weber", "fluxo magnético"), "T": ("tesla", "densidade de fluxo magnético"), "Hz": ("hertz", "frequência"),
    "lm": ("lúmen", "fluxo luminoso"), "lx": ("lux", "iluminância"), "Bq": ("becquerel", "atividade radioativa"),
    "Gy": ("gray", "dose absorvida"), "Sv": ("sievert", "dose equivalente"), "kat": ("katal", "atividade catalítica"),
    "rad": ("radiano", "ângulo"), "sr": ("esferorradiano", "ângulo sólido"), "°": ("grau", "ângulo"),
    "VA": ("volt-ampère", "potência aparente"), "var": ("volt-ampère reativo", "potência reativa"),
    "min": ("minuto", "tempo"), "h": ("hora", "tempo"), "d": ("dia", "tempo"),
    "ano": (f"ano de {U.DIAS_POR_ANO} dias", "tempo"), "ha": ("hectare", "área"), "L": ("litro", "volume"),
    "l": ("litro", "volume"), "t": ("tonelada", "massa"), "bar": ("bar", "pressão"), "eV": ("elétron-volt", "energia"),
    "Wh": ("watt-hora", "energia"), "Ah": ("ampère-hora", "carga elétrica"), "%": ("por cento", "fração"),
    "atm": ("atmosfera", "pressão"), "mmHg": ("milímetro de mercúrio", "pressão"), "cal": ("caloria", "energia"),
    "Btu": ("unidade térmica britânica", "energia"), "cv": ("cavalo-vapor", "potência"),
    "hp": ("horsepower", "potência"), "in": ("polegada", "comprimento"), "ft": ("pé", "comprimento"),
    "yd": ("jarda", "comprimento"), "mi": ("milha", "comprimento"), "lb": ("libra", "massa"),
    "lbf": ("libra-força", "força"), "kgf": ("quilograma-força", "força"), "psi": ("libra por polegada quadrada", "pressão"),
    "Δ°C": ("diferença em grau Celsius", "diferença de temperatura"),
    "Δ°F": ("diferença em grau Fahrenheit", "diferença de temperatura"),
    "°C": ("grau Celsius", "temperatura"), "°F": ("grau Fahrenheit", "temperatura"),
}
NOMES_PREFIXOS = {"p": "pico", "n": "nano", "μ": "micro", "m": "mili", "c": "centi", "d": "deci", "k": "quilo",
                  "M": "mega", "G": "giga", "T": "tera"}
# as com prefixo que mais aparecem em memorial de engenharia (as outras se escrevem do mesmo jeito)
COM_PREFIXO = ["km", "cm", "mm", "μm", "nm", "kg", "mg", "ms", "μs", "ns", "kN", "MN", "kPa", "MPa", "GPa", "kJ",
               "MJ", "kW", "MW", "kWh", "mV", "kV", "mA", "μA", "kΩ", "MΩ", "μF", "nF", "pF", "mH", "μH", "kHz", "MHz",
               "GHz", "mL", "mol", "kmol", "mbar"]

# funções: descrição e uso (o nome canônico do motor; os apelidos em português também encontram)
FUNCOES = {
    "sqrt": ("raiz quadrada", "sqrt(x)"), "root": ("raiz n-ésima", "root(x; n)"), "ln": ("logaritmo natural", "ln(x)"),
    "log": ("logaritmo na base 10, ou na base b", "log(x) ou log(x; b)"), "exp": ("exponencial, e elevado a x", "exp(x)"),
    "sin": ("seno", "sin(x)"), "cos": ("cosseno", "cos(x)"), "tan": ("tangente", "tan(x)"), "cot": ("cotangente", "cot(x)"),
    "sec": ("secante", "sec(x)"), "csc": ("cossecante", "csc(x)"), "asin": ("arco seno", "asin(x)"),
    "acos": ("arco cosseno", "acos(x)"), "atan": ("arco tangente", "atan(x)"), "acot": ("arco cotangente", "acot(x)"),
    "asec": ("arco secante", "asec(x)"), "acsc": ("arco cossecante", "acsc(x)"),
    "atan2": ("ângulo do ponto de coordenadas x e y, com o quadrante certo: o y vem primeiro", "atan2(y; x)"),
    "sinh": ("seno hiperbólico", "sinh(x)"), "cosh": ("cosseno hiperbólico", "cosh(x)"),
    "tanh": ("tangente hiperbólica", "tanh(x)"), "coth": ("cotangente hiperbólica", "coth(x)"),
    "sech": ("secante hiperbólica", "sech(x)"), "csch": ("cossecante hiperbólica", "csch(x)"),
    "asinh": ("arco seno hiperbólico", "asinh(x)"), "acosh": ("arco cosseno hiperbólico", "acosh(x)"),
    "atanh": ("arco tangente hiperbólica", "atanh(x)"), "acoth": ("arco cotangente hiperbólica", "acoth(x)"),
    "asech": ("arco secante hiperbólica", "asech(x)"), "acsch": ("arco cossecante hiperbólica", "acsch(x)"),
    "abs": ("valor absoluto", "abs(x)"), "sign": ("sinal: -1, 0 ou 1", "sign(x)"),
    "round": ("arredondar, com as casas pedidas", "round(x; casas)"), "floor": ("arredondar para baixo", "floor(x)"),
    "ceil": ("arredondar para cima", "ceil(x)"), "trunc": ("cortar as casas decimais", "trunc(x)"),
    "mod": ("resto da divisão", "mod(a; b)"), "fact": ("fatorial", "fact(n), ou n!"),
    "max": ("maior valor", "max(a; b; ...)"), "min": ("menor valor", "min(a; b; ...)"),
    "sum": ("somatório", "sum(i; início; fim; corpo)"), "prod": ("produtório", "prod(k; início; fim; corpo)"),
    "se": ("condição: um valor se sim, outro se não", "se(condição; se sim; se não)"),
    "gcd": ("máximo divisor comum (mdc), de números inteiros", "mdc(12; 18) = 6"),
    "lcm": ("mínimo múltiplo comum (mmc), de números inteiros", "mmc(4; 6) = 12"),
    "div": ("quociente inteiro, arredondado para baixo (fecha com o mod)", "div(7; 2) = 3"),
    "hypot": ("hipotenusa: raiz da soma dos quadrados", "hypot(3; 4) = 5"),
    "mround": ("arredondar para o múltiplo mais perto", "mround(7,5; 5) = 10"),
    "nCr": ("combinação de n, k a k", "nCr(5; 2) = 10"),
    "nPr": ("arranjo de n, k a k", "nPr(5; 2) = 20"),
    "log10": ("logaritmo na base 10", "log10(1000) = 3"), "log2": ("logaritmo na base 2", "log2(8) = 3"),
    "graus": ("radiano para grau", "graus(π) = 180"), "rad": ("grau para radiano", "rad(180) = 3,14159..."),
    "gamma": ("função gama, Γ(n) = (n − 1)!", "Γ(5) = 24"),
    "erf": ("função erro", "erf(1) = 0,8427..."), "erfc": ("função erro complementar, 1 − erf(x)", "erfc(1) = 0,1573..."),
    "J0": ("Bessel de primeira espécie, ordem 0", "J0(1) = 0,7652..."),
    "J1": ("Bessel de primeira espécie, ordem 1", "J1(1) = 0,4401..."),
    "Jn": ("Bessel de primeira espécie, ordem inteira n", "Jn(2; 1) = 0,1149..."),
    "Y0": ("Bessel de segunda espécie, ordem 0 (x > 0)", "Y0(1) = 0,0883..."),
    "Y1": ("Bessel de segunda espécie, ordem 1 (x > 0)", "Y1(1) = −0,7812..."),
    "Yn": ("Bessel de segunda espécie, ordem inteira n (x > 0)", "Yn(2; 1) = −1,6507..."),
    # numéricos, com unidades
    "derivada": ("derivada no ponto (d/dx no valor de x definido acima)", "derivada(x^3; x; 2) = 12"),
    "integral": ("integral definida de a até b", "integral(sin(x); x; 0; π) = 2"),
    "isolar": ("a fórmula com a letra sozinha de um lado (no →); as letras ficam letras, mesmo com valor na folha",
               "isolar(F = m·a; a) → a = F/m, se m ≠ 0"),
    "resolver": ("raiz de uma equação de uma variável, a partir de um chute", "resolver(x^2 = 2; x; 1) = 1,4142..."),
    # números complexos
    "Re": ("parte real do número complexo", "Re(3 + 4i) = 3"), "Im": ("parte imaginária do número complexo", "Im(3 + 4i) = 4"),
    "arg": ("ângulo do número complexo, em radiano (apelido âng)", "arg(i) = 1,5708..."),
    "conj": ("conjugado do número complexo", "conj(3 + 4i) = 3 − 4i"),
    # polar(z) e ret(z) são só forma de mostrar (o valor não muda)
    "polar": ("número complexo pelo módulo e pelo ângulo; com um argumento só, é forma de mostrar: o resultado sai na "
              "forma polar e o valor não muda", "polar(5; 30°) = 4,33 + 2,5i"),
    "ret": ("forma de mostrar: o resultado sai na forma retangular e o valor não muda", "ret(5∠30°) = 4,33 + 2,5i"),
    # vetores e matrizes
    "det": ("determinante da matriz quadrada", "det([1; 2 | 3; 4]) = −2"),
    "traço": ("soma da diagonal da matriz quadrada", "traço([1; 2 | 3; 4]) = 5"),
    "posto": ("número de linhas independentes da matriz", "posto([1; 2 | 2; 4]) = 1"),
    "norma": ("comprimento do vetor (raiz da soma dos quadrados)", "norma([3; 4]) = 5"),
    "linhas": ("número de linhas da matriz", "linhas([1; 2; 3 | 4; 5; 6]) = 2"),
    "colunas": ("número de colunas da matriz", "colunas([1; 2; 3 | 4; 5; 6]) = 3"),
    "identidade": ("matriz identidade n×n", "identidade(3)"),
    "matriz": ("matriz m×n com o elemento ij dado por f(i; j), uma função definida acima", "matriz(2; 3; f)"),
    "aumentar": ("junta matrizes lado a lado (mesmo número de linhas)", "aumentar(A; b)"),
    "empilhar": ("junta matrizes uma embaixo da outra (mesmo número de colunas)", "empilhar(A; B)"),
    "submatriz": ("pedaço da matriz, das linhas i1 a i2 e das colunas j1 a j2", "submatriz(M; i1; i2; j1; j2)"),
    "autovalores": ("autovalores da matriz quadrada, num vetor", "autovalores([2; 0 | 0; 3]) = [2 | 3]"),
    "transposta": ("matriz transposta, o mesmo que M^T", "transposta([1; 2]) = [1 | 2]"),
    "inversa": ("matriz inversa, o mesmo que M^-1", "inversa([2; 0 | 0; 4])"),
    # sistemas e raízes
    "resolverlin": ("o x do sistema linear A·x = b, exato", "resolverlin([2; 1 | 1; 3]; [3 | 5]) = [0,8 | 1,4]"),
    "raizes": ("raízes reais e complexas do polinômio em x, num vetor (o x pode ter unidade)", "raizes(x^2 - 5 * x + 6; x) = [2 | 3]"),
    # estatística (estatistica.py)
    "media": ("média dos valores", "media([1 | 2 | 3 | 4]) = 2,5"),
    "mediana": ("mediana dos valores", "mediana([3 | 1 | 2]) = 2"),
    "moda": ("o valor que mais se repete (no empate, o menor)", "moda([1 | 2 | 2 | 3]) = 2"),
    "soma": ("soma dos valores", "soma([1 | 2 | 3]) = 6"),
    "desvio": ("desvio-padrão da amostra (divide por n − 1)", "desvio([1 | 2 | 3 | 4]) = 1,29..."),
    "desviop": ("desvio-padrão da população (divide por n)", "desviop([1 | 2 | 3 | 4]) = 1,118..."),
    "variancia": ("variância da amostra (divide por n − 1)", "variancia([1 | 2 | 3 | 4]) = 1,666..."),
    "variancap": ("variância da população (divide por n)", "variancap([1 | 2 | 3 | 4]) = 1,25"),
    "quartil": ("quartil q (0 a 4), por interpolação linear", "quartil([1 | 2 | 3 | 4]; 1) = 1,75"),
    "percentil": ("percentil p (0 a 1, ou em %), por interpolação linear", "percentil([1 | 2 | 3 | 4 | 5]; 0,9) = 4,6"),
    "correlacao": ("coeficiente de correlação r de Pearson", "correlacao([1 | 2 | 3]; [3 | 2 | 1]) = -1"),
    "regressao": ("reta y = a·x + b: devolve [inclinação | intercepto | r²]",
                  "regressao([0 | 1 | 2]; [1 | 3 | 5]) = [2 | 1 | 1]"),
    "ajusteparabola": ("parábola y = a·x² + b·x + c: devolve [a | b | c | R²]",
                       "ajusteparabola([0 | 1 | 2 | 3]; [1 | 2 | 5 | 10]) = [1 | 0 | 1 | 1]"),
    "ajusteexp": ("exponencial y = A·e^(k·x), pela reta de ln(y), com y > 0: devolve [A | k | R²]",
                  "ajusteexp([0 | 1 | 2]; [2 | 4 | 8]) = [2 | 0,693… | 1]"),
    # simbólico, com o → (Ctrl+.)
    "simplificar": ("simplifica a expressão (no →)", "simplificar(sin(x)^2 + cos(x)^2) → 1"),
    "expandir": ("multiplica e abre os parênteses (no →)", "expandir((a + b)^2) → a^2 + 2·a·b + b^2"),
    "fatorar": ("escreve como produto de fatores (no →)", "fatorar(x^2 - 1) → (x − 1)·(x + 1)"),
    "lim": ("limite de f quando x vai para a (a pode ser ∞); no → e no =", "lim(sin(x) / x; x; 0) = 1"),
    # texto
    **{n: (d, ex) for n, (_a, d, ex) in TEXTO.items()},
}
# os que o LaTeX tem como comando próprio; os outros entram como \operatorname{...}
_COMANDO_LATEX = {"sin", "cos", "tan", "cot", "sec", "csc", "sinh", "cosh", "tanh", "coth", "ln", "log", "exp"}
_ARCOS = {"asin": "\\arcsin", "acos": "\\arccos", "atan": "\\arctan"}


def _latex_funcao(nome: str) -> str:
    if nome == "sqrt":
        return "\\sqrt{#0}"
    if nome == "root":
        return "\\sqrt[#?]{#0}"
    if nome == "sum":
        return "\\sum_{#?=#?}^{#?}#?"
    if nome == "prod":
        return "\\prod_{#?=#?}^{#?}#?"
    if nome == "derivada":
        return "\\frac{\\mathrm{d}}{\\mathrm{d}#?}#?"
    if nome == "integral":
        return "\\int_{#?}^{#?}#?\\,\\mathrm{d}#?"
    if nome == "lim":
        return "\\lim_{#?\\to #?}#?"
    if nome == "gamma":
        return "\\Gamma\\left(#0\\right)"
    cabeca = _ARCOS.get(nome) or (f"\\{nome}" if nome in _COMANDO_LATEX else f"\\operatorname{{{nome}}}")
    return cabeca + "\\left(#0\\right)"


def _latex_unidade(nome: str) -> str:
    from .escrita import unidade_latex
    from .linear import ler_unidade
    return unidade_latex(ler_unidade(nome))


def _nome_unidade(nome: str) -> tuple:
    nome = U.normalizar(nome)
    if nome in NOMES_UNIDADES:
        return NOMES_UNIDADES[nome]
    for p, pn in NOMES_PREFIXOS.items():
        if nome.startswith(p) and nome[len(p):] in NOMES_UNIDADES:
            base, grandeza = NOMES_UNIDADES[nome[len(p):]]
            # quilo-ohm (vogal igual se separa), miliampère
            return (pn + "-" + base if base[0] == pn[-1] else pn + base), grandeza
    return nome, ""


def _base_si(dims: tuple) -> str:
    """A unidade em unidades de base do SI (sem os nomes derivados), em texto linear."""
    cima, baixo = [], []
    for nome, x in zip(U._BASES, dims):
        if x > 0:
            cima.append(nome if x == 1 else f"{nome}^{U._expoente(x)}")
        elif x < 0:
            baixo.append(nome if x == -1 else f"{nome}^{U._expoente(-x)}")
    texto = "*".join(cima) or "1"
    if baixo:
        texto += "/" + (baixo[0] if len(baixo) == 1 else "(" + "*".join(baixo) + ")")
    return texto


@lru_cache(maxsize=1)
def catalogo() -> tuple:
    """Lista (imutável, calculada uma vez) para o autocompletar. Cada item: nome, tipo, inserir (LaTeX),
    titulo, descricao, definicao (LaTeX) e busca (nomes que também encontram o item)."""
    from .calculo import APELIDOS, calcular_formulas
    from .cli import listar_constantes, valor_latex
    itens = []
    # unidades: definição pela conversão do próprio motor
    nomes = [n for n in U.UNIDADES if n not in ("l",)] + COM_PREFIXO
    contas = []
    for n in nomes:
        _f, dims = U.resolver(n)
        base = _base_si(dims)
        contas.append((n, f"1 [{n}] = [{base}]" if base != "1" else f"1 [{n}] ="))
    resultados = {r.id: r for r in calcular_formulas(contas)}
    vistos = set()
    for n in nomes:
        if n in vistos:
            continue
        vistos.add(n)
        titulo, grandeza = _nome_unidade(n)
        r = resultados[n]
        lado = valor_latex(r.valor, r.unidade) if r.valor is not None else None
        definicao = f"1\\,{_latex_unidade(n)}={lado}" if lado and (r.unidade or lado != "1") else None
        if definicao and lado == f"1\\,{_latex_unidade(n)}":
            definicao = None  # unidade de base: a definição seria ela mesma
        itens.append({"nome": n, "tipo": "unidade", "inserir": f"\\left\\lbrack {_latex_unidade(n)}\\right\\rbrack ",
                      "titulo": titulo, "descricao": grandeza, "definicao": definicao, "busca": [n, titulo]})
    for n, (de_k, deslocamento) in U.TEMPERATURAS.items():
        titulo, grandeza = NOMES_UNIDADES[n]
        itens.append({"nome": n, "tipo": "unidade", "inserir": f"\\left\\lbrack {_latex_unidade(n)}\\right\\rbrack ",
                      "titulo": titulo, "descricao": grandeza + " (escala; para diferença, Δ" + n + ")",
                      "definicao": None, "busca": [n, titulo]})
    # funções
    apelidos = {}
    from .estatistica import APELIDOS as APELIDOS_ESTATISTICA
    from .textos import APELIDOS as APELIDOS_TEXTO
    for ap, of in [*APELIDOS.items(), *APELIDOS_ESTATISTICA.items(), *APELIDOS_TEXTO.items()]:
        apelidos.setdefault(of, []).append(ap)
    for n, (descricao, uso) in FUNCOES.items():
        itens.append({"nome": n, "tipo": "funcao", "inserir": _latex_funcao(n), "titulo": n, "descricao": descricao,
                      "definicao": None, "uso": uso, "busca": [n, *apelidos.get(n, [])]})
    # constantes (as mesmas do quadro)
    for c in listar_constantes():
        itens.append({"nome": c["nome"], "tipo": "constante", "inserir": c["latex"], "titulo": c["nome"],
                      "descricao": c["descricao"], "definicao": c.get("valor_latex"), "busca": [c["nome"]]})
    return tuple(itens)
