# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Servidor MCP por entrada e saída padrão (JSON-RPC 2.0, uma mensagem por linha), só biblioteca padrão e o motor.

Ferramentas, níveis 1 a 4. Toda gravação valida o lote inteiro (tudo ou nada), guarda a cópia
anterior no histórico, grava de uma vez, recalcula e devolve resultados e erros. F12c: o memorial aberto na janela só
no nível 4, pela conversa por arquivos de janela.py (o lote entra como uma entrada do Desfazer da janela, sem passar
pelo disco); nos níveis 1 a 3 ele é lido do disco e não muda. PDF e imagem saem da janela aberta (exportar).
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import sys
from pathlib import Path

from .. import VERSAO
from ..em_json import em_json
from ..arquivo import ArquivoInvalido, Bloco, Memorial, ler_texto
from ..calculo import APELIDOS, CONSTANTES_DESCRICAO, FUNCOES_PRONTAS
from ..cli import calcular_memorial
from ..formato import memorial_para_texto
from ..escrita import latex as escrever_latex, linear as escrever_linear, unidade_linear
from ..linear import Definicao, ErroDeLeitura, Pergunta, Unidade, ler_formula, ler_unidade
from ..prazo import PRAZO_PADRAO, Trabalhadores
from .. import unidades as U
from . import janela as J
from . import memoriais as M
from .guardas import (NIVEIS, Recusa, _tem_link, abertos_na_janela, caminho_seguro, exigir, ler_config,
                      pasta_de_dados, relativo)

PROTOCOLO = "2025-06-18"
INSTRUCOES = ("MC Livre: memoriais de cálculo (.mcl) numa pasta escolhida pelo professor. Fórmulas em texto linear: "
              "':=' define, '=' pergunta, vírgula decimal, ';' entre argumentos, unidade entre colchetes "
              "(R_1 := 4,7 [kΩ]; V_s = [mV]). Formato completo em docs/FORMATO.md. Caminhos sempre relativos à pasta. "
              "Toda gravação é tudo ou nada e guarda a cópia anterior; nada se apaga de vez. Memorial aberto na janela: "
              "só no nível 4; a mudança aparece na hora para o professor, numa entrada do Desfazer, e pode ser "
              "recusada (o professor editando uma região ou o agente pausado: tente de novo depois). Nos outros "
              "níveis, peça ao professor para fechar o memorial. PDF e imagem saem do MC Livre (aberto ou não).")
_trabalhadores = Trabalhadores()

# ---------- utilidades ----------


def _cfg_nivel(nivel: int, o_que: str):
    cfg = ler_config()
    exigir(cfg, nivel, o_que)
    return cfg


def _resultados(m: Memorial) -> dict:
    dados = calcular_memorial(m, PRAZO_PADRAO, _trabalhadores)
    blocos = [{k: b.get(k) for k in ("id", "formula", "valor", "unidade", "selo", "aviso", "erro") if b.get(k) is not None}
              for b in dados["blocos"]]
    return {"blocos": blocos, "erros": dados["erros"], "avisos": dados["avisos"]}


ABERTO_ABAIXO_DO_4 = ("{nome} está aberto na janela do MC Livre: feche o memorial ou suba o nível (mudar o memorial "
                      "aberto é o nível 4, Editar, apagar e trabalhar no aberto)")


class Alvo:
    """O memorial em que o agente vai gravar: no disco, ou (nível 4) o que está aberto na janela."""

    def __init__(self, caminho: Path, m: Memorial, janela: dict | None = None, base: str | None = None):
        self.caminho, self.m, self.janela, self.base = caminho, m, janela, base


def _do_aberto(cfg, caminho: Path, nome: str) -> tuple:
    """(janela, texto) do memorial aberto na janela, ou (None, None) se ele não estiver aberto. Abaixo do nível 4,
    a janela não é consultada (quem chama decide se lê do disco ou recusa)."""
    j = J.janela_do(caminho)
    if j is None or cfg.nivel < 4:
        return j, None
    r = J.pedir(j, "ler", {"caminho": str(caminho)})
    texto = r.get("texto")
    if not isinstance(texto, str):
        raise Recusa("a janela não mandou o memorial aberto")
    return j, texto


def _alvo(cfg, caminho_rel, o_que: str) -> Alvo:
    """Carrega o memorial para gravar e confere o nível: do agente (nível 2) ou não (nível 3); aberto, só no 4."""
    caminho = caminho_seguro(cfg, caminho_rel, deve_existir=True)
    j, texto = _do_aberto(cfg, caminho, str(caminho_rel))
    if j is not None and texto is None:
        raise Recusa(ABERTO_ABAIXO_DO_4.format(nome=relativo(cfg, caminho)))
    try:
        m = ler_texto(texto) if texto is not None else M.carregar(caminho)
    except ArquivoInvalido as e:
        raise Recusa(f"{caminho_rel}: {e}") from e
    proprio = m.cabecalho.get("criado_por") == "agente"
    exigir(cfg, 2 if proprio else 3, o_que + ("" if proprio else " num memorial que o agente não criou"))
    return Alvo(caminho, m, j, texto)


def _bloco_publico(b: Bloco, com_latex: bool) -> dict:
    d = {"id": b.atributos.get("id"), "tipo": b.tipo, "conteudo": b.conteudo}
    for k in ("pagina", "x", "y", "w", "h", "legenda"):
        if k in b.atributos:
            d[k] = b.atributos[k]
    if com_latex and b.tipo == "formula" and b.conteudo.strip():
        try:
            d["latex"] = escrever_latex(ler_formula(b.conteudo))
        except ErroDeLeitura:
            pass
    return d


def _gravar(cfg, ferramenta: str, alvo: Alvo, ids: list) -> dict:
    caminho, m = alvo.caminho, alvo.m
    if alvo.janela is not None:
        # nível 4, memorial aberto: o lote vai para a janela e entra como uma entrada do Desfazer (nada no disco: o
        # professor salva quando quiser)
        texto = memorial_para_texto(m)
        ler_texto(texto)
        J.pedir(alvo.janela, "aplicar", {"caminho": str(caminho), "texto": texto, "base": alvo.base,
                                         "resumo": ferramenta, "ids": ids})
        M.registrar(cfg, ferramenta, caminho, ids)
        return {"na_janela": relativo(cfg, caminho), "ids": ids, "resultados": _resultados(m),
                "aviso": "a mudança apareceu na janela do professor, numa entrada do Desfazer, e ainda não foi salva"}
    M.gravar(cfg, caminho, m)
    M.registrar(cfg, ferramenta, caminho, ids)
    return {"gravado": relativo(cfg, caminho), "ids": ids, "resultados": _resultados(m)}


def _carregar(cfg, caminho_rel: str) -> tuple:
    """Para ler: no nível 4, o memorial aberto vem da janela (com o que ainda não foi salvo); senão, do disco."""
    caminho = caminho_seguro(cfg, caminho_rel, deve_existir=True)
    try:
        _j, texto = _do_aberto(cfg, caminho, str(caminho_rel))
        return caminho, (ler_texto(texto) if texto is not None else M.carregar(caminho))
    except ArquivoInvalido as e:
        raise Recusa(f"{caminho_rel}: {e}") from e


# ---------- nível 1 ----------


def estado_mc_livre(_a: dict) -> dict:
    cfg = ler_config()
    pronto = cfg.permitido and cfg.pasta is not None and cfg.pasta.is_dir()
    return {"versao": VERSAO, "agentes_permitidos": cfg.permitido, "nivel": cfg.nivel, "nome_do_nivel": NIVEIS[cfg.nivel],
            "pasta_escolhida": pronto, "memoriais_abertos_na_janela": len(abertos_na_janela()) if pronto else 0}


def _memoriais(cfg) -> list:
    saida = []
    raiz = cfg.pasta.resolve()
    for p in sorted(cfg.pasta.rglob("*.mcl")):
        # A13: uma junção do Windows não é link simbólico para o rglob, que entrava nela e listava (e o procurar lia)
        # memoriais de fora da pasta; o relativo() também falhava com eles
        if _tem_link(p, cfg.pasta) or not p.resolve().is_relative_to(raiz):
            continue
        rel = relativo(cfg, p)
        if rel.startswith((".mc-livre/", "lixeira/")):
            continue
        saida.append(p)
        if len(saida) >= 2000:
            break
    return saida


def listar_memoriais(_a: dict) -> dict:
    cfg = _cfg_nivel(1, "listar_memoriais")
    lista = []
    for p in _memoriais(cfg):
        item = {"caminho": relativo(cfg, p), "modificado": M.dt.datetime.fromtimestamp(p.stat().st_mtime).astimezone()
                .isoformat(timespec="seconds")}
        try:
            m = M.carregar(p)
            item.update(titulo=m.cabecalho.get("titulo", ""), criado_por=m.cabecalho.get("criado_por", ""),
                        blocos=len(M.posicionados(m)))
        except (ArquivoInvalido, OSError) as e:
            item["erro"] = str(e)
        lista.append(item)
    return {"memoriais": lista}


def ler_memorial(a: dict) -> dict:
    cfg = _cfg_nivel(1, "ler_memorial")
    caminho, m = _carregar(cfg, a.get("caminho"))
    saida = {"caminho": relativo(cfg, caminho), "cabecalho": m.cabecalho,
             "blocos": [_bloco_publico(b, bool(a.get("latex"))) for b in m.blocos if b.tipo != "resultados"]}
    if a.get("resultados"):
        saida["resultados"] = _resultados(m)
    return saida


def calcular(a: dict) -> dict:
    cfg = _cfg_nivel(1, "calcular")
    if isinstance(a.get("texto"), str):
        if len(a["texto"]) > M.MAX_TEXTO * 200:
            raise Recusa("texto grande demais")
        try:
            m = ler_texto(a["texto"], gravado=False)
        except ArquivoInvalido as e:
            raise Recusa(str(e)) from e
        return _resultados(m)
    _caminho, m = _carregar(cfg, a.get("caminho"))
    return _resultados(m)


_GRUPOS = {
    "trigonométricas": ["sin", "cos", "tan", "cot", "sec", "csc", "asin", "acos", "atan", "acot", "asec", "acsc", "atan2"],
    "hiperbólicas": ["sinh", "cosh", "tanh", "coth", "sech", "csch", "asinh", "acosh", "atanh", "acoth", "asech", "acsch"],
    "logaritmo e exponencial": ["ln", "log", "exp"],
    "raízes": ["sqrt", "root"],
    "arredondamento e sinal": ["round", "floor", "ceil", "trunc", "abs", "sign", "mod"],
    "agregados": ["max", "min", "fact"],
    "inteiros e combinatória": ["gcd", "lcm", "div", "nCr", "nPr"],
    "geometria e conversões": ["hypot", "mround", "log10", "log2", "graus", "rad"],
    "funções especiais": ["gamma", "erf", "erfc", "J0", "J1", "Jn", "Y0", "Y1", "Yn"],
    "números complexos": ["Re", "Im", "arg", "conj", "polar", "ret"],
}
_EXEMPLOS = {"log": "log(8; 2) = 3", "root": "root(-8; 3) = -2", "round": "round(2,675; 2) = 2,68",
             "atan2": "atan2(1; 1) = 0,785...", "mod": "mod(-7; 3) = 2", "sin": "sin(30°) = 0,5",
             "max": "max(1; 5; 3) = 5", "fact": "5! = 120", "sqrt": "sqrt(16 [m^2]) = 4 m",
             "gcd": "mdc(12; 18) = 6", "lcm": "mmc(4; 6) = 12", "div": "div(-7; 3) = -3",
             "nCr": "nCr(5; 2) = 10", "nPr": "nPr(5; 2) = 20", "hypot": "hypot(3 [m]; 4 [m]) = 5 m",
             "mround": "mround(7,5; 5) = 10", "log10": "log10(1000) = 3", "log2": "log2(8) = 3",
             "graus": "graus(π) = 180", "rad": "rad(180) = 3,14159...", "gamma": "Γ(5) = 24",
             "erf": "erf(1) = 0,8427...", "erfc": "erfc(1) = 0,1573...", "J0": "J0(1) = 0,7652...",
             "J1": "J1(1) = 0,4401...", "Jn": "Jn(2; 1) = 0,1149...", "Y0": "Y0(1) = 0,0883...",
             "Y1": "Y1(1) = -0,7812...", "Yn": "Yn(2; 1) = -1,6507...",
             "Re": "Re(3 + 4i) = 3", "Im": "Im(3 + 4i) = 4", "arg": "arg(i) = 1,5708...", "conj": "conj(3 + 4i) = 3 - 4i",
             "polar": "polar(5; 30°) = 4,33 + 2,5i; polar(3 + 4i) = 5∠53,13°", "ret": "ret(5 ∠ 30°) = 4,33 + 2,5i"}


def listar_funcoes(_a: dict) -> dict:
    _cfg_nivel(1, "listar_funcoes")
    return dados_funcoes()


def dados_funcoes() -> dict:
    """A lista de funções do agente (listar_funcoes); a janela mostra a mesma em Ajuda → Funções prontas."""
    apelidos = {}
    for ap, of in APELIDOS.items():
        apelidos.setdefault(of, []).append(ap)
    grupos = {}
    for grupo, nomes in _GRUPOS.items():
        grupos[grupo] = [{"nome": n, "argumentos": FUNCOES_PRONTAS[n][0], "apelidos": apelidos.get(n, []),
                          **({"exemplo": _EXEMPLOS[n]} if n in _EXEMPLOS else {})} for n in nomes]
    grupos["especiais"] = [
        {"nome": "sum", "uso": "sum(i; 1; n; corpo)", "exemplo": "sum(i; 1; 100; i) = 5050"},
        {"nome": "prod", "uso": "prod(k; 1; n; corpo)", "exemplo": "prod(k; 1; 5; k) = 120"},
        {"nome": "se", "uso": "se(condição; valor se sim; valor se não)", "exemplo": "se(x > 0; 1; -1)"},
        {"nome": "!", "uso": "fatorial", "exemplo": "5! = 120"}, {"nome": "°", "uso": "ângulo em grau", "exemplo": "sin(30°)"}]
    grupos["cálculo numérico"] = [
        {"nome": "derivada", "uso": "derivada(expressão; x; x0), ou d/dx no 2D (no valor de x definido acima)",
         "exemplo": "derivada(x^3; x; 2) = 12"},
        {"nome": "integral", "uso": "integral(expressão; x; a; b), ou ∫ com limites no 2D",
         "exemplo": "integral(3 [m/s]; t; 0; 2 [s]) = 6 m"},
        {"nome": "resolver", "uso": "resolver(f(x) = g(x); x; chute): o x na unidade do chute",
         "exemplo": "resolver(x^2 = 2; x; 1) = 1,414..."},
        {"nome": "isolar", "uso": "isolar(equação; letra), no →: a fórmula com a letra sozinha, e a condição para valer. As letras "
                                  "ficam letras mesmo com valor na folha (m := 2 não entra); no =, usa os valores",
         "exemplo": "isolar(F = m*a; a) → F/m, se m ≠ 0"},
        {"nome": "isolar (sistema)", "uso": "isolar([eq1 | eq2]; [x | y]), no →: duas ou três letras de um sistema linear, na ordem pedida, e a condição do "
                                            "determinante. O que não é linear é recusado; no =, um vetor com os valores",
         "exemplo": "isolar([x + y = S | x - y = D]; [x | y]) → [(D + S)/2 | (S - D)/2]"}]
    from ..matrizes import FUNCOES as FUNCOES_MATRIZ
    exemplos_matriz = {"det": "det([1; 2 | 3; 4]) = -2", "traço": "traço([1; 2 | 3; 4]) = 5",
                       "posto": "posto([1; 2 | 2; 4]) = 1", "norma": "norma([3; 4]) = 5",
                       "linhas": "linhas([1; 2; 3 | 4; 5; 6]) = 2", "colunas": "colunas([1; 2; 3 | 4; 5; 6]) = 3",
                       "identidade": "identidade(2) = [1; 0 | 0; 1]", "aumentar": "aumentar([1 | 2]; [3 | 4]) = [1; 3 | 2; 4]",
                       "empilhar": "empilhar([1; 2]; [3; 4]) = [1; 2 | 3; 4]",
                       "submatriz": "submatriz(M; 1; 2; 2; 3): linhas 1 a 2, colunas 2 a 3",
                       "autovalores": "autovalores([2; 0 | 0; 3]) = [2 | 3]", "transposta": "transposta([1; 2]) = [1 | 2]",
                       "inversa": "inversa([2; 0 | 0; 4]) = [0,5; 0 | 0; 0,25]",
                       "resolverlin": "resolverlin([2; 1 | 1; 3]; [3 | 5]) = [0,8 | 1,4]"}
    grupos["vetores e matrizes"] = [{"nome": n, "argumentos": a, "apelidos": apelidos.get(n, []),
                                     "exemplo": exemplos_matriz[n]} for n, (a, _f) in FUNCOES_MATRIZ.items()] + [
        {"nome": "matriz", "uso": "matriz(m; n; f): elemento ij = f(i; j), com f definida acima", "exemplo": "matriz(2; 2; f)"},
        {"nome": "[ ]", "uso": "matriz no texto: ; separa as colunas e | separa as linhas", "exemplo": "A := [1; 2 | 3; 4]"},
        {"nome": "_[ ]", "uso": "índice, a partir de 1: v_[i] e M_[i; j]", "exemplo": "A_[2; 1] = 3"},
        {"nome": "^T", "uso": "transposta", "exemplo": "[1; 2]^T = [1 | 2]"},
        {"nome": "^-1", "uso": "inversa", "exemplo": "[2; 0 | 0; 4]^-1"},
        {"nome": "×", "uso": "produto vetorial de vetores de 3 elementos", "exemplo": "[1; 0; 0] × [0; 1; 0] = [0; 0; 1]"},
        {"nome": "·", "uso": "produto de matrizes, por número, ou escalar de dois vetores iguais em forma",
         "exemplo": "[1; 2] * [3; 4] = 11"}]
    grupos["faixas e iteração"] = [
        {"nome": "..", "uso": "faixa de 1 em 1: início..fim; com passo, início; segundo..fim (vetor coluna, mostrado "
                              "em tabela; até 100 000 valores)", "exemplo": "x := 0; 0,5..2"},
        {"nome": "faixa na conta", "uso": "uma conta com faixa vale para cada valor e dá a tabela; funções de número "
                                          "também valem elemento a elemento em vetor e matriz", "exemplo": "y := x^2"},
        {"nome": "sum", "uso": "sum(i; faixa ou vetor; corpo), ou sum(v) para a soma dos elementos",
         "exemplo": "sum(i; 1..10; i^2) = 385"},
        {"nome": "prod", "uso": "prod(k; faixa ou vetor; corpo), ou prod(v)", "exemplo": "prod(k; 1..5; k) = 120"},
        {"nome": "_[ ] :=", "uso": "atribuir a um elemento (redefine o vetor dali para baixo; cresce com zeros)",
         "exemplo": "v_[3] := 5"}]
    grupos["mais ou menos e infinito"] = [
        {"nome": "±", "uso": "os dois valores, num vetor de dois (x = 2 e x = −3)",
         "exemplo": "x := (-b ± sqrt(b^2 - 4 * a * c)) / (2 * a)"},
        {"nome": "∞", "uso": "só como limite do Σ, do Π, da integral e do lim", "exemplo": "sum(n; 1; ∞; 1 / n^2) = 1,6449..."}]
    grupos["sistemas e raízes"] = [
        {"nome": "resolverlin", "uso": "resolverlin(A; b): o x de A·x = b, exato", "argumentos": 2,
         "apelidos": apelidos.get("resolverlin", []), "exemplo": "resolverlin([2; 1 | 1; 3]; [3 | 5]) = [0,8 | 1,4]"},
        {"nome": "resolver", "uso": "resolver([eq1 | eq2]; [x | y]; [chute x | chute y]): sistema numérico, cada "
                                    "incógnita na unidade do seu chute",
         "exemplo": "resolver([x + y = 3 | x - y = 1]; [x | y]; [0 | 0]) = [2 | 1]"},
        {"nome": "raizes", "uso": "raizes(p; x): raízes reais e complexas do polinômio p em x, num vetor",
         "apelidos": apelidos.get("raizes", []), "exemplo": "raizes(x^2 - 5 * x + 6; x) = [2 | 3]"}]
    from .. import estatistica as E
    ap_est = {}
    for ap, of in E.APELIDOS.items():
        ap_est.setdefault(of, []).append(ap)
    usos = {"media": ("media(v)", "media([1 | 2 | 3 | 4]) = 2,5"), "mediana": ("mediana(v)", "mediana([3 | 1 | 2]) = 2"),
            "moda": ("moda(v): o valor que mais se repete (no empate, o menor)", "moda([1 | 2 | 2 | 3]) = 2"),
            "soma": ("soma(v)", "soma([1 | 2 | 3]) = 6"),
            "desvio": ("desvio(v): desvio-padrão da amostra (n − 1)", "desvio([1 | 2 | 3 | 4]) = 1,29..."),
            "desviop": ("desviop(v): desvio-padrão da população (n)", "desviop([1 | 2 | 3 | 4]) = 1,118..."),
            "variancia": ("variancia(v): variância da amostra (n − 1)", "variancia([1 | 2 | 3 | 4]) = 1,666..."),
            "variancap": ("variancap(v): variância da população (n)", "variancap([1 | 2 | 3 | 4]) = 1,25"),
            "quartil": ("quartil(v; q), q de 0 a 4, interpolação linear (tipo 7)", "quartil([1 | 2 | 3 | 4]; 1) = 1,75"),
            "percentil": ("percentil(v; p), p de 0 a 1 (ou em %), tipo 7", "percentil([1 | 2 | 3 | 4 | 5]; 0,9) = 4,6"),
            "correlacao": ("correlacao(x; y): r de Pearson", "correlacao([1 | 2 | 3]; [3 | 2 | 1]) = -1"),
            "regressao": ("regressao(x; y): [inclinação | intercepto | r²] da reta y = a·x + b",
                          "regressao([0 | 1 | 2]; [1 | 3 | 5]) = [2 | 1 | 1]"),
            "ajusteparabola": ("ajusteparabola(x; y): [a | b | c | R²] da parábola y = a·x² + b·x + c (pede 3 valores diferentes de x)",
                               "ajusteparabola([0 | 1 | 2 | 3]; [1 | 2 | 5 | 10]) = [1 | 0 | 1 | 1]"),
            "ajusteexp": ("ajusteexp(x; y): [A | k | R²] de y = A·e^(k·x), pela reta de ln(y) contra x; todo y maior que zero",
                          "ajusteexp([0 | 1 | 2]; [2 | 4 | 8]) = [2 | 0,693… | 1]")}
    grupos["estatística"] = [{"nome": n, "uso": usos[n][0], "exemplo": usos[n][1], "apelidos": ap_est.get(n, [])}
                             for n in E.FUNCOES] + [
        {"nome": "max e min", "uso": "com vetor, o maior e o menor elemento", "exemplo": "max([4 | 9 | 2]) = 9"}]
    grupos["simbólico"] = [
        {"nome": "→", "uso": "expressão → (Ctrl+.; no texto linear, ->): o resultado simbólico; o = continua "
                             "numérico. Nome sem definição fica como símbolo; a unidade entra como símbolo",
         "exemplo": "(a + b)^2 - a^2 →"},
        {"nome": "simplificar", "uso": "simplificar(expressão), no →", "exemplo": "simplificar(sin(x)^2 + cos(x)^2) → 1"},
        {"nome": "expandir", "uso": "expandir(expressão), no →", "exemplo": "expandir((a + b)^2) → a^2 + 2·a·b + b^2"},
        {"nome": "fatorar", "uso": "fatorar(expressão), no →", "exemplo": "fatorar(x^2 - 1) → (x − 1)·(x + 1)"},
        {"nome": "derivada", "uso": "derivada(expressão; x), ou d/dx no 2D: no →, deriva em relação ao símbolo x "
                                    "(mesmo com x definido acima; o = dá o número)", "exemplo": "derivada(x^3; x) → 3·x^2"},
        {"nome": "integral", "uso": "integral(expressão; x), ou ∫ sem limites no 2D: a integral indefinida, no →",
         "exemplo": "integral(x^2; x) → x^3/3"},
        {"nome": "lim", "uso": "lim(expressão; x; a), ou lim com x → a embaixo no 2D (a pode ser ∞); no → e no =",
         "exemplo": "lim((1 + 1/n)^n; n; ∞) = 2,718..."}]
    from .. import textos as TX
    ap_tx = {}
    for ap, of in TX.APELIDOS.items():
        ap_tx.setdefault(of, []).append(ap)
    grupos["texto"] = [{"nome": n, "argumentos": a, "uso": d, "exemplo": ex, "apelidos": ap_tx.get(n, [])}
                       for n, (a, d, ex) in TX.FUNCOES.items()] + [
        {"nome": "\"...\"", "uso": "texto entre aspas como valor (\\\" é a aspa, \\\\ a barra)", "exemplo": 't := "aço 1020"'},
        {"nome": "==", "uso": "compara dois textos (também ≡ e <>), no se", "exemplo": 'se(t == "aço 1020"; 1; 0)'}]
    grupos["lógicos"] = [
        {"nome": "e", "uso": "a e b: sim quando os dois são sim", "exemplo": "se(x > 0 e y > 0; 1; 0)"},
        {"nome": "ou", "uso": "a ou b: sim quando um dos dois é sim", "exemplo": "se(x < 0 ou x > 10; 1; 0)"},
        {"nome": "xor", "uso": "a xor b: sim quando só um dos dois é sim", "exemplo": "1 xor 0 = 1"},
        {"nome": "não", "uso": "não a: troca sim por não", "exemplo": "não 3 > 2 = 0"},
        {"nome": "≡", "uso": "igual lógico (no texto linear, ==)", "exemplo": "se(n ≡ 2; 1; 0)"},
        {"nome": "comparação solta", "uso": "fora do se, a comparação vale 1 (sim) ou 0 (não)", "exemplo": "3 > 2 = 1"}]
    return {"grupos": grupos, "constantes": [{"nome": n, "descricao": d} for n, d in CONSTANTES_DESCRICAO.items()] +
            [{"nome": n, "descricao": d, "natureza": U.natureza_da_constante(n),
              **({"incerteza_padrao_si": f"{float(U.INCERTEZA_PADRAO[n]):.2g}"} if n in U.INCERTEZA_PADRAO else {})}
             for n, (_v, _d, d) in U.CONSTANTES_FISICAS.items()],
            "regras": "argumentos separados por ';', vírgula decimal, ângulo sem ° é em radiano; i e j são a unidade "
                      "imaginária (3 + 4i; 5 ∠ 30° é a forma polar); matriz [1; 2 | 3; 4] com ; entre colunas e | "
                      "entre linhas; faixa 0..10 ou 0; 0,5..10; funções de número valem elemento a elemento em "
                      "vetor e matriz; ± dá dois valores; ∞ só nos limites do Σ, do Π, da integral e do lim; "
                      "expressão -> (→) dá o resultado simbólico; texto entre aspas"}


def listar_unidades(a: dict) -> dict:
    _cfg_nivel(1, "listar_unidades")
    return dados_unidades(a.get("busca") or "")


def dados_unidades(busca: str = "") -> dict:
    """A lista de unidades do agente (listar_unidades); a janela mostra a mesma em Ajuda → Unidades."""
    busca = busca.strip().lower()
    lista = [{"nome": n, "dimensao": U.nome_por_dimensao(d) or "sem dimensão", "aceita_prefixo": p}
             for n, (_f, d, p) in U.UNIDADES.items()]
    lista += [{"nome": n, "dimensao": "K (temperatura absoluta; só sozinha)", "aceita_prefixo": False} for n in U.TEMPERATURAS]
    if busca:
        lista = [u for u in lista if busca in u["nome"].lower() or busca in u["dimensao"].lower()]
    return {"unidades": lista, "prefixos": {k: str(v) for k, v in U.PREFIXOS.items()},
            "como_escrever": "entre colchetes depois do número: 4,7 [kΩ]; resposta numa unidade: V_s = [mV]"}


def procurar(a: dict) -> dict:
    cfg = _cfg_nivel(1, "procurar")
    termo = (a.get("texto") or "").strip()
    if not termo or len(termo) > 200:
        raise Recusa("diga o que procurar (até 200 caracteres)")
    achados = []
    for p in _memoriais(cfg):
        try:
            m = M.carregar(p)
        except (ArquivoInvalido, OSError):
            continue
        ids = [b.atributos.get("id") for b in M.posicionados(m) if termo.lower() in b.conteudo.lower()]
        if ids or termo.lower() in (m.cabecalho.get("titulo") or "").lower():
            achados.append({"caminho": relativo(cfg, p), "blocos": ids})
    return {"achados": achados}


# ---------- nível 2 e 3: gravação ----------


def criar_memorial(a: dict) -> dict:
    cfg = _cfg_nivel(2, "criar_memorial")
    caminho = caminho_seguro(cfg, a.get("caminho"))
    if caminho.exists():
        raise Recusa("já existe um memorial com esse nome; use inserir_blocos ou outro nome")
    papel = a.get("papel") or "A4 retrato"
    if papel not in ("A4 retrato", "A4 paisagem", "Carta retrato", "Carta paisagem"):
        raise Recusa("papel: A4 retrato, A4 paisagem, Carta retrato ou Carta paisagem")
    titulo = str(a.get("titulo") or "")[:200]
    m = Memorial(1, {"titulo": titulo, "papel": papel, "criado_por": "agente"}, [])
    ids = M.inserir(m, a.get("blocos") or [])
    return _gravar(cfg, "criar_memorial", Alvo(caminho, m), ids)


def inserir_blocos(a: dict) -> dict:
    cfg = _cfg_nivel(2, "inserir_blocos")
    alvo = _alvo(cfg, a.get("caminho"), "inserir_blocos")
    ids = M.inserir(alvo.m, a.get("blocos") or [])
    return _gravar(cfg, "inserir_blocos", alvo, ids)


def editar_blocos(a: dict) -> dict:
    cfg = _cfg_nivel(2, "editar_blocos")
    alvo = _alvo(cfg, a.get("caminho"), "editar_blocos")
    m = alvo.m
    mudancas = a.get("mudancas")
    if not isinstance(mudancas, list) or not mudancas or len(mudancas) > M.MAX_LOTE:
        raise Recusa("mudancas: uma lista de {id, conteudo?, x?, y?, legenda?}")
    por_id = {b.atributos.get("id"): b for b in M.posicionados(m)}
    erros = []
    for i, mud in enumerate(mudancas):
        if not isinstance(mud, dict) or mud.get("id") not in por_id:
            erros.append(f"mudança {i + 1}: não achei o bloco {mud.get('id') if isinstance(mud, dict) else mud!r}")
            continue
        b = por_id[mud["id"]]
        teste = {"tipo": b.tipo, "conteudo": mud.get("conteudo", b.conteudo), **{k: mud[k] for k in ("x", "y", "legenda") if k in mud}}
        erros += [e.replace("bloco 1", f"mudança {i + 1}") for e in M.validar_bloco(0, teste)]
    if erros:
        raise Recusa("nada foi gravado; o lote tem erros:\n" + "\n".join(erros))
    movidos, ordem = [], M.ordem_dos_blocos(m)
    posicoes = {}
    for mud in mudancas:
        b = por_id[mud["id"]]
        if "conteudo" in mud:
            b.conteudo = mud["conteudo"]
        if "legenda" in mud:
            b.atributos["legenda"] = mud["legenda"]
        if "x" in mud or "y" in mud:
            posicoes.setdefault(b.id, {}).update({k: float(mud[k]) for k in ("x", "y") if k in mud})
    for i, posicao in posicoes.items():
        b = por_id[i]
        caixa = M._caixa(b)
        # Repetir a coordenada original não autoriza mover a conta ao arredondar para gravar.
        if any(v != caixa[k] and M._ler_mm(M._mm(v)) != caixa[k] for k, v in posicao.items()):
            M._por(m, b, x=posicao.get("x", caixa["x"]), y=posicao.get("y", caixa["y"]))
            movidos.append(b)
    M.assentar(m, movidos, ordem_antes=ordem)
    return _gravar(cfg, "editar_blocos", alvo, [mud["id"] for mud in mudancas])


def definir_variavel(a: dict) -> dict:
    cfg = _cfg_nivel(2, "definir_variavel")
    alvo = _alvo(cfg, a.get("caminho"), "definir_variavel")
    m = alvo.m
    nome, valor = a.get("nome"), a.get("valor")
    texto = f"{nome} := {valor}"
    try:
        formula = ler_formula(texto)
    except ErroDeLeitura as e:
        raise Recusa(f"não entendi {texto!r}: {e}") from e
    if not isinstance(formula, Definicao):
        raise Recusa("definir_variavel muda uma variável: nome e valor, como R_2 e 5,6 [kΩ]")
    originais = _resultados(m)["blocos"]
    antes = {b["id"]: (b.get("valor"), b.get("unidade")) for b in originais}
    selos = {b["id"]: b["selo"] for b in originais if b.get("selo")}
    bloco = None
    for b in M.posicionados(m):
        try:
            f = ler_formula(b.conteudo)
        except ErroDeLeitura:
            continue
        if isinstance(f, Definicao) and f.nome == formula.nome:
            bloco = b  # a definição mais de baixo? não: a primeira, que é a que vale para quem vem depois dela
            break
    if bloco is not None:
        ordem = M.ordem_dos_blocos(m)
        bloco.conteudo = escrever_linear(formula)
        M.assentar(m, [], ordem_antes=ordem)
        ids = [bloco.atributos["id"]]
    else:
        ids = M.inserir(m, [{"tipo": "formula", "conteudo": escrever_linear(formula)}])
    saida = _gravar(cfg, "definir_variavel", alvo, ids)
    depois = {b["id"]: (b.get("valor"), b.get("unidade")) for b in saida["resultados"]["blocos"]}
    novos = {b["id"]: b["selo"] for b in saida["resultados"]["blocos"] if b.get("selo")}
    saida["mudou"] = []
    for i, v in depois.items():
        if antes.get(i) != v or selos.get(i) != novos.get(i):
            item = {"id": i, "antes": antes.get(i), "depois": v}
            if i in selos:
                item["selo_antes"] = selos[i]
            if i in novos:
                item["selo_depois"] = novos[i]
            saida["mudou"].append(item)
    return saida


def mudar_unidade_resultado(a: dict) -> dict:
    cfg = _cfg_nivel(2, "mudar_unidade_resultado")
    alvo = _alvo(cfg, a.get("caminho"), "mudar_unidade_resultado")
    m = alvo.m
    b = next((q for q in M.posicionados(m) if q.atributos.get("id") == a.get("id")), None)
    if b is None:
        raise Recusa(f"não achei o bloco {a.get('id')!r}")
    try:
        f = ler_formula(b.conteudo)
        unidade = Unidade(ler_unidade(a.get("unidade") or "")) if a.get("unidade") else None
    except ErroDeLeitura as e:
        raise Recusa(str(e)) from e
    if not isinstance(f, Pergunta):
        raise Recusa("esse bloco não pede resultado (não termina em =)")
    ordem = M.ordem_dos_blocos(m)
    b.conteudo = escrever_linear(Pergunta(f.expr, unidade))
    M.assentar(m, [], ordem_antes=ordem)
    return _gravar(cfg, "mudar_unidade_resultado", alvo, [b.atributos["id"]])


def desfazer_ultima_mudanca(a: dict) -> dict:
    cfg = _cfg_nivel(2, "desfazer_ultima_mudanca")
    alvo = _alvo(cfg, a.get("caminho"), "desfazer_ultima_mudanca")
    caminho = alvo.caminho
    if alvo.janela is not None:
        raise Recusa("no memorial aberto, a mudança do agente é uma entrada do Desfazer da janela: o professor desfaz "
                     "com Ctrl+Z")
    copia = M.ultima_do_historico(cfg, caminho)
    if copia is None:
        raise Recusa("não há mudança do agente para desfazer neste memorial")
    # auditoria 10: só desfaz se o memorial ainda é o que o agente deixou; uma edição do professor depois dele nunca
    # é apagada (a versão de antes do agente continua no histórico, no menu IA, para ele escolher)
    if not M.ainda_como_o_agente_deixou(caminho, copia):
        raise Recusa("o memorial mudou depois da última mudança do agente (o professor editou?); nada foi desfeito. "
                     "A versão de antes do agente continua no histórico: o professor pode voltar a ela pelo menu IA, "
                     "Mudanças do agente")
    texto = copia.read_text(encoding="utf-8")
    M.gravar_atomico(caminho, texto)
    copia.unlink()
    copia.with_name(copia.name + M.DEPOIS).unlink(missing_ok=True)
    M.registrar(cfg, "desfazer_ultima_mudanca", caminho)
    return {"desfeito": relativo(cfg, caminho), "resultados": _resultados(ler_texto(texto))}


def mover_para_lixeira(a: dict) -> dict:
    cfg = _cfg_nivel(3, "mover_para_lixeira")
    alvo = _alvo(cfg, a.get("caminho"), "mover_para_lixeira")
    caminho = alvo.caminho
    exigir(cfg, 3, "mover_para_lixeira")
    ids = a.get("ids")
    if ids:
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise Recusa("ids: lista de ids de blocos")
        movidos = M.para_lixeira(alvo.m, ids)
        return _gravar(cfg, "mover_para_lixeira", alvo, movidos)
    if alvo.janela is not None:
        raise Recusa("o memorial está aberto na janela: o professor fecha antes de ele ir inteiro para a lixeira")
    rel = relativo(cfg, caminho)
    agora = M.dt.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    destino = cfg.pasta / "lixeira" / f"{agora}__{rel.replace('/', '__')}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        raise Recusa("já há um memorial com esse nome na lixeira agora; tente de novo")
    # auditoria 09: o caminho de origem fica ao lado (o nome com `__` não separa `a/b.mcl` de `a__b.mcl`)
    _origem_na_lixeira(destino).write_text(rel, encoding="utf-8")
    shutil.move(str(caminho), str(destino))
    M.registrar(cfg, "mover_para_lixeira", caminho)
    return {"na_lixeira": relativo(cfg, destino)}


def _origem_na_lixeira(p: Path) -> Path:
    return p.with_name(p.name + ".origem")


def _origem_na_lixeira_de(p: Path) -> str | None:
    """O caminho de origem de um memorial na lixeira. Os de antes (sem `.origem`) só valem quando o nome não deixa
    dúvida: sem `__` depois da data (senão `a/b.mcl` e `a__b.mcl` dariam o mesmo nome)."""
    marca = _origem_na_lixeira(p)
    if marca.is_file():
        return marca.read_text(encoding="utf-8").strip()
    partes = p.name.split("__", 1)
    return partes[1] if len(partes) == 2 and "__" not in partes[1] else None


def restaurar(a: dict) -> dict:
    cfg = _cfg_nivel(3, "restaurar")
    ids = a.get("ids")
    if ids:
        alvo = _alvo(cfg, a.get("caminho"), "restaurar")
        voltaram = M.restaurar_blocos(alvo.m, ids)
        return _gravar(cfg, "restaurar", alvo, voltaram)
    caminho = caminho_seguro(cfg, a.get("caminho"))
    if caminho.exists():
        raise Recusa("já existe um memorial nesse caminho; nada foi restaurado")
    rel = relativo(cfg, caminho)
    candidatos = sorted(p for p in (cfg.pasta / "lixeira").glob("*.mcl") if _origem_na_lixeira_de(p) == rel) \
        if (cfg.pasta / "lixeira").is_dir() else []
    if not candidatos:
        raise Recusa("esse memorial não está na lixeira")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(candidatos[-1]), str(caminho))
    _origem_na_lixeira(candidatos[-1]).unlink(missing_ok=True)
    M.registrar(cfg, "restaurar", caminho)
    return {"restaurado": relativo(cfg, caminho)}


SEM_JANELA = ("abra o MC Livre para exportar: {o_que} sai da janela do programa, e o MCLivre.exe não está ao lado deste "
              "motor (qualquer memorial aberto na janela serve, e a tela do professor não muda). O pedido foi conferido e "
              "está certo; nada foi gravado")
MAGICOS = {"pdf": (b"%PDF",), "png": (b"\x89PNG\r\n\x1a\n",), "svg": (b"<svg", b"<?xml")}
PPP_IMAGEM = (300, 600)
FORMATOS_IMAGEM = {".png": "png", ".svg": "svg"}


def _pela_janela(cfg, caminho: Path, m: Memorial, destino: Path, formato: str, o_que: str, extra: dict) -> dict:
    """Pede o arquivo à janela aberta e grava os bytes no destino, dentro da pasta escolhida. Com o MC Livre
    fechado, abre uma janela só para isso, fora da tela, que fecha sozinha depois (janela.janela_so_para_exportar)."""
    pedido = {"formato": formato, "texto": memorial_para_texto(m), "nome": caminho.name, **extra}
    j = J.janela_do(caminho) or J.alguma_janela()
    if j is not None:
        r = J.pedir(j, "exportar", pedido, prazo=90)
    else:
        with J.janela_so_para_exportar() as so:
            if so is None:
                raise Recusa(SEM_JANELA.format(o_que=o_que))
            r = J.pedir(so, "exportar", pedido, prazo=75)
    try:
        dados = base64.b64decode(r.get("base64") or "", validate=True)
    except (ValueError, TypeError) as e:
        raise Recusa("a janela mandou um arquivo inválido") from e
    if not dados.lstrip()[:8].startswith(MAGICOS[formato]):
        raise Recusa(f"a janela não mandou um {formato.upper()}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(f".{destino.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(dados)
        os.replace(tmp, destino)
    finally:
        if tmp.exists():
            tmp.unlink()
    M.registrar(cfg, f"exportar_{'pdf' if formato == 'pdf' else 'imagem'}", caminho, list(extra.get("ids") or []))
    saida = {"exportado": relativo(cfg, destino), "bytes": len(dados)}
    if formato == "pdf" and isinstance(r.get("paginas"), int):
        saida["paginas"] = r["paginas"]
    ocultas = r.get("marcas_ocultas")
    if formato == "pdf" and isinstance(ocultas, int) and not isinstance(ocultas, bool) and ocultas > 0:
        # a folha escolheu um papel com menos mensagens: quem pediu precisa saber que faltam marcas nele
        saida["marcas_ocultas"] = ocultas
        saida["aviso"] = (f"{ocultas} marca(s) das contas (selos, avisos ou erros) não aparecem no PDF, pela escolha da "
                          "folha em Arquivo → Configurar página. O resultado de cada região continua em ler_memorial.")
    return saida


def exportar(a: dict) -> dict:
    """PDF do memorial (nível 2: arquivo novo; trocar um PDF que já existe pede o nível 3)."""
    cfg = _cfg_nivel(2, "exportar_pdf")
    caminho, m = _carregar(cfg, a.get("caminho"))
    destino_rel = a.get("destino") or relativo(cfg, caminho)[:-4] + ".pdf"
    destino = caminho_seguro(cfg, destino_rel, {".pdf"})
    if destino.exists():
        exigir(cfg, 3, "trocar um PDF que já existe")
    return _pela_janela(cfg, caminho, m, destino, "pdf", "o PDF", {})


def exportar_imagem(a: dict) -> dict:
    """Nível 2 (cria um arquivo novo; ler o memorial já é do nível 1). Trocar uma imagem que já existe é mudar um
    arquivo: pede o nível 3. Confere tudo antes; a imagem sai da janela aberta."""
    cfg = _cfg_nivel(2, "exportar_imagem")
    caminho, m = _carregar(cfg, a.get("caminho"))
    destino = caminho_seguro(cfg, a.get("destino"), set(FORMATOS_IMAGEM))
    formato = FORMATOS_IMAGEM[destino.suffix.lower()]
    ppp = a.get("ppp", 300)
    if formato == "png" and ppp not in PPP_IMAGEM:
        raise Recusa("ppp aceitos: 300 ou 600")
    fundo = a.get("fundo", "branco")
    if fundo not in ("branco", "transparente"):
        raise Recusa("fundo aceito: branco ou transparente")
    ids = a.get("ids") or []
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        raise Recusa("ids deve ser uma lista de ids de blocos")
    existentes = {b.atributos.get("id") for b in m.blocos}
    faltam = [i for i in ids if i not in existentes]
    if faltam:
        raise Recusa(f"blocos que não existem neste memorial: {', '.join(faltam)}")
    if destino.exists():
        exigir(cfg, 3, "trocar uma imagem que já existe")
    return _pela_janela(cfg, caminho, m, destino, formato, "a imagem", {"ppp": ppp, "fundo": fundo, "ids": ids})


# ---------- catálogo ----------

_TXT = {"type": "string"}
_BLOCOS = {"type": "array", "items": {"type": "object", "properties": {
    "tipo": {"type": "string", "enum": ["formula", "texto"]}, "conteudo": _TXT, "legenda": _TXT,
    "depois_de": {"type": "string", "description": "id do bloco de cima"},
    "x": {"type": "number", "description": "mm"}, "y": {"type": "number", "description": "mm"},
    "pagina": {"type": "integer"}}, "required": ["tipo", "conteudo"]}}


def _f(nome, nivel, descricao, props=None, req=()):
    return {"name": nome, "description": f"[nível {nivel}] {descricao}",
            "inputSchema": {"type": "object", "properties": props or {}, "required": list(req)}}


FERRAMENTAS = {
    "estado_mc_livre": (estado_mc_livre, _f("estado_mc_livre", 1, "Interruptor, nível, pasta escolhida e versão.")),
    "listar_memoriais": (listar_memoriais, _f("listar_memoriais", 1, "Memoriais .mcl da pasta, com título e quem criou.")),
    "ler_memorial": (ler_memorial, _f("ler_memorial", 1, "Blocos do memorial; com resultados=true também valor, "
                                      "unidade e erro de cada fórmula; com latex=true, o LaTeX que o professor vê.",
                                      {"caminho": _TXT, "resultados": {"type": "boolean"}, "latex": {"type": "boolean"}}, ["caminho"])),
    "calcular": (calcular, _f("calcular", 1, "Recalcula sem gravar (um caminho, ou um texto .mcl ainda não gravado).",
                              {"caminho": _TXT, "texto": _TXT})),
    "listar_funcoes": (listar_funcoes, _f("listar_funcoes", 1, "Funções prontas por grupo, apelidos e constantes.")),
    "listar_unidades": (listar_unidades, _f("listar_unidades", 1, "Unidades e prefixos, com busca.", {"busca": _TXT})),
    "procurar": (procurar, _f("procurar", 1, "Memoriais com um nome, função ou texto.", {"texto": _TXT}, ["texto"])),
    "criar_memorial": (criar_memorial, _f("criar_memorial", 2, "Memorial novo com título e um lote de blocos; tudo ou nada.",
                                          {"caminho": _TXT, "titulo": _TXT, "papel": _TXT, "blocos": _BLOCOS}, ["caminho", "blocos"])),
    "inserir_blocos": (inserir_blocos, _f("inserir_blocos", 2, "Lote de blocos (depois_de, x e y, ou no fim); empurra os de baixo.",
                                          {"caminho": _TXT, "blocos": _BLOCOS}, ["caminho", "blocos"])),
    "editar_blocos": (editar_blocos, _f("editar_blocos", 2, "Lote de mudanças por id: conteúdo, posição, legenda.",
                                        {"caminho": _TXT, "mudancas": {"type": "array", "items": {"type": "object"}}},
                                        ["caminho", "mudancas"])),
    "definir_variavel": (definir_variavel, _f("definir_variavel", 2, "Muda o valor de uma variável (ou cria) e diz o que mudou.",
                                              {"caminho": _TXT, "nome": _TXT, "valor": _TXT}, ["caminho", "nome", "valor"])),
    "mudar_unidade_resultado": (mudar_unidade_resultado, _f("mudar_unidade_resultado", 2, "Unidade em que um resultado é mostrado.",
                                                            {"caminho": _TXT, "id": _TXT, "unidade": _TXT}, ["caminho", "id"])),
    "desfazer_ultima_mudanca": (desfazer_ultima_mudanca, _f("desfazer_ultima_mudanca", 2, "Volta a cópia anterior do histórico.",
                                                            {"caminho": _TXT}, ["caminho"])),
    "mover_para_lixeira": (mover_para_lixeira, _f("mover_para_lixeira", 3, "Blocos para a lixeira do arquivo, ou o memorial "
                                                  "inteiro (sem ids) para a lixeira da pasta.",
                                                  {"caminho": _TXT, "ids": {"type": "array", "items": _TXT}}, ["caminho"])),
    "restaurar": (restaurar, _f("restaurar", 3, "Traz de volta blocos (ids) ou o memorial inteiro.",
                                {"caminho": _TXT, "ids": {"type": "array", "items": _TXT}}, ["caminho"])),
    "exportar_pdf": (exportar, _f("exportar_pdf", 2, "PDF do memorial, como o Exportar PDF da janela. Sai da janela "
                                  "aberta (a tela do professor não muda) ou, com o MC Livre fechado, de uma janela fora "
                                  "da tela que fecha sozinha (alguns segundos a mais). destino: .pdf relativo à "
                                  "pasta (sem ele, o nome do memorial). Trocar um PDF que já existe pede o nível 3.",
                                  {"caminho": _TXT, "destino": {"type": "string", "description": "arquivo .pdf, relativo à pasta"}},
                                  ["caminho"])),
    "exportar_imagem": (exportar_imagem, _f(
        "exportar_imagem", 2, "Imagem em alta definição do memorial ou de alguns blocos: PNG de 300 ou 600 ppp, ou SVG "
        "vetorial, com fundo branco ou transparente. Sai da janela aberta (a tela do professor não muda) ou, com o MC "
        "Livre fechado, de uma janela fora da tela que fecha sozinha. Trocar uma imagem que já "
        "existe pede o nível 3.",
        {"caminho": _TXT, "destino": {"type": "string", "description": "arquivo .png ou .svg, relativo à pasta"},
         "ppp": {"type": "integer", "enum": list(PPP_IMAGEM)},
         "fundo": {"type": "string", "enum": ["branco", "transparente"]},
         "ids": {"type": "array", "items": _TXT, "description": "blocos; sem ids, a folha toda"}},
        ["caminho", "destino"])),
}


# ---------- JSON-RPC ----------


def tratar(msg: dict) -> dict | None:
    """Uma mensagem JSON-RPC -> a resposta (ou None para notificação)."""
    ident = msg.get("id")
    metodo = msg.get("method")
    if ident is None:
        return None
    if metodo == "initialize":
        versao = (msg.get("params") or {}).get("protocolVersion") or PROTOCOLO
        resultado = {"protocolVersion": versao, "capabilities": {"tools": {}},
                     "serverInfo": {"name": "mc-livre", "version": VERSAO}, "instructions": INSTRUCOES}
    elif metodo == "ping":
        resultado = {}
    elif metodo == "tools/list":
        resultado = {"tools": [d for _f_, d in FERRAMENTAS.values()]}
    elif metodo == "tools/call":
        params = msg.get("params") or {}
        nome = params.get("name")
        if nome not in FERRAMENTAS:
            return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32602, "message": f"ferramenta desconhecida: {nome}"}}
        argumentos = params.get("arguments") or {}
        try:
            if not isinstance(argumentos, dict):
                raise Recusa("argumentos inválidos")
            dados, erro = FERRAMENTAS[nome][0](argumentos), False
        except Recusa as e:
            dados, erro = {"recusado": str(e)}, True
        except (ValueError, TypeError, KeyError, OSError) as e:
            dados, erro = {"recusado": f"não consegui ({type(e).__name__}): {e}"}, True
        except Exception as e:  # um defeito nosso não derruba o servidor: o agente recebe o erro e segue
            dados, erro = {"recusado": f"erro interno do MC Livre ({type(e).__name__}); nada foi gravado"}, True
        resultado = {"content": [{"type": "text", "text": em_json(dados, indent=1)}],
                     "isError": erro}
    else:
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32601, "message": f"método desconhecido: {metodo}"}}
    return {"jsonrpc": "2.0", "id": ident, "result": resultado}


def servir_mcp() -> int:
    out = sys.stdout.buffer
    try:
        for linha in sys.stdin.buffer:
            if not linha.strip():
                continue
            try:
                if len(linha) > 25 * 1024 * 1024:
                    raise ValueError("mensagem grande demais")
                msg = json.loads(linha.decode("utf-8"))
                if not isinstance(msg, dict):
                    raise ValueError("mensagem inválida")
                resposta = tratar(msg)
            except (ValueError, UnicodeDecodeError) as e:
                resposta = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}
            if resposta is not None:
                out.write(em_json(resposta).encode("utf-8") + b"\n")
                out.flush()
    finally:
        _trabalhadores.fechar()
    return 0
