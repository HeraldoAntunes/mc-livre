# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT

"""Orientação sobre a escrita da folha. Nunca reavaliar a conta para dar uma dica."""
from __future__ import annotations

import re
import unicodedata

from . import dicas
from .mensagens import diz, juntar, tem


def ordinal(texto, i, anteriores):
    """A tecla º pode representar grau depois de um número ou de )."""
    if not anteriores or (i+1 < len(texto) and (texto[i+1].isalnum() or texto[i+1] == "_")):
        return False
    ultimo = anteriores[-1]
    if ultimo.texto == ")":
        return True
    if ultimo.tipo != "num":
        return False
    # No editor, V1 chega separado em letra e número.
    return len(anteriores) == 1 or anteriores[-2].tipo != "letra" and anteriores[-2].texto != "_"


def leitura(texto, mensagem):
    """Traduzir apenas o diagnóstico de uma fórmula que o leitor já recusou."""
    if tem(mensagem, "linear.sobrou_unidade", "linear.nao_entendi_unidade"):
        if re.search(r"\\[dt]?frac\s*\{[^{}]*\}\s*\{[^{}]*;", texto):
            return diz("escrita.fracao", "O separador ficou dentro da fração. Saia da fração antes de separar os elementos do vetor.")
        plano = re.sub(r"\\(?:left|right)", "", texto)
        plano = re.sub(r"\\(?:[, :;!]|quad|thinspace)", " ", plano)
        if m := re.search(r"\[\s*([+-]?\d+(?:\s+[+-]?\d+){1,15})\s*\]", plano):
            vetor = "[" + "; ".join(m[1].split()) + "]"
            return diz("escrita.vetor", f"No vetor, separe os elementos com ponto e vírgula, como em {vetor}", vetor=vetor)
    if "\\" not in mensagem and not ("((" in mensagem and tem(mensagem, "linear.nao_entendi_unidade", "linear.sobrou_unidade")):
        return None
    if re.search(r"(?:\\cdot|\*)\s*(?:\\cdot|\*)", texto):
        return diz("escrita.potencia", "Falta um número entre dois sinais de multiplicação. Para elevar a uma potência, use ^ como em 2^3.")
    if re.search(r"(?:\\cdot|\*|\\times)\s*(?:\\degree|°|\^\{?\\circ)", texto):
        return diz("escrita.grau", "Escreva o grau junto ao número, como em 30°.")
    if re.search(r"\\(?:~|sim\b|tilde\b|\$)", texto):
        sinal = "$" if r"\$" in texto else "~"
        return diz("escrita.sinal", f"Não entendi o sinal {sinal}. Verifique a fórmula.", sinal=sinal)
    if tem(mensagem, "dicas.falta_numero_entre_dois_sinais"):
        return diz("escrita.operadores", "Falta um número entre os dois sinais. Confira a operação.")
    if tem(mensagem, "linear.nao_entendi_unidade", "linear.sobrou_unidade"):
        return diz("escrita.unidade", "Confira a unidade entre colchetes, como em 5 [m/s].")
    # Manter a dica já traduzida (por exemplo a posição de %), sem
    # repetir a parte do diagnóstico que expunha o comando do editor.
    for parte in getattr(mensagem, "partes", ()):
        if isinstance(parte, tuple) and parte[0].startswith("dicas.") and "\\" not in parte[2]:
            codigo, campos, dica = parte
            return diz(codigo, dica, **campos)
    return diz("escrita.simbolo", "Não reconheci um sinal da fórmula. Confira os símbolos e os parênteses.")


def _parecido(nome, amb):
    def simples(s):
        return "".join(c for c in unicodedata.normalize("NFD", s.casefold())
                       if not unicodedata.combining(c) and c != "_")
    chave = simples(nome)
    from . import calculo as C
    achados = [n for n, (_, q) in amb.nomes.items() if n != nome and not isinstance(q, C._Falhou) and simples(n) == chave]
    if len(achados) == 1:
        return achados[0]


def conta(mensagem, no, amb):
    from . import calculo as C, linear as L
    from .escrita import expr_linear

    nome = dicas._citado(mensagem)
    if not nome or not re.fullmatch(r"\w+", nome):
        return None
    if tem(mensagem, "unidades.unidade_desconhecida") and nome.casefold() == "kwh":
        return mensagem + ". " + diz("escrita.kwh", "Use [kWh].")
    if tem(mensagem, "calculo.nao_funcao", "calculo.pede_argumento", "calculo.nao_funcao_existe_ainda_definida"):
        chamada = next((n for n in C._nos(no) if isinstance(n, L.Chamada) and n.nome == nome), None)
        if chamada is None:
            return None
        args = chamada.args
        if tem(mensagem, "calculo.nao_funcao") and len(args) == 1:
            produto = f"{nome}*({expr_linear(args[0])})"
            return mensagem + ". " + diz("escrita.multiplicar", f"Para multiplicar, escreva {produto}", produto=produto)
        if nome == "raiz" and len(args) == 2 and nome not in amb.nomes:
            return mensagem + ". " + diz("escrita.raiz", "A raiz com índice é root(número; índice), como em root(27; 3), a raiz cúbica de 27")  # em raiz(27; 3) e raiz(3; 27), qual é o índice só a pessoa sabe
        inversa = {"asen": "arcsen", "acosen": "arccos", "atg": "arctg"}.get(nome)
        if inversa and len(args) == 1 and tem(mensagem, "calculo.nao_funcao_existe_ainda_definida"):
            exemplo = f"{inversa}({expr_linear(args[0])})"
            return mensagem + ". " + diz("escrita.inversa", f"Para a função inversa, use {exemplo}", exemplo=exemplo)
    if not tem(mensagem, "calculo.nao_ainda_definido_acima"):
        return None
    if achado := _parecido(nome, amb):
        return mensagem + ". " + diz("escrita.parecido", f"Existe {achado}. É esse o nome?", achado=achado)
    for n in C._nos(no):
        if not isinstance(n, L.Operacao) or n.op not in ("*", "/"):
            continue
        a, b = C._sem_parenteses(n.esq), C._sem_parenteses(n.dir)
        unidade = None
        if n.op == "*" and b == L.Nome(nome):
            if isinstance(a, L.Numero) and re.fullmatch(r"x\d+", nome):
                produto = f"{a.texto}*{nome[1:]}"
                return mensagem + ". " + diz("escrita.multiplicar", f"Para multiplicar, escreva {produto}", produto=produto)
            if isinstance(a, L.Graus) and nome in ("C", "F"):
                unidade = f"{expr_linear(a.arg)} [°{nome}]"
        # O editor pode colocar o número dentro ou fora da fração.
        if n.op == "*" and isinstance(b, L.Operacao) and b.op == "/" and b.esq == L.Nome(nome):
            numero, divisor = a, b.dir
        elif n.op == "/" and isinstance(a, L.Operacao) and a.op == "*" and a.dir == L.Nome(nome):
            numero, divisor = a.esq, b
        else:
            numero = divisor = None
        if isinstance(numero, L.Numero) and isinstance(divisor, L.Nome) and dicas._unidade(nome) and dicas._unidade(divisor.nome):
            unidade = f"{numero.texto} [{nome}/{divisor.nome}]"
        if unidade:
            return mensagem + ". " + diz("escrita.colchetes", f"Para indicar a unidade, use colchetes como em {unidade}", unidade=unidade)
    return None


def nota(r, no):
    from . import linear as L
    if isinstance(no, L.Definicao) and no.nome in ("e", "π", "pi") and r.valor is not None and not r.erro:
        nome = no.nome
        valor = r.valor + (f" [{r.unidade}]" if r.unidade else "")
        info = diz("escrita.constante", f"daqui para baixo, {nome} vale {valor}", nome=nome, valor=valor)
        r.aviso = juntar("; ", filter(None, (r.aviso, info)))
