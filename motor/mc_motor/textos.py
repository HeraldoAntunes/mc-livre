# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Texto como valor dentro de uma fórmula.

Não confundir com a região de texto, que é escrita livre e não calcula. Aqui o texto é um valor entre aspas,
`t := "aço 1020"`, que se guarda num nome, passa por funções e se compara no `se` (`==` e `≡`). Texto não entra em
conta de número, nem em vetor ou matriz: dá erro claro.
"""
from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from . import unidades as U


@dataclass(frozen=True)
class Texto:
    texto: str


MAX_TEXTO = 10_000  # um texto calculado (juntar, trocar) tem até 10 000 caracteres

# nome: (aridade, descrição, exemplo). "n" é qualquer número de argumentos (ao menos um).
FUNCOES = {
    "juntar": ("n", "junta os textos, na ordem", 'juntar("aço "; "1020") = "aço 1020"'),
    "comprimento": (1, "número de caracteres do texto", 'comprimento("viga") = 4'),
    "maiusculas": (1, "o texto em letras maiúsculas", 'maiusculas("viga v1") = "VIGA V1"'),
    "minusculas": (1, "o texto em letras minúsculas", 'minusculas("VIGA") = "viga"'),
    "trocar": (3, "troca, no texto, cada pedaço igual ao segundo pelo terceiro", 'trocar("V1"; "1"; "2") = "V2"'),
    "texto": ((1, 2), "o número (com a unidade) como texto, com as casas pedidas",
              'texto(2,5 [m]; 2) = "2,50 m"'),
    "numero": (1, "o número escrito no texto (vírgula ou ponto; a unidade entre colchetes também vale)",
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
        raise ErroDeTexto(f"{nome} pede texto entre aspas{posicao}" + (": para um número, use texto(x; casas)"
                                                                         if nome == "juntar" else ""))
    return q.texto


def _limitar(t: str) -> Texto:
    if len(t) > MAX_TEXTO:
        raise ErroDeTexto(f"texto longo demais (mais de {MAX_TEXTO} caracteres)")
    return Texto(t)


def chamar(nome: str, escrito: str, args: list):
    """Uma função de texto. Devolve Texto ou Grandeza (comprimento, numero)."""
    aridade = FUNCOES[nome][0]
    if aridade == "n":
        if not args:
            raise ErroDeTexto(f"{escrito} pede ao menos um texto")
    else:
        aceitas = aridade if isinstance(aridade, tuple) else (aridade,)
        if len(args) not in aceitas:
            raise ErroDeTexto(f"{escrito} pede {' ou '.join(map(str, aceitas))} argumento(s)")
    if nome == "juntar":
        return _limitar("".join(_texto(a, escrito) for a in args))
    if nome == "comprimento":
        return U.pura(sp.Integer(len(_texto(args[0], escrito))))
    if nome == "maiusculas":
        return Texto(_texto(args[0], escrito).upper())
    if nome == "minusculas":
        return Texto(_texto(args[0], escrito).lower())
    if nome == "trocar":
        t, de, para = (_texto(a, escrito) for a in args)
        if not de:
            raise ErroDeTexto(f"{escrito}: o pedaço a trocar não pode ser vazio")
        return _limitar(t.replace(de, para))
    if nome == "texto":
        return Texto(_numero_para_texto(args, escrito))
    if nome == "numero":
        return _texto_para_numero(_texto(args[0], escrito), escrito)
    raise ErroDeTexto(f"função de texto que o motor não conhece: {escrito}")


def _numero_para_texto(args: list, escrito: str) -> str:
    from . import calculo as C
    from . import matrizes as M
    q = args[0]
    if isinstance(q, Texto):
        return q.texto
    if isinstance(q, M.Matriz):
        raise ErroDeTexto(f"{escrito} pede um número, não um vetor nem uma matriz")
    casas = None
    if len(args) == 2:
        c = args[1]
        if isinstance(c, Texto) or isinstance(c, M.Matriz) or not c.sem_dimensao or not c.valor.is_Integer \
                or not -6 <= int(c.valor) <= 15:
            raise ErroDeTexto(f"{escrito}: as casas são um número inteiro de -6 a 15")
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
    erro = f'{escrito}: o texto "{t[:40]}" não é um número'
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
