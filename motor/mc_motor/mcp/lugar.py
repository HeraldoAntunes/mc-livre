# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O lugar do que o agente põe, muda ou restaura na folha. Quem está embaixo desce, e a ordem das contas que já estavam lá não muda: a mesma regra da tela (empurrarAbaixo, manterOrdem e ajustarSecoes,
em web/src/folha/modelo.ts). A seção se calcula inteira, no lugar da linha dela (ordem_com_secoes): a conta que ficasse à vista no meio dela sem fazer parte dela seria calculada fora da ordem em que
aparece. Ela entra na seção ou, se não pode entrar, é recusada."""
from __future__ import annotations

from dataclasses import replace

from ..arquivo import Bloco, Memorial, ler_texto
from ..calculo import MESMA_ALTURA_MM, ordem_com_secoes, ordem_de_calculo, outra_faixa
from ..cli import pedido_do_memorial, ordem_do_pedido
from ..formato import _ler_mm, _mm, memorial_para_texto
from ..texto_formulas import blocos_do_texto
from .guardas import Recusa

PAPEIS = {"A4": (210.0, 297.0), "Carta": (215.9, 279.4)}
MARGEM = 15.0
GRADE = 5.0
NA_FOLHA = ("formula", "texto", "grafico", "imagem", "secao", "quebra")
SEM_CONTA = ("imagem", "secao", "quebra")
COBRE = 1.0  # a caixa tem folga em volta do que se lê: menos que isto não esconde nada


def tamanho_pagina(m: Memorial) -> tuple:
    partes = (m.cabecalho.get("papel") or "A4 retrato").split()
    largura, altura = PAPEIS.get(partes[0] if partes else "A4", PAPEIS["A4"])
    return (altura, largura) if len(partes) > 1 and partes[1] == "paisagem" else (largura, altura)


def _acima(v: float) -> float:
    return -(-(v - 1e-9) // GRADE) * GRADE


class _No(dict):
    """Um bloco na folha. É o item que ordem_com_secoes lê, e se compara por ser o mesmo, e não por ter os mesmos valores."""
    __hash__ = object.__hash__
    __eq__ = object.__eq__


class _Folha:
    def __init__(self, m: Memorial):
        largura, altura = tamanho_pagina(m)
        self.fundo, self.util = altura - MARGEM, altura - 2 * MARGEM
        self.nos: list = []
        for b in m.blocos:
            a = b.atributos
            if b.tipo not in NA_FOLHA or "x" not in a or "y" not in a:
                continue
            faixa = b.tipo in ("secao", "quebra")  # a linha da seção e a da quebra vão de margem a margem
            n = _No(bloco=b, tipo=b.tipo, pagina=int(a.get("pagina", "1")), x=MARGEM if faixa else _ler_mm(a["x"]), y=_ler_mm(a["y"]),
                    w=largura - 2 * MARGEM if faixa else _ler_mm(a.get("w", "40")), h=(7.0 if b.tipo == "secao" else 4.0) if faixa else _ler_mm(a.get("h", "10")),
                    secao=a.get("secao") if b.tipo != "secao" else None)
            if b.tipo == "secao":
                n.update(id_secao=a.get("id"), fechada=a.get("fechada") == "sim", trancada=a.get("trancada") == "sim")
            self.nos.append(n)
        self.secoes = {n["id_secao"]: n for n in self.nos if n["tipo"] == "secao"}
        for n in self.nos:
            if n["secao"] not in self.secoes:
                n["secao"] = None
        self.de_antes = {n: (n["pagina"], n["y"]) for n in self.nos}

    def no(self, b: Bloco) -> _No:
        return next(n for n in self.nos if n["bloco"] is b)

    def zona(self, n: _No) -> str | None:
        """None, à vista; ou a seção fechada em que está escondido. Só se empurra quem está na mesma zona."""
        s = self.secoes.get(n["secao"])
        return n["secao"] if s and s["fechada"] else None

    def ordem(self) -> list:
        return ordem_com_secoes(self.nos)

    def reta(self, ordem: list | None = None) -> bool:
        """O que está à vista aparece, de cima para baixo, na ordem em que se calcula?"""
        return ordem_de_calculo([q for q in self.nos if self.zona(q) is None]) == [q for q in ordem or self.ordem() if self.zona(q) is None]

    def trocados(self, n: _No) -> int:
        """Com quantas contas à vista `n` aparece numa ordem e se calcula na outra."""
        if self.zona(n) is not None or n["tipo"] in SEM_CONTA:
            return 0
        vistos = ordem_de_calculo([q for q in self.nos if self.zona(q) is None and q["tipo"] not in SEM_CONTA])
        a, b = vistos.index(n), {q: k for k, q in enumerate(self.ordem())}
        return sum((k < a) != (b[q] < b[n]) for k, q in enumerate(vistos) if q is not n)

    def escolher_secao(self, n: _No) -> None:
        """A seção aberta e destrancada em cuja faixa ela caiu; e, se assim ela se calcula fora da ordem em que aparece, a que acerta a ordem."""
        if self.zona(n) is not None:
            return
        abertas = [s for s in self.secoes.values() if not s["fechada"] and (not s["trancada"] or s["id_secao"] == n["secao"])]
        dela, n["secao"] = n["secao"], None
        for s in abertas:
            topo = _acima(s["y"] + s["h"])
            base = max((q["y"] + q["h"] for q in self.nos if q is not n and q["secao"] == s["id_secao"] and q["pagina"] == s["pagina"]), default=topo)
            fim = max(topo + 2 * GRADE, _acima(base)) + (2 * GRADE if s["id_secao"] == dela else 0)
            if s["pagina"] == n["pagina"] and topo - 1e-9 <= n["y"] < fim:
                n["secao"] = s["id_secao"]
                break
        melhor, qual = self.trocados(n), n["secao"]
        for casa in [None, *(s["id_secao"] for s in abertas)] if melhor else []:
            n["secao"] = casa
            if (t := self.trocados(n)) < melhor:
                melhor, qual = t, casa
        n["secao"] = qual

    # ---------- empurrar ----------

    def levar_escondidos(self, antes: dict) -> None:
        """O conteúdo da seção fechada vai com a linha dela."""
        for s in self.secoes.values():
            if not s["fechada"] or (s["pagina"], s["y"]) == antes[s]:
                continue
            d = (s["pagina"] - antes[s][0]) * self.util + s["y"] - antes[s][1]
            for q in self.nos:
                if q["secao"] == s["id_secao"]:
                    e = (q["pagina"] - 1) * self.util + q["y"] - MARGEM + d
                    q["pagina"] = max(1, int(e // self.util) + 1)
                    q["y"] = MARGEM + e - (q["pagina"] - 1) * self.util

    def empurrar(self, origens: list, com_linha: bool = True) -> None:
        """Quem está embaixo e encosta desce até o fim de quem chegou, em cascata; quem passa do fim da página vai para o topo da próxima. Decisão 1 do professor (opção A): a linha desce inteira (quem
        começava na mesma linha de uma empurrada, topo a menos de meio passo da grade, desce o mesmo tanto)."""
        inicio = {n: (n["pagina"], n["y"]) for n in self.nos}
        por_zona: dict = {}
        for n in self.nos:
            por_zona.setdefault(self.zona(n), []).append(n)
        fila = list(origens)

        def descer(s: _No, pagina: int, y: float) -> None:
            era = (s["pagina"], s["y"])
            s["pagina"], s["y"] = pagina, y
            fila.append(s)
            if s["tipo"] == "secao" and not s["fechada"]:  # o que é dela não fica acima do título
                for t in self.nos:
                    if t["secao"] == s["id_secao"] and t not in origens and t["pagina"] == era[0] and (t["pagina"], t["y"]) < (pagina, y + s["h"]):
                        ty, tp = y + max(t["y"] - era[1], s["h"]), pagina
                        if ty + t["h"] > self.fundo and t["h"] <= self.util:
                            tp, ty = tp + 1, MARGEM
                        descer(t, tp, ty)
            if not com_linha:
                return
            p0, y0 = inicio[s]
            for t in por_zona[self.zona(s)]:
                tp0, ty0 = inicio[t]
                if t is s or t in origens or tp0 != p0 or abs(ty0 - y0) >= GRADE / 2:
                    continue
                ty, tp = max(MARGEM, y + (ty0 - y0)), pagina
                if ty + t["h"] > self.fundo:
                    if t["h"] > self.util:
                        continue
                    tp, ty = tp + 1, MARGEM
                if (tp, ty) > (t["pagina"], t["y"]):
                    descer(t, tp, ty)

        passos = 0
        while fila and passos < (200 + 40 * len(self.nos) if com_linha else 100_000):
            passos += 1
            a = fila.pop(0)
            abaixo = [s for s in por_zona[self.zona(a)] if s is not a and s["pagina"] == a["pagina"] and a["y"] <= s["y"] < a["y"] + a["h"]
                      and s["x"] < a["x"] + a["w"] and a["x"] < s["x"] + s["w"]]
            for s in sorted(abaixo, key=lambda n: (n["y"], n["x"])):
                if s["y"] == a["y"] and s in origens and a not in origens:
                    continue
                y, pagina = _acima(a["y"] + a["h"]), a["pagina"]
                if y + s["h"] > self.fundo:
                    if s["y"] == MARGEM and s["h"] > self.util:
                        continue  # não cabe em página nenhuma: fica
                    pagina, y = pagina + 1, MARGEM
                if (pagina, y) > (s["pagina"], s["y"]):
                    descer(s, pagina, y)
        if fila and com_linha:  # linhas cruzadas, uma puxando a outra: cada bloco desce por si, e isso termina
            for n, (pagina, y) in inicio.items():
                n["pagina"], n["y"] = pagina, y
            return self.empurrar(origens, False)
        self.levar_escondidos(inicio)

    def manter(self, ordem: list, mexidos: set, reta: bool) -> None:
        """Os blocos na ordem de leitura pedida: percorre um por um, e o que ficou antes do anterior desce para depois dele, sem cobrir quem já está no lugar. Ninguém sobe. `reta`: a folha aparecia na
        ordem em que se calcula, e continua assim; senão, cada seção aberta se acerta por si, e o resto da folha não se mexe à toa."""
        for escondidos in (False, True):
            if self.ordem() == ordem and (escondidos or not reta or self.reta(ordem)):
                continue
            inicio = {n: (n["pagina"], n["y"]) for n in self.nos}
            self._acertar(ordem, escondidos, set(mexidos), reta)
            if not escondidos:
                self.levar_escondidos(inicio)

    def _acertar(self, ordem: list, escondidos: bool, mexidos: set, reta: bool) -> None:
        def junto(n: _No, pagina: int, y: float) -> float:
            return pagina * 10_000 + y

        linhas: dict = {}  # a última linha de leitura de cada grupo: o topo mais alto, o mais baixo, o x e o topo do último
        postos: dict = {}
        lista = {n: k for k, n in enumerate(self.nos)}
        for r in ordem:
            if (self.zona(r) is not None) != escondidos:
                continue
            grupo, (pagina, y) = None if reta and not escondidos else r["secao"], (r["pagina"], r["y"])
            ultimo = linhas.get(grupo)
            for _ in range(1000):
                e, alvo = junto(r, pagina, y), None
                if ultimo:
                    topo, baixo, x, dele, qual, anterior = ultimo
                    mesma = not outra_faixa(max(e, baixo), min(e, topo)) and outra_faixa(min(e, topo), anterior) and (
                        r["x"] > x or (r["x"] == x and (e, lista[r]) > (dele, qual)))
                    if not mesma and not outra_faixa(e, topo):
                        p = int(topo // 10_000)
                        alvo = (p, _acima(topo - p * 10_000 + MESMA_ALTURA_MM))
                if alvo is None:
                    for q in postos.get((self.zona(r), pagina), ()):
                        if (r in mexidos or q in mexidos) and q["x"] < r["x"] + r["w"] and r["x"] < q["x"] + q["w"] and y < q["y"] + q["h"] and q["y"] < y + r["h"]:
                            alvo = (pagina, _acima(q["y"] + q["h"]))
                            break
                if alvo is None:
                    break
                p, novo = alvo
                if novo + r["h"] > self.fundo and (r["h"] <= self.util or novo > self.fundo - GRADE):
                    p, novo = p + 1, MARGEM
                if (p, novo) <= (pagina, y):
                    break
                pagina, y = p, novo
                mexidos.add(r)
            r["pagina"], r["y"] = pagina, y
            e = junto(r, pagina, y)
            if ultimo and not outra_faixa(max(e, ultimo[1]), min(e, ultimo[0])):
                linhas[grupo] = (min(e, ultimo[0]), max(e, ultimo[1]), r["x"], e, lista[r], ultimo[5])
            else:
                linhas[grupo] = (e, e, r["x"], e, lista[r], ultimo[0] if ultimo else float("-inf"))
            postos.setdefault((self.zona(r), pagina), []).append(r)

    def gravar(self, motor: list) -> bool:
        """Confere a posição que vai para o arquivo antes de aplicá-la ao memorial."""
        proposta = []
        for n in self.nos:
            a = n["bloco"].atributos.copy()
            if (n["pagina"], n["y"]) != self.de_antes[n]:
                a["pagina"], a["y"] = str(n["pagina"]), _mm(n["y"])
            if n["secao"]:
                a["secao"] = n["secao"]
            elif "secao" in a and n["tipo"] != "secao":
                del a["secao"]
            proposta.append(replace(n["bloco"], atributos=a))
        if not _preserva(motor, proposta):
            return False
        for n, b in zip(self.nos, proposta):
            n["bloco"].atributos = b.atributos
        return True


def _ids_do_motor(blocos: list) -> list:
    pedido = pedido_do_memorial(Memorial(1, {}, blocos))
    return [r["id"] for r in ordem_do_pedido(pedido["regioes"])]


def _preserva(antes: list, blocos: list) -> bool:
    """Só os ids comuns, sem tirar da ordenação as contas novas que também iniciam faixas."""
    def mesma(depois: list) -> bool:
        comuns = set(antes).intersection(depois)
        return [i for i in antes if i in comuns] == [i for i in depois if i in comuns]

    if not mesma(_ids_do_motor(blocos)):
        return False
    # Se a entrada tinha casas a mais, a gravação ainda pode juntar ou separar faixas.
    medidas = (_ler_mm(b.atributos[k]) for b in blocos if b.tipo in NA_FOLHA for k in ("x", "y") if k in b.atributos)
    if any(v != round(v * 10) / 10 for v in medidas):
        gravado = ler_texto(memorial_para_texto(Memorial(1, {}, blocos)))
        return mesma(_ids_do_motor(gravado.blocos))
    return True


def _contas(ordem: list, fora: list) -> list:
    return [n for n in ordem if n not in fora and n["tipo"] not in SEM_CONTA]


def _no_meio(f: _Folha, nos: list) -> None:
    for n in nos:
        if f.trocados(n):
            raise Recusa(f"nada foi gravado: o bloco {n['bloco'].id!r} ficaria no meio de uma seção e seria calculado fora da ordem em que aparece. Ponha-o acima ou abaixo da seção, "
                         "ou use depois_de com um bloco de dentro dela; se a seção estiver trancada, peça ao professor para destrancá-la")


def ordem_dos_blocos(m: Memorial) -> tuple[list, list]:
    """Guarda a ordem visual dos blocos e a das contas antes de mover, editar ou retirar."""
    return [n["bloco"] for n in _Folha(m).ordem()], _ids_do_motor(m.blocos)


def guardar_ordem(m: Memorial, antes: tuple[list, list]) -> None:
    """Depois de tirar blocos: os que ficaram, na ordem de antes. Uma linha de leitura junta o que está a menos de 2,5 mm, e um bloco a menos muda onde ela começa."""
    blocos, motor = antes
    if _preserva(motor, m.blocos):
        return
    f = _Folha(m)
    ordem = [f.no(b) for b in blocos if any(n["bloco"] is b for n in f.nos)]
    f.manter(ordem, set(), f.reta())
    if _contas(f.ordem(), []) != _contas(ordem, []) or not f.gravar(motor):
        raise Recusa("nada foi gravado: tirar esses blocos mudaria a ordem das contas da folha")


def assentar(m: Memorial, novos: list, depois_de: Bloco | None = None, ordem_antes: tuple[list, list] | None = None) -> None:
    """Os blocos `novos` já têm a posição pedida e estão na folha: acha a seção de cada um, empurra os de baixo e confere a ordem do cálculo. Com `depois_de`, o novo se lê logo depois da linha daquele
    bloco, na mesma seção. `ordem_antes`: a de ordem_dos_blocos, quando os `novos` já estavam na folha e só mudaram de lugar. O que não dá para pôr sem trocar a ordem é recusado, e quem chama não grava."""
    recusa = "nada foi gravado: neste lugar, a ordem das contas da folha mudaria. Escolha outro lugar, acima ou abaixo da seção"
    if not novos:
        if ordem_antes is not None and not _preserva(ordem_antes[1], m.blocos):
            raise Recusa(recusa)
        return
    f = _Folha(m)
    nos = [f.no(b) for b in novos]
    f.nos = [n for n in f.nos if n not in nos]
    ordem, reta = None, f.reta()  # como a folha estava, sem os novos: com eles, a linha de leitura já começaria noutro ponto, e a troca de duas contas passava sem se ver
    if ordem_antes is None:
        outros = [n["bloco"] for n in f.ordem()]
        motor = _ids_do_motor([n["bloco"] for n in f.nos])
    else:
        blocos, motor = ordem_antes
        outros = [b for b in blocos if not any(b is x for x in novos)]
        movidos = {b.id for b in novos}
        movidos.update(q.id for b in novos if b.tipo == "texto" for q, _ in blocos_do_texto(b))
        motor = [i for i in motor if i not in movidos]
    f = _Folha(m)
    nos = [f.no(b) for b in novos]
    antes = [f.no(b) for b in outros]
    if depois_de is not None:
        ref, novo = f.no(depois_de), nos[0]
        s = f.secoes.get(ref["secao"])
        if s and s["trancada"]:
            raise Recusa(f"nada foi gravado: o bloco {depois_de.id!r} está dentro de uma seção trancada, onde nada entra. Ponha o bloco novo depois da seção, ou peça ao professor para destrancá-la")
        novo["secao"] = ref["secao"]
        k = antes.index(ref)
        while k + 1 < len(antes) and antes[k + 1]["secao"] == ref["secao"] and antes[k + 1]["tipo"] not in ("secao", "quebra") and antes[k + 1]["pagina"] == ref["pagina"] \
                and abs(antes[k + 1]["y"] * 10 - ref["y"] * 10) < MESMA_ALTURA_MM * 10:
            k += 1  # os que estão ao lado dele, na mesma linha
        ordem = [*antes[:k + 1], novo, *antes[k + 1:]]
    else:
        for n in nos:
            f.escolher_secao(n)
        _no_meio(f, nos)
    f.empurrar(nos)
    livre = all((n["pagina"], n["y"]) == f.de_antes[n] for n in f.nos)
    if ordem is None:  # o que chegou fica onde foi posto; os outros, entre eles, como estavam
        resto = iter(antes)
        ordem = [n if n in nos else next(resto) for n in f.ordem()]
    f.manter(ordem, set(nos), reta)
    final = f.ordem()
    if _contas(final, nos) != _contas(antes, nos) or (depois_de is not None and _contas(final, []) != _contas(ordem, [])):
        raise Recusa(recusa)
    _no_meio(f, nos)
    if f.gravar(motor):
        return
    # Sem colisão, a ordem visual pode ter deslocado contas só por causa de uma legenda.
    # Tente o lugar pedido, sem empurrar as demais regiões.
    if livre and (depois_de is None or not _ids_do_motor(novos)):
        for n, (pagina, y) in f.de_antes.items():
            n["pagina"], n["y"] = pagina, y
        _no_meio(f, nos)
        if f.gravar(motor):
            return
    raise Recusa(recusa)
