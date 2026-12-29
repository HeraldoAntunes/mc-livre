# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Grandezas com unidade.

Uma grandeza guarda o valor em SI, exato sempre que dá (SymPy), e o vetor de dimensões: os expoentes de massa,
comprimento, tempo, corrente, temperatura, intensidade luminosa e quantidade de matéria, nessa ordem. Ângulo não tem
dimensão (como o radiano no SI).

Aqui moram também a tabela das unidades aceitas, com os prefixos, as escalas Celsius e Fahrenheit (regra T1: °C e
°F sozinhos são temperatura absoluta e a conta corre em kelvin), as constantes físicas e o nome da unidade SI que o
resultado mostra.

Fontes dos números: SI, 9ª edição (BIPM, 2019); NIST SP 811 (2008), apêndice B; CODATA 2022 (NIST, maio de 2024);
IAU 2012 B2 e IAU 2015 B2/B3. Nenhum fator passa por número de ponto flutuante.

O leitor de texto linear (linear.py) depende deste módulo; por isso ele só é importado dentro das funções.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import combinations

import sympy as sp
from .mensagens import diz
from .dominio import potencia

# ---------------------------------------------------------------------------------------------------------------
# Dimensões
# ---------------------------------------------------------------------------------------------------------------

NUM_DIMS = 7
_POSICAO = {"massa": 0, "comprimento": 1, "tempo": 2, "corrente": 3, "temperatura": 4, "luz": 5, "quantidade": 6}
_BASES = ["kg", "m", "s", "A", "K", "cd", "mol"]


def _d(*expoentes, **por_nome) -> tuple:
    """Uma dimensão: os 7 expoentes por posição, ou pelo nome da grandeza de base; o que faltar é zero."""
    if len(expoentes) > NUM_DIMS:
        raise ValueError(diz("unidades.dimensao_7_posicoes", "uma dimensão tem 7 posições"))
    lista = list(expoentes) + [0] * (NUM_DIMS - len(expoentes))
    for nome, valor in por_nome.items():
        lista[_POSICAO[nome]] = valor
    return tuple(sp.Rational(x) for x in lista)


SEM = _d()
_TEMPERATURA = _d(temperatura=1)


def _soma(a, b) -> tuple:
    """Dimensão do produto: os expoentes somados posição a posição."""
    return tuple(x + y for x, y in zip(a, b))


def _diferenca(a, b) -> tuple:
    return tuple(x - y for x, y in zip(a, b))


def _vezes(a, k) -> tuple:
    return tuple(x * k for x in a)


def _expoente(x) -> str:
    """`2`, `-3` ou `(1/2)`: o expoente como aparece no nome da unidade."""
    r = sp.Rational(x)
    return str(r.p) if r.q == 1 else f"({r.p}/{r.q})"


# ---------------------------------------------------------------------------------------------------------------
# Erros, avisos e a grandeza
# ---------------------------------------------------------------------------------------------------------------

class ErroDeUnidade(Exception):
    """Unidade que o motor não conhece, ou conta com unidades que não combinam. Vira aviso na região."""


AVISO_KELVIN = diz("unidades.temperatura_convertida_kelvin", "temperatura em °C convertida para kelvin")
AVISO_COMPARADA = diz("unidades.kelvin_comparado", "valor em K comparado com uma temperatura em °C ou °F. Se ele é uma diferença de temperatura, escreva o outro lado em [Δ°C]")
AVISO_K_VARIACAO = diz("unidades.kelvin_como_variacao", "o valor em K entrou como variação de temperatura. Para a diferença entre duas temperaturas, escreva as duas em °C ou as duas em K")
VARIACAO, KELVIN = "variação", "kelvin"
VARIAVEL = "variável"  # a incógnita do resolver e a variável da integral: quem dá o valor é o programa, e não há o que avisar
# o mesmo para as unidades que o SI mede igual e que não se trocam: ciclos e radianos por segundo; potência ativa, reativa e aparente
HERTZ, ANGULAR, ATIVA, REATIVA, APARENTE = "Hz", "rad/s", "W", "var", "VA"
CICLO_E_RADIANO = diz("unidades.ciclo_e_radiano", "Hz conta ciclos e rad/s conta radianos, e um ciclo tem 2π radianos: escreva a conta, ω := 2*π*f ou f := ω/(2*π)")
AVISO_POTENCIAS = diz("unidades.potencias_somadas", "W, var e VA foram somados direto. A potência aparente é S = sqrt(P^2 + Q^2), com P em W e Q em var")
K_GRANDE = 200  # daqui para cima, um valor em K somado a uma temperatura em °C parece outra temperatura, e não uma variação
_MENOS = "−"  # o sinal de menos da tipografia, como aparece na mensagem


def _rotulo(dims) -> str:
    return nome_por_dimensao(dims) or diz("unidades.sem_unidade", "sem unidade")


@dataclass(frozen=True)
class Grandeza:
    """Valor em SI com as dimensões. `absoluta` marca a temperatura escrita em °C ou °F (o valor está em kelvin) e
    `escala` lembra em qual delas foi escrita, para o resultado voltar a ela. `perda` conta os bits que as somas e as
    subtrações já gastaram de um valor aproximado; não faz parte do valor. `papel`: na temperatura em K, VARIACAO
    quando ela é com certeza uma diferença (T1 - T2 em °C, [Δ°C]), KELVIN quando foi escrita em K, None quando não se sabe. Na frequência e na potência,
    é a unidade em que o valor foi escrito, e uma multiplicação qualquer a apaga: 2*π*f já não é Hz."""
    valor: object
    dims: tuple = SEM
    absoluta: bool = False
    escala: str | None = None
    avisos: frozenset = frozenset()
    perda: int = field(default=0, compare=False, repr=False)
    papel: str | None = field(default=None, compare=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.avisos, frozenset):
            object.__setattr__(self, "avisos", frozenset(self.avisos))
        if not all(isinstance(x, sp.Rational) for x in self.dims):
            object.__setattr__(self, "dims", tuple(sp.Rational(x) for x in self.dims))

    @property
    def sem_dimensao(self) -> bool:
        return all(x == 0 for x in self.dims)

    def _avisos_com(self, outra: "Grandeza", *novos: str) -> frozenset:
        return self.avisos | outra.avisos | frozenset(novos)

    def __neg__(self) -> "Grandeza":
        return Grandeza(-self.valor, self.dims, self.absoluta, self.escala, self.avisos, papel=self.papel)

    def __add__(self, outra: "Grandeza") -> "Grandeza":
        return self._somar(outra, subtrair=False)

    def __sub__(self, outra: "Grandeza") -> "Grandeza":
        return self._somar(outra, subtrair=True)

    def _somar(self, outra: "Grandeza", subtrair: bool) -> "Grandeza":
        if self.dims != outra.dims:
            sinal = _MENOS if subtrair else "+"
            raise ErroDeUnidade(diz("unidades.nao_unidades_combinam", f"unidades que não combinam: {_rotulo(self.dims)} {sinal} {_rotulo(outra.dims)}", dims=_rotulo(self.dims), sinal=sinal, dims2=_rotulo(outra.dims)))
        valor = self.valor - outra.valor if subtrair else self.valor + outra.valor
        a, b = self.absoluta, outra.absoluta
        if self.dims != _TEMPERATURA:
            diferentes = None not in (self.papel, outra.papel) and self.papel != outra.papel
            if diferentes and self.dims == _POR_SEGUNDO:
                raise ErroDeUnidade(CICLO_E_RADIANO)
            return Grandeza(valor, self.dims, False, None, self._avisos_com(outra, *((AVISO_POTENCIAS,) if diferentes else ())),
                            papel=self.papel if self.papel == outra.papel else None)
        # tabela das temperaturas (regra T1): absoluta ± diferença continua absoluta; o resto é diferença em K
        if subtrair:
            if a and not b:
                return Grandeza(valor, self.dims, True, self.escala, self._avisos_com(outra, *outra._parece_temperatura()))
            aviso = (AVISO_KELVIN,) if (b and not a) else ()
            papel = VARIACAO if a and b or self.papel == outra.papel == VARIACAO else self.papel if outra.papel == VARIACAO and not b else None
        else:
            if a != b:
                escala = self.escala if a else outra.escala
                return Grandeza(valor, self.dims, True, escala, self._avisos_com(outra, *(outra if a else self)._parece_temperatura()))
            aviso = (AVISO_KELVIN,) if (a and b) else ()
            papel = None if a else self.papel if outra.papel == VARIACAO else outra.papel if self.papel == VARIACAO else None
        return Grandeza(valor, self.dims, False, None, self._avisos_com(outra, *aviso), papel=papel)

    def _parece_temperatura(self) -> tuple:
        """O aviso de 80 [°C] - 293,15 [K]: o K entra como variação, e este tem tamanho de temperatura."""
        if self.papel in (VARIACAO, VARIAVEL) or not getattr(self.valor, "is_number", False) or not self.valor.is_real:
            return ()
        return (AVISO_K_VARIACAO,) if abs(sp.N(self.valor, 15)) >= K_GRANDE else ()

    def _vezes_numero(self, outra: "Grandeza") -> str | None:
        """Uma variação vezes (ou sobre) um número sem unidade continua variação."""
        return VARIACAO if outra.sem_dimensao and self.papel == VARIACAO else None

    def __mul__(self, outra: "Grandeza") -> "Grandeza":
        aviso = (AVISO_KELVIN,) if (self.absoluta or outra.absoluta) else ()
        return Grandeza(self.valor * outra.valor, _soma(self.dims, outra.dims), False, None,
                        self._avisos_com(outra, *aviso), papel=self._vezes_numero(outra) or outra._vezes_numero(self))

    def __truediv__(self, outra: "Grandeza") -> "Grandeza":
        aviso = (AVISO_KELVIN,) if (self.absoluta or outra.absoluta) else ()
        return Grandeza(self.valor / outra.valor, _diferenca(self.dims, outra.dims), False, None,
                        self._avisos_com(outra, *aviso), papel=self._vezes_numero(outra))

    def __pow__(self, expoente: "Grandeza") -> "Grandeza":
        if not expoente.sem_dimensao:
            raise ErroDeUnidade(diz("unidades.nao_expoente_pode_ter_unidade", "o expoente não pode ter unidade. Use a seta → para sair do expoente antes de digitar a unidade"))
        aviso = (AVISO_KELVIN,) if self.absoluta else ()
        avisos = self._avisos_com(expoente, *aviso)
        if self.sem_dimensao:
            return Grandeza(potencia(self.valor, expoente.valor), SEM, False, None, avisos)
        if not getattr(expoente.valor, "is_Rational", False):
            raise ErroDeUnidade(diz("unidades.grandeza_unidade_so_pode_elevada", "grandeza com unidade só pode ser elevada a um número fixo"))
        return Grandeza(potencia(self.valor, expoente.valor), _vezes(self.dims, expoente.valor), False, None, avisos)


def pura(valor) -> Grandeza:
    """Número sem unidade."""
    if not isinstance(valor, sp.Basic):
        valor = sp.sympify(valor)
    return Grandeza(valor)


# ---------------------------------------------------------------------------------------------------------------
# Tabelas: prefixos, unidades e escalas de temperatura
# ---------------------------------------------------------------------------------------------------------------

def _r(texto: str) -> sp.Rational:
    """Decimal escrito em texto, guardado como fração exata."""
    return sp.Rational(texto)


PREFIXOS = {
    "p": sp.Rational(1, 10**12),
    "n": sp.Rational(1, 10**9),
    "μ": sp.Rational(1, 10**6),  # letra grega mi
    "u": sp.Rational(1, 10**6),  # o micro escrito só com ASCII
    "m": sp.Rational(1, 1000),
    "c": sp.Rational(1, 100),
    "d": sp.Rational(1, 10),
    "k": sp.Integer(1000),
    "M": sp.Integer(10**6),
    "G": sp.Integer(10**9),
    "T": sp.Integer(10**12),
}

# dimensões das unidades derivadas que aparecem mais de uma vez
_FORCA = _d(1, 1, -2)
_ENERGIA = _d(1, 2, -2)
_POTENCIA = _d(1, 2, -3)
_PRESSAO = _d(1, -1, -2)
_CARGA = _d(tempo=1, corrente=1)
_POR_SEGUNDO = _d(tempo=-1)
_DOSE = _d(0, 2, -2)
_VOLUME = _d(comprimento=3)

_PE = _r("0.3048")
_POLEGADA = _r("0.0254")
_LIBRA = _r("0.45359237")
_GRAVIDADE_PADRAO = _r("9.80665")
_LIBRA_FORCA = _LIBRA * _GRAVIDADE_PADRAO
_SEGUNDOS_POR_DIA = sp.Integer(86400)
DIAS_POR_ANO = 365  # Duração fixa para taxas anuais. O ano-luz usa o ano juliano.

# nome -> (fator para o SI, dimensão, aceita prefixo). A ordem é a da lista do agente e do autocompletar.
UNIDADES = {
    "m": (sp.Integer(1), _d(comprimento=1), True),
    "g": (sp.Rational(1, 1000), _d(massa=1), True),
    "s": (sp.Integer(1), _d(tempo=1), True),
    "A": (sp.Integer(1), _d(corrente=1), True),
    "K": (sp.Integer(1), _TEMPERATURA, True),
    "mol": (sp.Integer(1), _d(quantidade=1), True),
    "cd": (sp.Integer(1), _d(luz=1), True),
    "N": (sp.Integer(1), _FORCA, True),
    "J": (sp.Integer(1), _ENERGIA, True),
    "W": (sp.Integer(1), _POTENCIA, True),
    "Pa": (sp.Integer(1), _PRESSAO, True),
    "C": (sp.Integer(1), _CARGA, True),
    "V": (sp.Integer(1), _d(1, 2, -3, -1), True),
    "Ω": (sp.Integer(1), _d(1, 2, -3, -2), True),
    "F": (sp.Integer(1), _d(-1, -2, 4, 2), True),
    "H": (sp.Integer(1), _d(1, 2, -2, -2), True),
    "S": (sp.Integer(1), _d(-1, -2, 3, 2), True),
    "Wb": (sp.Integer(1), _d(1, 2, -2, -1), True),
    "T": (sp.Integer(1), _d(1, 0, -2, -1), True),
    "Hz": (sp.Integer(1), _POR_SEGUNDO, True),
    "lm": (sp.Integer(1), _d(luz=1), True),
    "lx": (sp.Integer(1), _d(comprimento=-2, luz=1), True),
    "Bq": (sp.Integer(1), _POR_SEGUNDO, True),
    "Gy": (sp.Integer(1), _DOSE, True),
    "Sv": (sp.Integer(1), _DOSE, True),
    "kat": (sp.Integer(1), _d(tempo=-1, quantidade=1), True),
    "rad": (sp.Integer(1), SEM, True),
    "sr": (sp.Integer(1), SEM, False),
    "°": (sp.pi / 180, SEM, False),
    "VA": (sp.Integer(1), _POTENCIA, True),
    "var": (sp.Integer(1), _POTENCIA, True),
    "min": (sp.Integer(60), _d(tempo=1), False),
    "h": (sp.Integer(3600), _d(tempo=1), False),
    "d": (_SEGUNDOS_POR_DIA, _d(tempo=1), False),
    "ano": (DIAS_POR_ANO * _SEGUNDOS_POR_DIA, _d(tempo=1), False),
    "ha": (sp.Integer(10000), _d(comprimento=2), False),
    "L": (sp.Rational(1, 1000), _VOLUME, True),
    "l": (sp.Rational(1, 1000), _VOLUME, True),
    "t": (sp.Integer(1000), _d(massa=1), False),
    "bar": (sp.Integer(100000), _PRESSAO, True),
    "eV": (_r("1.602176634e-19"), _ENERGIA, True),
    "Wh": (sp.Integer(3600), _ENERGIA, True),
    "Ah": (sp.Integer(3600), _CARGA, True),
    "%": (sp.Rational(1, 100), SEM, False),
    "atm": (sp.Integer(101325), _PRESSAO, False),
    "mmHg": (_r("133.322387415"), _PRESSAO, False),
    "cal": (_r("4.184"), _ENERGIA, True),
    "Btu": (_r("1055.05585262"), _ENERGIA, False),
    "cv": (_r("735.49875"), _POTENCIA, False),
    "hp": (_r("745.69987158227022"), _POTENCIA, False),
    "in": (_POLEGADA, _d(comprimento=1), False),
    "ft": (_PE, _d(comprimento=1), False),
    "yd": (3 * _PE, _d(comprimento=1), False),
    "mi": (5280 * _PE, _d(comprimento=1), False),
    "lb": (_LIBRA, _d(massa=1), False),
    "lbf": (_LIBRA_FORCA, _FORCA, False),
    "kgf": (_GRAVIDADE_PADRAO, _FORCA, False),
    "psi": (_LIBRA_FORCA / _POLEGADA**2, _PRESSAO, False),
    "Δ°C": (sp.Integer(1), _TEMPERATURA, False),
    "Δ°F": (sp.Rational(5, 9), _TEMPERATURA, False),
}

# escala -> (fator, deslocamento): kelvin = fator · leitura + deslocamento
_ZERO_CELSIUS = _r("273.15")
TEMPERATURAS = {
    "°C": (sp.Integer(1), _ZERO_CELSIUS),
    "°F": (sp.Rational(5, 9), _ZERO_CELSIUS - 32 * sp.Rational(5, 9)),
}


# ---------------------------------------------------------------------------------------------------------------
# Constantes físicas
# ---------------------------------------------------------------------------------------------------------------

# definições exatas do SI 2019
_H = _r("6.62607015e-34")
_E = _r("1.602176634e-19")
_K = _r("1.380649e-23")
_C = sp.Integer(299792458)
_NA = _r("6.02214076e23")
_G = _r("6.67430e-11")  # CODATA 2022
_UA = sp.Integer(149597870700)
_ATM = sp.Integer(101325)

_FONTE_SI = "exata, SI 2019"
_FONTE_CODATA = "CODATA 2022"
_CALOR_ESPECIFICO = _d(0, 2, -2, 0, -1)
_MOMENTO_MAGNETICO = _d(0, 2, 0, 1)

# nome -> (valor exato em SI, dimensão, descrição com a fonte entre parênteses). Nenhum nome é letra solta.
CONSTANTES_FISICAS = {
    "c_0": (_C, _d(0, 1, -1), f"velocidade da luz no vácuo ({_FONTE_SI})"),
    "h_P": (_H, _d(1, 2, -1), f"constante de Planck ({_FONTE_SI})"),
    "G_N": (_G, _d(-1, 3, -2), f"constante da gravitação universal ({_FONTE_CODATA})"),
    "q_e": (_E, _CARGA, f"carga elementar ({_FONTE_SI})"),
    "ε_0": (_r("8.8541878188e-12"), _d(-1, -3, 4, 2), f"permissividade do vácuo ({_FONTE_CODATA})"),
    "μ_0": (_r("1.25663706127e-6"), _d(1, 1, -2, -2), f"permeabilidade do vácuo ({_FONTE_CODATA})"),
    "Z_0": (_r("376.730313412"), _d(1, 2, -3, -2), f"impedância característica do vácuo ({_FONTE_CODATA})"),
    "Φ_0": (_H / (2 * _E), _d(1, 2, -2, -1), f"quantum de fluxo magnético, h/2e ({_FONTE_SI})"),
    "R_K": (_H / _E**2, _d(1, 2, -3, -2), f"constante de von Klitzing, h/e² ({_FONTE_SI})"),
    "m_e": (_r("9.1093837139e-31"), _d(massa=1), f"massa do elétron ({_FONTE_CODATA})"),
    "m_p": (_r("1.67262192595e-27"), _d(massa=1), f"massa do próton ({_FONTE_CODATA})"),
    "m_n": (_r("1.67492750056e-27"), _d(massa=1), f"massa do nêutron ({_FONTE_CODATA})"),
    "m_u": (_r("1.66053906892e-27"), _d(massa=1), f"constante de massa atômica ({_FONTE_CODATA})"),
    "a_0": (_r("5.29177210544e-11"), _d(comprimento=1), f"raio de Bohr ({_FONTE_CODATA})"),
    "α_f": (_r("7.2973525643e-3"), SEM, f"constante de estrutura fina ({_FONTE_CODATA})"),
    "N_A": (_NA, _d(quantidade=-1), f"constante de Avogadro ({_FONTE_SI})"),
    "k_B": (_K, _d(1, 2, -2, 0, -1), f"constante de Boltzmann ({_FONTE_SI})"),
    "R_u": (_NA * _K, _d(1, 2, -2, 0, -1, 0, -1), f"constante universal dos gases, N_A·k ({_FONTE_SI})"),
    "F_a": (_NA * _E, _d(0, 0, 1, 1, 0, 0, -1), f"constante de Faraday, N_A·e ({_FONTE_SI})"),
    "σ_SB": (2 * sp.pi**5 * _K**4 / (15 * _H**3 * _C**2), _d(1, 0, -3, 0, -4),
             f"constante de Stefan-Boltzmann ({_FONTE_SI})"),
    "g_n": (_GRAVIDADE_PADRAO, _d(0, 1, -2), "gravidade padrão (exata, CGPM 1901)"),
    "p_atm": (_ATM, _PRESSAO, "atmosfera padrão (exata, CGPM 1954)"),
    "T_0": (_ZERO_CELSIUS, _TEMPERATURA, "zero da escala Celsius em kelvin (exata, definição da escala)"),
    "ħ": (_H / (2 * sp.pi), _d(1, 2, -1), f"constante de Planck reduzida, h/2π ({_FONTE_SI})"),
    "K_J": (2 * _E / _H, _d(-1, -2, 2, 1), f"constante de Josephson, 2e/h ({_FONTE_SI})"),
    "G_q": (2 * _E**2 / _H, _d(-1, -2, 3, 2), f"quantum de condutância, 2e²/h ({_FONTE_SI})"),
    "m_μ": (_r("1.883531627e-28"), _d(massa=1), f"massa do múon ({_FONTE_CODATA})"),
    "m_d": (_r("3.3435837768e-27"), _d(massa=1), f"massa do dêuteron ({_FONTE_CODATA})"),
    "m_α": (_r("6.6446573450e-27"), _d(massa=1), f"massa da partícula alfa ({_FONTE_CODATA})"),
    "r_e": (_r("2.8179403205e-15"), _d(comprimento=1), f"raio clássico do elétron ({_FONTE_CODATA})"),
    "λ_C": (_r("2.42631023538e-12"), _d(comprimento=1),
            f"comprimento de onda Compton do elétron ({_FONTE_CODATA})"),
    "R_inf": (_r("10973731.568157"), _d(comprimento=-1), f"constante de Rydberg ({_FONTE_CODATA})"),
    "E_h": (_r("4.3597447222060e-18"), _ENERGIA, f"energia de Hartree ({_FONTE_CODATA})"),
    "μ_B": (_r("9.2740100657e-24"), _MOMENTO_MAGNETICO, f"magneton de Bohr ({_FONTE_CODATA})"),
    "μ_N": (_r("5.0507837393e-27"), _MOMENTO_MAGNETICO, f"magneton nuclear ({_FONTE_CODATA})"),
    "q_me": (_r("1.75882000838e11"), _d(-1, 0, 1, 1),
             f"carga específica do elétron, e/m_e, em módulo ({_FONTE_CODATA})"),
    "E_eV": (_E, _ENERGIA, f"elétron-volt em joules ({_FONTE_SI})"),
    "V_m0": (_NA * _K * _ZERO_CELSIUS / _ATM, _d(0, 3, 0, 0, 0, 0, -1),
             f"volume molar do gás ideal a 273,15 K e 101,325 kPa ({_FONTE_SI})"),
    "n_L": (_ATM / (_K * _ZERO_CELSIUS), _d(comprimento=-3),
            f"constante de Loschmidt a 273,15 K e 101,325 kPa ({_FONTE_SI})"),
    "b_W": (_H * _C / (_K * (5 + sp.LambertW(-5 * sp.exp(-5)))), _d(0, 1, 0, 0, 1),
            f"constante de Wien do deslocamento do comprimento de onda ({_FONTE_SI}, com a função W de Lambert)"),
    "c_r1": (2 * sp.pi * _H * _C**2, _d(1, 4, -3), f"primeira constante de radiação, 2πhc² ({_FONTE_SI})"),
    "c_r2": (_H * _C / _K, _d(0, 1, 0, 0, 1), f"segunda constante de radiação, hc/k ({_FONTE_SI})"),
    "d_UA": (_UA, _d(comprimento=1), "unidade astronômica (exata, IAU 2012 B2)"),
    "d_al": (_C * _r("365.25") * 86400, _d(comprimento=1), "ano-luz, com o ano juliano (exata, IAU)"),
    "d_pc": (_UA * 648000 / sp.pi, _d(comprimento=1), "parsec, UA·648000/π (exata, IAU 2015 B2)"),
    "R_Terra": (_r("6.3781e6"), _d(comprimento=1), "raio equatorial nominal da Terra (IAU 2015 B3)"),
    "M_Terra": (_r("3.986004e14") / _G, _d(massa=1),
                "massa da Terra, GM nominal dividido por G_N (IAU 2015 B3 e CODATA 2022)"),
    "R_Sol": (_r("6.957e8"), _d(comprimento=1), "raio nominal do Sol (IAU 2015 B3)"),
    "M_Sol": (_r("1.3271244e20") / _G, _d(massa=1),
              "massa do Sol, GM nominal dividido por G_N (IAU 2015 B3 e CODATA 2022)"),
    "ρ_agua": (sp.Integer(1000), _d(1, -3), "massa específica da água (convenção; a 4 °C é cerca de 999,97 kg/m³)"),
    "c_agua": (sp.Integer(4186), _CALOR_ESPECIFICO, "calor específico da água (convenção, perto de 15 °C)"),
    "ρ_ar": (_r("1.225"), _d(1, -3), "massa específica do ar ao nível do mar a 15 °C (convenção, ISO 2533)"),
    "c_ar": (sp.Integer(1005), _CALOR_ESPECIFICO,
             "calor específico do ar a pressão constante (convenção, perto de 300 K)"),
    "R_ar": (_r("287.05287"), _CALOR_ESPECIFICO, "constante do ar seco, R/M (convenção, ISO 2533)"),
}

# Auditoria, achado 20: a incerteza padrão das constantes medidas, em SI (CODATA 2022, NIST, tabela "allascii",
# coluna "Uncertainty", conferida na tabela publicada). Só informa: a conta usa o valor central, como antes.
INCERTEZA_PADRAO = {
    "G_N": _r("0.00015e-11"),
    "ε_0": _r("0.0000000014e-12"),
    "μ_0": _r("0.00000000020e-6"),
    "Z_0": _r("0.000000059"),
    "m_e": _r("0.0000000028e-31"),
    "m_p": _r("0.00000000052e-27"),
    "m_n": _r("0.00000000085e-27"),
    "m_u": _r("0.00000000052e-27"),
    "a_0": _r("0.00000000082e-11"),
    "α_f": _r("0.0000000011e-3"),
    "m_μ": _r("0.000000042e-28"),
    "m_d": _r("0.0000000010e-27"),
    "m_α": _r("0.0000000021e-27"),
    "r_e": _r("0.0000000013e-15"),
    "λ_C": _r("0.00000000076e-12"),
    "R_inf": _r("0.000012"),
    "E_h": _r("0.0000000000048e-18"),
    "μ_B": _r("0.0000000029e-24"),
    "μ_N": _r("0.0000000016e-27"),
    "q_me": _r("0.00000000055e11"),
}
# massas da Terra e do Sol: GM nominal (exato) dividido por G_N, com a incerteza relativa de G_N
for _nome in ("M_Terra", "M_Sol"):
    INCERTEZA_PADRAO[_nome] = CONSTANTES_FISICAS[_nome][0] * INCERTEZA_PADRAO["G_N"] / _G
del _nome


def natureza_da_constante(nome: str) -> str:
    """"medida" (tem incerteza padrão), "exata" (definição do SI ou convenção internacional exata), "nominal" (valor
    fixado pela IAU) ou "convenção" (valor de costume, não constante da natureza). Só informa; a conta não muda."""
    nome = normalizar(nome)
    if nome in INCERTEZA_PADRAO:
        return "medida"
    descricao = CONSTANTES_FISICAS[nome][2]
    if "convenção" in descricao:
        return "convenção"
    if "exata" in descricao:
        return "exata"
    return "nominal"


def incerteza_relativa(nome: str) -> float | None:
    """A incerteza padrão dividida pelo valor central, para as constantes medidas; None para as outras."""
    nome = normalizar(nome)
    if nome not in INCERTEZA_PADRAO:
        return None
    return float(INCERTEZA_PADRAO[nome] / abs(CONSTANTES_FISICAS[nome][0]))


# unidade em que o quadro de constantes mostra cada uma (as outras saem na unidade de nome_por_dimensao)
CONSTANTES_UNIDADE_QUADRO = {
    "h_P": "J*s", "ħ": "J*s",
    "G_N": "m^3/(kg*s^2)",
    "ε_0": "F/m",
    "μ_0": "H/m",
    "k_B": "J/K",
    "R_u": "J/(mol*K)",
    "F_a": "C/mol",
    "σ_SB": "W/(m^2*K^4)",
    "N_A": "1/mol",
    "K_J": "Hz/V",
    "G_q": "S",
    "R_inf": "1/m",
    "E_h": "J", "E_eV": "J",
    "μ_B": "J/T", "μ_N": "J/T",
    "q_me": "C/kg",
    "V_m0": "m^3/mol",
    "n_L": "1/m^3",
    "b_W": "m*K", "c_r2": "m*K",
    "c_r1": "W*m^2",
    "ρ_agua": "kg/m^3", "ρ_ar": "kg/m^3",
    "c_agua": "J/(kg*K)", "c_ar": "J/(kg*K)", "R_ar": "J/(kg*K)",
}

CONSTANTES_AREAS = {
    diz("constantes.area.fisica_universal", "Física universal"): ["c_0", "h_P", "ħ", "G_N"],
    diz("constantes.area.eletromagnetismo", "Eletromagnetismo"): ["q_e", "ε_0", "μ_0", "Z_0", "Φ_0", "R_K", "K_J", "G_q"],
    diz("constantes.area.atomicas_nucleares", "Atômicas e nucleares"): ["m_e", "m_p", "m_n", "m_u", "m_μ", "m_d", "m_α", "a_0", "r_e", "λ_C", "α_f", "R_inf",
                             "E_h", "μ_B", "μ_N", "q_me", "E_eV"],
    diz("constantes.area.fisico_quimicas", "Físico-químicas"): ["N_A", "k_B", "R_u", "F_a", "V_m0", "n_L"],
    diz("constantes.area.radiacao_termica", "Radiação térmica"): ["σ_SB", "b_W", "c_r1", "c_r2"],
    diz("constantes.area.terra_engenharia", "Terra e engenharia"): ["g_n", "p_atm", "T_0"],
    diz("constantes.area.astronomia", "Astronomia"): ["d_UA", "d_al", "d_pc", "R_Terra", "M_Terra", "R_Sol", "M_Sol"],
    diz("constantes.area.agua_ar_convencoes", "Água e ar (convenções)"): ["ρ_agua", "c_agua", "ρ_ar", "c_ar", "R_ar"],
}


# ---------------------------------------------------------------------------------------------------------------
# Nomes, leitura das unidades e conversão
# ---------------------------------------------------------------------------------------------------------------

_GRAFIAS = (
    ("µ", "μ"),  # sinal de micro -> letra grega mi
    ("Ω", "Ω"),  # símbolo de ohm -> letra grega ômega
    ("ohm", "Ω"),
)


def normalizar(nome: str) -> str:
    """O nome na grafia das tabelas: µ vira μ e ohm (por extenso ou no símbolo próprio) vira Ω."""
    for de, para in _GRAFIAS:
        nome = nome.replace(de, para)
    return nome


def resolver(nome: str):
    """Nome de unidade -> (fator para o SI, dimensão). O nome inteiro da tabela vence; senão, um prefixo de uma letra
    seguido de unidade que aceita prefixo."""
    nome = normalizar(nome)
    if nome in UNIDADES:
        fator, dims, _ = UNIDADES[nome]
        return fator, dims
    prefixo, resto = nome[:1], nome[1:]
    if prefixo in PREFIXOS and resto in UNIDADES and UNIDADES[resto][2]:
        fator, dims, _ = UNIDADES[resto]
        return PREFIXOS[prefixo] * fator, dims
    raise ErroDeUnidade(diz("unidades.unidade_desconhecida", f"unidade desconhecida: {nome}", nome=nome))


def constante(nome: str) -> Grandeza | None:
    """A constante física com esse nome, ou None."""
    achada = CONSTANTES_FISICAS.get(normalizar(nome))
    if achada is None:
        return None
    valor, dims, _descricao = achada
    return Grandeza(valor, dims)


def _escala_do_no(no) -> str | None:
    """'°C' ou '°F' quando o nó é só o nome de uma das escalas."""
    from .linear import Nome
    if isinstance(no, Nome):
        nome = normalizar(no.nome)
        if nome in TEMPERATURAS:
            return nome
    return None


def _expoente_da_unidade(no) -> sp.Rational:
    """O expoente escrito numa unidade, como fração exata."""
    from .linear import Numero, Operacao, Oposto, Parenteses
    if isinstance(no, Numero):
        return sp.Rational(no.valor.numerator, no.valor.denominator)
    if isinstance(no, Oposto):
        return -_expoente_da_unidade(no.arg)
    if isinstance(no, Parenteses):
        return _expoente_da_unidade(no.expr)
    if isinstance(no, Operacao) and no.op == "/":
        return _expoente_da_unidade(no.esq) / _expoente_da_unidade(no.dir)
    raise ErroDeUnidade(diz("unidades.expoente_unidade_numero", "o expoente de uma unidade é um número. Se a barra ou o ponto entrou no expoente, apague, saia dele com a seta → do teclado e digite de novo: em [m^2/s], a seta vem depois do 2"))


def tem_celsius(no) -> bool:
    from .linear import Nome, Operacao, Parenteses
    if isinstance(no, Nome):
        return normalizar(no.nome) == "°C"
    if isinstance(no, Parenteses):
        return tem_celsius(no.expr)
    return isinstance(no, Operacao) and (tem_celsius(no.esq) or tem_celsius(no.dir))


def avaliar_unidade(no, dentro=False):
    """Árvore de uma unidade composta (linear.ler_unidade) -> (fator, dimensão). Dentro dela, o °C é uma variação, como no livro: J/(g·°C) vale o mesmo que J/(g·K)."""
    from .linear import Nome, Numero, Operacao, Parenteses
    if isinstance(no, Nome):
        nome = normalizar(no.nome)
        if nome == "°C" and dentro:
            return sp.Integer(1), _TEMPERATURA
        if nome in TEMPERATURAS:
            raise ErroDeUnidade(diz("unidades.so_pode_aparecer_sozinho_numa", f"{no.nome} só pode aparecer sozinho; numa unidade composta use K ou Δ{no.nome}", nome=no.nome))
        return resolver(no.nome)
    if isinstance(no, Numero) and no.valor == 1:
        return sp.Integer(1), SEM
    if isinstance(no, Parenteses):
        return avaliar_unidade(no.expr, dentro)
    if isinstance(no, Operacao):
        if not dentro:
            fator, dims = avaliar_unidade(no, True)
            if dims == _TEMPERATURA and tem_celsius(no):  # °C^1 e %*°C: seria temperatura ou variação?
                raise ErroDeUnidade(diz("unidades.so_pode_aparecer_sozinho_variacao", "°C só pode aparecer sozinho; para uma variação de temperatura use K ou Δ°C"))
            return fator, dims
        if no.op in ("*", "/"):
            fa, da = avaliar_unidade(no.esq, True)
            fb, db = avaliar_unidade(no.dir, True)
            if no.op == "*":
                return fa * fb, _soma(da, db)
            return fa / fb, _diferenca(da, db)
        if no.op == "^":
            fator, dims = avaliar_unidade(no.esq, True)
            k = _expoente_da_unidade(no.dir)
            return fator**k, _vezes(dims, k)
    raise ErroDeUnidade(diz("unidades.unidade_escrita_jeito_entendi", "unidade escrita de um jeito que não entendi"))


def grandeza_da_unidade(no) -> Grandeza:
    """Quanto vale "1 dessa unidade". Para °C e °F sozinhos, a marca de temperatura absoluta (o número vem depois)."""
    escala = _escala_do_no(no)
    if escala is not None:
        return Grandeza(sp.Integer(1), _TEMPERATURA, True, escala)
    fator, dims = avaliar_unidade(no)
    return Grandeza(fator, dims, papel=_papel(no, dims))


def _papel(no, dims) -> str | None:
    """O que a unidade escrita diz além da dimensão (ver Grandeza)."""
    if dims not in (_TEMPERATURA, _POR_SEGUNDO, _POTENCIA):
        return None
    nomes, pilha = [], [no]
    while pilha:
        n = pilha.pop()
        if hasattr(n, "nome"):
            nomes.append(normalizar(n.nome))
        pilha += [x for x in (getattr(n, "esq", None), getattr(n, "dir", None), getattr(n, "arg", None)) if x is not None]
    if dims == _TEMPERATURA:
        return VARIACAO if any(n.startswith("Δ") for n in nomes) else KELVIN
    if dims == _POR_SEGUNDO:
        return ANGULAR if any(n.endswith("rad") or n == "°" for n in nomes) else HERTZ if any(n.endswith("Hz") for n in nomes) else None
    if len(nomes) != 1:
        return None  # J/s, V*A
    return REATIVA if nomes[0].endswith("var") else APARENTE if nomes[0].endswith("VA") else ATIVA


def comparaveis(a: Grandeza, b: Grandeza) -> frozenset:
    """Antes de comparar (ou de escolher o maior): 60 °C de diferença contra 50 [°C] compararia 60 K com 323,15 K. A diferença certa é recusada; a que
    pode ser diferença ou temperatura (P/(h*A), P*V/(n*R)) é comparada em kelvin, como sempre, com aviso. Devolve os avisos."""
    if a.dims == b.dims == _POR_SEGUNDO and {a.papel, b.papel} == {HERTZ, ANGULAR}:
        raise ErroDeUnidade(CICLO_E_RADIANO)
    if a.absoluta == b.absoluta or a.dims != b.dims:
        return frozenset()
    abs_, outra = (a, b) if a.absoluta else (b, a)
    if outra.papel == VARIACAO:
        escala = abs_.escala or "°C"
        raise ErroDeUnidade(diz("unidades.diferenca_e_temperatura", f"diferença de temperatura e temperatura em {escala} não se comparam: escreva o limite em [Δ{escala}] ou [K], como em T1 - T2 > 50 [Δ{escala}]", escala=escala))
    return frozenset() if outra.papel in (KELVIN, VARIAVEL) else frozenset((AVISO_COMPARADA,))


def medida(valor: Grandeza, no_unidade) -> Grandeza:
    """O número escrito com a unidade: `20 [°C]`, `4,7 [kΩ]`."""
    escala = _escala_do_no(no_unidade)
    if escala is None:
        unidade = grandeza_da_unidade(no_unidade)
        return replace(valor * unidade, papel=unidade.papel)
    if not valor.sem_dimensao:
        raise ErroDeUnidade(diz("unidades.temperatura_numero_vem_sem_unidade", "temperatura: o número vem sem unidade antes de °C ou °F"))
    fator, deslocamento = TEMPERATURAS[escala]
    return Grandeza(fator * valor.valor + deslocamento, _TEMPERATURA, True, escala, valor.avisos)


def _na_escala(q: Grandeza, escala: str):
    fator, deslocamento = TEMPERATURAS[escala]
    return (q.valor - deslocamento) / fator


def valor_na_unidade(q: Grandeza, unidade: str | None):
    """(valor, texto da unidade) para mostrar `q`: na unidade pedida ou, sem pedido, em SI (ou na escala em que a
    temperatura absoluta foi escrita)."""
    if unidade is None:
        if q.absoluta and q.escala in TEMPERATURAS:
            return _na_escala(q, q.escala), q.escala
        return q.valor, nome_por_dimensao(q.dims)
    pedida = normalizar(unidade)
    if pedida in TEMPERATURAS:
        if q.dims != _TEMPERATURA:
            raise ErroDeUnidade(diz("unidades.nao_unidade_pedida_combina_resultado", f"a unidade pedida ({pedida}) não combina com o resultado ({_rotulo(q.dims)})", pedida=pedida, dims=_rotulo(q.dims)))
        if not q.absoluta:
            # (T1 + T2)/2, T·1,1 e T := 300 [K]: em kelvin não se sabe se o que saiu é temperatura ou diferença, e a mensagem dá as duas saídas
            raise ErroDeUnidade(diz("unidades.conta_passou_kelvin_resultado_temperatura", f"esta conta passou para kelvin. Se o resultado é uma temperatura, subtraia 0 [{pedida}] e peça em [Δ{pedida}]: T - 0 [{pedida}] = [Δ{pedida}]. Se é uma diferença, peça em [Δ{pedida}]", pedida=pedida))
        return _na_escala(q, pedida), pedida
    from .linear import ler_unidade
    no = ler_unidade(pedida)
    fator, dims = avaliar_unidade(no)
    if dims != q.dims:
        raise ErroDeUnidade(diz("unidades.nao_unidade_pedida_combina_resultado", f"a unidade pedida ({pedida}) não combina com o resultado ({_rotulo(q.dims)})", pedida=pedida, dims=_rotulo(q.dims)))
    if dims == _POR_SEGUNDO and {q.papel, _papel(no, dims)} == {HERTZ, ANGULAR}:
        raise ErroDeUnidade(CICLO_E_RADIANO)
    return q.valor / fator, pedida


# ---------------------------------------------------------------------------------------------------------------
# Nome da unidade do resultado
# ---------------------------------------------------------------------------------------------------------------

# dimensões que têm nome próprio no resultado (Hz, Bq, Gy, Sv, lm, lx e kat ficam de fora de propósito)
_NOME_DIRETO = {
    SEM: "",
    _d(massa=1): "kg",
    _d(comprimento=1): "m",
    _d(tempo=1): "s",
    _d(corrente=1): "A",
    _TEMPERATURA: "K",
    _d(luz=1): "cd",
    _d(quantidade=1): "mol",
    _d(comprimento=2): "m^2",
    _VOLUME: "m^3",
    _FORCA: "N",
    _ENERGIA: "J",
    _POTENCIA: "W",
    _PRESSAO: "Pa",
    _CARGA: "C",
    _d(-1, -2, 4, 2): "F",
    _d(1, 2, -3, -1): "V",
    _d(1, 2, -3, -2): "Ω",
    _d(1, 2, -2, -2): "H",
    _d(-1, -2, 3, 2): "S",
    _d(1, 2, -2, -1): "Wb",
    _d(1, 0, -2, -1): "T",
}

# unidades com nome que podem compor o resultado, na ordem de preferência
_COMPONIVEIS = [(nome, UNIDADES[nome][1]) for nome in ("N", "J", "W", "Pa", "V", "Ω", "C", "F", "H", "S", "Wb", "T")]


def _complicada(dims) -> bool:
    """Vale tentar um nome composto? Só quando as bases dariam um nome comprido."""
    nao_nulos = sum(1 for x in dims if x != 0)
    return nao_nulos >= 4 or sum(abs(x) for x in dims) >= 5


def _uma_base(dims):
    """(nome da base, expoente) quando a dimensão é uma base só; senão None."""
    posicoes = [k for k, x in enumerate(dims) if x != 0]
    if len(posicoes) != 1:
        return None
    k = posicoes[0]
    return _BASES[k], dims[k]


def _nome_composto(dims) -> str | None:
    for nome, d in _COMPONIVEIS:  # a) potência de uma unidade com nome
        for k in (2, 3):
            if _vezes(d, k) == dims:
                return f"{nome}^{k}"
    for passo in (1, 2):  # b) unidade com nome vezes (ou dividida por) uma base, primeiro com ±1, depois com ±2
        for nome, d in _COMPONIVEIS:
            sobra = _uma_base(_diferenca(dims, d))
            if sobra is None or abs(sobra[1]) != passo:
                continue
            base, e = sobra
            sinal = "*" if e > 0 else "/"
            return f"{nome}{sinal}{base}" + (f"^{passo}" if passo > 1 else "")
    for (n1, d1), (n2, d2) in combinations(_COMPONIVEIS, 2):  # c) produto de duas unidades com nome
        if _soma(d1, d2) == dims:
            return f"{n1}*{n2}"
    return None


def _nome_pelas_bases(dims) -> str:
    cima, baixo = [], []
    for base, e in zip(_BASES, dims):
        if e == 0:
            continue
        lado, e = (cima, e) if e > 0 else (baixo, -e)
        lado.append(base if e == 1 else f"{base}^{_expoente(e)}")
    texto = "*".join(cima) or "1"
    if len(baixo) == 1:
        texto += "/" + baixo[0]
    elif baixo:
        texto += "/(" + "*".join(baixo) + ")"
    return texto


def nome_por_dimensao(dims) -> str:
    """Texto linear da unidade SI do resultado (vazio quando não há dimensão)."""
    dims = tuple(sp.Rational(x) for x in dims)
    if dims in _NOME_DIRETO:
        return _NOME_DIRETO[dims]
    if _complicada(dims):
        composto = _nome_composto(dims)
        if composto is not None:
            return composto
    return _nome_pelas_bases(dims)
