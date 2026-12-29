// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// As mensagens do motor na tela. O motor manda o texto em português e, ao lado, as partes dele com o código de cada mensagem
// (`erro_partes`, `aviso_partes`; motor/mc_motor/mensagens.py). A tela traduz pelo código e decide pelo código; sem partes, vale o
// texto. O que o motor manda solto (selo, descrição de função, área de constante) se acha no catálogo pelo próprio texto.
// Testes: testes/mensagens-do-motor.test.mjs.
import motor from '../../idiomas/pt-BR/motor.json' with { type: 'json' };
import { t, tMotor } from './textos.ts';
import type { Campo, Tradutor } from './idioma.ts';
import { comoNoArquivo } from './notacao.ts';
import { linearParaTela, exemploParaTela, graficoParaTela } from './sintaxe.ts';

export interface Mensagem { codigo: string; texto: string; campos?: Record<string, string | number | { partes: Parte[] }> }
export type Parte = string | Mensagem;
export interface ComMensagens { erro?: string | null; aviso?: string | null; erro_partes?: Parte[] | null; aviso_partes?: Parte[] | null }

/** As mensagens em que {nome} é o de uma função pronta, sem parênteses: "media não aceita texto". Nas outras, é o nome que a pessoa deu, e não se traduz. */
export const COM_FUNCAO = /^(?:(?:estatistica|ajuste|textos|matrizes)\.|isolar\.nao_isolar_trabalha|calculo\.(?:nao_aceita_|faixa_corpo|grande_demais|nao_pode_maior|numeros_inteiros|ordem_numero|pede_|valores_unidades)|simbolico\.(?:pede_|nao_vale|so_calcula|vetor_matriz|limites_ponto|nao_achei_forma))/;
const PALAVRAS_DO_GRAFICO: Record<string, string> = { CORES_NOMEADAS: 'cor', TRACOS: 'traco', MARCADORES: 'marcador' };

function naEscrita(v: string, tr: Tradutor, chamada: string, codigo: string): string {
  if (tr.neutro || comoNoArquivo(tr.idioma)) return v;
  if (codigo === 'grafico.grafico_linha' && chamada === '{chave}(') return graficoParaTela(`${v}: 1`, tr.idioma).split(':')[0].trim(); // a palavra como está na linha: points
  const lista = PALAVRAS_DO_GRAFICO[chamada.slice(1, -2)]; // azul, vermelho, verde: as palavras que valem na linha
  if (lista) return v.split(', ').map((x) => graficoParaTela(`${lista}: ${x}`, tr.idioma).replace(/^[^:：]*[:：]\s*/, '')).join(', ');
  if (/^[\p{L}_][\p{L}\p{N}_]*$/u.test(v) && (tr(codigo).includes(chamada) || (COM_FUNCAO.test(codigo) && /^\{(nome|oficial|escrito|populacao)\}/.test(chamada)))) return linearParaTela(`${v}(`, tr.idioma).slice(0, -1);
  return exemploParaTela(v, tr.idioma);
}

/** As partes no idioma do tradutor. Um código que o catálogo não tem fica com o texto do motor. */
export function dizer(partes: readonly Parte[], tr: Tradutor = tMotor): string {
  return partes.map((p) => {
    if (typeof p === 'string') return p;
    if (!tr.tem(p.codigo)) return p.texto;
    const campos: Record<string, Campo> = {};
    // o motor escreve número e fórmula na forma neutra; o que vem antes de um parêntese da própria frase é nome de função
    for (const [nome, v] of Object.entries(p.campos ?? {})) campos[nome] = typeof v === 'object' ? dizer(v.partes, tr) : typeof v === 'string' ? naEscrita(v, tr, `{${nome}}(`, p.codigo) : v;
    return tr(p.codigo, campos);
  }).join('');
}

const POR_TEXTO = new Map(Object.entries(motor).filter(([, v]) => !/\{\w+\}/.test(v)).map(([k, v]) => [v, k]));
/** Um texto solto do motor no idioma da tela. O que não está no catálogo volta como veio. */
export function doMotor(texto: string, tr: Tradutor = tMotor): string {
  const chave = POR_TEXTO.get(texto);
  return chave ? tr(chave) : texto;
}

/** Os códigos que a mensagem tem, também os de dentro dos campos. */
export function codigos(partes: readonly Parte[] | null | undefined): string[] {
  return (partes ?? []).flatMap((p) => typeof p === 'string' ? [] : [p.codigo, ...Object.values(p.campos ?? {}).flatMap((v) => typeof v === 'object' ? codigos(v.partes) : [])]);
}

// ---- o que a tela decide pela mensagem ----

/** A segunda frase, para quem ainda não sabe o que fazer com a recusa. */
const DICAS: [RegExp, string][] = [
  [/^(calculo|matrizes|simbolico)\.divisao_zero(_2)?$/, 'folha.dica.divisao_por_zero'], [/^unidades\.nao_unidades_combinam$/, 'folha.dica.unidades_que_nao_combinam'],
  [/^unidades\.nao_unidade_pedida_combina_resultado$/, 'folha.dica.unidade_pedida'],
];
function dicaDe(texto: string, partes: Parte[] | null | undefined): string | null {
  const primeira = partes?.[0];
  if (typeof primeira === 'object') {
    const chave = DICAS.find(([r]) => r.test(primeira.codigo))?.[1] ?? null;
    return chave === 'folha.dica.divisao_por_zero' && (partes!.length > 1 || primeira.campos) ? null : chave; // com mais alguma coisa dita, a dica sobra
  }
  // sem as partes (resposta de um motor antigo), o texto em português
  if (texto === 'divisão por zero') return 'folha.dica.divisao_por_zero';
  if (texto.startsWith('unidades que não combinam:')) return 'folha.dica.unidades_que_nao_combinam';
  return texto.startsWith('a unidade pedida (') && texto.includes('não combina com o resultado') ? 'folha.dica.unidade_pedida' : null;
}

/** O texto curto que aparece ao lado da linha. */
export function aviso(b: ComMensagens | undefined): string {
  const doErro = b?.erro !== null && b?.erro !== undefined, texto = b?.erro ?? b?.aviso ?? '', partes = doErro ? b?.erro_partes : b?.aviso_partes;
  const dito = partes ? dizer(partes) : texto, dica = dicaDe(texto, partes);
  return dica ? t('folha.dica.junta', { dito, dica: t(dica) }) : dito;
}

/** O aviso que só informa, com o resultado certo: a conversão para kelvin (unidades.py) e como 2e+1 foi lido (calculo.py). */
const SO_INFORMA = /^(escrita\.constante|unidades\.temperatura_convertida_kelvin|calculo\.lido_com_e\.\w+)$/;
export function soInforma(b: ComMensagens): boolean {
  if (b.aviso_partes) return b.aviso_partes.every((p) => typeof p === 'string' ? p === '; ' : SO_INFORMA.test(p.codigo));
  return (b.aviso ?? '').split('; ').every((a) => a === motor['unidades.temperatura_convertida_kelvin'] || a.startsWith('lido como potência de 10: '));
}

export const REGIOES_DEMAIS = 'cli.regioes_demais';
/** O erro do pedido inteiro (`erro_arquivo`) no idioma da tela. */
export function erroDoPedido(r: any, qual = 'erro_arquivo'): string {
  return r[`${qual}_partes`] ? dizer(r[`${qual}_partes`]) : String(r[qual]);
}
