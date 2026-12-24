# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Achados da auditoria externa da 1.0.0, reproduzidos no motor e nos arquivos de montagem.

Triagem em docs/RESPOSTA-AUDITORIA-1.0.md. Cada teste marcado com xfail(strict=True) reproduz um defeito ainda não
corrigido: a bateria segue verde, e o teste passa a falhar (XPASS estrito) no dia da correção, para lembrar de tirar
a marca. Os testes sem xfail provam que a parte do achado que não se confirmou está certa.
"""
import base64
import re
from pathlib import Path

import pytest

from mc_motor import linear as L
from mc_motor.arquivo import MAX_BYTES, ArquivoInvalido, ler_texto
from mc_motor.calculo import Ambiente, ErroDeCalculo, avaliar
from mc_motor.formato import folha_para_texto, texto_para_folha

RAIZ = Path(__file__).resolve().parents[2]


# ---------- B03: folha aceita para salvar que não reabre ----------

def _svg_de(tamanho: int) -> bytes:
    cabeca, rabo = b'<svg xmlns="http://www.w3.org/2000/svg">' + b"<!--", b"--></svg>"
    return cabeca + b"a" * (tamanho - len(cabeca) - len(rabo)) + rabo


def _folha_com_tres_imagens() -> dict:
    url = "data:image/svg+xml;base64," + base64.b64encode(_svg_de(5_190_067)).decode()
    return {"regioes": [{"id": f"r{k}", "tipo": "imagem", "pagina": 1, "x": 20, "y": 20 + 50 * k, "w": 60, "h": 40,
                         "conteudo": url} for k in range(3)]}


def test_b03_o_que_o_escritor_grava_o_leitor_reabre():
    """Três imagens de 5.190.067 bytes (cada uma abaixo do limite de 5 MiB): o .mcl passaria de 20 MiB, que o leitor
    recusa ("arquivo grande demais"). O escritor recusa antes, com o tamanho e o que fazer."""
    with pytest.raises(ArquivoInvalido, match=r"grande demais para gravar \(20,1 MB; o limite é 20,0 MB\)"):
        folha_para_texto(_folha_com_tres_imagens())


def test_b03_duas_imagens_grandes_gravam_e_reabrem():
    folha = _folha_com_tres_imagens()
    folha["regioes"] = folha["regioes"][:2]
    texto = folha_para_texto(folha)
    assert len(texto.encode("utf-8")) <= MAX_BYTES
    volta = texto_para_folha(texto)
    assert sum(r["tipo"] == "imagem" and r["conteudo"].startswith("data:") for r in volta["regioes"]) == 2


def test_b03_escritor_no_limite_exato():
    """Um byte abaixo e no limite gravam e reabrem; um acima é recusado, como no leitor."""
    from mc_motor.arquivo import Bloco, Memorial
    from mc_motor.formato import memorial_para_texto
    vazio = memorial_para_texto(Memorial(1, {}, [Bloco("texto", {"x": "1", "y": "1", "w": "10", "h": "10"}, "x")]))
    sobra = MAX_BYTES - len(vazio.encode("utf-8"))
    for extra, aceita in ((sobra - 1, True), (sobra, True), (sobra + 1, False)):
        m = Memorial(1, {}, [Bloco("texto", {"x": "1", "y": "1", "w": "10", "h": "10"}, "x" * (1 + extra))])
        if aceita:
            ler_texto(memorial_para_texto(m))
        else:
            with pytest.raises(ArquivoInvalido, match="grande demais para gravar"):
                memorial_para_texto(m)


def test_b03_salvar_pela_janela_devolve_erro_e_nao_texto():
    """O pedido "salvar" da janela recebe erro_arquivo (a janela não grava nada e o arquivo de antes fica)."""
    import json
    import subprocess
    import sys
    pedido = (json.dumps({"id": 1, "salvar": _folha_com_tres_imagens()}) + "\n").encode("utf-8")
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120, input=pedido)
    resposta = json.loads(p.stdout.decode("utf-8").splitlines()[0])
    assert "texto" not in resposta and "grande demais para gravar" in resposta["erro_arquivo"]


def test_b03_limite_do_leitor_exato():
    """O leitor aceita exatamente MAX_BYTES e recusa um byte acima (a parte do achado que já está certa)."""
    cabeca, rabo = "mc-livre 1\n::: texto {x=1 y=1 w=10 h=10}\n", "\n:::\n"
    miolo = MAX_BYTES - len(cabeca) - len(rabo)
    ler_texto(cabeca + "x" * miolo + rabo)
    with pytest.raises(ArquivoInvalido, match="grande demais"):
        ler_texto(cabeca + "x" * (miolo + 1) + rabo)


# ---------- B04: derivada numérica em quina ----------

def _numero(texto: str):
    return avaliar(L.ler_expressao(texto), Ambiente())


@pytest.mark.parametrize("texto", ["derivada(abs(x); x; 0)", "derivada(max(x; 0); x; 0)", "derivada(abs(x-3); x; 3)"])
def test_b04_derivada_em_quina_nao_da_numero(texto):
    """Laterais diferentes (-1 e 1; 0 e 1): a derivada não existe. Antes da correção o motor dava 0; 0,5; 0."""
    with pytest.raises(ErroDeCalculo, match="a derivada não existe neste ponto"):
        _numero(texto)


@pytest.mark.parametrize("texto, esperado", [
    ("derivada(x^4 - x; x; 2)", 31), ("derivada(x^2; x; 0)", 0), ("derivada(abs(x); x; 2)", 1),
    ("derivada(abs(x); x; -2)", -1), ("derivada(max(x; 0); x; 1)", 1), ("derivada(exp(x); x; 0)", 1),
    ("derivada(x^3; x; 1e8)", 3e16), ("derivada(sqrt(x); x; 1e-6)", 500),
])
def test_b04_derivadas_regulares_continuam_certas(texto, esperado):
    assert abs(float(_numero(texto).evalf(30)) - esperado) < 1e-12 * max(1, abs(esperado))


def test_b04_derivada_com_unidade_e_fronteira_do_dominio():
    """A unidade sai a da função dividida pela da variável; na borda do domínio (sqrt em 0) não sai número."""
    from mc_motor.calculo import avaliar_grandeza
    q = avaliar_grandeza(L.ler_expressao("derivada(abs(t) * 3 [m/s]; t; 2 [s])"), Ambiente())
    assert abs(float(q.valor.evalf(30)) - 3) < 1e-12
    assert q.dims == avaliar_grandeza(L.ler_expressao("1 [m/s]"), Ambiente()).dims
    with pytest.raises(ErroDeCalculo):
        _numero("derivada(sqrt(x); x; 0)")


def test_b04_limite_numerico_ja_confere_os_dois_lados():
    """O lim pelo = já compara esquerda e direita (caso 29 do auditor): abs(x)/x em 0 não tem limite."""
    with pytest.raises(ErroDeCalculo, match="esquerda e pela direita"):
        _numero("lim(abs(x)/x; x; 0)")


# ---------- B07: avisos das bibliotecas Rust fora dos pacotes ----------

def test_b07_avisos_rust_vao_nos_dois_zips():
    """Os avisos das 223 bibliotecas Rust ficam em licencas/, que o montador leva inteira para o zip de instalação e o
    portátil (e o instalador copia para a pasta do programa); o THIRD-PARTY-NOTICES.md aponta para lá."""
    assert (RAIZ / "licencas" / "THIRD-PARTY-NOTICES-JANELA.md").is_file()
    assert not (RAIZ / "janela" / "THIRD-PARTY-NOTICES-JANELA.md").exists()
    montador = (RAIZ / "scripts" / "montar_porta.py").read_text(encoding="utf-8")
    assert montador.count('(RAIZ / "licencas").glob("*")') == 2  # um laço por zip
    assert "licencas/THIRD-PARTY-NOTICES-JANELA.md" in (RAIZ / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")


def test_b07_quatro_entradas_com_o_texto_completo():
    """selectors (MPL 2.0) e os três webview2-com (MIT) não traziam o texto no pacote; agora o texto está inteiro,
    e cada biblioteca MPL tem o endereço dos fontes."""
    avisos = (RAIZ / "licencas" / "THIRD-PARTY-NOTICES-JANELA.md").read_text(encoding="utf-8")
    assert "vale o texto padrão" not in avisos
    for nome in ("selectors 0.38.0", "webview2-com 0.39.1", "webview2-com-macros 0.8.1", "webview2-com-sys 0.39.1"):
        trecho = avisos.split(f"### {nome}\n", 1)[1].split("\n### ", 1)[0]
        assert "Mozilla Public License Version 2.0" in trecho or "Copyright (c) 2021 Bill Avery" in trecho, nome
    for nome in ("cssparser", "cssparser-macros", "dtoa-short", "option-ext", "selectors"):
        assert f"https://crates.io/crates/{nome}/" in avisos, nome


# ---------- achado 24: cabeçalho SPDX em todo arquivo próprio ----------

_PROPRIOS = ["motor/mc_motor", "motor/tests", "motor/empacotar", "motor/pyproject.toml", "web/src", "web/testes",
             "web/index.html", "janela/src", "janela/build.rs", "janela/Cargo.toml", "scripts", "tests", ".github"]
_EXTENSOES = {".py", ".ts", ".mjs", ".js", ".svelte", ".rs", ".ps1", ".toml", ".yml", ".yaml", ".html", ".css"}
_FORA = {"node_modules", "__pycache__", ".venv", "build", "dist", "target"}


def test_24_todo_arquivo_proprio_tem_spdx():
    faltam = []
    for lugar in _PROPRIOS:
        raiz = RAIZ / lugar
        if not raiz.exists():
            continue
        for p in [raiz] if raiz.is_file() else raiz.rglob("*"):
            if p.is_file() and p.suffix in _EXTENSOES and not _FORA & set(p.relative_to(RAIZ).parts):
                if "SPDX-License-Identifier" not in p.read_text(encoding="utf-8", errors="replace")[:1500]:
                    faltam.append(p.relative_to(RAIZ).as_posix())
    assert faltam == []


# ---------- achado 09: históricos do agente que colidem ----------

def test_09_historico_de_cada_memorial_e_so_dele(tmp_path):
    from mc_motor.mcp import memoriais as M
    from mc_motor.mcp.guardas import Config
    pasta = tmp_path / "memoriais"
    (pasta / "A").mkdir(parents=True)
    cfg = Config(True, 3, pasta)
    caminhos = [pasta / "A B.mcl", pasta / "A_B.mcl", pasta / "A" / "B.mcl"]
    assert len({M._pasta_historico(cfg, c) for c in caminhos}) == 3


def test_09_lixeira_nao_confunde_subpasta_com_nome(tmp_path, monkeypatch):
    """`a/b.mcl` e `a__b.mcl` ganham a mesma marca na lixeira: restaurar um pode trazer o outro."""
    from mc_motor.mcp import servidor as S
    from mc_motor.mcp.guardas import Config
    pasta = tmp_path / "memoriais"
    (pasta / "a").mkdir(parents=True)
    cfg = Config(True, 3, pasta)
    monkeypatch.setattr(S, "_cfg_nivel", lambda nivel, o_que: cfg)
    monkeypatch.setattr(S, "_do_aberto", lambda cfg, caminho, rel: (None, None))
    (pasta / "a__b.mcl").write_text("mc-livre 1\ntitulo: raiz\n", encoding="utf-8")
    S.mover_para_lixeira({"caminho": "a__b.mcl"})
    with pytest.raises(S.Recusa):  # a/b.mcl nunca foi para a lixeira
        S.restaurar({"caminho": "a/b.mcl"})


# ---------- achado 10: desfazer do agente por cima de edição humana ----------

def test_10_desfazer_do_agente_nao_apaga_edicao_humana(tmp_path, monkeypatch):
    from mc_motor.mcp import memoriais as M
    from mc_motor.mcp import servidor as S
    from mc_motor.mcp.guardas import Config
    pasta = tmp_path / "memoriais"
    pasta.mkdir()
    cfg = Config(True, 3, pasta)
    monkeypatch.setattr(S, "_cfg_nivel", lambda nivel, o_que: cfg)
    caminho = pasta / "m.mcl"
    caminho.write_text("mc-livre 1\ntitulo: antes\n", encoding="utf-8")
    M.gravar(cfg, caminho, ler_texto("mc-livre 1\ntitulo: do agente\n"))  # a mudança do agente (com histórico)
    humano = "mc-livre 1\ntitulo: do professor\n"
    caminho.write_text(humano, encoding="utf-8")  # o professor edita depois
    try:
        S.desfazer_ultima_mudanca({"caminho": "m.mcl"})
    except S.Recusa:
        pass  # recusar com explicação é uma correção aceitável
    assert caminho.read_text(encoding="utf-8") == humano


# ---------- achado 11: o cargo test do Actions sem o Python que ele procura ----------

def test_11_actions_prepara_o_python_que_o_cargo_test_procura():
    """janela/src/motor.rs (localizar, montagem de teste) procura motor/.venv/Scripts/python.exe: o testes.yml cria
    esse .venv, roda o pytest com ele e confere que ele responde antes do cargo test."""
    fluxo = (RAIZ / ".github" / "workflows" / "testes.yml").read_text(encoding="utf-8")
    assert "python -m venv .venv" in fluxo
    assert ".venv\\Scripts\\python.exe -m pytest" in fluxo
    assert "python -m pip install" not in fluxo.replace(".venv\\Scripts\\python.exe -m pip", "")
    confere = fluxo.index(".venv\\Scripts\\python.exe -m mc_motor servir")
    assert fluxo.index("python -m venv .venv") < confere < fluxo.index("run: cargo test")


# ---------- achado 12: montagem que não confere a versão de dentro ----------

def _montador():
    import importlib.util
    spec = importlib.util.spec_from_file_location("montar_porta", RAIZ / "scripts" / "montar_porta.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _exe_falso(caminho: Path, versao: str) -> None:
    """Bytes com o recurso VERSIONINFO como o do MCLivre.exe, e um ProductVersion solto antes (como no código)."""
    u = lambda t: t.encode("utf-16-le")  # noqa: E731
    caminho.write_bytes(b"MZ" + u("ProductVersion\0") + b"lixo" + u("VS_VERSION_INFO\0") + b"\0" * 6
                        + u("FileVersion\0") + b"\0\0" + u(versao + "\0") + u("ProductVersion\0") + u(versao + "\0"))


def _motor_falso(pasta: Path, versao: str) -> tuple:
    import zipfile
    (pasta / "mc-motor" / "codigo" / "mc_motor").mkdir(parents=True)
    texto = f'"""motor"""\n\nVERSAO = "{versao}"\n'
    (pasta / "mc-motor" / "codigo" / "mc_motor" / "__init__.py").write_text(texto, encoding="utf-8")
    zip_motor = pasta / "motor.zip"
    with zipfile.ZipFile(zip_motor, "w") as z:
        z.writestr("mc-motor/codigo/mc_motor/__init__.py", texto)
    return pasta / "mc-motor", zip_motor


@pytest.mark.parametrize("exe, motor, recusa", [("1.0.0", "1.0.0", None), ("0.9.1", "1.0.0", "exe FileVersion diz 0.9.1"),
                                                ("1.0.0", "0.9.1", "motor montado diz 0.9.1")])
def test_12_montador_confere_a_versao_do_exe_e_do_motor(tmp_path, exe, motor, recusa):
    """Um exe ou motor de outra montagem não entra com o nome da versão nova: o montador lê a versão de dentro."""
    m = _montador()
    _exe_falso(tmp_path / "MCLivre.exe", exe)
    pasta_motor, zip_motor = _motor_falso(tmp_path, motor)
    assert m.versao_do_exe(tmp_path / "MCLivre.exe") == {"FileVersion": exe, "ProductVersion": exe}
    if recusa is None:
        m.conferir_versoes("1.0.0", tmp_path / "MCLivre.exe", pasta_motor, zip_motor)
    else:
        with pytest.raises(SystemExit, match=recusa):
            m.conferir_versoes("1.0.0", tmp_path / "MCLivre.exe", pasta_motor, zip_motor)


@pytest.mark.parametrize("exe, motor, recusa", [
    ("1.0.0-rc.2+2", "1.0.0-rc.2", None),                       # candidata: o exe traz o +N do quarto campo
    ("1.0.0-rc.2", "1.0.0-rc.2", "exe FileVersion diz 1.0.0-rc.2;"),  # exe montado sem o build.rs novo
    ("1.0.0-rc.1+1", "1.0.0-rc.2", "exe FileVersion diz 1.0.0-rc.1"),
    ("1.0.0-rc.2+2", "1.0.0", "motor montado diz 1.0.0"),
])
def test_18_montador_entende_a_candidata(tmp_path, exe, motor, recusa):
    m = _montador()
    assert m.versao_de_teste("1.0.0-rc.2") and not m.versao_de_teste("1.0.0")
    assert m.versao_no_exe("1.0.0-rc.12") == "1.0.0-rc.12+12" and m.versao_no_exe("1.0.0") == "1.0.0"
    _exe_falso(tmp_path / "MCLivre.exe", exe)
    pasta_motor, zip_motor = _motor_falso(tmp_path, motor)
    if recusa is None:
        m.conferir_versoes("1.0.0-rc.2", tmp_path / "MCLivre.exe", pasta_motor, zip_motor)
    else:
        with pytest.raises(SystemExit, match=recusa.replace("+", r"\+")):
            m.conferir_versoes("1.0.0-rc.2", tmp_path / "MCLivre.exe", pasta_motor, zip_motor)


def test_12_montador_confere_antes_de_montar():
    texto = (RAIZ / "scripts" / "montar_porta.py").read_text(encoding="utf-8")
    principal = texto[texto.index("def main()"):]
    assert principal.index("conferir_versoes(") < principal.index("zipfile.ZipFile(")


# ---------- achado 13: versão futura do formato ----------

_FUTURO = "mc-livre 2\ntitulo: x\n\n::: texto {x=1 y=1 w=10 h=10}\noi\n:::\n"


def test_13_versao_futura_abre_so_para_leitura_e_nao_vira_1():
    folha = texto_para_folha(_FUTURO)
    assert folha["somente_leitura"] is True and folha["versao"] == 2
    assert "versão 2 do formato" in folha["motivo_somente_leitura"]
    assert folha["regioes"][0]["conteudo"] == "oi"  # abre, com o conteúdo
    with pytest.raises(ArquivoInvalido, match="não gravei"):
        folha_para_texto(folha)
    # a tela pode mandar só a marca (sem a versão), ou só a versão: as duas recusam
    with pytest.raises(ArquivoInvalido, match="só para leitura"):
        folha_para_texto({**folha, "versao": None})
    sem_marca = {k: v for k, v in folha.items() if k not in ("somente_leitura", "motivo_somente_leitura")}
    with pytest.raises(ArquivoInvalido, match="versão 2"):
        folha_para_texto(sem_marca)


def test_13_pela_janela_abrir_marca_e_salvar_recusa():
    import json
    import subprocess
    import sys
    abrir = json.dumps({"id": 1, "abrir": _FUTURO})
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120,
                       input=(abrir + "\n").encode("utf-8"))
    folha = json.loads(p.stdout.decode("utf-8").splitlines()[0])["folha"]
    assert folha["somente_leitura"] is True
    salvar = json.dumps({"id": 2, "salvar": folha})
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120,
                       input=(salvar + "\n").encode("utf-8"))
    resposta = json.loads(p.stdout.decode("utf-8").splitlines()[0])
    assert "texto" not in resposta and "só para leitura" in resposta["erro_arquivo"]


@pytest.mark.parametrize("nome", ["divisor.mcl", "fasor-e-matriz.mcl", "divisor-sem-unidades.mcl"])
def test_13_arquivo_de_hoje_abre_e_grava_como_antes(nome):
    """Um .mcl da versão 1 não ganha chave nova na folha e grava o mesmo texto canônico de sempre."""
    texto = (RAIZ / "motor" / "exemplos" / nome).read_text(encoding="utf-8")
    folha = texto_para_folha(texto)
    assert "somente_leitura" not in folha and "motivo_somente_leitura" not in folha and folha["versao"] == 1
    gravado = folha_para_texto(folha)
    assert gravado.startswith("mc-livre 1\n")
    assert folha_para_texto(texto_para_folha(gravado)) == gravado
    if nome != "divisor-sem-unidades.mcl":  # este exemplo foi escrito à mão, fora do texto canônico
        assert gravado == texto.replace("\r\n", "\n")


# ---------- achado 22: barra antes de ::: ----------

@pytest.mark.parametrize("conteudo", [
    "\\::: teste", "\\\\::: teste", "\\\\\\::: teste", "::: teste", " ::: teste", "\\ ::: teste", "\\\t:::",
    "linha\n\\::: no meio\n:::\nfim", "\\:::", "a \\::: não é começo", "\\:: dois pontos só",
])
def test_22_barra_antes_de_tres_dois_pontos_volta_igual(conteudo):
    folha = texto_para_folha("mc-livre 1\n\n::: texto {x=1 y=1 w=10 h=10}\nx\n:::\n")
    folha["regioes"][0]["conteudo"] = conteudo
    f = folha
    for _ in range(3):
        f = texto_para_folha(folha_para_texto(f))
        assert f["regioes"][0]["conteudo"] == conteudo


def test_22_arquivo_gravado_antes_com_o_escape_simples_le_igual():
    """O escape de sempre (uma linha que começa com ":::" ganha uma barra) continua lido do mesmo jeito."""
    folha = texto_para_folha("mc-livre 1\n\n::: texto {x=1 y=1 w=10 h=10}\n\\::: a\n\\  ::: b\n:::\n")
    assert folha["regioes"][0]["conteudo"] == "::: a\n  ::: b"


# ---------- achado 16: o README diz o que fica na pasta dos memoriais ----------

def test_16_readme_mostra_a_pasta_do_agente_e_a_retencao():
    from mc_motor.mcp import memoriais as M
    leia = " ".join((RAIZ / "README.md").read_text(encoding="utf-8").split())
    assert ".mc-livre" in leia and "agente.log" in leia and "historico/" in leia and "lixeira/" in leia
    assert f"até {M.MAX_HISTORICO} cópias ou {M.DIAS_HISTORICO} dias" in leia
    assert "sem o texto das fórmulas" in leia and "sincroniza" in leia
