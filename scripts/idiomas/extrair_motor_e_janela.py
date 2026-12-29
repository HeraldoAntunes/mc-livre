# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Lê os textos que o motor (Python) e a janela (Rust) mostram, com o arquivo e a linha, e escreve um JSON.

Não muda nada no programa. No motor lê pela árvore de sintaxe: as f-strings e as somas viram uma frase com campos entre
chaves, e cada texto diz se está num `raise`. Uso: python extrair_motor_e_janela.py RAIZ SAIDA.json
"""
import ast
import json
import re
import sys
from pathlib import Path

FORA_DO_MOTOR = {"cli.py"}  # as mensagens da linha de comando continuam em português na 1.1


def parece_texto(t: str) -> bool:
    limpo = re.sub(r"\{[^}]*\}", " ", t).strip()
    if not re.search(r"[^\W\d_]{3}", limpo):
        return False
    if re.match(r"\\|https?:|[\w./-]+\.(py|json|mcl|exe|txt|dll)$|--|</?\w|%[A-Z]", limpo):
        return False
    return bool(re.search(r"[\u00c0-\u024f]", limpo) or re.search(r"[^\W\d_]\s+\S", limpo) or re.search(r"(^|\s)[A-ZÀ-Ý][a-zà-ÿ]{2}", limpo))


def nome_do_campo(txt: str, usados: dict) -> str:
    palavras = [p for p in re.findall(r"[^\W\d]\w*", txt) if p not in ("str", "len", "self", "join", "format", "repr", "int", "sorted", "f")]
    nome = "n" if "len(" in txt else (palavras[-1] if palavras else "valor")
    base, k = nome, 2
    while usados.get(nome, txt) != txt:
        nome = f"{base}{k}"
        k += 1
    usados[nome] = txt
    return nome


def tem_texto(no) -> bool:
    if isinstance(no, ast.JoinedStr) or isinstance(no, ast.Constant) and isinstance(no.value, str):
        return True
    return isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add) and (tem_texto(no.left) or tem_texto(no.right))


def frase(no, usados, info) -> str:
    if isinstance(no, ast.Constant) and isinstance(no.value, str):
        return no.value
    if isinstance(no, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else campo(v.value, usados, info) for v in no.values)
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add) and tem_texto(no):
        return frase(no.left, usados, info) + frase(no.right, usados, info)
    return campo(no, usados, info)


def campo(no, usados, info) -> str:
    if tem_texto(no):
        return frase(no, usados, info)
    txt = ast.unparse(no)
    nome = nome_do_campo(txt, usados)
    info["campos"][nome] = txt
    if any(isinstance(n, ast.IfExp) and (tem_texto(n.body) or tem_texto(n.orelse)) for n in ast.walk(no)):
        info["escolhas"].append(nome)
    return "{" + nome + "}"


class Leitor(ast.NodeVisitor):
    def __init__(self, arquivo, saida):
        self.arquivo, self.saida, self.classe = arquivo, saida, ""

    def visit_Raise(self, no):
        antes = self.classe
        if isinstance(no.exc, ast.Call):
            self.classe = ast.unparse(no.exc.func).split(".")[-1]
        self.generic_visit(no)
        self.classe = antes

    def visit_Compare(self, no):
        for filho in (no.left, *no.comparators):
            if not tem_texto(filho):
                self.visit(filho)

    def visit_Subscript(self, no):
        self.visit(no.value)

    def visit_Expr(self, no):  # docstring
        if not (isinstance(no.value, ast.Constant) and isinstance(no.value.value, str)):
            self.generic_visit(no)

    def visit_Call(self, no):
        nome = ast.unparse(no.func).split(".")[-1]
        if nome in ("compile", "match", "search", "fullmatch", "sub", "findall", "split", "startswith", "endswith", "encode", "decode", "strip", "getattr", "hasattr", "open", "namedtuple"):
            self.visit(no.func)
            return
        self.generic_visit(no)

    def texto(self, no):
        info = {"campos": {}, "escolhas": []}
        t = frase(no, {}, info)
        if parece_texto(t):
            item = {"arquivo": self.arquivo, "linha": no.lineno, "onde": self.classe or "texto", "texto": t}
            if info["campos"]:
                item["campos"] = info["campos"]
            if info["escolhas"]:
                item["escolhas"] = info["escolhas"]
            self.saida.append(item)
        for n in ast.walk(no):
            if isinstance(n, ast.IfExp):
                for r in (n.body, n.orelse):
                    if tem_texto(r):
                        self.texto(r)

    def generic_visit(self, no):
        for _campo, valor in ast.iter_fields(no):
            for filho in valor if isinstance(valor, list) else [valor]:
                if isinstance(filho, ast.AST):
                    self.visit(filho) if not tem_texto(filho) else self.texto(filho)


def do_rust(codigo: str, arquivo: str, saida: list) -> None:
    corte = re.search(r"^#\[cfg\(test\)\]\s*\nmod ", codigo, flags=re.M)
    codigo = codigo[:corte.start()] if corte else codigo
    ficha = re.compile(r"//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\])'|r#\"(.*?)\"#|\"((?:\\.|[^\"\\])*)\"", re.S)
    for m in ficha.finditer(codigo):
        t = m[1] if m[1] is not None else m[2]
        if t is None:
            continue
        if m[2] is not None:
            t = re.sub(r"\\\n\s*", "", t)
            t = re.sub(r"\\u\{([0-9a-fA-F]+)\}", lambda h: chr(int(h[1], 16)), t)
            t = t.replace("\\n", "\n").replace("\\r", "\r").replace("\\t", "\t").replace('\\"', '"').replace("\\\\", "\\")
        if parece_texto(t):
            linha = codigo.count("\n", 0, m.start()) + 1
            antes = codigo[max(0, m.start() - 60):m.start()]
            nome = re.findall(r"([\w!:.]+)\(\s*$", antes)
            saida.append({"arquivo": arquivo, "linha": linha, "onde": nome[-1] if nome else "", "texto": t})


def main():
    raiz, destino = Path(sys.argv[1]), Path(sys.argv[2])
    motor, janela = [], []
    pasta = raiz / "motor" / "mc_motor"
    for p in sorted(pasta.rglob("*.py")):
        if p.name in FORA_DO_MOTOR:
            continue
        Leitor(p.relative_to(raiz).as_posix(), motor).visit(ast.parse(p.read_text(encoding="utf-8")))
    for p in sorted((raiz / "janela" / "src").rglob("*.rs")):
        do_rust(p.read_text(encoding="utf-8").replace("\r\n", "\n"), p.relative_to(raiz).as_posix(), janela)
    destino.write_text(json.dumps({"motor": motor, "janela": janela}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    erros = [m for m in motor if m["onde"] != "texto"]
    print(f"motor: {len(motor)} textos, {len({m['texto'] for m in motor})} distintos; {len(erros)} em raise, {len({m['texto'] for m in erros})} distintos")
    print(f"janela: {len(janela)} textos, {len({m['texto'] for m in janela})} distintos")


main()
