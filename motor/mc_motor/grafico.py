# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Gráfico 2D: curvas de funções e pontos, com unidades nos eixos, escala linear ou logarítmica.

O bloco `grafico` traz linhas `chave: valor` (docs/FORMATO.md). O motor calcula os pontos na ordem da folha (usa o
que foi definido acima do gráfico) e a janela só desenha. Os pontos de uma curva são `de + k·(até − de)/(n − 1)`,
com o passo exato (achado A4 do EP: somar o passo repetidas vezes perde ou ganha o último ponto).

    variavel: R_2
    de: 1 [kΩ]
    ate: 10 [kΩ]
    pontos: 101
    curva: V_e * R_2 / (R_1 + R_2)
    ponto: 2 [kΩ]; 3 [V]
    unidade_x: kΩ
    unidade_y: V
    escala_x: linear
    escala_y: log
    titulo: Tensão de saída

eixos e estilo. Limites e rótulos dos eixos, grade, e o estilo de cada curva ou dos pontos
numa linha logo abaixo dela (vale para a última `curva` ou para os `ponto`):

    x_min: 0          x_max: 10        y_min: -1        y_max: 1     (números, na unidade do eixo)
    rotulo_x: Tempo   rotulo_y: Tensão                                 (texto; sem ele, o nome da variável)
    grade: sim | nao
    cor: #c00000 | azul | vermelho | verde | preto | laranja | roxo | cinza
    traco: continuo | tracejado | pontilhado
    espessura: 0,5 a 6
    marcador: nenhum | circulo | quadrado | triangulo

legenda. Uma linha `nome: texto` logo abaixo da `curva` ou do `ponto` dá o nome da série;
ele volta em `legenda` na série, e a janela desenha a caixa da legenda quando há um nome ou mais.

outros tipos de traço, cada um numa linha, com o mesmo estilo e a mesma legenda:

    curva: (2 * cos(t); 2 * sin(t))   paramétrico: x(t) e y(t) na variavel, de `de` até `ate`
    polar: 1 + cos(θ)                 polar: r(θ); x = r·cos θ, y = r·sin θ; sem de e ate, uma volta inteira; número
                                      sem unidade em de e ate conta na unidade de ângulo da folha (grau ou radiano)
    pontos: vx; vy                    por vetores (ou faixas) do mesmo tamanho; `pontos: 101` continua sendo o número
                                      de pontos das curvas
    variavel: x (sem de e ate)        com x definido acima como faixa (ou vetor): os pontos são os valores dele

O índice do estilo conta os traços na ordem em que aparecem (curva, polar e pontos com `;`).

Falta para a 1.0 (grupo a): uma variável por traço. Com duas linhas `variavel:` ou mais no bloco, a que vem logo
abaixo de uma `curva`, de um `polar` ou de uma `curva3d` (no meio do estilo dela, se houver) vale só para ela, e os
`de` e `ate` logo abaixo dessa variável também. Com uma linha `variavel:` só, ela vale para o gráfico todo, esteja
onde estiver (os arquivos de antes continuam iguais).

    variavel: x      de: 0     ate: 5                o gráfico todo
    curva: x^2
    polar: 1 + cos(θ)
    variavel: θ                                      só para o polar (sem de e ate, uma volta inteira)
    curva: (cos(t); sin(t))
    variavel: t      de: 0     ate: π                só para o paramétrico

gráfico 3D. Uma superfície z(x; y) em malha e curvas 3D paramétricas; não se
misturam com os traços 2D. A janela projeta e gira (o ângulo de vista fica na linha `vista`).

    superficie: x^2 + y^2             z(x; y), em malha de `malha` pontos em cada direção (2 a 80; 31 se faltar)
    variavel: x     de: -2   ate: 2   o eixo x da malha
    variavel_y: y   de_y: -2 ate_y: 2 o eixo y da malha
    malha: 41 | 41; 21                o mesmo número nas duas direções, ou nx; ny
    curva3d: (cos(t); sin(t); t)      x(t), y(t) e z(t), em `pontos` pontos, de `de_t` até `ate_t` na `variavel_t`
                                      (sem superfície, valem variavel, de e ate)
    unidade_z: m    rotulo_z: Altura  o terceiro eixo, como o x e o y
    vista: 35; 25                     azimute e elevação, em graus (de fábrica, 35; 25)
    z_min: 0   z_max: 4               cortam a superfície (e as curvas 3D) na altura; cada um sozinho vale
    x_min, x_max, y_min, y_max        também cortam no 3D, do mesmo jeito, e os eixos vão até eles
    escala_z: log                     escala logarítmica no eixo z (também escala_x e escala_y no 3D); valor menor
                                      ou igual a zero num eixo log dá erro (abaixo de um x_min, y_min ou z_min
                                      maior que zero, é corte)
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import sympy as sp

from .mensagens import INTEGRAL_NAO_EXISTE, diz, frase, tem
from .em_json import em_float
from . import linear as L
from . import unidades as U

MAX_PONTOS = 2000
MAX_CURVAS = 10
MAX_PONTOS_SOLTOS = 500
MAX_VETOR = 100_000  # o tamanho máximo da faixa
PONTOS_POLAR = 361  # sem `pontos:`, o polar usa um ponto por grau
CHAVES = ("titulo", "variavel", "de", "ate", "pontos", "curva", "polar", "ponto", "unidade_x", "unidade_y", "escala_x",
          "escala_y", "x_min", "x_max", "y_min", "y_max", "rotulo_x", "rotulo_y", "grade", "cor", "traco", "espessura",
          "marcador", "nome", "mesma_escala", "superficie", "curva3d", "variavel_y", "de_y", "ate_y", "variavel_t",
          "de_t", "ate_t", "malha", "unidade_z", "rotulo_z", "vista", "z_min", "z_max", "escala_z")
TIPOS = ("funcao", "parametrica", "polar", "vetores", "superficie", "curva3d")
TIPOS_3D = ("superficie", "curva3d")
MAX_MALHA = 80  # até 80 × 80 pontos na superfície (6400 contas, dentro do prazo de sempre)
MALHA_PADRAO = 31
VISTA_PADRAO = (35.0, 25.0)  # azimute e elevação, em graus
MAX_NOME = 80
CORES_NOMEADAS = {"azul": "#1f5f99", "vermelho": "#c0392b", "verde": "#2e7d32", "preto": "#1d1d1b", "laranja": "#d35400",
                  "roxo": "#8e44ad", "cinza": "#6a6a65"}
TRACOS = ("continuo", "tracejado", "pontilhado")
MARCADORES = ("nenhum", "circulo", "quadrado", "triangulo")


@dataclass
class Traco:
    """Um traço do gráfico: `funcao` (curva: y(x)), `parametrica` (curva: (x(t); y(t))), `polar` (polar: r(θ))
    ou `vetores` (pontos: vx; vy). `arvores` tem uma expressão (função, polar) ou duas (paramétrica, vetores)."""
    tipo: str
    texto: str
    arvores: tuple
    variavel: str | None = None  # falta 1.0: a variável só deste traço (linha `variavel:` logo abaixo dele)
    de: object = None
    ate: object = None


@dataclass
class Grafico:
    variavel: str | None = None
    de: object = None
    ate: object = None
    pontos: int = 101
    pontos_dado: bool = False                        # `pontos: n` escrito (sem ele, o polar usa 361)
    tracos: list = field(default_factory=list)      # Traco, na ordem do texto
    pontos_soltos: list = field(default_factory=list)  # (árvore x, árvore y)
    unidade_x: str | None = None
    unidade_y: str | None = None
    escala_x: str = "linear"
    escala_y: str = "linear"
    escala_z: str = "linear"  # só no 3D
    titulo: str = ""
    limites: dict = field(default_factory=dict)     # x_min, x_max, y_min, y_max (float, na unidade do eixo)
    rotulo_x: str = ""
    rotulo_y: str = ""
    grade: bool = True
    mesma_escala: bool | None = None  # sim, nao ou automático (sim com polar)
    # o 3D (o eixo y da malha, o parâmetro da curva 3D, a malha, o eixo z e a vista)
    variavel_y: str | None = None
    de_y: object = None
    ate_y: object = None
    variavel_t: str | None = None
    de_t: object = None
    ate_t: object = None
    malha: tuple = (MALHA_PADRAO, MALHA_PADRAO)
    unidade_z: str | None = None
    rotulo_z: str = ""
    vista: tuple = VISTA_PADRAO
    estilos: dict = field(default_factory=dict)     # índice do traço (ou "pontos") -> {cor, traco, espessura, ...}
    extras: dict = field(default_factory=dict)

    @property
    def tres_d(self) -> bool:
        return any(t.tipo in TIPOS_3D for t in self.tracos)

    @property
    def curvas(self) -> list:
        """As curvas y(x) (compatível com o gráfico de antes): (texto, árvore)."""
        return [(t.texto, t.arvores[0]) for t in self.tracos if t.tipo == "funcao"]


def _numero_do_texto(valor: str) -> float:
    try:
        v = float(valor.strip().replace(",", "."))
    except ValueError:
        raise L.ErroDeLeitura(diz("grafico.esperava_numero_use_virgula_ponto", "esperava um número (use vírgula ou ponto)")) from None
    if v != v or v in (float("inf"), float("-inf")):
        raise L.ErroDeLeitura(diz("grafico.esperava_numero_finito", "esperava um número finito"))
    return v


def partir_no_topo(valor: str, sep: str = ";") -> list[str]:
    """Parte o texto no `;` que não está dentro de parênteses, colchetes ou chaves (`[1; 2]; [3; 4]` dá dois)."""
    partes, nivel, atual = [], 0, []
    for c in valor:
        if c in "([{":
            nivel += 1
        elif c in ")]}":
            nivel -= 1
        if c == sep and nivel == 0:
            partes.append("".join(atual))
            atual = []
        else:
            atual.append(c)
    partes.append("".join(atual))
    return partes


def par_parametrico(valor: str) -> tuple[str, str] | None:
    """`(x(t); y(t))`: o parêntese de fora envolve tudo e tem um `;` no topo. Senão, None (é uma curva y(x))."""
    v = valor.strip()
    if not (v.startswith("(") and v.endswith(")")):
        return None
    nivel = 0
    for k, c in enumerate(v):
        if c in "([{":
            nivel += 1
        elif c in ")]}":
            nivel -= 1
            if nivel == 0 and k != len(v) - 1:
                return None  # (a) * (b): o primeiro parêntese fecha antes do fim
    partes = partir_no_topo(v[1:-1])
    return (partes[0], partes[1]) if len(partes) == 2 else None


def trio_parametrico(valor: str) -> tuple[str, str, str] | None:
    """`(x(t); y(t); z(t))`, um parêntese que envolve tudo, com dois `;` no topo. Senão, None."""
    v = valor.strip()
    if not (v.startswith("(") and v.endswith(")")):
        return None
    nivel = 0
    for k, c in enumerate(v):
        if c in "([{":
            nivel += 1
        elif c in ")]}":
            nivel -= 1
            if nivel == 0 and k != len(v) - 1:
                return None
    partes = partir_no_topo(v[1:-1])
    return (partes[0], partes[1], partes[2]) if len(partes) == 3 else None


def _nome_de_variavel(valor: str, o_que: str) -> str:
    no = L.ler_expressao_grafico(valor)
    if not isinstance(no, L.Nome):
        raise L.ErroDeLeitura(diz("grafico.nome", f"{o_que} é um nome", o_que=o_que))
    return no.nome


def _malha(valor: str) -> tuple[int, int]:
    partes = [p.strip() for p in valor.split(";")]
    try:
        ns = [int(p) for p in partes]
    except ValueError:
        raise L.ErroDeLeitura(diz("grafico.malha_numero_2_nx_ny", f"malha: um número de 2 a {MAX_MALHA}, ou nx; ny", MAX_MALHA=MAX_MALHA)) from None
    if len(ns) == 1:
        ns = ns * 2
    if len(ns) != 2 or not all(2 <= n <= MAX_MALHA for n in ns):
        raise L.ErroDeLeitura(diz("grafico.malha_2_pontos_cada_direcao", f"malha: de 2 a {MAX_MALHA} pontos em cada direção (nx; ny)", MAX_MALHA=MAX_MALHA))
    return ns[0], ns[1]


def _vista(valor: str) -> tuple[float, float]:
    partes = valor.split(";")
    if len(partes) != 2:
        raise L.ErroDeLeitura(diz("grafico.vista_azimute_elevacao_graus_exemplo", "vista: azimute; elevação, em graus (por exemplo 35; 25)"))
    az, el = (_numero_do_texto(p) for p in partes)
    if not -90 <= el <= 90:
        raise L.ErroDeLeitura(diz("grafico.vista_elevacao_vai_90_90", "vista: a elevação vai de -90 a 90 graus"))
    az = (az + 180) % 360 - 180  # o azimute dá a volta: 370 é 10
    return az, el


def _estilo(chave: str, valor: str):
    if chave == "cor":
        v = valor.strip().lower()
        if v in CORES_NOMEADAS:
            return CORES_NOMEADAS[v]
        if len(v) == 7 and v[0] == "#" and all(c in "0123456789abcdef" for c in v[1:]):
            return v
        raise L.ErroDeLeitura(diz("grafico.cor_rrggbb", "cor: #rrggbb ou " + ", ".join(CORES_NOMEADAS), CORES_NOMEADAS=', '.join(CORES_NOMEADAS)))
    if chave == "traco":
        if valor not in TRACOS:
            raise L.ErroDeLeitura(diz("grafico.traco", "traço: " + ", ".join(TRACOS), TRACOS=', '.join(TRACOS)))
        return valor
    if chave == "marcador":
        if valor not in MARCADORES:
            raise L.ErroDeLeitura(diz("grafico.marcador", "marcador: " + ", ".join(MARCADORES), MARCADORES=', '.join(MARCADORES)))
        return valor
    v = _numero_do_texto(valor)
    if not 0.5 <= v <= 6:
        raise L.ErroDeLeitura(diz("grafico.espessura_0_5_6", "espessura: de 0,5 a 6"))
    return v


def _novo_traco(g: Grafico, traco: Traco) -> int:
    if len(g.tracos) >= MAX_CURVAS:
        raise L.ErroDeLeitura(diz("grafico.maximo_curvas", f"no máximo {MAX_CURVAS} curvas", MAX_CURVAS=MAX_CURVAS))
    g.tracos.append(traco)
    return len(g.tracos) - 1


CHAVES_DO_BLOCO = ("cor", "traco", "espessura", "marcador", "nome")  # o estilo logo abaixo de um traço
TIPOS_COM_VARIAVEL = ("funcao", "parametrica", "polar", "curva3d")


def _variavel_local(g: Grafico, bloco, chave: str, valor: str, varias: bool) -> bool:
    """Falta 1.0: a linha é a `variavel` (ou o `de`, o `ate` logo abaixo dela) só do traço do bloco? Só quando o
    gráfico tem duas linhas `variavel:` ou mais; com uma só, ela é do gráfico todo, como antes."""
    if not isinstance(bloco, int) or not varias:
        return False
    traco = g.tracos[bloco]
    if traco.tipo not in TIPOS_COM_VARIAVEL:
        return False  # abaixo da superfície e dos vetores, a variavel é a do gráfico (o eixo x da malha)
    if chave == "variavel":
        traco.variavel = _nome_de_variavel(valor, diz("grafico.variavel_traco", "a variável do traço"))
        return True
    if chave in ("de", "ate") and traco.variavel is not None:
        setattr(traco, chave, L.ler_expressao_grafico(valor))
        return True
    return False


def ler_grafico(texto: str) -> Grafico:
    g = Grafico()
    ultimo = None  # a quem vale o estilo: índice do último traço, ou "pontos"
    bloco = None  # o traço cujo bloco (o estilo e a variável dele, logo abaixo) continua nesta linha
    varias = sum(1 for linha in texto.split("\n") if linha.partition(":")[0].strip() == "variavel") > 1
    for n, linha in enumerate(texto.split("\n"), 1):
        if not linha.strip():
            continue
        chave, sep, valor = linha.partition(":")
        chave, valor = chave.strip(), valor.strip()
        if not sep:
            raise L.ErroDeLeitura(diz("grafico.grafico_linha_esperava_chave_valor", f"gráfico, linha {n}: esperava 'chave: valor'", n=n))
        try:
            if _variavel_local(g, bloco, chave, valor, varias):
                continue
            if chave not in CHAVES_DO_BLOCO:
                bloco = None
            if chave == "variavel":
                no = L.ler_expressao_grafico(valor)
                if not isinstance(no, L.Nome):
                    raise L.ErroDeLeitura(diz("grafico.variavel_eixo_nome", "a variável do eixo x é um nome"))
                g.variavel = no.nome
            elif chave in ("de", "ate", "de_y", "ate_y", "de_t", "ate_t"):
                setattr(g, chave, L.ler_expressao_grafico(valor))
            elif chave in ("variavel_y", "variavel_t"):
                setattr(g, chave, _nome_de_variavel(valor, diz("grafico.variavel_eixo", "a variável do eixo y") if chave == "variavel_y" else
                                                    diz("grafico.parametro_curva_3", "o parâmetro da curva 3D")))
            elif chave == "superficie":  # z(x; y)
                if any(t.tipo == "superficie" for t in g.tracos):
                    raise L.ErroDeLeitura(diz("grafico.grafico_superficie_so", "o gráfico tem uma superfície só"))
                ultimo = bloco = _novo_traco(g, Traco("superficie", valor, (L.ler_expressao_grafico(valor),)))
            elif chave == "curva3d":  # (x(t); y(t); z(t))
                trio = trio_parametrico(valor)
                if trio is None:
                    raise L.ErroDeLeitura(diz("grafico.curva3d_tres_expressoes_entre_parenteses", "curva3d: (x(t); y(t); z(t)), três expressões entre parênteses"))
                ultimo = bloco = _novo_traco(g, Traco("curva3d", valor, tuple(L.ler_expressao_grafico(p) for p in trio)))
            elif chave == "malha":
                g.malha = _malha(valor)
            elif chave == "vista":
                g.vista = _vista(valor)
            elif chave == "rotulo_z":
                g.rotulo_z = valor[:120]
            elif chave == "pontos" and len(partir_no_topo(valor)) > 1:
                partes = partir_no_topo(valor)  # pontos: vx; vy
                if len(partes) != 2:
                    raise L.ErroDeLeitura(diz("grafico.pontos_vx_vy_dois_vetores", "pontos: vx; vy (dois vetores ou faixas do mesmo tamanho)"))
                ultimo = bloco = _novo_traco(g, Traco("vetores", valor, (L.ler_expressao_grafico(partes[0]),
                                                                  L.ler_expressao_grafico(partes[1]))))
            elif chave == "pontos":
                try:
                    g.pontos = int(valor)
                except ValueError:
                    raise L.ErroDeLeitura(diz("grafico.pontos_2_vx_vy", f"pontos: de 2 a {MAX_PONTOS}, ou vx; vy", MAX_PONTOS=MAX_PONTOS)) from None
                g.pontos_dado = True
                if not 2 <= g.pontos <= MAX_PONTOS:
                    raise L.ErroDeLeitura(diz("grafico.pontos_2", f"pontos: de 2 a {MAX_PONTOS}", MAX_PONTOS=MAX_PONTOS))
            elif chave == "curva":
                par = par_parametrico(valor)
                if par is not None:  # curva: (x(t); y(t))
                    traco = Traco("parametrica", valor, (L.ler_expressao_grafico(par[0]), L.ler_expressao_grafico(par[1])))
                else:
                    traco = Traco("funcao", valor, (L.ler_expressao_grafico(valor),))
                ultimo = bloco = _novo_traco(g, traco)
            elif chave == "polar":  # polar: r(θ)
                ultimo = bloco = _novo_traco(g, Traco("polar", valor, (L.ler_expressao_grafico(valor),)))
            elif chave == "ponto":
                partes = valor.split(";")
                if len(partes) != 2:
                    raise L.ErroDeLeitura(diz("grafico.ponto_forma", "ponto: x; y"))
                if len(g.pontos_soltos) >= MAX_PONTOS_SOLTOS:
                    raise L.ErroDeLeitura(diz("grafico.maximo_pontos", f"no máximo {MAX_PONTOS_SOLTOS} pontos", MAX_PONTOS_SOLTOS=MAX_PONTOS_SOLTOS))
                g.pontos_soltos.append((L.ler_expressao_grafico(partes[0]), L.ler_expressao_grafico(partes[1])))
                ultimo = "pontos"
            elif chave in ("unidade_x", "unidade_y", "unidade_z"):
                L.ler_unidade(valor)
                setattr(g, chave, valor)
            elif chave in ("escala_x", "escala_y", "escala_z"):
                if valor not in ("linear", "log"):
                    raise L.ErroDeLeitura(diz("grafico.escala_linear_log", "escala: linear ou log"))
                setattr(g, chave, valor)
            elif chave == "titulo":
                g.titulo = valor[:200]
            elif chave in ("x_min", "x_max", "y_min", "y_max", "z_min", "z_max"):
                corpo = valor.strip().lstrip("-+")
                if corpo[:1].isdigit():
                    n, tamanho = L.numero_escrito(corpo)
                    valor = valor.replace(corpo, n + corpo[tamanho:])
                g.limites[chave] = _numero_do_texto(valor)
            elif chave in ("rotulo_x", "rotulo_y"):
                setattr(g, chave, valor[:120])
            elif chave == "grade":
                if valor not in ("sim", "nao", "não"):
                    raise L.ErroDeLeitura(diz("grafico.grade_sim", "grade: sim ou nao"))
                g.grade = valor == "sim"
            elif chave == "mesma_escala":
                if valor not in ("sim", "nao", "não"):
                    raise L.ErroDeLeitura(diz("grafico.mesma_escala_sim", "mesma_escala: sim ou nao"))
                g.mesma_escala = valor == "sim"
            elif chave in ("cor", "traco", "espessura", "marcador"):
                if ultimo is None:
                    raise L.ErroDeLeitura(diz("grafico.estilo_vem_logo_abaixo_curva", "o estilo vem logo abaixo de uma curva ou de um ponto"))
                g.estilos.setdefault(ultimo, {})[chave] = _estilo(chave, valor)
            elif chave == "nome":
                if ultimo is None:
                    raise L.ErroDeLeitura(diz("grafico.nome_vem_logo_abaixo_curva", "o nome vem logo abaixo de uma curva ou de um ponto"))
                if valor:
                    g.estilos.setdefault(ultimo, {})["legenda"] = valor[:MAX_NOME]
            else:
                g.extras[chave] = valor  # chave desconhecida: guardada, não usada
        except L.ErroDeLeitura as e:
            raise L.ErroDeLeitura(diz("grafico.grafico_linha", f"gráfico, linha {n} ({chave}): {e}", n=n, chave=chave, e=e)) from e
    if g.tres_d:
        return _conferir_3d(g)
    if g.escala_z != "linear" or "z_min" in g.limites or "z_max" in g.limites:
        raise L.ErroDeLeitura(diz("grafico.min_max_escala_grafico_3", "z_min, z_max e escala_z são do gráfico 3D (superficie ou curva3d)"))
    precisa_variavel = any(t.tipo in ("funcao", "parametrica") and t.variavel is None for t in g.tracos)
    if precisa_variavel and g.variavel is None:
        raise L.ErroDeLeitura(diz("grafico.grafico_curva_pede_variavel_ate", "gráfico de curva pede variavel, de e ate"))
    if (g.de is None) != (g.ate is None):
        raise L.ErroDeLeitura(diz("grafico.grafico_curva_pede_ate_dois", "gráfico de curva pede de e ate (os dois, ou nenhum com a variavel definida como faixa)"))
    for t in g.tracos:
        if (t.de is None) != (t.ate is None):
            raise L.ErroDeLeitura(diz("grafico.variavel_traco_pede_ate_dois", f"a variável {t.variavel} do traço {t.texto!r} pede de e ate (os dois, ou nenhum)", variavel=t.variavel, texto=repr(t.texto)))
    if not g.tracos and not g.pontos_soltos:
        raise L.ErroDeLeitura(diz("grafico.nao_grafico_curva_nem_ponto", "o gráfico não tem curva nem ponto"))
    for eixo in ("x", "y"):
        lo, hi = g.limites.get(f"{eixo}_min"), g.limites.get(f"{eixo}_{'max'}")
        if lo is not None and hi is not None and lo >= hi:
            raise L.ErroDeLeitura(diz("grafico.min_menor_max", f"{eixo}_min tem de ser menor que {eixo}_max", eixo=eixo))
        if getattr(g, f"escala_{eixo}") == "log" and any(v is not None and v <= 0 for v in (lo, hi)):
            raise L.ErroDeLeitura(diz("grafico.escala_logaritmica_eixo_pede_limites", f"escala logarítmica no eixo {eixo} pede limites maiores que zero", eixo=eixo))
    return g


def _conferir_3d(g: Grafico) -> Grafico:
    """o 3D não se mistura com os traços 2D; a superfície pede as duas variáveis com de e ate; a curva 3D, o
    parâmetro (variavel_t, ou a variavel quando não há superfície) com de e ate."""
    if any(t.tipo not in TIPOS_3D for t in g.tracos) or g.pontos_soltos:
        raise L.ErroDeLeitura(diz("grafico.grafico_3_superficie_curva3d_mistura", "o gráfico 3D (superficie e curva3d) não se mistura com curvas 2D nem com ponto"))
    for eixo in "xyz":  # os limites dos três eixos cortam no 3D (o z desde a prova do; o x e o y depois)
        lo, hi = g.limites.get(f"{eixo}_min"), g.limites.get(f"{eixo}_max")
        if lo is not None and hi is not None and lo >= hi:
            raise L.ErroDeLeitura(diz("grafico.min_menor_max", f"{eixo}_min tem de ser menor que {eixo}_max", eixo=eixo))
        if getattr(g, f"escala_{eixo}") == "log" and any(v is not None and v <= 0 for v in (lo, hi)):
            raise L.ErroDeLeitura(diz("grafico.escala_logaritmica_eixo_pede_min", f"escala logarítmica no eixo {eixo} pede {eixo}_min e {eixo}_max maiores que zero", eixo=eixo))
    if any(t.tipo == "superficie" for t in g.tracos):
        if g.variavel is None or g.variavel_y is None:
            raise L.ErroDeLeitura(diz("grafico.superficie_pede_variavel_variavel_cada", "a superfície pede variavel (x) e variavel_y (y), cada uma com de e ate"))
        if g.variavel == g.variavel_y:
            raise L.ErroDeLeitura(diz("grafico.superficie_pede_duas_variaveis_diferentes", "a superfície pede duas variáveis diferentes em variavel e variavel_y"))
        if None in (g.de, g.ate, g.de_y, g.ate_y):
            raise L.ErroDeLeitura(diz("grafico.superficie_pede_ate_eixo_ate", "a superfície pede de e ate (eixo x) e de_y e ate_y (eixo y)"))
    for traco in g.tracos:
        if traco.tipo != "curva3d":
            continue
        t, de, ate = _parametro_3d(g, traco)
        if t is None or de is None or ate is None:
            raise L.ErroDeLeitura(diz("grafico.curva3d_pede_parametro_ate_variavel", "a curva3d pede o parâmetro com de e ate (variavel_t, de_t e ate_t; sem superfície, "
                                  "variavel, de e ate; ou a variavel, o de e o ate logo abaixo dela)"))
    return g


def _parametro_3d(g: Grafico, traco: Traco | None = None) -> tuple:
    """O parâmetro da curva 3D: a variável só dela (logo abaixo, com o de e o ate dela, ou os do parâmetro de
    sempre); senão variavel_t, de_t e ate_t; sem eles e sem superfície, variavel, de e ate."""
    if traco is not None and traco.variavel is not None:
        if traco.de is not None:
            return traco.variavel, traco.de, traco.ate
        return (traco.variavel, *_parametro_3d(g)[1:])
    if g.variavel_t is not None or g.de_t is not None or g.ate_t is not None:
        return g.variavel_t, g.de_t, g.ate_t
    if any(t.tipo == "superficie" for t in g.tracos):
        return None, None, None
    return g.variavel, g.de, g.ate


def _numero(q: U.Grandeza, unidade: str | None, eixo: str) -> float | None:
    valor, _ = U.valor_na_unidade(q, unidade)
    v = sp.N(valor, 20)
    if not v.is_real or v.has(sp.zoo, sp.oo, sp.nan):
        return None
    return em_float(v) if v else 0.0


class _Temperaturas:
    """Os números de cada eixo e a escala em que cada temperatura saiu. Sem `unidade_`, a temperatura em °C dá o número em °C, e o eixo tem de dizer °C.
    Quando o eixo junta °C com K, ou com °F, nenhum dos dois nomes serve: `em_kelvin` refaz o gráfico com o eixo em K."""

    def __init__(self, g: Grafico):
        self.g = g
        self.vistas = {e: set() for e in "xyz"}
        self.fora = {e: set() for e in "xyz"}  # o que passou por cada eixo: "enorme" e "minimo" não cabem num float; "visto" é o que se desenha fora do zero
        self.pedida = any(getattr(g, f"unidade_{e}") in U.TEMPERATURAS for e in "xyz")  # aí a variável em °C segue como temperatura

    def numero(self, q: U.Grandeza, eixo: str) -> float | None:
        self.vistas[eixo].add(q.escala if q.absoluta else None)
        v, self.passou = _numero(q, getattr(self.g, f"unidade_{eixo}"), eixo), False
        if v:
            self.fora[eixo].add("visto")
        elif v is None and (n := sp.N(q.valor, 20)).is_real and n.is_finite:  # existe, e não coube no float
            minimo = abs(n) < 1
            self.fora[eixo].add("minimo" if minimo else "enorme")
            self.passou = not minimo
            v = 0.0 if minimo else None  # perto do que se desenha, ele é zero mesmo; `avisos` diz quando só há deles
        return v

    def avisos(self) -> list:
        """O que o desenho não mostra: o ponto que passa de 1,8·10^308 e o eixo em que todos são pequenos demais."""
        saida = []
        for e, vistos in self.fora.items():
            if "enorme" in vistos:
                saida.append(diz("grafico.valor_enorme", f"eixo {e}: há valor acima de 1,8·10^308, e o desenho não o alcança. Mude a unidade ou a faixa", eixo=e))
            if "minimo" in vistos and "visto" not in vistos:
                saida.append(diz("grafico.valor_minimo", f"eixo {e}: os valores são menores que 5·10^(-324), e o desenho os mostra em zero. Mude a unidade", eixo=e))
        return saida

    def em_kelvin(self) -> Grafico | None:
        misturados = {f"unidade_{e}": "K" for e, v in self.vistas.items() if len(v) > 1 and getattr(self.g, f"unidade_{e}") is None}
        return replace(self.g, **misturados) if misturados else None

    def unidade(self, eixo: str, dims) -> str:
        pedida, vistas = getattr(self.g, f"unidade_{eixo}"), self.vistas[eixo]
        if pedida or dims is None:
            return pedida or ""
        return next(iter(vistas)) or U.nome_por_dimensao(dims) if len(vistas) == 1 else U.nome_por_dimensao(dims)


def _entre(de: U.Grandeza, ate: U.Grandeza, valor, absoluta: bool) -> U.Grandeza:
    """Um valor da variável, de `de` até `ate`. Com os dois em °C ou °F e uma temperatura pedida num eixo, ele também é temperatura."""
    if absoluta and de.absoluta and ate.absoluta:
        return U.Grandeza(valor, de.dims, True, de.escala)
    # de 0 a 100 [°C], ou em [K], a variável é temperatura, e não diferença: T < 50 [°C] não tem o que avisar
    temperatura = all(q.absoluta or q.papel == U.KELVIN for q in (de, ate))
    return U.Grandeza(valor, de.dims, papel=U.KELVIN if temperatura else None)


def _tem_unidade(no) -> bool:
    """A expressão traz unidade ou grau escrito (`360 [°]`, `90°`)? Então o ângulo do polar já vem convertido."""
    if isinstance(no, (L.Medida, L.Unidade, L.Graus)):
        return True
    if isinstance(no, tuple):
        return any(_tem_unidade(x) for x in no)
    if hasattr(no, "__dataclass_fields__"):
        return any(_tem_unidade(getattr(no, c)) for c in no.__dataclass_fields__)
    return False


def _veio_com_unidade(no, amb, profundidade: int = 0) -> bool:
    """Falta 1.0: a expressão traz unidade ou grau, ela mesma ou na definição de um nome dela (`θ := 0 [°]..360 [°]`
    e depois `de: 0` e `variavel: θ`; ou `a := 90°` e `ate: a`)? Então o ângulo já vem convertido."""
    if _tem_unidade(no):
        return True
    if profundidade > 8:
        return False
    exprs = getattr(amb, "exprs", {})
    from .calculo import _nomes_em
    return any(n in exprs and _veio_com_unidade(exprs[n], amb, profundidade + 1) for n in _nomes_em(no, set()))


def _usa_pi(no, amb, profundidade: int = 0) -> bool:
    """π como radiano no polar: a expressão usa o π, ela mesma ou na definição de
    um nome dela (`ate: 2 * π`, `θ := 0; π / 2..2 * π`, `a := π` e `ate: 2 * a`)? Então o número sem unidade do ângulo
    do polar conta em radiano, qualquer que seja a unidade de ângulo da folha. Um `π` redefinido pela folha é um nome
    como outro."""
    exprs = getattr(amb, "exprs", {})
    if isinstance(no, L.Nome) and no.nome in ("π", "pi") and no.nome not in exprs:
        return True
    if isinstance(no, tuple):
        return any(_usa_pi(x, amb, profundidade) for x in no)
    if hasattr(no, "__dataclass_fields__") and not isinstance(no, L.Nome):
        if any(_usa_pi(getattr(no, c), amb, profundidade) for c in no.__dataclass_fields__):
            return True
    if profundidade > 8:
        return False
    from .calculo import _nomes_em
    return any(n in exprs and _usa_pi(exprs[n], amb, profundidade + 1) for n in _nomes_em(no, set()))


def _elementos(valor, o_que: str) -> list:
    """Os valores de um vetor, de uma faixa ou de um número solto, para os eixos."""
    from . import matrizes as M
    if isinstance(valor, M.Matriz):
        if not valor.vetor:
            raise U.ErroDeUnidade(diz("grafico.esperava_vetor_faixa_matriz", f"{o_que}: esperava um vetor (ou uma faixa), não uma matriz {valor.tamanho}", o_que=o_que, tamanho=valor.tamanho))
        return list(valor.elementos())
    return [valor]


class _Eixos:
    """Guarda a dimensão de cada eixo e reclama quando um traço não combina com os outros."""

    def __init__(self):
        self.x = self.y = None

    def conferir(self, dims_x, dims_y, o_que: str):
        if dims_x is not None:
            if self.x is None:
                self.x = dims_x
            elif dims_x != self.x:
                raise U.ErroDeUnidade(diz("grafico.unidade_eixo_combina_outros_tracos", f"{o_que}: a unidade do eixo x não combina com a dos outros traços", o_que=o_que))
        if dims_y is not None:
            if self.y is None:
                self.y = dims_y
            elif dims_y != self.y:
                raise U.ErroDeUnidade(diz("grafico.unidade_eixo_combina_outros_tracos_2", f"{o_que}: a unidade do eixo y não combina com a dos outros traços", o_que=o_que))


def _fonte(g: Grafico, traco: Traco) -> tuple:
    """A variável, o de e o ate de um traço: os dele (logo abaixo dele) ou os do gráfico. A variável só do traço sem
    de e ate usa os do gráfico; no polar, uma volta (ou a faixa)."""
    if traco.variavel is None:
        return g.variavel, g.de, g.ate
    if traco.de is not None or traco.tipo == "polar":
        return traco.variavel, traco.de, traco.ate
    return traco.variavel, g.de, g.ate


def _parametro(g: Grafico, fonte: tuple, avaliar, avaliar_bruto, amb, tipo: str, grau: bool, absoluta: bool = False) -> list:
    """Os valores da variável: de `de` até `ate` com o passo exato (escala log só na curva y(x) com escala_x log), ou os
    da faixa definida acima (sem de e ate). No polar sem de e ate, uma volta; o ângulo vai em radianos. `fonte` é a
    (variável, de, ate) do traço (_fonte)."""
    variavel, de_no, ate_no = fonte
    if de_no is None:
        valor = None
        if variavel is not None:
            try:
                valor = avaliar_bruto(L.Nome(variavel), amb, {})
            except Exception:
                valor = None
        from . import matrizes as M
        if isinstance(valor, M.Matriz) and valor.vetor:
            xs = list(valor.elementos())
            if len(xs) > MAX_VETOR:
                raise U.ErroDeUnidade(diz("grafico.faixa_grafico_passa_valores", f"a faixa do gráfico passa de {MAX_VETOR} valores", MAX_VETOR=MAX_VETOR))
            if tipo == "polar" and grau and not _veio_com_unidade(L.Nome(variavel), amb) \
                    and not _usa_pi(L.Nome(variavel), amb):
                xs = [U.Grandeza(q.valor * sp.pi / 180, q.dims) for q in xs]  # faixa em número: na unidade da folha
            return xs
        if tipo == "polar":
            n = g.pontos if g.pontos_dado else PONTOS_POLAR
            return [U.pura(2 * sp.pi * k / (n - 1)) for k in range(n)]
        raise U.ErroDeUnidade(diz("grafico.grafico_pede_ate_definida_acima", f"o gráfico pede de e ate, ou {variavel} definida acima como faixa (ou vetor)", variavel=variavel))
    de, ate = avaliar(de_no, amb, {}), avaliar(ate_no, amb, {})
    if de.dims != ate.dims:
        raise U.ErroDeUnidade(diz("grafico.ate_grafico_unidades_combinam", "de e ate do gráfico têm unidades que não combinam"))
    if tipo == "polar":
        if de.dims != U.SEM:
            raise U.ErroDeUnidade(diz("grafico.angulo_polar_unidade_use_rad", "o ângulo do polar não tem unidade (use ° ou rad, ou um número)"))
        # número sem unidade conta na unidade da folha; com π no de ou no ate, a faixa é em radiano (decisão de 14/12)
        if grau and not (_usa_pi(de_no, amb) or _usa_pi(ate_no, amb)):
            if not _veio_com_unidade(de_no, amb):
                de = U.Grandeza(de.valor * sp.pi / 180, de.dims)
            if not _veio_com_unidade(ate_no, amb):
                ate = U.Grandeza(ate.valor * sp.pi / 180, ate.dims)
    n = g.pontos if (g.pontos_dado or tipo != "polar") else PONTOS_POLAR
    log = tipo == "funcao" and g.escala_x == "log"
    if log and (sp.N(de.valor) <= 0 or sp.N(ate.valor) <= 0):
        raise U.ErroDeUnidade(diz("grafico.escala_logaritmica_eixo_pede_ate", "escala logarítmica no eixo x pede de e ate maiores que zero"))
    saida = []
    for k in range(n):
        if log:
            v = sp.exp(sp.log(de.valor) + k * (sp.log(ate.valor) - sp.log(de.valor)) / (n - 1))
        else:
            v = de.valor + k * (ate.valor - de.valor) / (n - 1)
        saida.append(_entre(de, ate, v, absoluta))
    return saida


# o começo da mensagem do motor e o que a tela mostra dentro do trecho vazio
_NAO_SE_CONFIRMA = diz("grafico.nao_integral_confirma", "a integral não se confirma")
PASSOU = diz("grafico.passou_do_desenho", "o valor passa de 1,8·10^308")
MOTIVOS = ((INTEGRAL_NAO_EXISTE, diz("grafico.nao_integral_existe", "a integral não existe")), (("calculo.expressao_cresce_depressa_demais*", "confirmar.nao_integral_confirma_neste_ponto"), _NAO_SE_CONFIRMA))


PAROU = diz("grafico.conta_parou", "a conta parou por um erro do programa. Escreva a expressão de outro jeito, e avise pelo menu Ajuda")


def _interna(falha, buraco) -> int:
    """1 se o ponto se perdeu por um erro do programa, e não por estar fora do domínio: o gráfico não pode sair vazio e calado."""
    return int(not isinstance(falha, (ArithmeticError, *buraco)) and not type(falha).__module__.startswith(__package__))


def _aviso_interno(traco, n: int):
    return diz("grafico.pontos_perdidos", f"{traco.texto}: em {n} ponto(s), {PAROU}", curva=traco.texto, n=n, motivo=PAROU)


def _com_argumentos(no, args: dict):
    """max(z), de f(z) := z/max(z), escrito com o argumento de f(2*x): max(2*x)."""
    if isinstance(no, L.Nome):
        novo = args.get(no.nome, no)
        return L.Parenteses(novo) if isinstance(novo, (L.Operacao, L.Oposto)) else novo
    if isinstance(no, tuple):
        return tuple(_com_argumentos(x, args) for x in no)
    if not hasattr(no, "__dataclass_fields__"):
        return no
    return replace(no, **{c: _com_argumentos(getattr(no, c), args) for c in no.__dataclass_fields__})


def _so_o_da_vez(arvores, amb, pontos: list) -> object | None:
    """max(x), media(x), sum(x) e norma(x) numa curva recebem o x de um ponto só, e x/max(x) saía sempre 1. O que se escreve assim é o maior da faixa: a curva é recusada, com a
    saída. max(x; 2) e max([x | 2]) comparam valores do mesmo ponto, e valem. `pontos`: alguns valores das variáveis, para saber se o argumento é um número só."""
    from . import calculo as C
    from .escrita import expr_linear

    def achar(no, amb, locais, letras, fundo=0):
        for n in C._nos(no):
            if not isinstance(n, L.Chamada) or not any(letras & C._nomes_em(a, set()) for a in n.args):
                continue
            definida = amb.nomes.get(n.nome, (None, None))[1]
            try:
                if isinstance(definida, C._Funcao):
                    if fundo < 20 and len(definida.params) == len(n.args):
                        dentro = {p for p, a in zip(definida.params, n.args) if letras & C._nomes_em(a, set())}
                        valores = {p: C.avaliar_grandeza(a, amb, locais) for p, a in zip(definida.params, n.args)}
                        if chamada := achar(definida.expr, definida.ambiente, valores, dentro, fundo + 1):
                            return _com_argumentos(chamada, dict(zip(definida.params, n.args)))
                elif C._junta_a_lista(n, amb, letras) and isinstance(C.avaliar_grandeza(n.args[0], amb, locais), U.Grandeza) and letras & C._nomes_em(n.args[0], set()):
                    return n
            except Exception:  # noqa: BLE001, S112 - o ponto está fora do domínio: quem responde é a própria curva
                continue
        return None

    for locais in pontos:
        for arvore in arvores:
            if chamada := achar(arvore, amb, locais, set(locais)):
                exemplo = expr_linear(chamada)
                return diz("grafico.so_o_da_vez", f"{exemplo}, na curva, usa só o valor de cada ponto, e não a faixa toda. Acima do gráfico, guarde o valor da faixa, M := {exemplo}, e use M na curva",
                           exemplo=exemplo)
    return None


def _alguns(ts: list) -> list:
    return [ts[k] for k in sorted({0, len(ts) // 2, len(ts) - 1})]


def calcular_grafico(g: Grafico, avaliar, amb, buraco: tuple = (), avaliar_bruto=None, opcoes: dict | None = None, avaliar_ponto=None
                     ) -> dict:
    """`avaliar(no, amb, locais)` é o avaliar_grandeza do motor, só com números; `avaliar_bruto` aceita também vetor e
    faixa (`pontos: vx; vy` e a variável de faixa); `amb`, os nomes definidos acima do gráfico; `opcoes`, as da
    região e da folha (o `angulo` do polar). Um erro de conta num ponto (`buraco`, como a divisão por zero) deixa um
    buraco na curva; um aviso (nome não definido) vale para a curva toda."""
    from .calculo import DominioIncerto
    avaliar_bruto, avaliar_ponto = avaliar_bruto or avaliar, avaliar_ponto or avaliar  # o ponto da curva passa pela decisão do `=` quando a integral pede
    if g.tres_d:
        return calcular_grafico_3d(g, avaliar, amb, buraco, avaliar_ponto)
    grau = (opcoes or {}).get("angulo", "grau") != "radiano"
    saida = {"tipo": "grafico", "titulo": g.titulo, "escala_x": g.escala_x, "escala_y": g.escala_y, "series": [],
             "avisos": []}
    eixos, temperaturas = _Eixos(), _Temperaturas(g)
    numero = temperaturas.numero
    falhas = (ZeroDivisionError, ArithmeticError, ValueError, TypeError, *buraco)
    parametros: dict = {}

    def valores(traco):
        tipo = traco.tipo
        fonte = _fonte(g, traco)
        chave = ("polar" if tipo == "polar" else "funcao" if tipo == "funcao" else "linear", fonte[0], id(fonte[1]),
                 id(fonte[2]))
        if chave not in parametros:
            parametros[chave] = _parametro(g, fonte, avaliar, avaliar_bruto, amb, tipo if tipo != "parametrica" else
                                           "linear", grau, temperaturas.pedida)
        return parametros[chave]

    for indice, traco in enumerate(g.tracos):
        xs, ys, erro, motivos = [], [], None, {}
        incerto, internas = False, 0
        if traco.tipo == "vetores":
            vx = _elementos(avaliar_bruto(traco.arvores[0], amb, {}), diz("grafico.pontos", "pontos (x)"))
            vy = _elementos(avaliar_bruto(traco.arvores[1], amb, {}), diz("grafico.pontos_3", "pontos (y)"))
            if len(vx) != len(vy):
                raise U.ErroDeUnidade(diz("grafico.pontos_vx_valores_vy_precisam", f"pontos: vx tem {len(vx)} valores e vy tem {len(vy)}; precisam ser do mesmo "
                                      "tamanho", n=len(vx), n2=len(vy)))
            for qx, qy in zip(vx, vy):
                eixos.conferir(qx.dims, qy.dims, "pontos")
                xs.append(numero(qx, "x"))
                ys.append(numero(qy, "y"))
        else:
            ts = valores(traco)
            variavel = _fonte(g, traco)[0]
            erro = _so_o_da_vez(traco.arvores, amb, [{variavel or "θ": t} for t in _alguns(ts)])
            for t in [] if erro else ts:
                try:
                    if traco.tipo == "funcao":
                        y = avaliar_ponto(traco.arvores[0], amb, {variavel: t})
                        eixos.conferir(t.dims, y.dims, f"curva {traco.texto!r}")
                        xs.append(numero(t, "x"))
                        v = numero(y, "y")
                        if temperaturas.passou:
                            motivos[len(ys)] = PASSOU
                        ys.append(v)
                        continue
                    if traco.tipo == "parametrica":
                        locais = {variavel: t}
                        qx = avaliar_ponto(traco.arvores[0], amb, locais)
                        qy = avaliar_ponto(traco.arvores[1], amb, locais)
                    else:  # polar: x = r·cos θ, y = r·sin θ, com θ em radianos
                        r = avaliar_ponto(traco.arvores[0], amb, {variavel or "θ": t})
                        qx = U.Grandeza(r.valor * sp.cos(t.valor), r.dims)
                        qy = U.Grandeza(r.valor * sp.sin(t.valor), r.dims)
                    eixos.conferir(qx.dims, qy.dims, f"curva {traco.texto!r}")
                    x, y = numero(qx, "x"), numero(qy, "y")
                    xs.append(x if y is not None else None)
                    ys.append(y if x is not None else None)
                except falhas as falha:
                    internas += _interna(falha, buraco)
                    incerto |= isinstance(falha, DominioIncerto)
                    if motivo := next((curto for deles, curto in MOTIVOS if tem(falha, *deles)), None):
                        motivos[len(ys)] = motivo
                    xs.append(None if traco.tipo != "funcao" else numero(t, "x"))
                    ys.append(None)
                except U.ErroDeUnidade as e:
                    raise e
                except Exception as e:  # aviso da conta (nome não definido...) vale para a curva toda
                    erro = frase(e) if type(e).__module__.startswith(__package__) else PAROU
                    break
        if erro:
            saida["avisos"].append(diz("grafico.curva", f"curva {traco.texto!r}: {erro}", texto=repr(traco.texto), erro=erro))
            continue
        invalidos = {i for i, (x, y) in enumerate(zip(xs,ys)) if x is None or y is None}
        if g.escala_y == "log":
            ys = [y if y is not None and y > 0 else None for y in ys]
        if g.escala_x == "log" and traco.tipo != "funcao":
            xs = [x if x is not None and x > 0 else None for x in xs]
        estilo = g.estilos.get(indice, {})
        modo = "pontos" if traco.tipo == "vetores" and "traco" not in estilo else "linha"
        serie = {"nome": traco.texto, "tipo": traco.tipo, "x": xs, "y": ys, "modo": modo, **estilo}
        if motivos:
            serie["motivos"] = motivos  # índice do ponto vazio -> por quê, em poucas palavras
        if modo == "linha":
            from .dominio_grafico import analisar
            fora = [i for i,(x,y) in enumerate(zip(xs,ys)) if i not in invalidos and (x is None or y is None)]
            vetor = traco.tipo == "vetores"
            parametro = None if vetor else (variavel or "θ")
            serie["tracado"] = analisar(traco, parametro, None if vetor else ts, amb, avaliar, xs, ys,
                                         fora, g.escala_x == "log", g.escala_y == "log", incerto)
        if internas:
            saida["avisos"].append(_aviso_interno(traco, internas))
        saida["series"].append(serie)
    if g.pontos_soltos:
        px, py = [], []
        for ax, ay in g.pontos_soltos:
            qx, qy = avaliar(ax, amb, {}), avaliar(ay, amb, {})
            if eixos.x is not None and qx.dims != eixos.x or eixos.y is not None and qy.dims != eixos.y:
                raise U.ErroDeUnidade(diz("grafico.pontos_grafico_unidades_combinam_curvas", "os pontos do gráfico têm unidades que não combinam com as curvas"))
            eixos.conferir(qx.dims, qy.dims, "ponto")
            px.append(numero(qx, "x"))
            py.append(numero(qy, "y"))
        saida["series"].append({"nome": "pontos", "tipo": "pontos", "x": px, "y": py, "modo": "pontos",
                                **g.estilos.get("pontos", {})})
    if outro := temperaturas.em_kelvin():
        return calcular_grafico(outro, avaliar, amb, buraco, avaliar_bruto, opcoes, avaliar_ponto)
    saida["avisos"] += temperaturas.avisos()
    for s in saida["series"]:
        for e in "xy":
            _cabe_no_desenho(e, s[e], estreita=e == "x" and s["tipo"] == "funcao")
    saida["unidade_x"], saida["unidade_y"] = temperaturas.unidade("x", eixos.x), temperaturas.unidade("y", eixos.y)
    tipos = {t.tipo for t in g.tracos}
    if "funcao" in tipos or (not tipos and g.variavel):
        primeira = next((t for t in g.tracos if t.tipo == "funcao"), None)
        saida["nome_x"] = (_fonte(g, primeira)[0] if primeira is not None else g.variavel) or "x"
    elif tipos == {"vetores"}:
        saida["nome_x"] = partir_no_topo(g.tracos[0].texto)[0].strip()
    else:
        saida["nome_x"] = "x"
    # o círculo sai redondo (a janela iguala as escalas quando os limites são automáticos). De fábrica, só com
    # polar e com a curva paramétrica; `mesma_escala: sim` liga para qualquer gráfico e `nao` desliga
    if g.mesma_escala is True or (g.mesma_escala is None and tipos & {"polar", "parametrica"}):
        saida["mesma_escala"] = True
    saida.update({k: v for k, v in g.limites.items()})
    saida["rotulo_x"], saida["rotulo_y"], saida["grade"] = g.rotulo_x, g.rotulo_y, g.grade
    return saida


def _cabe_no_desenho(eixo: str, valores: list, estreita: bool = False) -> None:
    """A faixa que o float não mede: de −10^308 a 10^308 a largura passa do maior deles, e de 10^20 a 10^20 + 10 todos os pontos são o mesmo."""
    v = [x for x in valores if x is not None]
    if v and max(v) / 2 - min(v) / 2 > 8e307:
        raise U.ErroDeUnidade(diz("grafico.faixa_larga", f"eixo {eixo}: a faixa é larga demais para o desenho, que vai até 1,6·10^308 de uma ponta à outra. Diminua a faixa ou mude a unidade", eixo=eixo))
    if estreita and len(v) > 2 and len(set(v)) < len(v) / 2:
        raise U.ErroDeUnidade(diz("grafico.faixa_estreita", f"eixo {eixo}: a faixa é estreita demais para o desenho, e os pontos caem um em cima do outro. Aumente a faixa ou meça a partir do começo dela, como em x - 10^20", eixo=eixo))


def _passos(avaliar, amb, de_no, ate_no, n: int, o_que: str, log: bool = False, absoluta: bool = False) -> list:
    """`n` valores de `de` até `ate`, com o passo exato (de + k·(até − de)/(n − 1)); com `log`, o passo é o mesmo no
    logaritmo (os dois maiores que zero), como a curva y(x) com escala_x log."""
    de, ate = avaliar(de_no, amb, {}), avaliar(ate_no, amb, {})
    if de.dims != ate.dims:
        raise U.ErroDeUnidade(diz("grafico.ate_unidades_combinam", f"{o_que}: de e ate têm unidades que não combinam", o_que=o_que))
    if log:
        if not (sp.N(de.valor) > 0 and sp.N(ate.valor) > 0):
            raise U.ErroDeUnidade(diz("grafico.escala_logaritmica_pede_ate_maiores", f"escala logarítmica no {o_que} pede de e ate maiores que zero", o_que=o_que))
        a, b = sp.log(de.valor), sp.log(ate.valor)
        return [_entre(de, ate, sp.exp(a + k * (b - a) / (n - 1)), absoluta) for k in range(n)]
    return [_entre(de, ate, de.valor + k * (ate.valor - de.valor) / (n - 1), absoluta) for k in range(n)]


def _fmt(v: float) -> str:
    """Número curto para a mensagem de erro, com vírgula decimal."""
    return f"{v:.4g}".replace(".", ",")


class _Eixo3:
    """A dimensão de cada um dos três eixos; reclama quando um ponto não combina com os outros."""

    def __init__(self):
        self.dims = {"x": None, "y": None, "z": None}

    def conferir(self, eixo: str, dims, o_que: str):
        if self.dims[eixo] is None:
            self.dims[eixo] = dims
        elif dims != self.dims[eixo]:
            raise U.ErroDeUnidade(diz("grafico.unidade_eixo_combina_outros_pontos", f"{o_que}: a unidade do eixo {eixo} não combina com a dos outros pontos", o_que=o_que, eixo=eixo))


def calcular_grafico_3d(g: Grafico, avaliar, amb, buraco: tuple = (), avaliar_ponto=None) -> dict:
    """a malha da superfície (z[j][i] = z(x_i; y_j)) e os pontos das curvas 3D, nas unidades dos eixos. Um erro
    de conta num ponto (divisão por zero) deixa um buraco (None); um aviso (nome não definido) vale para o traço todo.
    A janela projeta, pinta pela altura e gira; o motor só manda os números e a vista."""
    saida = {"tipo": "grafico", "tres_d": True, "titulo": g.titulo, "escala_x": g.escala_x, "escala_y": g.escala_y,
             "escala_z": g.escala_z, "series": [], "superficie": None, "curvas3d": [], "avisos": []}
    def conferir_log(eixo: str, v: float | None, onde: str) -> float | None:
        """Num eixo log, o valor tem de ser maior que zero (erro claro); abaixo de um x_min, y_min ou z_min dado (já
        maior que zero, _conferir_3d) é corte."""
        if v is None or getattr(g, f"escala_{eixo}") != "log" or v > 0:
            return v
        if g.limites.get(f"{eixo}_min") is not None:
            return None
        raise U.ErroDeUnidade(diz("grafico.escala_logaritmica_eixo_todo_valor", f"escala logarítmica no eixo {eixo}: {onde} dá {eixo} = {_fmt(v)}; todo valor tem de "
                              f"ser maior que zero (ou ponha um {eixo}_min maior que zero para cortar)", eixo=eixo, onde=onde, v=_fmt(v)))
    from .dominio_grafico import onda_rapida
    eixos, temperaturas = _Eixo3(), _Temperaturas(g)
    from .calculo import Aviso
    numero, absoluta = temperaturas.numero, temperaturas.pedida
    falhas = (ZeroDivisionError, ArithmeticError, ValueError, TypeError, *buraco)
    for indice, traco in enumerate(g.tracos):
        estilo, internas = g.estilos.get(indice, {}), 0
        try:
            if traco.tipo == "superficie":
                nx, ny = g.malha
                xs = _passos(avaliar, amb, g.de, g.ate, nx, diz("grafico.eixo_superficie", "eixo x da superfície"), g.escala_x == "log", absoluta)
                ys = _passos(avaliar, amb, g.de_y, g.ate_y, ny, diz("grafico.eixo_superficie_2", "eixo y da superfície"), g.escala_y == "log", absoluta)
                eixos.conferir("x", xs[0].dims, diz("grafico.superficie", "superfície"))
                eixos.conferir("y", ys[0].dims, diz("grafico.superficie", "superfície"))
                if erro := _so_o_da_vez(traco.arvores, amb, [{g.variavel: a, g.variavel_y: b} for a, b in zip(_alguns(xs), _alguns(ys))]):
                    raise Aviso(erro)
                zs = []
                for qy in ys:
                    linha = []
                    for qx in xs:
                        try:
                            qz = (avaliar_ponto or avaliar)(traco.arvores[0], amb, {g.variavel: qx, g.variavel_y: qy})
                        except falhas as falha:
                            internas += _interna(falha, buraco)
                            linha.append(None)
                            continue
                        eixos.conferir("z", qz.dims, diz("grafico.superficie_2", f"superfície {traco.texto!r}", texto=repr(traco.texto)))
                        vz = numero(qz, "z")
                        linha.append(conferir_log("z", vz, diz("grafico.superficie_3", f"a superfície em ({_fmt(float(sp.N(qx.valor)))}; "
                                                           f"{_fmt(float(sp.N(qy.valor)))})", valor=_fmt(float(sp.N(qx.valor))), valor2=_fmt(float(sp.N(qy.valor))))) if vz is not None
                                     else None)
                    zs.append(linha)
                if rapida := onda_rapida(traco.arvores, {g.variavel: xs, g.variavel_y: ys}, amb, avaliar, dica="malha"):
                    saida["avisos"].append(rapida)
                saida["superficie"] = {"nome": traco.texto, "x": [numero(q, "x") for q in xs],
                                       "y": [numero(q, "y") for q in ys], "z": zs, **estilo}
            else:  # curva3d
                nome_t, de_t, ate_t = _parametro_3d(g, traco)
                ts = _passos(avaliar, amb, de_t, ate_t, g.pontos, diz("grafico.parametro_curva_3_2", "parâmetro da curva 3D"), absoluta=absoluta)
                if erro := _so_o_da_vez(traco.arvores, amb, [{nome_t: t} for t in _alguns(ts)]):
                    raise Aviso(erro)
                cx, cy, cz = [], [], []
                for t in ts:
                    try:
                        q = [(avaliar_ponto or avaliar)(a, amb, {nome_t: t}) for a in traco.arvores]
                    except falhas as falha:
                        internas += _interna(falha, buraco)
                        cx.append(None), cy.append(None), cz.append(None)
                        continue
                    for eixo, qq in zip("xyz", q):
                        eixos.conferir(eixo, qq.dims, f"curva3d {traco.texto!r}")
                    v = [numero(qq, e) for e, qq in zip("xyz", q)]
                    v = [conferir_log(e, vv, diz("grafico.curva3d", f"a curva3d em t = {_fmt(float(sp.N(t.valor)))}", valor=_fmt(float(sp.N(t.valor))))) for e, vv in zip("xyz", v)]
                    if None in v:
                        v = [None, None, None]
                    cx.append(v[0]), cy.append(v[1]), cz.append(v[2])
                if rapida := onda_rapida(traco.arvores, {nome_t: ts}, amb, avaliar):
                    saida["avisos"].append(rapida)
                saida["curvas3d"].append({"nome": traco.texto, "x": cx, "y": cy, "z": cz, **estilo})
            if internas:
                saida["avisos"].append(_aviso_interno(traco, internas))
        except U.ErroDeUnidade:
            raise
        except Exception as e:  # aviso da conta (nome não definido...) vale para o traço todo
            motivo = frase(e) if type(e).__module__.startswith(__package__) else PAROU
            saida["avisos"].append(diz("grafico.superficie_falhou" if traco.tipo == "superficie" else "grafico.curva3d_falhou",
                                       f"{'superfície' if traco.tipo == 'superficie' else 'curva3d'} {traco.texto!r}: {motivo}", texto=repr(traco.texto), erro=motivo))
    if outro := temperaturas.em_kelvin():
        return calcular_grafico_3d(outro, avaliar, amb, buraco, avaliar_ponto)
    saida["avisos"] += temperaturas.avisos()
    if sup := saida["superficie"]:
        _cabe_no_desenho("x", sup["x"], True)
        _cabe_no_desenho("y", sup["y"], True)
        _cabe_no_desenho("z", [z for linha in sup["z"] for z in linha])
    for c in saida["curvas3d"]:
        for eixo in "xyz":
            _cabe_no_desenho(eixo, c[eixo])
    for eixo in "xyz":
        saida[f"unidade_{eixo}"] = temperaturas.unidade(eixo, eixos.dims[eixo])
    tem_sup = any(t.tipo == "superficie" for t in g.tracos)
    saida["nome_x"] = g.variavel if tem_sup else "x"
    saida["nome_y"] = g.variavel_y if tem_sup else "y"
    saida["nome_z"] = "z"
    saida["rotulo_x"], saida["rotulo_y"], saida["rotulo_z"] = g.rotulo_x, g.rotulo_y, g.rotulo_z
    saida["vista"] = list(g.vista)
    saida["grade"] = g.grade
    saida.update(g.limites)  # x_min ... z_max: a janela corta e põe os eixos neles
    return saida
