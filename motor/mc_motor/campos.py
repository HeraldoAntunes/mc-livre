# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Os campos que o aluno preenche (docs/FORMATO.md, 3.1). O campo é uma definição comum, `m := 2 [kg]`, com opções na região:

- em branco, `m := "falta preencher" * 1` ou `m := "falta preencher" * 1 [kg]`, com `campo: livre` ou `campo: lista`: o nome fica sem valor, e quem o usa diz
  que falta preencher. Nunca vale um `m` definido mais acima. A conta de texto com número é de propósito: ela falha em toda versão, inclusive nas de antes dos
  campos, e um nome que falhou não entra em conta nenhuma. Só o texto não bastava: `m == "aço"` compara texto com texto e responderia não, calado;
- com lista, `opcoes: aço = 7850 [kg/m^3] | alumínio = 2700 [kg/m^3]` e `escolha: aço`. A fórmula guarda o valor da opção escolhida, e por isso a conta
  não depende da lista. Se alguém mudar a fórmula à mão, a escolha escrita na tela mentiria: aí o campo não vale até se escolher de novo."""
from __future__ import annotations

from .mensagens import Molde, diz
from . import linear as L

EM_BRANCO = "falta preencher"  # a marca no arquivo: não muda, nem com a interface em outra língua (docs/FORMATO.md)
FALTA = diz("campos.falta_preencher", "falta preencher")  # o que se diz na tela; este se traduz
FORA_DA_LISTA = Molde("campos.nao_valor_opcao_escolhida_escolha", "o valor não é o da opção escolhida ({}). Escolha de novo", "valor")


def ler_lista(texto: str) -> dict:
    """`aço = 7850 [kg/m^3] | alumínio = 2700 [kg/m^3]` -> {nome: valor}. O que não se lê fica de fora."""
    saida = {}
    for parte in str(texto).split("|"):
        nome, sinal, valor = parte.partition("=")
        if sinal and nome.strip() and valor.strip():
            saida[nome.strip()] = valor.strip()
    return saida


def em_branco(no) -> bool:
    if not isinstance(no, L.Definicao) or not isinstance(no.expr, L.Operacao) or no.expr.op != "*":
        return False
    texto, um = no.expr.esq, no.expr.dir
    um = um.arg if isinstance(um, L.Medida) else um
    return isinstance(texto, L.Texto) and texto.valor == EM_BRANCO and isinstance(um, L.Numero) and um.valor == 1


def conferir(no, opcoes) -> str | None:
    """Por que este campo não tem valor, ou None (a região não é campo, ou está em ordem)."""
    if not isinstance(opcoes, dict) or not isinstance(no, L.Definicao):
        return None
    if opcoes.get("campo") in ("livre", "lista") and em_branco(no):
        return FALTA
    if not opcoes.get("opcoes"):
        return None
    from .escrita import expr_linear
    escolha = str(opcoes.get("escolha") or "").strip()
    valor = ler_lista(opcoes["opcoes"]).get(escolha)
    try:
        igual = valor is not None and expr_linear(L.ler_formula(f"x := {valor}").expr) == expr_linear(no.expr)
    except L.ErroDeLeitura:
        igual = False
    return None if igual else FORA_DA_LISTA.format(escolha or "nenhuma")
