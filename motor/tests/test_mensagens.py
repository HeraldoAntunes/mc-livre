# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""As mensagens por código (mc_motor/mensagens.py): toda mensagem tem um código do catálogo, com o mesmo texto e os mesmos campos; nenhum erro sai sem
código; e cada ponto que decide pela mensagem reconhece exatamente as que o texto reconhecia."""
import ast
import json
import pickle
import re
from pathlib import Path

import pytest

from mc_motor import calculo as C
from mc_motor import linear as L
from mc_motor import mensagens as G

RAIZ = Path(__file__).resolve().parents[2]
PT = json.loads((RAIZ / "idiomas" / "pt-BR" / "motor.json").read_text(encoding="utf-8"))
MOTOR = RAIZ / "motor" / "mc_motor"
FORA = {"cli.py"}  # a linha de comando fica em português
ERROS = {"ErroDeCalculo", "ErroDeLeitura", "ErroDeUnidade", "ErroDeTexto", "Aviso", "NaoSimbolico", "DominioIncerto", "ForaDoDominio", "_Inconclusivo", "erro"}


def _texto(no) -> str:
    if isinstance(no, ast.Constant):
        return str(no.value)
    if isinstance(no, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else _texto(v.value) if isinstance(v.value, (ast.Constant, ast.JoinedStr)) else "{}" for v in no.values)
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add):
        return _texto(no.left) + _texto(no.right)
    return "{}"


def _chamadas():
    for p in sorted(MOTOR.rglob("*.py")):
        if p.name in FORA or p.parent.name == "mcp":
            continue
        for no in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id in ("diz", "Molde") and not isinstance(no.args[0], ast.Name):
                yield f"{p.name}:{no.lineno}", no


def _codigos(no) -> list[str]:
    if isinstance(no, ast.Constant):
        return [no.value]
    if isinstance(no, ast.Attribute):  # self.codigo, dentro de Molde
        return []
    if isinstance(no, ast.IfExp):
        return _codigos(no.body) + _codigos(no.orelse)
    if isinstance(no, ast.BinOp):
        return [a + b for a in _codigos(no.left) for b in _codigos(no.right)]
    molde = re.compile("".join(re.escape(v.value) if isinstance(v, ast.Constant) else r"\w+" for v in no.values))
    return [k for k in PT if molde.fullmatch(re.sub(r"\.(one|other)$", "", k))]


def _do_catalogo(codigo: str) -> list[str]:
    return [PT[k] for k in (codigo, f"{codigo}.one", f"{codigo}.other") if k in PT]


def test_toda_mensagem_esta_no_catalogo_com_o_mesmo_texto_e_os_mesmos_campos():
    n = 0
    for onde, no in _chamadas():
        codigos = _codigos(no.args[0])
        if not codigos and onde.startswith("mensagens.py"):
            continue
        assert codigos, onde
        for codigo in codigos:
            textos = _do_catalogo(codigo)
            assert textos, f"{onde}: falta {codigo}"
            pede = {c for t in textos for c in re.findall(r"\{(\w+)\}", t)}
            if no.func.id == "diz" and not any(k.arg is None for k in no.keywords):
                tem = {k.arg for k in no.keywords}
                assert pede <= tem and (len(codigos) > 1 or tem <= pede), f"{onde}: {codigo} pede {pede}, e recebe {tem}"
            if len(codigos) == 1 and no.func.id == "diz" and not onde.startswith("mensagens.py") and not any(isinstance(n, ast.IfExp) for n in ast.walk(no.args[1])):
                assert re.sub(r"\{\w+\}", "{}", textos[0]) == _texto(no.args[1]), f"{onde}: {codigo}"
            n += 1
    assert n > 750


def test_nenhum_erro_sai_sem_codigo():
    soltos = []
    for p in sorted(MOTOR.glob("*.py")):
        if p.name in FORA:
            continue
        for no in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if not isinstance(no, ast.Raise) or not isinstance(no.exc, ast.Call) or ast.unparse(no.exc.func).split(".")[-1] not in ERROS or not no.exc.args:
                continue
            a = no.exc.args[0]
            if isinstance(a, ast.JoinedStr) or isinstance(a, ast.Constant) and a.value or isinstance(a, ast.Call) and ast.unparse(a.func) == "str":
                soltos.append(f"{p.name}:{no.lineno} {ast.unparse(a)}")
    assert soltos == []


def test_nenhuma_chave_do_motor_sobra():
    usados = {re.sub(r"\.(one|other)$", "", c) for _, no in _chamadas() for c in _codigos(no.args[0])}
    fora = re.compile(r"(cli|catalogo|constantes|agente|selos|formato|unidades\.fonte|condicoes\.(a|de|para|para_intervalo))\b")  # listas, agente, selo e modelo da folha: a tela acha pelo texto
    assert [k for k in PT if re.sub(r"\.(one|other)$", "", k) not in usados and not fora.match(k)] == []


@pytest.mark.parametrize("familia, texto", [
    (G.DO_DETERMINANTE, r"\bdet"), (G.DERIVADA_NAO_EXISTE, r"^a derivada não existe neste ponto"), (G.INTEGRAL_NAO_EXISTE, r"a integral não existe"),
    (G.DIVISAO_POR_ZERO, r"divisão por zero"), (G.INCONCLUSIVAS, r"inconclusivo|demorou demais|não convergiu"), (("matrizes.matriz_singular_det_0_inversa",), r"singular"),
])
def test_cada_decisao_reconhece_as_mesmas_mensagens_de_antes(familia, texto):
    certos = {k for k, v in PT.items() if re.search(texto, v) and not k.startswith(("selos.", "agente.", "catalogo.", "constantes."))}
    assert certos == {k for k in PT if G.tem(G.diz(k, PT[k]), *familia)}


def test_a_frase_e_um_texto_que_guarda_o_codigo():
    f = G.diz("matrizes.divisao_zero", "divisão por zero")
    assert f == "divisão por zero" and hash(f) == hash("divisão por zero") and {f} == {"divisão por zero"}
    assert pickle.loads(pickle.dumps(f)).partes == f.partes
    duas = G.juntar("; ", sorted([f, G.diz("a.b", "aviso {}".format(2), n=2)]))
    assert duas == "aviso 2; divisão por zero" and G.codigos(duas) == {"a.b", "matrizes.divisao_zero"}
    assert G.para_json(duas) == [{"codigo": "a.b", "texto": "aviso 2", "campos": {"n": 2}}, "; ", {"codigo": "matrizes.divisao_zero", "texto": "divisão por zero"}]
    assert ("resolver: " + f) == "resolver: divisão por zero" and G.tem("resolver: " + f, "matrizes.*")
    assert G.para_json("texto solto") is None and G.juntar("; ", ["a", "b"]) == "a; b"
    por_fora = G.diz("x.y", "por fora: divisão por zero", e=C.ErroDeCalculo(f), texto="ok")  # campo com o nome de um argumento
    assert G.tem(por_fora, "matrizes.divisao_zero")


def _linha(texto: str, *antes: str) -> dict:
    return [r.como_dict() for r in C.calcular_formulas([(f"a{k}", a) for k, a in enumerate(antes)] + [("x", texto)])][-1]


@pytest.mark.parametrize("texto, codigo, fim", [
    ("max(1, 2) =", "linear.nao_entendi_sinal", "max(1; 2)"), ("5 * =", "linear.nao_esperava_aqui", "Falta um número antes do ="),
    ("2 * * 3 =", "linear.nao_esperava_aqui", "A potência leva ^: 2^3"), ("(2 + 3 =", "linear.esperava", "Falta fechar um parêntese"),
    ("2 + 3) =", "linear.sobrou_fim_formula", "Há um parêntese fechado a mais"), ("√4 =", "linear.nao_entendi_sinal", "A raiz é raiz(4)"),
    ("seno(1) =", "calculo.nao_funcao_existe_ainda_definida", "Use sen(x)"), ("pow(2; 3) =", "calculo.nao_funcao_existe_ainda_definida", "A potência leva ^: 2^3"),
    ("3 [hr] =", "unidades.unidade_desconhecida", "Use [h]"), ("senx =", "calculo.nao_ainda_definido_acima", "escreva sen(x)"), ("1/0 =", "calculo.divisao_zero*", "divisão por zero"),
])
def test_a_dica_sai_pelo_codigo(texto, codigo, fim):
    r = _linha(texto)
    dito = r["erro"] or r["aviso"]
    partes = r.get("erro_partes") or r.get("aviso_partes")
    assert partes and G.em_texto(partes) == dito
    assert fim is None or dito.endswith(fim), dito
    achados = json.dumps(partes, ensure_ascii=False)
    assert codigo.rstrip("*") in achados, achados


def test_resultado_pronto_de_outro_processo_mantem_as_partes():
    r = _linha("1/0 =")
    outro = C.Resultado(**r)
    assert outro.como_dict() == r
    outro.erro = "outra coisa"
    assert "erro_partes" not in outro.como_dict()


def test_leitura_recusada_guarda_o_codigo():
    with pytest.raises(L.ErroDeLeitura) as e:
        L.ler_formula("2 + ")
    assert G.codigos(e.value)


def test_o_motivo_de_so_abrir_para_leitura_vai_com_o_codigo():
    import subprocess
    import sys
    from mc_motor import cli
    pedidos = "".join(json.dumps({"id": i, "abrir": f"mc-livre {v}\n::: formula {{id=a pagina=1 x=20 y=20}}\nx := 2\n:::\n"}) + "\n" for i, v in ((1, 2), (2, 1)))
    r = subprocess.run([sys.executable, "-B", "-m", "mc_motor", "servir"], input=pedidos, capture_output=True, text=True, encoding="utf-8",
                       cwd=Path(cli.__file__).parent.parent, timeout=60)
    nova, normal = (json.loads(l) for l in r.stdout.splitlines()[:2])
    assert nova["folha"]["somente_leitura"] is True
    assert "".join(p if isinstance(p, str) else p["texto"] for p in nova["motivo_partes"]) == nova["folha"]["motivo_somente_leitura"]
    assert any(isinstance(p, dict) and p["codigo"].startswith("formato.") for p in nova["motivo_partes"])
    assert "motivo_partes" not in normal


ERROS_DE_LEITURA = json.loads((RAIZ / "web" / "testes" / "apoio" / "erros-de-leitura.json").read_text("utf-8"))


@pytest.mark.parametrize("latex, partes", ERROS_DE_LEITURA)
def test_erro_de_leitura_chega_a_tela_com_o_codigo(latex, partes):
    """web/testes/mensagens-do-motor.test.mjs diz as mesmas partes nas cinco línguas."""
    from mc_motor.cli import calcular_regioes_latex
    b, = calcular_regioes_latex([{"id": "r", "x": 1, "y": 1, "latex": latex}], None)["blocos"]
    assert b["erro"] and G.em_texto(b["erro_partes"]) == b["erro"]
    assert json.loads(json.dumps(b["erro_partes"])) == partes


def test_erro_de_leitura_no_arquivo_e_no_meio_do_texto_tambem():
    from mc_motor import cli
    from mc_motor.arquivo import ler_texto
    folha = ("mc-livre 1\n\n::: formula {id=a pagina=1 x=20 y=20 latex=\"x:=2+*3\"}\n:::\n\n"
             "::: texto {id=t pagina=1 x=20 y=40}\nvale [y:=(2+3]{formula} e [2+*3=]{formula}\n:::\n")
    erros = [b for b in cli.calcular_memorial(ler_texto(folha))["blocos"] if b["erro"]]
    assert len(erros) == 3
    for b in erros:
        assert G.em_texto(b["erro_partes"]) == b["erro"]


def test_o_tempo_sai_igual_no_texto_e_no_campo():
    from mc_motor.prazo import SEM_TEMPO
    for molde in (C.TEMPO_ESGOTADO, SEM_TEMPO):
        for valor, dito in ((25.0, 25), (1.0, 1), (2.5, "2.5")):
            (parte,) = G.para_json(molde.format(valor))
            assert f"{dito} s" in parte["texto"] and parte["campos"] == {"valor": dito}
