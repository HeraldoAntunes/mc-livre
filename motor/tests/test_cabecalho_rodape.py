# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
""" (só a parte do arquivo; a tela é): cabeçalho e rodapé da página e o autor
da folha no .mcl. Ida e volta, modelo de fábrica, autor vazio e logo. Dados sintéticos."""
import base64

from mc_motor.formato import (cabecalho_rodape_de_fabrica, canonico, folha_para_texto, preencher_campos,
                              texto_para_folha)


_PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
_SIMPLES = "mc-livre 1\ntitulo: Viga\n\n::: formula {id=b1 x=20 y=20 w=40 h=10}\nx := 2\n:::\n"


def test_fabrica_e_autor_vazio():
    folha = texto_para_folha(_SIMPLES)
    assert folha["autor"] == ""
    cr = folha["cabecalho_rodape"]
    assert cr == cabecalho_rodape_de_fabrica()
    assert cr["ligado"] is True and cr["primeira_diferente"] is False and cr["logo"] is None
    assert cr["cabecalho"] == {"esquerda": "{titulo}", "centro": "", "direita": "{data}"}
    assert cr["rodape"] == {"esquerda": "", "centro": "página {pagina} de {paginas}", "direita": ""}
    # a folha de fábrica não ganha chave nova no arquivo (e o autor vazio não vai)
    assert folha_para_texto(folha) == canonico(_SIMPLES)
    assert "autor" not in folha_para_texto(folha) and "cabecalho" not in folha_para_texto(folha)


def test_folha_sem_o_dicionario_grava_igual():
    folha = texto_para_folha(_SIMPLES)
    folha.pop("cabecalho_rodape")
    folha.pop("autor")
    assert folha_para_texto(folha) == canonico(_SIMPLES)


def test_cabecalho_rodape_ida_e_volta():
    folha = texto_para_folha(_SIMPLES)
    folha["autor"] = "Pessoa Fictícia"
    cr = folha["cabecalho_rodape"]
    cr["cabecalho"]["direita"] = ""  # apagou a data: fica "cabecalho_direita:" no arquivo
    cr["cabecalho"]["centro"] = "**Memorial** de *cálculo* {arquivo}"
    cr["rodape"]["esquerda"] = "[{autor}]{cor=#c00000}"
    cr["primeira_diferente"] = True
    cr["primeira"]["cabecalho"]["esquerda"] = "Capa: {titulo}"
    cr["primeira"]["rodape"]["centro"] = ""
    cr["logo"] = "data:image/png;base64," + base64.b64encode(_PNG).decode()
    cr["logo_lugar"] = "direita"
    texto = folha_para_texto(folha)
    linhas = texto.split("\n")
    assert "autor: Pessoa Fictícia" in linhas and "cabecalho_direita:" in linhas
    assert "cabecalho_centro: **Memorial** de *cálculo* {arquivo}" in linhas
    assert "primeira_diferente: sim" in linhas and "primeira_rodape_centro:" in linhas
    assert "logo: logo_cabecalho" in linhas and "logo_lugar: direita" in linhas
    assert "::: anexo {id=logo_cabecalho tipo=png}" in linhas
    de_volta = texto_para_folha(texto)
    assert de_volta["cabecalho_rodape"] == cr and de_volta["autor"] == "Pessoa Fictícia"
    assert de_volta["cabecalho_extra"] == {} and de_volta["outros_blocos"] == []
    assert folha_para_texto(de_volta) == texto and canonico(texto) == texto


def test_cabecalho_desligado_e_partes_de_uma_linha():
    folha = texto_para_folha(_SIMPLES)
    folha["cabecalho_rodape"]["ligado"] = False
    folha["cabecalho_rodape"]["rodape"]["direita"] = "duas\nlinhas " + "x" * 400
    texto = folha_para_texto(folha)
    assert "cabecalho_rodape: nao" in texto.split("\n")
    cr = texto_para_folha(texto)["cabecalho_rodape"]
    assert cr["ligado"] is False and "\n" not in cr["rodape"]["direita"] and len(cr["rodape"]["direita"]) == 300


def test_logo_grande_demais_ou_invalido_nao_entra():
    folha = texto_para_folha(_SIMPLES)
    grande = _PNG + b"\x00" * (300 * 1024)
    folha["cabecalho_rodape"]["logo"] = "data:image/png;base64," + base64.b64encode(grande).decode()
    assert "logo" not in folha_para_texto(folha)
    folha["cabecalho_rodape"]["logo"] = "data:image/png;base64," + base64.b64encode(b"nao e imagem").decode()
    assert "logo" not in folha_para_texto(folha)
    folha["cabecalho_rodape"]["logo"] = "https://exemplo.invalid/logo.png"  # nada de endereço de fora
    assert "logo" not in folha_para_texto(folha)


def test_chaves_de_arquivo_escrito_a_mao():
    texto = ("mc-livre 1\ntitulo: T\nautor: Autor Sintético\ncabecalho_rodape: nao\nrodape_centro: {pagina}/{paginas}"
             "\nlogo_lugar: meio\n\n::: formula {id=b1 x=20 y=20}\nx := 1\n:::\n")
    folha = texto_para_folha(texto)
    cr = folha["cabecalho_rodape"]
    assert folha["autor"] == "Autor Sintético" and cr["ligado"] is False
    assert cr["rodape"]["centro"] == "{pagina}/{paginas}" and cr["logo_lugar"] == "esquerda"  # lugar inválido
    assert "rodape_centro: {pagina}/{paginas}" in folha_para_texto(folha)


def test_preencher_campos():
    valores = {"titulo": "Viga", "arquivo": "viga.mcl", "data": "14/12/2030", "pagina": 2, "paginas": 5,
               "autor": ""}
    assert preencher_campos("página {pagina} de {paginas}", valores) == "página 2 de 5"
    assert preencher_campos("{titulo} ({arquivo}) {autor}", valores) == "Viga (viga.mcl) "
    assert preencher_campos("\\{titulo} e {outro}", valores) == "\\{titulo} e {outro}"
    assert preencher_campos("[{titulo}]{sublinhado}", valores) == "[Viga]{sublinhado}"


def test_abrir_e_salvar_pelo_servir_levam_o_cabecalho():
    import json
    import subprocess
    import sys
    folha = texto_para_folha(_SIMPLES)
    folha["autor"] = "Autor Sintético"
    folha["cabecalho_rodape"]["rodape"]["direita"] = "rev. 1"
    pedido = json.dumps({"id": 1, "salvar": folha}, ensure_ascii=False) + "\n"
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120,
                       input=pedido.encode("utf-8"))
    texto = json.loads(p.stdout.decode("utf-8").splitlines()[0])["texto"]
    assert "rodape_direita: rev. 1" in texto.split("\n")
    pedido = json.dumps({"id": 2, "abrir": texto}, ensure_ascii=False) + "\n"
    p = subprocess.run([sys.executable, "-m", "mc_motor", "servir"], capture_output=True, timeout=120,
                       input=pedido.encode("utf-8"))
    aberta = json.loads(p.stdout.decode("utf-8").splitlines()[0])["folha"]
    assert aberta["autor"] == "Autor Sintético" and aberta["cabecalho_rodape"]["rodape"]["direita"] == "rev. 1"
