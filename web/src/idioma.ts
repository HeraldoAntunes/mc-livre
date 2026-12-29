// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Os textos da tela por chave. `t('menu.salvar')` devolve o texto do idioma escolhido; os campos vão entre chaves,
// `t('folha.recuperado.com_nome', { nome })`. O plural é por categoria do Intl.PluralRules (one, few, many, other), com o
// campo `n`: `t('imagem.copiada', { n: 3, ppp: 300 })` lê `imagem.copiada.other`. Falta no idioma: vale o português; falta
// também nele: aparece a chave, para o erro ser visto. Uma frase inteira por chave, nunca pedaços somados.
// Testes: testes/idioma.test.mjs e testes/catalogos.test.mjs.
import IDIOMAS from '../../idiomas/idiomas.json' with { type: 'json' };
import { linearParaTela, numeroNaTela, type Idioma, type Usuario } from './sintaxe.ts';

export type { Idioma } from './sintaxe.ts';
export type Catalogo = Readonly<Record<string, string>>;
/** O campo pode dizer o que é, para sair na escrita do idioma: um número ou uma fórmula, os dois na forma neutra. */
export type Campo = string | number | { numero: string } | { formula: string };
export type Campos = Readonly<Record<string, Campo>>;

export const PADRAO = IDIOMAS.padrao as Idioma;
export const LISTA = Object.keys(IDIOMAS.idiomas) as Idioma[];

export function ehIdioma(v: unknown): v is Idioma { return typeof v === 'string' && Object.hasOwn(IDIOMAS.idiomas, v); }

/** A palavra "experimental" na própria língua, para a tradução que nenhum falante nativo revisou; vazia nas outras. */
export function experimental(id: Idioma): string { return (IDIOMAS.idiomas[id] as { experimental?: string }).experimental ?? ''; }

/** Os idiomas de Exibir → Idioma: os publicados e o que está em uso; os que esperam revisão, só com `todos`. */
export function idiomasDoMenu(todos = false, emUso?: Idioma): { id: Idioma; nome: string }[] {
  return LISTA.filter((id) => todos || id === emUso || IDIOMAS.idiomas[id].publicado).map((id) => ({ id, nome: IDIOMAS.idiomas[id].nome + (experimental(id) ? ` (${experimental(id)})` : '') }));
}

/** O idioma da primeira vez, pelo do Windows ou do navegador ("pt-PT", "en-US"): português para qualquer pt; dos outros, o publicado de mesma
 *  língua; sem ele, inglês. */
export function idiomaDoSistema(preferidos: readonly string[], todos = false): Idioma {
  const servem = idiomasDoMenu(todos).map((i) => i.id);
  const lingua = (preferidos[0] ?? '').toLowerCase().split(/[-_]/)[0];
  const nome = (preferidos[0] ?? '').toLowerCase().replace(/_/g, '-');
  const fora = (id: Idioma) => ((IDIOMAS.idiomas[id] as { exceto?: string[] }).exceto ?? []).some((x) => `${nome}-`.startsWith(`${x.toLowerCase()}-`));
  return servem.find((id) => id.toLowerCase().split('-')[0] === lingua && !fora(id)) ?? 'en';
}

const plurais = new Map<Idioma, Intl.PluralRules>();
/** O Intl põe o zero do português no singular ("0 região"); o programa diz "0 regiões", e continua assim. */
export function categoria(n: number, idioma: Idioma): Intl.LDMLPluralRule {
  if (n === 0 && idioma === PADRAO) return 'other';
  let r = plurais.get(idioma);
  if (!r) plurais.set(idioma, r = new Intl.PluralRules(idioma));
  return r.select(n);
}

function escrever(v: Campo, idioma: Idioma, usuario?: Usuario, neutro = false): string {
  if (neutro && typeof v === 'object') return 'numero' in v ? v.numero : v.formula;
  if (neutro) return typeof v === 'number' && !Number.isInteger(v) ? String(v).replace('.', ',') : String(v);
  if (typeof v === 'object') return 'numero' in v ? numeroNaTela(v.numero, idioma) : linearParaTela(v.formula, idioma, usuario);
  return typeof v === 'number' && !Number.isInteger(v) ? numeroNaTela(String(v).replace('.', ','), idioma) : String(v);
}

function texto(catalogo: Catalogo | undefined, chave: string, n: number | undefined, idioma: Idioma): string | undefined {
  if (!catalogo) return undefined;
  if (n !== undefined) {
    const doPlural = catalogo[`${chave}.${categoria(n, idioma)}`] ?? catalogo[`${chave}.other`];
    if (doPlural !== undefined) return doPlural;
  }
  return Object.hasOwn(catalogo, chave) ? catalogo[chave] : undefined;
}

export interface Tradutor {
  (chave: string, campos?: Campos, conta?: number): string;
  readonly idioma: Idioma;
  /** O do agente de IA: a escrita do arquivo, sem a notação que a pessoa escolheu para a tela. */
  readonly neutro: boolean;
  /** A chave existe neste idioma ou no português? */
  tem(chave: string): boolean;
}

/** Um `t` para um idioma. `conta` decide o plural quando o `n` que se mostra já vem escrito (contagem(12000, idioma)). */
export function criarT(catalogos: Partial<Record<Idioma, Catalogo>>, idioma: Idioma, usuario?: Usuario, neutro = false): Tradutor {
  const t = (chave: string, campos: Campos = {}, conta?: number): string => {
    const n = conta ?? (typeof campos.n === 'number' ? campos.n : undefined);
    const achado = texto(catalogos[idioma], chave, n, idioma) ?? texto(catalogos[PADRAO], chave, n, PADRAO);
    if (achado === undefined) return chave;
    // só troca o campo que foi passado: {autor}, num texto que fala do campo do cabeçalho, continua escrito
    return achado.replace(/\{(\w+)\}/g, (tudo, nome: string) => (Object.hasOwn(campos, nome) ? escrever(campos[nome], idioma, usuario, neutro) : tudo));
  };
  return Object.assign(t, { idioma, neutro, tem: (chave: string) => [idioma, PADRAO].some((i) => catalogos[i] && (Object.hasOwn(catalogos[i]!, chave) || Object.hasOwn(catalogos[i]!, `${chave}.other`))) });
}

/** A data do campo {data}: dd/mm/aaaa em português, 15 Dec 2026 em inglês. */
export function dataNoIdioma(d: Date, idioma: Idioma): string {
  const { locale, ordem, ...opcoes } = IDIOMAS.idiomas[idioma].data as { locale: string; ordem?: string[] } & Intl.DateTimeFormatOptions;
  const formato = new Intl.DateTimeFormat(locale, opcoes);
  if (!ordem) return formato.format(d);
  const partes = formato.formatToParts(d);
  return ordem.map((p) => partes.find((x) => x.type === p)!.value).join(' ');
}
