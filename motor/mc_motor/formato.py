# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""Arquivo .mcl (docs/FORMATO.md): folha da janela <-> texto, gravação canônica.

- A folha da janela é um dicionário: título, papel, orientação, regiões (fórmula em LaTeX, texto) e os blocos que
  a janela ainda não conhece (guardados sem perda).
- Gravar é canônico: a mesma folha dá sempre o mesmo texto. Os blocos vão na ordem da posição (a ordem de cálculo),
  os atributos numa ordem fixa, a fórmula no texto linear canônico (escrita.py).
- Fórmula que o motor não entende não se perde: vai com o LaTeX do editor no atributo `latex`, e o texto do bloco
  fica vazio.
- Gravação atômica: arquivo temporário na mesma pasta, fsync e troca (os.replace). Nunca fica meio arquivo.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from .mensagens import diz
from .arquivo import (A_ESCAPAR, ESCAPADA, MAX_BLOCOS, MAX_BYTES, ArquivoInvalido, Bloco, Memorial, juntar_opcoes,
                      ler_texto, separar_opcoes)
from .calculo import ordem_com_secoes

VERSAO_FORMATO = 1
CABECALHO_ORDEM = ("titulo", "papel", "criado_por", "autor")
ATRIBUTOS_ORDEM = ("id", "pagina", "x", "y", "w", "h", "legenda", "latex")
COM_POSICAO = ("formula", "texto", "imagem", "grafico", "quebra", "secao")
_SIMPLES = re.compile(r"[^\s\"{}\\]+")
# opções da região (arquivo.OPCOES_ORDEM) <-> campos da região na folha da janela (com tipo)
CAMPOS_OPCOES = ("substituir", "casas", "notacao", "complexo", "angulo", "simbolico", "desligada")


def _opcoes_para_regiao(opcoes: dict, r: dict) -> None:
    """Linhas de opção do .mcl -> campos da região: substituir e desligada (bool), casas (int), notacao (texto).
    O que não se lê fica em `opcoes_extra`, como veio."""
    from .calculo import ler_opcoes
    lidas = ler_opcoes(opcoes)
    extra = {}
    for k, v in opcoes.items():
        if k in CAMPOS_OPCOES and k in lidas:
            r[k] = lidas[k]
        else:
            extra[k] = v
    if extra:
        r["opcoes_extra"] = extra


def _opcoes_da_regiao(r: dict) -> dict:
    saida = {}
    for k in CAMPOS_OPCOES:
        v = r.get(k)
        if v is None or (k == "desligada" and v is not True):
            continue
        saida[k] = ("sim" if v else "nao") if isinstance(v, bool) else str(v)
    for k, v in (r.get("opcoes_extra") or {}).items():
        saida.setdefault(k, str(v))
    return saida


# ---------- números e atributos ----------

def _mm(v) -> str:
    """Milímetros com no máximo uma casa, vírgula decimal, sem zero sobrando: 20, 12,5."""
    x = round(float(v) * 10) / 10
    texto = f"{x:.1f}".rstrip("0").rstrip(".")
    return "0" if texto in ("-0", "") else texto.replace(".", ",")


def _ler_mm(texto: str) -> float:
    return float(str(texto).replace(",", "."))


def _valor_atributo(v: str) -> str:
    v = str(v)
    if v and _SIMPLES.fullmatch(v):
        return v
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _atributos(attrs: dict) -> str:
    chaves = [k for k in ATRIBUTOS_ORDEM if k in attrs] + sorted(k for k in attrs if k not in ATRIBUTOS_ORDEM)
    return " ".join(f"{k}={_valor_atributo(attrs[k])}" for k in chaves)


def _escapar_conteudo(texto: str) -> str:
    # uma linha que começa com ":::" fecharia o bloco: ganha "\" na frente (e perde na leitura); a que já começa
    # com barras antes do ":::" também ganha uma, para a leitura saber tirar só a do escape (achado 22)
    return "\n".join("\\" + l if A_ESCAPAR.match(l) else l for l in texto.split("\n"))


def desescapar_conteudo(texto: str) -> str:
    return "\n".join(l[1:] if ESCAPADA.match(l) else l for l in texto.split("\n"))


# ---------- imagem ----------

MAX_IMAGEM = 5 * 1024 * 1024
MIME = {"png": "image/png", "jpeg": "image/jpeg", "svg": "image/svg+xml"}
_DATA_URL = re.compile(r"data:image/(png|jpeg|svg\+xml);base64,([A-Za-z0-9+/=]+)")


def tipo_da_imagem(dados: bytes) -> str | None:
    """Pela assinatura do arquivo, não pelo nome; SVG com script ou evento é recusado."""
    if dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if dados.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    inicio = dados[:2048].decode("utf-8", "ignore").lstrip("\ufeff").lstrip()
    if (inicio.startswith("<svg") or inicio.startswith("<?xml")) and "<svg" in inicio:
        texto = dados.decode("utf-8", "ignore").lower()
        if re.search(r"<script|javascript:|\son[a-z]+\s*=|<foreignobject|<iframe|<!entity", texto):
            return None
        return "svg"
    return None


def _imagem_de_url(url: str, limite: int = MAX_IMAGEM) -> tuple | None:
    """data:image/...;base64,... -> (tipo, base64), conferido; ou None."""
    import base64
    import binascii
    m = _DATA_URL.fullmatch(url or "")
    if not m or len(m.group(2)) > limite * 4 // 3 + 4:
        return None
    try:
        dados = base64.b64decode(m.group(2), validate=True)
    except (binascii.Error, ValueError):
        return None
    tipo = tipo_da_imagem(dados)
    return (tipo, base64.b64encode(dados).decode("ascii")) if tipo and len(dados) <= limite else None


def _quebrar(b64: str, largura: int = 76) -> str:
    return "\n".join(b64[i:i + largura] for i in range(0, len(b64), largura))


# ---------- cabeçalho e rodapé da página (só o arquivo; a tela é) ----------

PARTES = ("esquerda", "centro", "direita")
FAIXAS = ("cabecalho", "rodape")
# campos que a tela troca pelo valor ao desenhar a página: {titulo} {arquivo} {data} {pagina} {paginas} {autor}
CAMPOS = ("titulo", "arquivo", "data", "pagina", "paginas", "autor")
FABRICA = {"cabecalho": {"esquerda": "{titulo}", "centro": "", "direita": "{data}"},
           "rodape": {"esquerda": "", "centro": "página {pagina} de {paginas}", "direita": ""}}
MAX_PARTE = 300  # caracteres de cada parte
MAX_AUTOR = 200
MAX_LOGO = 256 * 1024  # bytes da imagem do logo
ID_LOGO = "logo_cabecalho"  # o bloco anexo do logo
_SIM_NAO = {"sim": True, "nao": False, "não": False}


def cabecalho_rodape_de_fabrica() -> dict:
    """O modelo de fábrica: título à esquerda e data à direita no cabeçalho; "página X de Y" no centro do
    rodapé; ligado; a primeira página igual às outras; sem logo."""
    import copy
    return {"ligado": True, "primeira_diferente": False,
            "cabecalho": copy.deepcopy(FABRICA["cabecalho"]), "rodape": copy.deepcopy(FABRICA["rodape"]),
            "primeira": {"cabecalho": copy.deepcopy(FABRICA["cabecalho"]),
                         "rodape": copy.deepcopy(FABRICA["rodape"])},
            "logo": None, "logo_lugar": "esquerda"}


def _parte(v) -> str:
    """Uma parte do cabeçalho ou do rodapé: texto de uma linha (formatação como no bloco de texto)."""
    return str(v or "").replace("\r", " ").replace("\n", " ").strip()[:MAX_PARTE]


def _chave(prefixo: str, faixa: str, parte: str) -> str:
    return f"{prefixo}{faixa}_{parte}"


def _cr_do_cabecalho(cab: dict, anexos: dict, usados: set) -> dict:
    """Chaves do cabeçalho do .mcl -> o dicionário do cabeçalho e rodapé da folha (sem a chave, vale a fábrica)."""
    cr = cabecalho_rodape_de_fabrica()
    cr["ligado"] = _SIM_NAO.get(cab.get("cabecalho_rodape", "sim").strip().lower(), True)
    cr["primeira_diferente"] = _SIM_NAO.get(cab.get("primeira_diferente", "nao").strip().lower(), False)
    for prefixo, alvo in (("", cr), ("primeira_", cr["primeira"])):
        for faixa in FAIXAS:
            for parte in PARTES:
                chave = _chave(prefixo, faixa, parte)
                if chave in cab:
                    alvo[faixa][parte] = _parte(cab[chave])
    lugar = cab.get("logo_lugar", "esquerda").strip().lower()
    cr["logo_lugar"] = lugar if lugar in PARTES else "esquerda"
    ref = cab.get("logo")
    anexo = anexos.get(ref) if ref else None
    if anexo is not None:
        url = f"data:{MIME.get(anexo.atributos.get('tipo', ''), '')};base64,{''.join(anexo.conteudo.split())}"
        if _imagem_de_url(url, MAX_LOGO):
            cr["logo"] = url
            usados.add(ref)
    return cr


def chaves_do_cabecalho_rodape() -> set:
    chaves = {"cabecalho_rodape", "primeira_diferente", "logo", "logo_lugar"}
    for prefixo in ("", "primeira_"):
        chaves |= {_chave(prefixo, f, p) for f in FAIXAS for p in PARTES}
    return chaves


def _cr_para_cabecalho(cr: dict) -> tuple[dict, Bloco | None]:
    """O dicionário da folha -> as chaves do .mcl (só as que diferem da fábrica) e o bloco anexo do logo."""
    if not isinstance(cr, dict):
        return {}, None
    saida = {}
    if cr.get("ligado") is False:
        saida["cabecalho_rodape"] = "nao"
    if cr.get("primeira_diferente") is True:
        saida["primeira_diferente"] = "sim"
    for prefixo, fonte in (("", cr), ("primeira_", cr.get("primeira") or {})):
        for faixa in FAIXAS:
            partes = fonte.get(faixa) if isinstance(fonte.get(faixa), dict) else {}
            for parte in PARTES:
                if parte in partes:
                    v = _parte(partes[parte])
                    if v != FABRICA[faixa][parte]:
                        saida[_chave(prefixo, faixa, parte)] = v
    bloco = None
    imagem = _imagem_de_url(cr.get("logo") or "", MAX_LOGO)
    if imagem:
        saida["logo"] = ID_LOGO
        bloco = Bloco("anexo", {"id": ID_LOGO, "tipo": imagem[0]}, _quebrar(imagem[1]))
        if cr.get("logo_lugar") in PARTES and cr["logo_lugar"] != "esquerda":
            saida["logo_lugar"] = cr["logo_lugar"]
    return saida, bloco


_CAMPO = re.compile(r"(?<!\\)\{(" + "|".join(CAMPOS) + r")\}")


def preencher_campos(texto: str, valores: dict) -> str:
    """Troca {titulo}, {data}... pelo valor (o que não veio em `valores` fica como está; \\{ é a chave escrita)."""
    return _CAMPO.sub(lambda m: str(valores[m.group(1)]) if m.group(1) in valores else m.group(0), texto)


# ---------- texto -> folha ----------

def texto_para_folha(texto: str) -> dict:
    """Lê o .mcl e devolve a folha da janela (fórmulas em LaTeX, para o editor 2D)."""
    return memorial_para_folha(ler_texto(texto))


def memorial_para_folha(m: Memorial, *, conferir_gravacao: bool = True) -> dict:
    """Leitura comum ao editor, à linha de comando e ao agente."""
    from .escrita import latex as escrever_latex
    from .latex import cru
    from .linear import ErroDeLeitura, ler_formula

    papel_txt = m.cabecalho.get("papel", "A4 retrato").split()
    folha = {
        "versao": m.versao,
        "titulo": m.cabecalho.get("titulo", ""),
        "papel": papel_txt[0] if papel_txt else "A4",
        "orientacao": papel_txt[1] if len(papel_txt) > 1 else "retrato",
        "criado_por": m.cabecalho.get("criado_por"),
        "autor": m.cabecalho.get("autor", ""),  # começa vazio; o programa nunca deduz quem é o autor
        "cabecalho_extra": {k: v for k, v in m.cabecalho.items()
                            if k not in CABECALHO_ORDEM and k not in chaves_do_cabecalho_rodape()},
        "regioes": [],
        "outros_blocos": [],
    }
    anexos = {b.atributos.get("id"): b for b in m.blocos if b.tipo == "anexo" and b.atributos.get("id")}
    usados = set()
    folha["cabecalho_rodape"] = _cr_do_cabecalho(m.cabecalho, anexos, usados)
    for b in m.blocos:
        if b.tipo == "resultados" or (b.tipo == "anexo" and b.atributos.get("id") in usados):
            continue  # gerado; refeito ao calcular
        if b.tipo == "imagem" and "x" in b.atributos and "y" in b.atributos:
            a = dict(b.atributos)
            r = {"id": a.pop("id", f"b{b.linha}"), "tipo": "imagem", "pagina": int(a.pop("pagina", "1")),
                 "x": _ler_mm(a.pop("x")), "y": _ler_mm(a.pop("y")), "w": _ler_mm(a.pop("w", "60")),
                 "h": _ler_mm(a.pop("h", "40")), "conteudo": ""}
            ref = a.pop("anexo", None)
            anexo = anexos.get(ref)
            if anexo is not None:
                url = f"data:{MIME.get(anexo.atributos.get('tipo', ''), '')};base64,{''.join(anexo.conteudo.split())}"
                if _imagem_de_url(url):
                    r["conteudo"] = url
                    usados.add(ref)
            if "legenda" in a:
                r["legenda"] = a.pop("legenda")
            if a:
                r["atributos_extra"] = a
            folha["regioes"].append(r)
            continue
        if b.tipo == "secao" and "x" in b.atributos and "y" in b.atributos:
            # a linha da seção; o título é o conteúdo, `fechada` e `trancada` são sim ou nada
            a = dict(b.atributos)
            r = {"id": a.pop("id", f"b{b.linha}"), "tipo": "secao", "pagina": int(a.pop("pagina", "1")),
                 "x": _ler_mm(a.pop("x")), "y": _ler_mm(a.pop("y")), "conteudo": b.conteudo.strip()}
            for k in ("w", "h"):
                if k in a:
                    r[k] = _ler_mm(a.pop(k))
            for k in ("fechada", "trancada"):
                if a.pop(k, "nao") == "sim":
                    r[k] = True
            a.pop("secao", None)  # seção dentro de seção não há
            if a:
                r["atributos_extra"] = a
            folha["regioes"].append(r)
            continue
        if b.tipo == "quebra" and "x" in b.atributos and "y" in b.atributos:
            # quebra de página manual: só posição; o motor não a calcula
            a = dict(b.atributos)
            r = {"id": a.pop("id", f"b{b.linha}"), "tipo": "quebra", "pagina": int(a.pop("pagina", "1")),
                 "x": _ler_mm(a.pop("x")), "y": _ler_mm(a.pop("y")), "conteudo": ""}
            for k in ("w", "h"):
                if k in a:
                    r[k] = _ler_mm(a.pop(k))
            if a:
                r["atributos_extra"] = a
            folha["regioes"].append(r)
            continue
        if b.tipo in ("formula", "texto", "grafico") and "x" in b.atributos and "y" in b.atributos:
            a = dict(b.atributos)
            r = {"id": a.pop("id", f"b{b.linha}"), "tipo": b.tipo, "pagina": int(a.pop("pagina", "1")),
                 "x": _ler_mm(a.pop("x")), "y": _ler_mm(a.pop("y")),
                 "w": _ler_mm(a.pop("w", {"formula": "40", "texto": "60"}.get(b.tipo, "120"))),
                 "h": _ler_mm(a.pop("h", "10"))}
            conteudo = b.conteudo  # o escape de ":::" já saiu na leitura
            if b.tipo == "formula":
                bruto = a.pop("latex", None)
                if bruto is not None and not conteudo.strip():
                    r["conteudo"] = bruto
                else:
                    try:
                        r["conteudo"] = escrever_latex(ler_formula(conteudo)) if conteudo.strip() else ""
                    except ErroDeLeitura:
                        r["conteudo"] = cru(conteudo)  # o motor não lê: a tela mostra o texto, e a conta diz por quê
            else:
                r["conteudo"] = conteudo
            _opcoes_para_regiao(b.opcoes, r)
            if "legenda" in a:
                r["legenda"] = a.pop("legenda")
            if a:
                r["atributos_extra"] = a
            folha["regioes"].append(r)
        else:
            folha["outros_blocos"].append({"tipo": b.tipo, "atributos": dict(b.atributos),
                                           "conteudo": juntar_opcoes(b.conteudo, b.opcoes)})
    for r in folha["regioes"]:  # quem está dentro de uma seção
        extra = r.get("atributos_extra") or {}
        if r["tipo"] != "secao" and "secao" in extra:
            r["secao"] = extra.pop("secao")
            if not extra:
                r.pop("atributos_extra")
    folha["outros_blocos"] = [o for o in folha["outros_blocos"]
                              if not (o["tipo"] == "anexo" and o["atributos"].get("id") in usados)]
    if m.versao > VERSAO_FORMATO:  # só aqui: a folha de um arquivo de hoje sai igual a antes, sem chave nova
        folha["somente_leitura"] = True
        folha["motivo_somente_leitura"] = motivo_somente_leitura(m.versao)
    elif conferir_gravacao and (diferente := _voltaria_diferente(m.blocos, folha["regioes"])) is not None:
        folha["somente_leitura"] = True
        folha["motivo_somente_leitura"] = (diz("formato.formula_seria_gravada_outra_escrita", f"a fórmula {diferente} seria gravada com outra escrita. A folha abre só para leitura, e Salvar fica desligado, para nada "
                                           "mudar sem você saber", diferente=diferente))
    return folha


def _voltaria_diferente(blocos, regioes: list) -> str | None:
    """A trava da gravação: a tela mostra o LaTeX da fórmula, e gravar passa por ele. A primeira fórmula que não voltaria igual, ou None."""
    from .escrita import linear as escrever_linear
    from .latex import ler_latex, nomes_da_folha, texto_cru
    from .linear import ErroDeLeitura, ler_formula
    from .texto_formulas import formulas_do_texto
    textos = {b.id: b.conteudo for b in blocos if b.tipo == "formula" and b.conteudo.strip()}
    nomes = nomes_da_folha([r["conteudo"] for r in regioes if r["tipo"] == "formula"] + [t for r in regioes if r["tipo"] == "texto" for t in formulas_do_texto(r["conteudo"] or "")])
    for r in regioes:
        if r["tipo"] != "formula" or texto_cru(r["conteudo"]) is not None or r["id"] not in textos:
            continue
        try:
            certo = escrever_linear(ler_formula(textos[r["id"]]))
            if escrever_linear(ler_latex(r["conteudo"], nomes)) != certo:
                return certo
        except ErroDeLeitura:
            return textos[r["id"]]
    return None


def _voltaria_como_conta(conteudo: str, letras: str, nomes) -> bool:
    """O texto colado que a tela recusou, como 25/12/2031 ou 3,0·108: num arquivo, essas letras são uma conta, e a folha reaberta mostraria um número. Ele vai no atributo latex, e volta recusado."""
    from .latex import ler_latex
    from .linear import ErroDeLeitura, do_arquivo, ler_formula
    try:
        ler_latex(conteudo, nomes)
        return False
    except ErroDeLeitura:
        pass
    try:
        ler_formula(do_arquivo(letras))
        return True
    except ErroDeLeitura:
        return False


def _corrigido_no_campo(conteudo: str, nomes) -> str | None:
    """O texto já corrigido, salvo com o cursor ainda no campo de letras: vai a leitura que a tela dá ao sair do campo (3/4 [in] é (3/4) in). None: o motor ainda
    não lê o texto, e ele vai letra por letra."""
    from .escrita import linear as escrever_linear
    from .latex import ler_latex
    from .linear import ErroDeLeitura
    try:
        return escrever_linear(ler_latex(conteudo, nomes))
    except ErroDeLeitura:
        return None


def motivo_somente_leitura(versao: int) -> str:
    return (diz("formato.arquivo_versao_formato_nova_deste", f"este arquivo é da versão {versao} do formato, mais nova que a deste MC Livre (versão {VERSAO_FORMATO}): "
            "abre só para leitura, e Salvar fica desligado; para mudar, atualize o MC Livre", versao=versao, VERSAO_FORMATO=VERSAO_FORMATO))


def _recusar_somente_leitura(folha: dict) -> None:
    """Versão futura do formato (achado 13 da auditoria externa): abre só para leitura e
    nunca é regravada como versão 1. A janela devolve a marca `somente_leitura` (ou a `versao` lida) no salvar."""
    try:
        versao = int(folha.get("versao") or VERSAO_FORMATO)
    except (TypeError, ValueError):
        versao = VERSAO_FORMATO
    if folha.get("somente_leitura") or versao > VERSAO_FORMATO:
        raise ArquivoInvalido(diz("formato.nao_gravei", f"não gravei: {motivo_somente_leitura(versao)}", versao=motivo_somente_leitura(versao))
                              if versao > VERSAO_FORMATO else
                              diz("formato.nao_gravei_memorial_aberto_so", "não gravei: este memorial foi aberto só para leitura (versão mais nova do formato)"))


# ---------- folha -> texto (canônico) ----------

def _linear_canonico(conteudo: str) -> str:
    """Fórmula em texto linear, reescrita pelo escritor canônico; a que não se lê fica como está."""
    from .escrita import linear as escrever_linear
    from .linear import ErroDeLeitura, ler_formula
    if not conteudo.strip():
        return ""
    try:
        return escrever_linear(ler_formula(conteudo))
    except ErroDeLeitura:
        return conteudo


def memorial_para_texto(m: Memorial) -> str:
    """Escreve um Memorial (blocos com o texto linear) no .mcl canônico. É o mesmo escritor da folha da janela."""
    linhas = [f"mc-livre {VERSAO_FORMATO}"]
    for k in CABECALHO_ORDEM:
        if m.cabecalho.get(k):
            linhas.append(f"{k}: {m.cabecalho[k]}")
    for k in sorted(k for k in m.cabecalho if k not in CABECALHO_ORDEM):
        v = str(m.cabecalho[k])
        linhas.append(f"{k}: {v}" if v else f"{k}:")  # a parte vazia (que a fábrica preenche) fica "chave:"
    posicionados, outros = [], []
    for b in m.blocos:
        if b.tipo == "resultados":
            continue
        if b.tipo in COM_POSICAO and "x" in b.atributos and "y" in b.atributos:
            q = {"pagina": int(b.atributos.get("pagina", "1")), "x": _ler_mm(b.atributos["x"]),
                 "y": _ler_mm(b.atributos["y"]), "b": b}
            if b.tipo == "secao":  # o conteúdo vai logo depois da linha da seção
                q["id_secao"] = b.atributos.get("id")
            elif b.atributos.get("secao"):
                q["secao"] = b.atributos["secao"]
            posicionados.append(q)
        else:
            outros.append(b)
    # o leitor recusa acima de MAX_BLOCOS (os anexos das imagens contam): o escritor recusa antes (reauditoria, achado 5)
    conferir_blocos(len(posicionados) + len(outros))
    for item in ordem_com_secoes(posicionados):
        b = item["b"]
        attrs = dict(b.atributos)
        if int(attrs.get("pagina", "1")) == 1:
            attrs.pop("pagina", None)
        for k in ("x", "y", "w", "h"):
            if k in attrs:
                attrs[k] = _mm(_ler_mm(attrs[k]))
        conteudo = _linear_canonico(b.conteudo) if b.tipo == "formula" else b.conteudo
        conteudo = juntar_opcoes(conteudo, b.opcoes)
        linhas += ["", f"::: {b.tipo} {{{_atributos(attrs)}}}", _escapar_conteudo(conteudo), ":::"]
    for b in outros:
        cab_bloco = f"::: {b.tipo}" + (f" {{{_atributos(b.atributos)}}}" if b.atributos else "")
        linhas += ["", cab_bloco, _escapar_conteudo(b.conteudo or ""), ":::"]
    texto = "\n".join(linhas) + "\n"
    conferir_tamanho(texto)
    return texto


def _mb(n: int) -> str:
    return f"{n / (1024 * 1024):.1f}".replace(".", ",") + " MB"


def conferir_blocos(n: int) -> None:
    """O escritor segue o limite de blocos do leitor (arquivo.MAX_BLOCOS), contando os anexos das imagens."""
    if n > MAX_BLOCOS:
        raise ArquivoInvalido(diz("formato.memorial_ficou_blocos_demais_gravar", f"o memorial ficou com blocos demais para gravar ({n}; o limite é {MAX_BLOCOS}, e cada "
                              "imagem conta dois): tire regiões ou imagens", n=n, MAX_BLOCOS=MAX_BLOCOS))


def conferir_tamanho(texto: str) -> None:
    """O escritor segue o limite do leitor (arquivo.MAX_BYTES): nunca sai um .mcl que o próprio motor recusa ao
    abrir. Quem grava (a janela, o agente, a recuperação) recebe o erro antes de tocar no arquivo de antes."""
    n = len(texto.encode("utf-8"))
    if n > MAX_BYTES:
        raise ArquivoInvalido(diz("formato.memorial_ficou_grande_demais_gravar", f"o memorial ficou grande demais para gravar ({_mb(n)}; o limite é {_mb(MAX_BYTES)}): "
                              "reduza ou tire imagens", n=_mb(n), MAX_BYTES=_mb(MAX_BYTES)))


def folha_para_texto(folha: dict) -> str:
    """Escreve a folha da janela como .mcl canônico (a fórmula chega em LaTeX e vai em texto linear)."""
    from .escrita import linear as escrever_linear
    from .latex import ler_latex, nomes_da_folha, texto_cru
    from .linear import ErroDeLeitura
    from .texto_formulas import formulas_do_texto

    _recusar_somente_leitura(folha)

    cab = {"titulo": folha.get("titulo") or "",
           "papel": f"{folha.get('papel', 'A4')} {folha.get('orientacao', 'retrato')}",
           "criado_por": folha.get("criado_por") or "professor",
           "autor": " ".join(str(folha.get("autor") or "").split())[:MAX_AUTOR]}
    extra = dict(folha.get("cabecalho_extra") or {})
    blocos, anexos = [], []
    if "cabecalho_rodape" in folha:  # o dicionário vale; as chaves soltas antigas saem
        for k in chaves_do_cabecalho_rodape():
            extra.pop(k, None)
        chaves_cr, logo = _cr_para_cabecalho(folha["cabecalho_rodape"])
        cab.update(chaves_cr)
        if logo is not None:
            anexos.append(logo)
    cab.update(extra)
    regioes = folha.get("regioes") or []
    nomes = nomes_da_folha([r.get("conteudo") for r in regioes if r.get("tipo") == "formula"] + [
        t for r in regioes if r.get("tipo") == "texto" for t in formulas_do_texto(r.get("conteudo") or "")])
    for r in regioes:
        attrs = {"id": r["id"]}
        if int(r.get("pagina", 1)) != 1:
            attrs["pagina"] = str(int(r["pagina"]))
        if r["tipo"] == "secao":
            attrs.update(x=_mm(r["x"]), y=_mm(r["y"]))
            attrs.update({k: _mm(r[k]) for k in ("w", "h") if r.get(k) is not None})
            for k in ("fechada", "trancada"):
                if r.get(k) is True:
                    attrs[k] = "sim"
            attrs.update({k: v for k, v in (r.get("atributos_extra") or {}).items() if k not in attrs})
            titulo = " ".join(str(r.get("conteudo") or "").split())[:200]
            blocos.append(Bloco("secao", attrs, titulo))
            continue
        if r.get("secao"):
            attrs["secao"] = str(r["secao"])
        if r["tipo"] == "quebra":
            attrs.update(x=_mm(r["x"]), y=_mm(r["y"]))
            attrs.update({k: _mm(r[k]) for k in ("w", "h") if r.get(k) is not None})
            attrs.update({k: v for k, v in (r.get("atributos_extra") or {}).items() if k not in attrs})
            blocos.append(Bloco("quebra", attrs, ""))
            continue
        attrs.update(x=_mm(r["x"]), y=_mm(r["y"]), w=_mm(r.get("w", 40)), h=_mm(r.get("h", 10)))
        if r.get("legenda"):
            attrs["legenda"] = r["legenda"]
        attrs.update({k: v for k, v in (r.get("atributos_extra") or {}).items() if k not in attrs})
        conteudo = r.get("conteudo") or ""
        if r["tipo"] == "imagem":
            imagem = _imagem_de_url(conteudo)
            if imagem:
                attrs["anexo"] = f"a_{r['id']}"
                anexos.append(Bloco("anexo", {"id": attrs["anexo"], "tipo": imagem[0]}, _quebrar(imagem[1])))
            blocos.append(Bloco("imagem", attrs, ""))
            continue
        if r["tipo"] == "formula" and (letras := texto_cru(conteudo)) is not None:
            if (corrigido := _corrigido_no_campo(conteudo, nomes)) is not None:
                conteudo = corrigido
            elif not letras.strip() or separar_opcoes("formula", letras)[1] or _voltaria_como_conta(conteudo, letras, nomes):
                # Não deixe as letras virarem uma opção do bloco (como "casas: 3")
                # nem deixe um campo visível desaparecer da faixa de cálculo.
                attrs["latex"], conteudo = conteudo, ""
            else:
                conteudo = letras
        elif r["tipo"] == "formula" and conteudo.strip():
            try:
                conteudo = escrever_linear(ler_latex(conteudo, nomes))
            except ErroDeLeitura:
                attrs["latex"] = conteudo  # o editor aceitou e o motor não entende: nada se perde
                conteudo = ""
        blocos.append(Bloco(r["tipo"], attrs, conteudo,
                            opcoes=_opcoes_da_regiao(r) if r["tipo"] in ("formula", "grafico") else {}))
    for b in folha.get("outros_blocos") or []:
        blocos.append(Bloco(b["tipo"], dict(b.get("atributos") or {}), b.get("conteudo") or ""))
    blocos += anexos  # imagens em base64 no fim do arquivo (docs/FORMATO.md)
    return memorial_para_texto(Memorial(VERSAO_FORMATO, cab, blocos))


def canonico(texto: str) -> str:
    """O mesmo memorial no texto canônico (ler e gravar de novo)."""
    return folha_para_texto(texto_para_folha(texto))


# ---------- gravação atômica ----------

def gravar_atomico(caminho: str | Path, texto: str) -> None:
    caminho = Path(caminho)
    temporario = caminho.with_name(f".{caminho.name}.{os.getpid()}.tmp")
    try:
        with open(temporario, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporario, caminho)
    finally:
        if temporario.exists():
            temporario.unlink()
