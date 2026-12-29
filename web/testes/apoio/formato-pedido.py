# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Execute na raiz com motor/.venv/Scripts/python.exe -I -B -X utf8 web/testes/apoio/formato-pedido.py.

Com --saida PASTA grava os memoriais, os pedidos, os resultados e a tabela de cobertura.
O modo padrão não grava nada, não abre a janela e usa apenas cálculos locais sem prazo.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

AQUI = Path(__file__).resolve()
PNG = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAA"
       "C0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


def bloco(id_, y, texto="", tipo="formula", x=20, atributos="", latex=None):
    if latex is not None:
        atributos += " latex=" + json.dumps(latex, ensure_ascii=False)
    a = f"id={id_} x={x} y={y} {atributos}".strip()
    return f"::: {tipo} {{{a}}}\n{texto}\n:::\n\n"


def casos():
    """Cada caso associa os itens do FORMATO às entradas e a controles independentes."""
    v1 = "mc-livre 1\n\n"
    # 1 in = 0,0254 m. Com unidade no divisor, 3/(4*0,0254) é um inverso de comprimento.
    for nome, letras, valor, unidade in [
        ("cru00", "3/4 [in] =", "0,01905", "m"),
        ("cru01", "3/4 [m] = [cm]", "75", "cm"),
        ("cru09", "q:=3/4 [m]", "0,75", "m"),
        ("cru10", "3/4 [m] =", "0,75", "m"),
        ("denominador", "3/(4 [m]) =", "0,75", "1/m"),
        ("decimal", "1,5/2,5 [km] =", "600", "m"),
    ]:
        define = nome == "cru09"
        texto = (v1 + bloco("z", 20, atributos="w=50 h=10", latex=cru(letras))
                 + bloco("u", 52, "q * 2 =" if define else "23+7 =", atributos="w=40 h=9"))
        if nome.startswith("cru"):  # os quatro arquivos da auditoria em CRLF com uma quebra final
            texto = texto.rstrip("\n").replace("\n", "\r\n") + "\r\n"
        yield nome, "2, 4 e 5 | LaTeX separado, campo de letras, unidade e dependência", texto, {
            "z": (valor, unidade), "u": ("1,5", "m") if define else ("30", None)}

    # R2 * 12 / (10000 + R2), antes e depois da redefinição de R2 (4700 e 5600).
    antigo = args.raiz / "motor/exemplos/divisor-sem-unidades.mcl"
    yield "divisor", "1 a 3 | Exemplo V1 sem medidas, subscritos e redefinição", antigo.read_bytes().decode(), {
        "b5": ("3,836734694", None), "b8": ("4,307692308", None)}

    yield "expressoes", "3, 3.3 a 3.6 | Função, ±, índice, sistema identidade, limite e lógica", (
        v1 + bloco("f", 20, "f(t) := t^2") + bloco("a", 35, "f(3) =") + bloco("b", 50, "2 ± 1 =")
        + bloco("c", 65, "v := [2 | 3]") + bloco("d", 80, "v_[2] := 4") + bloco("e", 95, "v_[2] =")
        + bloco("g", 110, "resolverlin([1; 0 | 0; 1]; v) =") + bloco("h", 125, "lim(1/x; x; ∞) =")
        + bloco("i", 140, "se(1 < 2 e 2 < 3; 9; 1) =")
    ), {"a": ("9", None), "b": ("[3 | 1]", None), "e": ("4", None), "g": ("[2 | 4]", None),
        "h": ("0", None), "i": ("9", None)}

    yield "linear", "3 a 5 | Linear antigo, parênteses e precedência do corpo sobre latex", (
        v1 + bloco("a", 20, "3/4 [in] =", latex=cru("9 ="))
        + bloco("b", 35, "(3/4) [in] =") + bloco("c", 50, latex=r"\frac{6}{2}=")
    ), {"a": ("29,52755906", "1/m"), "b": ("0,01905", "m"), "c": ("3", None)}

    # O trecho não é um campo de letras da caixa de fórmula. No trecho vale 3/(4 m).
    yield "trecho", "4, 5 e 7.1 | Mesma escrita no texto e na caixa de letras", (
        v1 + bloco("z", 20, latex=cru("3/4 [m] ="))
        + bloco("t", 35, r"[\\texttt\{3/4 \[m\] =\}]{formula} [2+3=]{formula}", "texto")
    ), {"z": ("0,75", "m"), "t~f1": ("0,75", "1/m"), "t~f2": ("5", None)}

    yield "indices", "3 e 5 | Subscrito e expoente Unicode no campo de letras", (
        v1 + bloco("a", 20, "k_1 := 7") + bloco("b", 35, latex=cru("k₁ := 9"))
        + bloco("c", 50, "k_1 =") + bloco("d", 65, "x := 3") + bloco("e", 80, latex=cru("x² ="))
    ), {"a": ("7", None), "b": ("9", None), "c": ("9", None), "e": ("9", None)}

    yield "legado", "1, 2, 3 e 5 | V1 sem opções, CRLF, ponto antigo, expoente vazio e palavras", (
        v1 + bloco("a", 20, "3.281 =") + bloco("b", 35, latex="2^{^{3}}=")
        + bloco("c", 50, latex=r"Texto\:livre") + bloco("d", 65, "2.5 =")
    ).replace("\n", "\r\n"), {"a": ("3,281", None), "b": ("8", None), "d": ("2,5", None)}

    yield "legado-ordem", "2, 5 e 7 | Manter a fórmula antiga de palavras que ancora a faixa", (
        v1 + bloco("a", 20, "q := 17") + bloco("b", 35, "h := 4")
        + bloco("c", 263, x=135, latex=r"Texto\:livre")
        + bloco("d", 264, "q*h =", x=80) + bloco("e", 266, "q := 6")
    ), {"d": ("68", None)}

    yield "limites", "1, 2 e 3.1 | Opções fora do contrato, página distante e quebra", (
        "mc-livre 1\ncasas: 2\n\n"
        + bloco("a", 30, "1/3 =") + bloco("b", 60, "1/8 =\ncasas: 16\nnotacao: ausente")
        + bloco("p", 80, "", "quebra", atributos="pagina=501")
        + bloco("c", 25, "3 =", atributos="pagina=1600")
    ), {"a": ("0,33", None), "b": ("0,13", None), "c": ("3", None)}

    yield "opcoes-invalidas", "1, 3.1 e 6.1 | Grafia não prevista no cabeçalho e ângulo do polar", (
        "mc-livre 1\ncasas: 2.0\nnotacao: Fixa\ncomplexo: Polar\nangulo: RADIANO\nsubstituir: 1\n\n"
        + bloco("a", 30, "1/3 =") + bloco("b", 50, "polar: 1\nde: 0\nate: 90\npontos: 2", "grafico")
    ), {"a": ("0,33", None), "b": "polar"}

    # Fora da escrita canônica, o contrato aqui é só a igualdade entre as vias.
    for i, casas in enumerate(("0x2", "0b10", "0o2", "1_0", "٣", "1e0")):
        yield f"casas{i}", "1 e 3.1 | Casas não canônicas, paridade sem ampliar a gramática", (
            f"mc-livre 1\ncasas: {casas}\n\n" + bloco("a", 20, "1/3 =")
        ), {}

    yield "futura", "1 | V2 em leitura, chave desconhecida", (
        "mc-livre 2\nfutura: sim\n\n" + bloco("z", 20, "2+2 =")
    ), {"z": ("4", None)}

    yield "recusas", "2, 3 e 5 | Data, definição quebrada, dependência e desligada", (
        v1 + bloco("a", 20, "q := 3") + bloco("b", 35, latex=cru("25/12/2031 ="))
        + bloco("c", 50, latex=cru("q := 3/4 [")) + bloco("d", 65, "q =")
        + bloco("e", 80, "desligada: sim", latex=cru("3/4 [in] ="))
        + bloco("f", 95, "7 =")
    ), {"b": "erro", "c": "erro", "d": "aviso", "e": "desligada", "f": ("7", None)}

    yield "faixa", "2 e 9 | caixa vazia, espaços, órfã e limite de 2,5 mm", (
        v1 + bloco("a", 20, "q := 17") + bloco("b", 35, "h := 4", atributos="secao=fantasma")
        + bloco("c", 263, x=135) + bloco("g", 263, "  ", "grafico", 125)
        + bloco("d", 264, "q*h =", x=80) + bloco("e", 266, "q := 6")
        + bloco("f", "62,1", "q =", x=90) + bloco("i", "64,6", "q := 11")
    ), {"d": ("24", None), "f": ("17", None)}

    for estado in ("aberta", "fechada"):
        yield estado, "2, 7, 7.1 e 9 | Seção, texto formatado, escapes, trecho vazio, ordem e quebra", (
            v1 + bloco("fim", 55, "b + 1 =", x=90)
            + bloco("s", 22, "Medidas", "secao", atributos="fechada=sim trancada=sim" if estado == "fechada" else "")
            + bloco("a", 31, "a := 3", atributos="secao=s")
            + bloco("t", 46, r"**Teste** [ ]{formula} [b:=2\\cdot a]{formula} [b=]{formula}"
                    "\n" r"\::: [b+4=]{formula}", "texto", "20,5", "secao=s")
            + bloco("p", 70, "", "quebra") + bloco("u", 20, "b =", atributos="pagina=2")
        ), {"t~f2": ("6", None), "t~f3": ("6", None), "t~f4": ("10", None),
            "fim": ("7", None), "u": ("6", None)}

    yield "opcoes", "1, 3.1, 3.2, 3.4 e 3.6 | Folha, cada linha, extremos, herança e substituição", (
        "mc-livre 1\ncasas: 3\nnotacao: engenharia\nsubstituir: sim\ncomplexo: polar\nangulo: radiano\n\n"
        + bloco("a", 20, "x := 2,5") + bloco("b", 35, "x =\nnotacao: fixa\ncasas: 2\nsubstituir: nao")
        + bloco("c", 50, "3+4i =\ncomplexo: retangular\nangulo: grau")
        + bloco("d", 65, "2,5 * y ->\nsimbolico: decimal\ncasas: 15\nnotacao: cientifica")
        + bloco("e", 80, "2,5 * y ->\nsimbolico: exato")
        + bloco("f", 95, "x := 0\ndesligada: sim") + bloco("g", 110, "x =\nsubstituir: sim")
        + bloco("h", 125, "2300000 =\ncasas: -6\nnotacao: automatica")
        + bloco("i", 140, "3+4i =\ncomplexo: polar\nangulo: radiano\nnotacao: engenharia")
    ), {"b": ("2,50", None), "f": "desligada", "g": ("2,500", None), "c": ("3 + 4i", None), "h": ("2000000", None)}

    yield "aluno", "1, 3.1, 3.7 e 4 | Só campos, livre sem valor, lista válida e divergente", (
        "mc-livre 1\nso_campos: sim\n\n" + bloco("a", 20, "m := 5 [kg]")
        + bloco("b", 35, 'm := "falta preencher" * 1 [kg]\ncampo: livre')
        + bloco("c", 50, "m =")
        + bloco("d", 65, "n := 2 [kg]\ncampo: lista\nopcoes: um = 1 [kg] | dois = 2 [kg]\nescolha: dois")
        + bloco("e", 80, "n = [g]") + bloco("f", 95, "n := 3\ncampo: lista\nopcoes: A = 1 | B = 2\nescolha: B")
        + bloco("g", 110, "n =") + bloco("h", 125, 'nome := "aço 1020"') + bloco("i", 140, "nome =")
    ), {"b": "aviso", "c": "aviso", "e": ("2000", "g"), "f": "aviso", "g": "aviso", "i": ("aço 1020", None)}

    yield "dados", "3.1, 3.3, 3.5, 6 e 6.1 | Dados, matriz, faixa, estatística, gráfico de vetores e desligado", (
        v1 + bloco("a", 20, "v := [1 | 2 | 3]\ndados: recolhidos")
        + bloco("b", 40, "w := [2 | 4 | 6]\ndados: abertos") + bloco("c", 60, "soma(w) =")
        + bloco("d", 75, "M := [1; 2 | 3; 4]") + bloco("e", 95, "M_[2; 1] =")
        + bloco("f", 110, "0; 0,5..1 =\ntabela: toda")
        + bloco("g", 130, "pontos: v; w\nnome: Medidas\nmarcador: quadrado", "grafico")
        + bloco("h", 200, "curva: desconhecida\ndesligada: sim", "grafico")
    ), {"c": ("12", None), "e": ("3", None), "g": "vetores", "h": "desligada"}

    yield "graficos", "6 a 6.2 | Curva, ponto, estilo, paramétrico, polar, 3D e variável por traço", (
        v1 + bloco("a", 20, "q := 3") + bloco("b", 35, "variavel: x\nde: 0\nate: 2\npontos: 3\ncurva: q*x\n"
                  "nome: Triplo\ncor: vermelho\ntraco: tracejado\nponto: 1; 3\nrotulo_x: Tempo\ngrade: nao", "grafico")
        + bloco("c", 100, "variavel: t\nde: 0\nate: 1\npontos: 3\ncurva: (t; t^2)\npolar: 1\nvariavel: θ\n"
                 "de: 0\nate: 90\nmesma_escala: sim", "grafico")
        + bloco("d", 165, "superficie: x+y\nvariavel: x\nde: 0\nate: 1\nvariavel_y: y\nde_y: 0\nate_y: 2\n"
                 "malha: 2; 2\nvista: 15; 25\ncurva3d: (t; t; t)\nvariavel_t: t\nde_t: 0\nate_t: 1\npontos: 2", "grafico")
    ), {"b": "funcao,pontos", "c": "parametrica,polar", "d": "3D"}

    yield "pagina", "1, 2, 8 e 10 | Imagem, anexo, logo, papel, PDF, cabeçalho, lixeira, resultados e desconhecidos", (
        "mc-livre 1\ntitulo: Teste\npapel: Carta paisagem\ncriado_por: teste\nautor: Autor fictício\n"
        "empurrar: nao\nsecoes_pdf: abertas\nmensagens_pdf: importantes\nprimeira_diferente: sim\n"
        "cabecalho_esquerda: {titulo}\nrodape_direita: {pagina}\nprimeira_cabecalho_centro: Teste\n"
        "logo: logo_cabecalho\nlogo_lugar: direita\nfutura: sim\n\n"
        + bloco("img", 20, "", "imagem", atributos='anexo=fig legenda="Uma figura"')
        + bloco("a", 90, "4 =\nfutura: valor", atributos="nova=sim")
        + f"::: anexo {{id=fig tipo=png}}\n{PNG}\n:::\n\n::: anexo {{id=logo_cabecalho tipo=png}}\n{PNG}\n:::\n\n"
        + "::: lixeira\n99 =\n:::\n\n::: resultados\nfalso\n:::\n\n::: futuro\n3 =\n:::\n"
    ), {"a": ("4", None)}

    for desligada in (False, True):
        # Combina a fração com unidade com um campo, uma seção fechada e uma curva consumidora.
        nome = "inativa" if desligada else "ativa"
        yield nome, "1, 3.1, 4, 5, 6 e 9 | Campo, fração decimal, seção trancada e curva", (
            "mc-livre 1\nso_campos: sim\nsubstituir: sim\nsecoes_recuo: s 35 40\n\n"
            + bloco("a", 20, "q := 2 [m]\ncampo: livre")
            + bloco("s", 35, "Entradas", "secao", atributos="fechada=sim trancada=sim")
            + bloco("b", 50, "desligada: sim" if desligada else "substituir: nao",
                    atributos="secao=s", latex=cru("q:=1,5/2 [m]"))
            + bloco("c", 65, "q = [cm]\ncasas: 1\nnotacao: fixa")
            + bloco("d", 85, "variavel: x\nde: 1\nate: 2\npontos: 2\ncurva: q*x\nunidade_y: cm", "grafico")
        ), {"c": ("200,0" if desligada else "75,0", "cm"), "d": "funcao"}


def leituras(blocos):
    return [{k: b.get(k) for k in ("id", "tipo", "valor", "numero", "preciso", "unidade", "erro", "aviso",
                                    "tipo_valor", "valor_latex", "partes", "dimensao", "mais_menos", "valores_latex",
                                    "substituir", "latex_substituida", "grafico", "tabela")}
            for b in blocos]


def conferir_controles(nome, resultados, esperado):
    por_id = {r["id"]: r for r in resultados}
    for id_, meta in esperado.items():
        r = por_id[id_]
        assert bool(r["erro"]) == (meta == "erro"), (id_, r)
        assert bool(r["aviso"]) == (meta == "aviso"), (id_, r)
        if isinstance(meta, tuple):
            assert (r["valor"], r["unidade"]) == meta, (id_, meta, r)
        elif meta in ("erro", "aviso", "desligada"):
            assert r["valor"] is None and r["numero"] is None, (id_, r)
            if meta == "desligada":
                assert r["tipo"] == meta
        elif meta == "3D":
            assert r["grafico"]["superficie"]["z"] == [[0, 1], [2, 3]]
            assert r["grafico"]["curvas3d"][0]["z"] == [0, 1]
        else:
            assert [s["tipo"] for s in r["grafico"]["series"]] == meta.split(",")
    for id_, r in por_id.items():
        if id_ not in esperado:
            assert not r["erro"] and not r["aviso"], (id_, r)
    if nome == "expressoes":
        assert por_id["b"]["mais_menos"] and len(por_id["b"]["valores_latex"]) == 2
        assert por_id["g"]["dimensao"] == [2, 1]
    if nome == "opcoes-invalidas":
        assert por_id["b"]["grafico"]["series"][0]["y"] == [0, 1]  # sen(0°), sen(90°)
    amostras = {"graficos": ("b", [0, 3, 6]), "dados": ("g", [2, 4, 6]),
                "ativa": ("d", [75, 150]), "inativa": ("d", [200, 400])}
    if nome in amostras:
        id_, y = amostras[nome]
        assert por_id[id_]["grafico"]["series"][0]["y"] == y


def conferir_pedido(a, b, caminho="pedido"):
    # JSON tem um só tipo numérico. Na comparação comum de Python, True == 1.
    if isinstance(a, dict) and isinstance(b, dict):
        assert a.keys() == b.keys(), (caminho, sorted(a.keys() ^ b.keys()))
        for k in a:
            conferir_pedido(a[k], b[k], caminho + "." + k)
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), (caminho, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            conferir_pedido(x, y, f"{caminho}[{i}]")
    else:
        assert a == b and isinstance(a, bool) == isinstance(b, bool), (caminho, a, b)


def executar(node, nome, texto, esperado, idioma):
    inicial = None
    for etapa in ("original", "reaberta"):
        arquivo = texto_para_folha(texto)
        assert bool(arquivo.get("somente_leitura")) == (nome == "futura")
        node.stdin.write(json.dumps(arquivo) + "\n")
        node.stdin.flush()
        web = json.loads(node.stdout.readline())
        memorial = cli.ler_texto(texto)
        motor = cli.pedido_do_memorial(memorial)
        tela = web["pedido"]
        janela = leituras(cli.calcular_regioes_latex(prazo=None, **tela)["blocos"])
        comando = leituras(cli.calcular_memorial(memorial)["blocos"])
        if args.saida:
            base = args.saida / f"{nome}-{etapa}"
            if idioma == "pt-BR":
                base.with_suffix(".mcl").write_bytes(texto.encode())
            prova = dict(idioma=idioma, ordem=web["ordem"], janela=tela, motor=motor,
                         resultados_janela=janela, resultados_memorial=comando, controles=esperado)
            (args.saida / f"{base.name}-{idioma}.json").write_text(
                json.dumps(prova, ensure_ascii=False, indent=2), encoding="utf-8")
        conferir_pedido(tela, motor)
        if nome == "trecho":
            assert [r.get("em_texto") for r in tela["regioes"]] == [None, True, None]
        assert web["ordem"] == [b["id"] for b in janela], web["ordem"]
        conferir_pedido(janela, comando, "resultado")
        conferir_controles(nome, janela, esperado)
        if inicial is not None:
            conferir_pedido(inicial, janela, "reabertura")
            return 2
        if nome == "futura":
            assert web["gravar"] is None and arquivo.get("motivo_somente_leitura")
            return 1
        inicial = janela
        texto = folha_para_texto(web["gravar"])
        if nome == "pagina":
            for marca in ("::: imagem", "::: anexo", "::: lixeira", "::: futuro", "futura: valor", "nova=sim",
                          "logo: logo_cabecalho", "primeira_diferente: sim", "mensagens_pdf: importantes"):
                assert marca in texto, marca
            assert "::: resultados" not in texto
        if nome == "dados":
            assert all(m in texto for m in ("dados: recolhidos", "dados: abertos", "tabela: toda"))


def analisar():
    if not __debug__:
        raise RuntimeError("Execute sem -O para conferir todas as asserções")
    if args.saida:
        args.saida.mkdir(parents=True, exist_ok=True)
    linhas = ["FORMATO | Prova | Caso | Idioma | Pedidos conferidos", "---|---|---|---|---"]
    falhas, total = [], 0
    for idioma in ("pt-BR", "en", "es", "ru", "zh"):
        cmd = ["node", str(AQUI.with_suffix(".mjs")), str(args.raiz), idioma]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8") as node:
            for nome, itens, texto, esperado in casos():
                try:
                    n = executar(node, nome, texto, esperado, idioma)
                    total += n
                except (AssertionError, KeyError, ValueError, TypeError) as e:
                    n = "FALHOU"
                    falhas.append(f"{nome} / {idioma} / {type(e).__name__} {e}")
                linhas.append(f"{itens} | {nome} | {idioma} | {n}")
            node.stdin.close()
            assert node.wait() == 0
    if args.saida:
        linhas += ["", "Cada par compara pedido integral, ordem de cálculo, respostas e controles.",
                   "A segunda leitura passa pela gravação da folha em memória. V2 só abre para leitura.",
                   "A língua é a preferência da tela no Node. Não há janela, renderização ou impressão.", *falhas]
        (args.saida / "tabela.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(json.dumps(dict(casos_por_idioma=len(list(casos())), idiomas=5, pedidos=total, falhas=falhas),
                     ensure_ascii=False, indent=2))
    return int(bool(falhas))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=AQUI.parents[3])
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    args.raiz = args.raiz.resolve()
    sys.path.insert(0, str(args.raiz / "motor"))
    from mc_motor import cli
    from mc_motor.formato import folha_para_texto, texto_para_folha
    from mc_motor.latex import cru

    sys.exit(analisar())
