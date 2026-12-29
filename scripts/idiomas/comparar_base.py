# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""O que mudou nos textos do programa desde o commit em que o catálogo foi tirado.

Compara as extrações de uma base nova com as da base de partida e diz: os textos novos (sem chave), os que sumiram (com a
chave que sobra) e onde está hoje cada chave. Uso, com as duas extrações feitas pelos outros scripts desta pasta:
python comparar_base.py RAIZ TELA_ANTES.json MOTOR_ANTES.json TELA_AGORA.json MOTOR_AGORA.json SAIDA.json
"""
import json
import re
import sys
from pathlib import Path


def ler(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def igual(t: str) -> str:
    """O texto sem os nomes dos campos: mudar o nome de uma variável no código não é mudar o texto."""
    return re.sub(r"\s+", " ", re.sub(r"\{[^}]*\}", "{}", t)).strip()


def por_texto(tela, motor):
    saida = {}
    for camada, itens in (("tela", tela), ("motor", motor["motor"]), ("janela", motor["janela"])):
        for x in itens:
            saida.setdefault((camada, x["arquivo"], igual(x["texto"])), []).append(x)
    return saida


def main():
    raiz = Path(sys.argv[1])
    antes, agora = por_texto(ler(sys.argv[2]), ler(sys.argv[3])), por_texto(ler(sys.argv[4]), ler(sys.argv[5]))
    mapa = ler(raiz / "idiomas" / "mapa.json")
    chave_de = {}
    for camada in ("tela", "motor", "janela"):
        for chave, lugares in mapa[camada].items():
            for lugar in lugares:
                for linha in lugar.get("linhas", []):
                    chave_de.setdefault((camada, lugar["arquivo"], linha), []).append(chave)
    novos = [{"camada": k[0], "arquivo": k[1], "linha": v[0]["linha"], "texto": v[0]["texto"]} for k, v in agora.items() if k not in antes]
    sumiram, lugares = [], {}
    for k, v in antes.items():
        chaves = sorted({c for x in v for c in chave_de.get((k[0], k[1], x["linha"]), [])})
        if not chaves:
            continue
        if k in agora:
            for c in chaves:
                lugares.setdefault(c, []).extend(f"{k[1]}:{x['linha']}" for x in agora[k])
        else:
            sumiram.append({"camada": k[0], "arquivo": k[1], "linha": v[0]["linha"], "texto": v[0]["texto"], "chaves": chaves})
    Path(sys.argv[6]).write_text(json.dumps({"novos": novos, "sumiram": sumiram, "lugares": {k: sorted(set(v)) for k, v in sorted(lugares.items())}},
                                            ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"novos: {len(novos)} | sumiram: {len(sumiram)} | chaves com lugar conhecido: {len(lugares)}")


main()
