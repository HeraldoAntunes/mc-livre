// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O `t()` da tela, no idioma escolhido. É por aqui que todo texto visível sai: um texto novo entra no catálogo
// (idiomas/<idioma>/tela.json) e é chamado pela chave. O idioma se decide uma vez, ao abrir a página, antes de qualquer
// módulo pedir um texto; trocar carrega a página de novo (folha/trocaDeIdioma.ts). O português vai sempre junto, como
// reserva; o catálogo de outra língua só é lido quando ela é a escolhida.
// Testes: testes/textos-no-catalogo.test.mjs e testes/idioma-da-tela.test.mjs.
import tela from '../../idiomas/pt-BR/tela.json' with { type: 'json' };
import paleta from '../../idiomas/pt-BR/paleta.json' with { type: 'json' };
import motor from '../../idiomas/pt-BR/motor.json' with { type: 'json' };
import { criarT, PADRAO, type Catalogo, type Idioma } from './idioma.ts';
import { idiomaAoAbrir } from './idiomaDaTela.ts';

type Lido = { default: Catalogo };
/** A tela, a paleta e o motor de cada idioma que não é o português. Um idioma novo ganha uma linha aqui. */
export const CATALOGOS: Record<Exclude<Idioma, 'pt-BR'>, () => Promise<[Lido, Lido, Lido]>> = {
  en: () => Promise.all([import('../../idiomas/en/tela.json', { with: { type: 'json' } }), import('../../idiomas/en/paleta.json', { with: { type: 'json' } }), import('../../idiomas/en/motor.json', { with: { type: 'json' } })]),
  es: () => Promise.all([import('../../idiomas/es/tela.json', { with: { type: 'json' } }), import('../../idiomas/es/paleta.json', { with: { type: 'json' } }), import('../../idiomas/es/motor.json', { with: { type: 'json' } })]),
  zh: () => Promise.all([import('../../idiomas/zh/tela.json', { with: { type: 'json' } }), import('../../idiomas/zh/paleta.json', { with: { type: 'json' } }), import('../../idiomas/zh/motor.json', { with: { type: 'json' } })]),
  ru: () => Promise.all([import('../../idiomas/ru/tela.json', { with: { type: 'json' } }), import('../../idiomas/ru/paleta.json', { with: { type: 'json' } }), import('../../idiomas/ru/motor.json', { with: { type: 'json' } })]),
};

let idioma = await idiomaAoAbrir();
let outros: Catalogo[] = [];
if (idioma !== PADRAO) {
  // sem o catálogo, a tela abre em português em vez de não abrir
  try { outros = (await CATALOGOS[idioma]()).map((m) => m.default); } catch { idioma = PADRAO; }
}
const juntar = (portugues: Catalogo, k: number) => (outros[k] ? { [PADRAO]: portugues, [idioma]: outros[k] } : { [PADRAO]: portugues });

export const t = criarT(juntar(tela, 0), idioma);
/** Os rótulos e as dicas da paleta, pelo id do botão (`unidades.kN.dica`). */
export const tPaleta = criarT(juntar(paleta, 1), idioma);
/** As mensagens do motor, pelo código. */
export const tMotor = criarT(juntar(motor, 2), idioma);
/** O que o agente de IA lê: sempre em português, como o motor e a linha de comando. */
export const tAgente = criarT({ [PADRAO]: tela }, PADRAO, undefined, true);

// o leitor de tela e a escolha da fonte do chinês seguem o idioma da página
globalThis.document?.documentElement?.setAttribute?.('lang', idioma);
