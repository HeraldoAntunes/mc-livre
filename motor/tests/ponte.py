# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""A ponte entre a tela e o motor: o que se digita, tecla por tecla, tem de chegar ao motor como a conta que se quis escrever.

`python tests/ponte.py pedir` grava a lista do que digitar (nomes, unidades, constantes e os exemplos do guia e da ajuda) em web/testes/apoio/digitar.json;
`node web/testes/apoio/ponte.mjs` digita tudo no programa montado e grava o LaTeX em web/testes/apoio/digitado.json; tests/test_ponte.py compara as duas pontas."""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
APOIO = RAIZ / "web" / "testes" / "apoio"
CTRL_G = "⌃"
DIREITA = "→"  # a seta do teclado: sai do expoente, do denominador ou do índice


def teclas(no) -> str:
    """O que uma pessoa digita para escrever a árvore, com a seta para sair da fração e do expoente."""
    from mc_motor import linear as L
    from mc_motor.escrita import unidade_linear
    t = teclas

    def fechado(n):  # o que a barra ou o expoente pega sozinho
        return t(n) if isinstance(n, (L.Numero, L.Nome, L.Parenteses, L.Chamada, L.Indice)) else f"({t(n)})"

    if isinstance(no, L.Numero):
        return no.texto
    if isinstance(no, L.Nome):
        base, _, sub = no.nome.partition("_")
        for grega, latina in {"α": "a", "μ": "m", "µ": "m"}.items():  # no índice, a letra e Ctrl+G
            sub = sub.replace(grega, latina + CTRL_G)
        return base + (f"_{sub}{DIREITA}" if sub else "")
    if isinstance(no, L.Parenteses):
        return f"({t(no.expr)})"
    if isinstance(no, L.Oposto):
        return f"-{t(no.arg)}"
    if isinstance(no, L.Graus):
        return f"{t(no.arg)}°"
    if isinstance(no, L.Fatorial):
        return f"{t(no.arg)}!"
    if isinstance(no, L.Medida) and no.direta:
        return f"{t(no.arg)}%"
    if isinstance(no, L.Medida):
        return f"{t(no.arg)} [{unidade_linear(no.unidade.expr).replace('/', '/')}]"
    if isinstance(no, L.Operacao):
        if no.op == "/":
            return f"{fechado(no.esq)}/{fechado(no.dir)}{DIREITA}"
        if no.op == "^":
            return f"{fechado(no.esq)}^{fechado(no.dir)}{DIREITA}"
        return f"{t(no.esq)}{no.op if no.op not in ('e', 'ou', 'xor') else f' {no.op} '}{t(no.dir)}"
    if isinstance(no, L.Nao):
        return f"não({t(no.arg)})"
    if isinstance(no, L.Chamada):
        return f"{no.nome}({'; '.join(map(t, no.args)).replace('; ', ';')})"
    if isinstance(no, L.MatrizLiteral):
        return "[" + "|".join(";".join(map(t, linha)) for linha in no.linhas) + "]"
    if isinstance(no, L.Texto):
        return f'"{no.valor}"'.replace("Ω", "V")  # o texto entra como está; a letra grega dele não tem tecla
    if isinstance(no, L.Definicao):
        return f"{t(L.Nome(no.nome))}:{t(no.expr)}" + ("->" if no.simbolica else "")
    if isinstance(no, L.DefinicaoDeFuncao):
        return f"{t(L.Nome(no.nome))}({';'.join(no.params)}):{t(no.expr)}" + ("->" if no.simbolica else "")
    if isinstance(no, L.Pergunta):
        return f"{t(no.expr)}=" + (f"[{unidade_linear(no.unidade.expr)}]" if no.unidade else "")
    if isinstance(no, L.Simbolica):
        return f"{t(no.expr)}->"
    raise NotImplementedError(type(no).__name__)


GREGAS_DIGITADAS = {"α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "Δ": "Delta", "ε": "varepsilon", "θ": "theta", "λ": "lambda", "µ": "mu", "μ": "mu", "ν": "nu", "π": "pi",
                    "ρ": "rho", "σ": "sigma", "Σ": "Sigma", "τ": "tau", "φ": "varphi", "Φ": "Phi", "ω": "omega", "Ω": "Omega", "η": "eta", "ψ": "psi"}


def no_teclado(t: str) -> str:
    """As letras gregas e os sinais que não têm tecla, do jeito que se digitam."""
    for de, para in {**GREGAS_DIGITADAS, "∞": "oo", "≥": ">=", "≤": "<=", "≠": "<>"}.items():
        t = t.replace(de, para)
    return t


def exemplos() -> list:
    """As contas escritas no guia, na ajuda e no catálogo do agente que o motor lê."""
    from mc_motor import catalogo
    from mc_motor import linear as L
    textos = re.findall(r"`([^`\n]+)`", (RAIZ / "docs" / "GUIA-DE-USO.md").read_text(encoding="utf-8"))
    textos += [ex for _d, ex in catalogo.FUNCOES.values()]
    saida = []
    for t in textos:
        t = t.replace("·", "*").replace("\\|", "|").replace("−", "-").replace("→", "->")
        for candidato in (t, re.split(r"(?<![:<>=!])=(?!=)", t)[0].strip() + " =", t.split("->")[0].strip() + " ->"):
            if not re.search(r"[(\^/*+\[]|:=", candidato) or re.search("…|\\.\\.\\.|[²³]|\\) ou ", candidato):  # reticências, ² e prosa
                continue
            try:
                no = L.ler_formula(candidato)
                teclas(no)
            except Exception:  # noqa: BLE001 - texto do guia que não é conta
                continue
            saida.append(candidato)
            break
    return list(dict.fromkeys(saida))


# a tabela de construcoes.py, tecla por tecla: cada bloco pronto (a seta sai dele), seguido de cada coisa que pode vir depois
TECLAS_DO_BLOCO = {
    "número": "6", "letra": "x", "fração": "6/2→", "fração quebrada": "3/2→", "fração na fração, em cima": "(12/2→)/3→", "fração na fração, embaixo": "6/4/2→→", "fração com soma": "(x+2)/3-1→", "fração negativa em cima": "(-6)/2→",
    "raiz": "sqrt(16)", "raiz de fração": "sqrt(8/2→)", "potência": "2^2→", "expoente fração": "4^2/4→→", "expoente negativo": "2^-1→", "fração ao quadrado": "(4/2→)^2→", "menos número": "-3", "menos fração": "-6/2→",
    "parênteses com soma": "(1+2)", "parênteses com fração": "(6/2→)", "parênteses com menos": "(-3)", "função": "exp(0)", "função por extenso": "max(2;3)", "função da folha": "f(1)", "fatorial": "3!", "com unidade": "6[m]", "fração com unidade": "6[m]/2→", "porcento": "50%",
}
TECLAS_DO_SEGUINTE = {"unidade": "[m]", "%": "%", "°": "°", "fatorial": "!", "quadrado": "^2→", "expoente negativo": "^-1→", "vezes letra": "*x", "vezes fração": "*3/2→", "mais": "+2", "menos fração": "-3/2→"}


def construcoes() -> list:
    """[(família, texto, teclas)]: o texto certo vem da árvore montada aqui, e não do que o leitor da tela entende."""
    from construcoes import BLOCOS, SEGUINTES, SOLTOS
    from mc_motor.escrita import linear
    from mc_motor.latex import ler_latex
    saida = []
    for b, digitado in TECLAS_DO_BLOCO.items():
        for s, depois in TECLAS_DO_SEGUINTE.items():
            if s in ("quadrado", "expoente negativo") and b in ("com unidade", "porcento"):
                continue  # recusada com explicação; está em test_leitura_ambigua.py
            if b in ("potência", "expoente fração", "expoente negativo", "fração ao quadrado") and s in ("quadrado", "expoente negativo"):
                continue  # dois expoentes seguidos: a tela não escreve
            texto = linear(ler_latex(BLOCOS[b][0] + (SEGUINTES.get(s) or SOLTOS[s])[0] + "="))
            if b == "letra" and s == "unidade":
                depois = " [m]"  # colado no nome, o colchete é o índice
            saida.append(["construção", texto, no_teclado(digitado + depois + "=")])
    vistos = {}
    for f, texto, teclas_ in saida:
        vistos.setdefault(texto, [f, texto, teclas_])
    return list(vistos.values())


# contas como um aluno digita, sem parênteses e sem espaços: o texto que o motor tem de entender, ou o pedaço da mensagem da recusa. Aqui o esperado é escrito à mão
DO_ALUNO = {
    "2x=": "2 * x =", "2(3)=": "2 * (3) =", "(2)(3)=": "(2) * (3) =", "3x+2y=": "3 * x + 2 * y =", "2pi=": "2 * π =", "5!=": "5! =", "n!=": "n! =", "3!+5!=": "3! + 5! =", "x²=": "x^2 =", "10%=": "10% =", "3.5*2=": "3,5 * 2 =",
    "a<=b=": "a <= b =", "4>=3=": "4 >= 3 =", "5<>4=": "5 <> 4 =", "a!=b=": "recusa: use o ≠ do menu", "5+-3=": "5 + -3 =", "-3+-2=": "-3 + -2 =", "1..3=": "1..3 =", "2-3x=": "2 - 3 * x =", "-3^2→=": "-3^2 =", "2^3^2→→=": "2^(3^2) =", "1/2x→=": "1 / (2 * x) =", "5!/3!→=": "5! / 3! =", "x/2→*3=": "x / 2 * 3 =",
    "d/dt→-v=": "d / dt - v =", "?x^2→=": "derivada(x^2; x; x) =", "1/2→[m]=": "(1 / 2) [m] =", "x:2,5": "x := 2,5",
    "2+cos 2x=": "recusa: Escreva cos(2x) ou cos(2)·x", "2+sen 2x=": "recusa: Escreva sen(2x) ou sen(2)·x", "2+sen2x=": "recusa: Escreva sen(2x) ou sen(2)·x", "ln2x=": "recusa: Escreva ln(2x) ou ln(2)·x", "2+sen30°=": "recusa: Escreva sen(30°)", "2+cos2pi=": "recusa: Escreva cos(2pi) ou cos(2)·pi", "raiz4=": "recusa: Escreva raiz(4)",
    "F*cos theta*d=": "F * cos(θ) * d =", "m*g*sen theta*d=": "m * g * sin(θ) * d =", "2*ln x*L=": "2 * ln(x) * L =", "F*cos 30°*d=": "F * cos(30°) * d =", "1/2→*a*b*sen theta*h=": "1 / 2 * a * b * sin(θ) * h =", "sen theta*cos theta=": "sin(θ) * cos(θ) =",
    "P*cos theta/2→=": "P * cos(θ / 2) =", "cos 2*x=": "recusa: ou", "4[s]^3→=": "recusa: Escreva 4 [s^3] ou (4 [s])^3",
    "5[m]^2→=": "recusa: Escreva 5 [m^2] ou (5 [m])^2", "2**3=": "recusa: entre dois sinais", "10:2=": "recusa: Para dividir, use /", "2^3=": "2^3 =", "3->2=": "recusa: sobrou",
}


def pedidos() -> list:
    """[(família, texto linear, teclas)]."""
    from mc_motor import linear as L
    from mc_motor import unidades as U
    nomes = json.loads((RAIZ / "web" / "src" / "nomes.json").read_text(encoding="utf-8"))
    lista = [("função", f"{n}(x)" if n in ("sqrt", "raiz") else f"{n}(x; 2)", None) for n in nomes["funcoes"]] + [("constante", f"2*{n}", None) for n in nomes["constantes"]]
    lista += [("unidade", f"2 [{u}]", None) for u in unidades_para_digitar(U)]
    lista += [("dentro", f"{n}([1; 2 | 2; 4])", None) for n in ("inversa", "autovalores", "det", "posto", "transposta", "norma", "linhas")]
    lista += [("dentro", t, None) for t in ("media([1 | 2 | 3]) =", "raiz(inversa([1; 2 | 3; 4])) =", "max(media([1 | 2]); 3) =", "norma([3; 4])/2 =")]
    lista += [("fração", f"{a}/{b} =", None) for a, b in ((1, 5), (1, 12), (12, 5), (3, 8), (2, 10))]
    lista += [("fração", t, None) for t in ("1/3+1/5 =", "1/2*3 =", "(1/2)^2 =", "2^(1/3) =", "1/(1/2+1/3) =", "x/2+1/x =", "sqrt(1/2) =", "sqrt(2)+1 =", "sqrt(sqrt(2)+1)*3 =",
                                            "2 [m]/5 [s] =", "9,8 [m/s^2]*2 [s] =", "1/2 [1/s] =")]
    lista += [("nome", f"{n} := 3", None) for n in ("valor", "vetor", "motor", "pino", "piso", "muro", "nuvem", "etapa", "sinal", "interno", "andar", "nota", "tempo", "custo", "fator", "massa",
                                                    "V_max", "R_1", "σ_adm", "x_or", "total", "area", "inicio", "taxa", "limite", "dx", "soma", "chave", "espessura")]
    lista += [("guia", t, None) for t in exemplos()]
    saida = []
    for familia, texto, _t in lista:
        no = L.ler_formula(texto) if familia not in ("função", "constante", "unidade", "dentro") or texto.endswith("=") else L.ler_expressao(texto)
        saida.append([familia, texto, no_teclado(teclas(no))])
    ja = {t for _f, t, _k in saida}
    return saida + [c for c in construcoes() if c[1] not in ja] + [["aluno", f"aluno: {t}", t] for t in DO_ALUNO]


def unidades_para_digitar(U) -> list:
    nomes = [n for n in U.UNIDADES if not re.search(r"\s", n)]
    return sorted(set(nomes) | {"kPa", "MPa", "kN", "mA", "kΩ", "µF", "nF", "MHz", "GW", "mm", "cm", "km", "kg", "mV", "kJ", "hPa", "J/(g*°C)", "W/(m*°C)", "1/°C", "t/ha"})


def le_igual(texto: str, latex: str) -> str | None:
    """None se as duas escritas são a mesma conta; senão, o que o motor entendeu."""
    from mc_motor import linear as L
    from mc_motor.escrita import expr_linear, linear
    from mc_motor.latex import ler_expressao_latex, ler_latex
    if texto.startswith("aluno: "):
        esperado = DO_ALUNO[texto.removeprefix("aluno: ")]
        try:
            lido = linear(ler_latex(latex, ("d", "dt")))
        except L.ErroDeLeitura as e:
            lido = f"recusa: {e}"
        return None if (esperado.removeprefix("recusa: ") in lido if esperado.startswith("recusa: ") else normal(L.ler_formula(esperado)) == normal(L.ler_formula(lido)) if not lido.startswith("recusa") else False) else lido
    formula = bool(re.search(r"(=\s*(\[.*\])?|->)\s*$|:=", texto))
    certo = L.ler_formula(texto) if formula else L.ler_expressao(texto)
    try:
        lido = (ler_latex if formula else ler_expressao_latex)(latex)
    except (L.ErroDeLeitura, ValueError) as e:
        return f"não leu: {e}"
    a, b = normal(certo), normal(lido)
    if a != b:
        return str(linear(lido) if formula else lido)
    # o motor calcula o texto, e não a árvore da tela: a conta tem de continuar a mesma depois de escrita (½ [m] virava 1 / 2 [m], que é 1/(2 [m]))
    volta = L.ler_formula(linear(lido)) if formula else L.ler_expressao(expr_linear(lido))
    return None if normal(volta) == a else f"ao virar texto, mudou: {linear(lido) if formula else expr_linear(lido)}"


def normal(no):
    """A árvore sem o que é só escrita: parênteses, o apelido da função e a letra grega por extenso."""
    from mc_motor import calculo as C
    from mc_motor import linear as L
    if isinstance(no, L.Parenteses):
        return normal(no.expr)
    if isinstance(no, L.Numero):
        return ("n", no.valor)
    if isinstance(no, tuple):
        return tuple(map(normal, no))
    if isinstance(no, L.Chamada) and no.nome == "não" and len(no.args) == 1:  # não(x > 5) digitado é a mesma negação
        return normal(L.Nao(no.args[0]))
    if isinstance(no, L.Chamada):
        return ("f", C.nome_oficial(no.nome), tuple(map(normal, no.args)))
    if isinstance(no, L.Texto):
        return ("t", no.valor.replace("Ω", "V"))
    if isinstance(no, L.Nome):
        return ("v", _grafia(no.nome))
    if hasattr(no, "__dataclass_fields__"):
        return (type(no).__name__, *(normal(getattr(no, c)) for c in no.__dataclass_fields__))
    return no


_GREGAS = {"alpha": "α", "beta": "β", "pi": "π"}


def _grafia(nome: str) -> str:
    from mc_motor import unidades as U
    return _GREGAS.get(nome, U.normalizar(nome))

if __name__ == "__main__" and sys.argv[1:] == ["pedir"]:
    APOIO.joinpath("digitar.json").write_text(json.dumps(pedidos(), ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print(len(pedidos()))
