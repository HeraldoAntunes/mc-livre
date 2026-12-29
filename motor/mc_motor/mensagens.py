# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
"""As mensagens do motor com o código delas. `diz("unidades.nao_unidade", "o texto", campo=valor)` devolve o texto em português, que é um `str` como
outro qualquer (compara, ordena e entra em conjunto igual), com o código e os campos presos. A tela traduz pelo código; a linha de comando e o
agente usam o texto. Quem decide pela mensagem pergunta o código, com `tem`, e nunca procura palavra no texto.

O que perde o código: `str(erro)`, f-string e `"; ".join`. No lugar deles: `frase(erro)`, a soma com `+` e `juntar`.
Os textos por código estão em idiomas/<idioma>/motor.json; testes em tests/test_mensagens.py."""
from __future__ import annotations


class Frase(str):
    """Um texto e as partes dele: cada parte é texto solto (`str`) ou (código, campos, texto)."""
    partes: tuple

    def __new__(cls, texto: str, partes: tuple = ()):
        nova = super().__new__(cls, texto)
        nova.partes = partes or (str(texto),)
        return nova

    def __reduce__(self):  # o resultado atravessa processos (prazo.py) e cópias
        return Frase, (str(self), self.partes)

    def __add__(self, outro):
        return Frase(str(self) + str(outro), self.partes + _partes(outro))

    def __radd__(self, outro):
        return Frase(str(outro) + str(self), _partes(outro) + self.partes)

    def __str__(self) -> str:
        return str.__str__(self)[:]


def _partes(texto) -> tuple:
    return texto.partes if isinstance(texto, Frase) else (str(texto),) if str(texto) else ()


def diz(codigo: str, texto: str, /, **campos) -> Frase:
    return Frase(texto, ((codigo, {k: frase(v) if isinstance(v, BaseException) else v for k, v in campos.items()}, str(texto)),))




class Molde:
    """Uma mensagem com `{}` que se preenche depois: `Molde(código, texto, "nome").format(valor)`."""

    def __init__(self, codigo: str, texto: str, *nomes: str):
        self.codigo, self.texto, self.nomes = codigo, texto, nomes

    def format(self, /, *valores, **campos) -> Frase:
        return diz(self.codigo, self.texto.format(*valores, **campos), **dict(zip(self.nomes, valores)), **campos)


def juntar(separador: str, itens) -> str:
    """O `separador.join(itens)` que guarda os códigos."""
    itens = list(itens)
    if not any(isinstance(i, Frase) for i in itens):
        return separador.join(itens)
    partes: tuple = ()
    for k, item in enumerate(itens):
        partes += ((separador,) if k else ()) + _partes(item)
    return Frase(separador.join(itens), partes)




def ou(itens) -> str:
    itens = [str(i) for i in itens]
    return itens[0] if len(itens) == 1 else diz("lista.ou", " ou ".join(itens), a=" ou ".join(itens[:-1]) if len(itens) == 2 else ou(itens[:-1]), b=itens[-1])


def lista(itens) -> str:
    itens = [str(i) for i in itens]
    return itens[0] if len(itens) == 1 else diz("lista.e", ", ".join(itens[:-1]) + " e " + itens[-1], a=", ".join(itens[:-1]), b=itens[-1])



def nem(itens) -> str:
    itens = [str(i) for i in itens]
    return itens[0] if len(itens) == 1 else diz("lista.nem", " nem ".join(itens), a=itens[0] if len(itens) == 2 else nem(itens[:-1]), b=itens[-1])


def frase(erro) -> str:
    """A mensagem de uma exceção, com o código (o `str(erro)` o perderia)."""
    if isinstance(erro, BaseException):
        return erro.args[0] if len(erro.args) == 1 and isinstance(erro.args[0], Frase) else str(erro)
    return erro


def codigos(mensagem) -> set[str]:
    saida = set()
    for p in getattr(frase(mensagem), "partes", ()):
        if isinstance(p, tuple):
            saida.add(p[0])
            for v in p[1].values():
                saida |= codigos(v) if isinstance(v, Frase) else set()
    return saida


def tem(mensagem, *procurados: str) -> bool:
    """A mensagem (texto ou exceção) tem um destes códigos? O que termina em * vale para todos os que começam assim."""
    return any(c == p or p.endswith("*") and c.startswith(p[:-1]) for c in codigos(mensagem) for p in procurados)



# as famílias de mensagem que mudam o que o motor faz (tests/test_mensagens.py confere cada uma com os textos do catálogo)
DO_DETERMINANTE = ("calculo.nao_abs_aceita_vetor_nem",
                   "isolar_sistema.determinante_sistema_zero_equacoes_repetem",
                   "matrizes.matriz_singular_det_0_inversa",
                   "matrizes.nao_resolverlin_sistema_solucao_unica",
                   "matrizes.nao_saber_matriz_inversa_determinante",
                   "simbolico.nao_matriz_inversa_determinante_zero")
DERIVADA_NAO_EXISTE = ("calculo.nao_derivada_existe_neste_ponto*",)
INTEGRAL_NAO_EXISTE = ("calculo.nao_integral_existe_expressao_cresce*", "grafico.nao_integral_existe", "simbolico.nao_integral_existe_neste_intervalo")
DIVISAO_POR_ZERO = ("calculo.divisao_zero*", "matrizes.divisao_zero", "simbolico.divisao_zero")
INCONCLUSIVAS = ("calculo.calculo_demorou_demais",
                 "calculo.distancia_entre_limites_perdeu_precisao",
                 "calculo.ha_trocas_ramo_demais_resultado",
                 "calculo.inconclusivo_area_positiva_negativa_anulam",
                 "calculo.inconclusivo_tempo_esgotado_tempo_calculo",
                 "calculo.integral_ate_infinito_convergiu_confira",
                 "calculo.nao_derivada_confirmou_neste_ponto",
                 "calculo.nao_derivada_confirmou_neste_ponto_2",
                 "calculo.nao_derivada_confirmou_neste_ponto_3",
                 "calculo.nao_derivada_confirmou_neste_ponto_4",
                 "calculo.nao_derivada_confirmou_neste_ponto_5",
                 "calculo.nao_derivada_confirmou_neste_ponto_6",
                 "calculo.nao_derivada_confirmou_neste_ponto_7",
                 "calculo.nao_derivada_convergiu_neste_ponto",
                 "calculo.nao_derivada_convergiu_neste_ponto_2",
                 "calculo.nao_integral_confirmou_ha_picos",
                 "calculo.nao_integral_convergiu_confira_expressao",
                 "calculo.nao_serie_convergiu_converge_devagar",
                 "calculo.resultado_derivada_inconclusivo_neste_ponto",
                 "calculo.resultado_derivada_inconclusivo_perto_degrau",
                 "calculo.resultado_derivada_inconclusivo_porque_condicao",
                 "calculo.resultado_derivada_inconclusivo_porque_ha",
                 "calculo.resultado_integral_inconclusivo_porque_cortes",
                 "calculo.resultado_integral_inconclusivo_porque_duas",
                 "calculo.resultado_integral_inconclusivo_porque_parte",
                 "calculo.resultado_integral_inconclusivo_porque_possivel",
                 "calculo.resultado_integral_inconclusivo_porque_possivel_2",
                 "escala.raizes_calculo_numerico_convergiu",
                 "raiz.nao_resolver_convergiu_partir_deste",
                 "raiz.nao_resolver_convergiu_partir_destes",
                 "serie.inconclusivo_dois_lados_soma_anulam")


def _campo(valor):
    if isinstance(valor, Frase):
        return {"partes": para_json(valor)}
    if isinstance(valor, float) and valor.is_integer():  # 25.0 s é 25 s, como no texto
        return int(valor)
    return valor if isinstance(valor, int) and not isinstance(valor, bool) else str(valor)



def em_texto(partes: list) -> str:
    return "".join(p if isinstance(p, str) else p["texto"] for p in partes)


def para_json(mensagem) -> list | None:
    """As partes para a tela: texto solto ou {"codigo", "campos", "texto"}. None: a mensagem não tem código nenhum."""
    if not isinstance(mensagem, Frase) or not codigos(mensagem):
        return None
    return [p if isinstance(p, str) else {"codigo": p[0], "texto": p[2], **({"campos": {k: _campo(v) for k, v in p[1].items()}} if p[1] else {})}
            for p in mensagem.partes]
