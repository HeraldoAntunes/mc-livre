# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Texto como valor dentro de uma fórmula.

Não confundir com a região de texto, que é escrita livre e não calcula. Aqui o texto é um valor entre aspas,
`t := "aço 1020"`, que se guarda num nome, passa por funções e se compara no `se` (`==` e `≡`). Texto não entra em
conta de número, nem em vetor ou matriz: dá erro claro.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from .mensagens import diz, juntar, ou
from . import unidades as U


@dataclass(frozen=True)
class Texto:
    """`virgulas`: onde está a vírgula decimal que texto(x; casas) escreveu. A tela em inglês a mostra como ponto. O valor é sempre o da vírgula: comparar, contar e
    trocar dão o mesmo em qualquer idioma."""
    texto: str
    virgulas: tuple = field(default=(), compare=False)

    def com_ponto(self) -> str:
        return "".join("." if k in self.virgulas else c for k, c in enumerate(self.texto))


MAX_TEXTO = 10_000  # um texto calculado (juntar, trocar) tem até 10 000 caracteres

# nome: (aridade, descrição, exemplo). "n" é qualquer número de argumentos (ao menos um).
FUNCOES = {
    "juntar": ("n", diz("textos.junta_textos_ordem", "junta os textos, na ordem"), diz("textos.juntar_aco_1020_aco_1020", 'juntar("aço "; "1020") = "aço 1020"')),
    "comprimento": (1, diz("textos.numero_caracteres_texto", "número de caracteres do texto"), 'comprimento("viga") = 4'),
    "maiusculas": (1, diz("textos.texto_letras_maiusculas", "o texto em letras maiúsculas"), diz("textos.maiusculas_viga_v1_viga_v1", 'maiusculas("viga v1") = "VIGA V1"')),
    "minusculas": (1, diz("textos.texto_letras_minusculas", "o texto em letras minúsculas"), 'minusculas("VIGA") = "viga"'),
    "trocar": (3, diz("textos.troca_texto_cada_pedaco_igual", "troca, no texto, cada pedaço igual ao segundo pelo terceiro"), 'trocar("V1"; "1"; "2") = "V2"'),
    "texto": ((1, 2), diz("textos.numero_unidade_como_texto_casas", "o número (com a unidade) como texto, com as casas pedidas"),
              'texto(2,5 [m]; 2) = "2,50 m"'),
    "numero": (1, diz("textos.numero_escrito_texto_virgula_ponto", "o número escrito no texto (vírgula ou ponto; a unidade entre colchetes também vale)"),
               'numero("4,7 [kΩ]") = 4,7 kΩ'),
}
APELIDOS = {"maiúsculas": "maiusculas", "minúsculas": "minusculas", "número": "numero", "concatenar": "juntar",
            "concat": "juntar", "tamanho": "comprimento"}


class ErroDeTexto(Exception):
    pass


def eh_texto(q) -> bool:
    return isinstance(q, Texto)


def _texto(q, nome: str, posicao: str = "") -> str:
    if not isinstance(q, Texto):
        raise ErroDeTexto(diz("textos.pede_texto_juntar" if nome == "juntar" else "textos.pede_texto", f"{nome} pede texto entre aspas{posicao}"
                              + (": para um número, use texto(x; casas)" if nome == "juntar" else ""), nome=nome, posicao=posicao))
    return q.texto


def _limitar(t: str, virgulas: tuple = ()) -> Texto:
    if len(t) > MAX_TEXTO:
        raise ErroDeTexto(diz("textos.texto_longo_demais_caracteres", f"texto longo demais (mais de {MAX_TEXTO} caracteres)", MAX_TEXTO=MAX_TEXTO))
    return Texto(t, virgulas)


def _juntar(pedacos: list) -> Texto:
    """Os pedaços (Texto) em seguida, cada um com as vírgulas decimais dele."""
    virgulas, n = [], 0
    for p in pedacos:
        virgulas += [n + k for k in p.virgulas]
        n += len(p.texto)
    return _limitar("".join(p.texto for p in pedacos), tuple(virgulas))


def _trocar(t: Texto, de: Texto, para: Texto) -> Texto:
    pedacos, i = [], 0
    while (j := t.texto.find(de.texto, i)) >= 0:
        pedacos += [Texto(t.texto[i:j], tuple(k - i for k in t.virgulas if i <= k < j)), para]
        i = j + len(de.texto)
        if sum(len(p.texto) for p in pedacos) > MAX_TEXTO:
            break
    return _juntar([*pedacos, Texto(t.texto[i:], tuple(k - i for k in t.virgulas if k >= i))])


def chamar(nome: str, escrito: str, args: list):
    """Uma função de texto. Devolve Texto ou Grandeza (comprimento, numero)."""
    aridade = FUNCOES[nome][0]
    if aridade == "n":
        if not args:
            raise ErroDeTexto(diz("textos.pede_menos_texto", f"{escrito} pede ao menos um texto", escrito=escrito))
    else:
        aceitas = aridade if isinstance(aridade, tuple) else (aridade,)
        if len(args) not in aceitas:
            raise ErroDeTexto(diz("textos.pede_argumento", f"{escrito} pede {' ou '.join(map(str, aceitas))} argumento(s)", escrito=escrito, aceitas=ou(aceitas)))
    if nome == "juntar":
        for a in args:
            _texto(a, escrito)
        return _juntar(args)
    if nome == "comprimento":
        return U.pura(sp.Integer(len(_texto(args[0], escrito))))
    if nome == "maiusculas":
        _texto(args[0], escrito)
        return _juntar([Texto(c.upper(), (0,) if k in args[0].virgulas else ()) for k, c in enumerate(args[0].texto)])
    if nome == "minusculas":
        return Texto(_texto(args[0], escrito).lower(), args[0].virgulas)
    if nome == "trocar":
        t, de, para = (_texto(a, escrito) for a in args)
        if not de:
            raise ErroDeTexto(diz("textos.nao_pedaco_trocar_pode_vazio", f"{escrito}: o pedaço a trocar não pode ser vazio", escrito=escrito))
        return _trocar(*args)
    if nome == "texto":
        if isinstance(args[0], Texto):
            return args[0]
        novo = _numero_para_texto(args, escrito)
        return Texto(novo, tuple(k for k, c in enumerate(novo) if c == ","))
    if nome == "numero":
        return _texto_para_numero(_texto(args[0], escrito), escrito)
    raise ErroDeTexto(diz("textos.funcao_texto_motor_conhece", f"função de texto que o motor não conhece: {escrito}", escrito=escrito))


def _numero_para_texto(args: list, escrito: str) -> str:
    from . import calculo as C
    from . import matrizes as M
    q = args[0]
    if isinstance(q, M.Matriz):
        raise ErroDeTexto(diz("textos.pede_numero_vetor_nem_matriz", f"{escrito} pede um número, não um vetor nem uma matriz", escrito=escrito))
    casas = None
    if len(args) == 2:
        c = args[1]
        if isinstance(c, Texto) or isinstance(c, M.Matriz) or not c.sem_dimensao or not c.valor.is_Integer \
                or not -6 <= int(c.valor) <= 15:
            raise ErroDeTexto(diz("textos.casas_numero_inteiro_6_15", f"{escrito}: as casas são um número inteiro de -6 a 15", escrito=escrito))
        casas = int(c.valor)
    q = C._num(q)
    valor, unidade = U.valor_na_unidade(q, None)
    re_, im_ = C.partes(valor)
    if not im_.is_zero:
        texto, _l, _p = C.formatar_complexo(re_, im_, {"casas": casas} if casas is not None else {}, None,
                                                     C._letra_imaginaria())
        return f"({texto}) {unidade}" if unidade else texto
    texto, _n, unidade, _e = C.formatar_com_unidade(re_, unidade or None, casas,
                                                     "fixa" if casas is not None else None)
    return f"{texto} {unidade}" if unidade else texto


def _texto_para_numero(t: str, escrito: str):
    """numero("4,7"), numero("-2.5e3"), numero("4,7 [kΩ]"): só número, sinal e unidade; nada de conta."""
    from . import calculo as C
    from . import linear as L
    erro = diz("textos.nao_texto_numero", f'{escrito}: o texto "{t[:40]}" não é um número', escrito=escrito, t=t[:40])
    try:
        no = L.ler_expressao(t.strip())
    except L.ErroDeLeitura:
        raise ErroDeTexto(erro) from None

    def so_numero(n) -> bool:
        if isinstance(n, L.Numero):
            return True
        if isinstance(n, L.Oposto):
            return so_numero(n.arg)
        if isinstance(n, L.Medida):
            return so_numero(n.arg)
        return False

    if not so_numero(no):
        raise ErroDeTexto(erro)
    return C.avaliar_grandeza(no, C.Ambiente())
