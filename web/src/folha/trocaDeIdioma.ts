// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Exibir → Idioma carrega a página de novo, e a folha tem de voltar como estava. A folha vai pela cópia de recuperação, no
// disco: se algo falhar no meio, ela é oferecida como depois de uma queda. Aqui fica só o recado de uma página para a
// outra (sessionStorage): qual documento, o arquivo dele, se estava salvo e o jeito da tela. O Desfazer não passa.
// Quem liga as peças é a Folha.svelte. Testes: testes/troca-de-idioma.test.mjs.
import { daJanela, type AlcaDaJanela } from './caixaArquivo.ts';
import { docIdValido } from './documento.ts';

export const CHAVE_VOLTA = 'mclivre-volta-do-idioma';

export interface Volta {
  doc: string | null;          // o documento da cópia de recuperação; null: não há cópia (folha vazia ou só para leitura)
  nome: string;
  alca: AlcaDaJanela | null;   // o arquivo aberto
  salva: boolean;              // sem mudança por salvar: a cópia só serviu para a troca
  notacao?: boolean;           // foi a notação dos números que mudou, e não o idioma
  zoom: number; grade: boolean; rolagem: [number, number];
  presos?: PresoNaVolta[];     // os avisos de conta presa que estavam à vista: [linha, onde, trecho, grupo escrito] (contaPresa.ts)
}
export type PresoNaVolta = [string, 'fracao' | 'expoente' | 'raiz', string, string];

export function escreverVolta(v: Volta): string {
  return JSON.stringify({ ...v, alca: daJanela(v.alca) ? { caminho: v.alca.caminho, nome: v.alca.nome } : null });
}

/** O recado conferido, ou null: a página abriu sem ser por uma troca de idioma. */
export function lerVolta(texto: string | null): Volta | null {
  let v: any;
  try { v = JSON.parse(texto ?? 'null'); } catch { return null; }
  if (!v || typeof v !== 'object' || typeof v.nome !== 'string' || (v.doc !== null && !docIdValido(v.doc))) return null;
  const n = (x: unknown, padrao: number) => (typeof x === 'number' && Number.isFinite(x) ? x : padrao);
  return { doc: v.doc, nome: v.nome, alca: daJanela(v.alca) ? v.alca : null, salva: v.salva === true, ...(v.notacao === true ? { notacao: true } : {}),
    zoom: Math.min(3, Math.max(0.5, n(v.zoom, 1))), grade: v.grade !== false, rolagem: [n(v.rolagem?.[0], 0), n(v.rolagem?.[1], 0)],
    ...(Array.isArray(v.presos) && v.presos.length ? { presos: v.presos.filter((p: unknown) => Array.isArray(p) && p.length === 4 && p.every((x) => typeof x === 'string') && ['fracao', 'expoente', 'raiz'].includes(p[1])).slice(0, 500) } : {}) };
}

/** A página se carregou de novo para trocar o idioma ou a notação, e a folha leva de 1,5 a 4 s para voltar: o que se digitasse nesse tempo começaria outro documento. Teclas, colagem e
 *  cliques ficam parados até `soltar`, ou por 15 s, se algo der errado. */
const ENTRADAS = ['keydown', 'keypress', 'beforeinput', 'paste', 'pointerdown', 'mousedown', 'dblclick'];
export function segurarEntrada(guarda: Pick<Storage, 'getItem'> | undefined, janela: Pick<Window, 'addEventListener' | 'removeEventListener' | 'setTimeout' | 'clearTimeout'>): () => void {
  let recado: string | null = null;
  try { recado = guarda?.getItem(CHAVE_VOLTA) ?? null; } catch { /* sem a guarda, não há volta */ }
  if (!lerVolta(recado)) return () => {};
  const parar = (e: Event) => { e.preventDefault(); e.stopImmediatePropagation(); };
  const soltar = () => { janela.clearTimeout(prazo); for (const x of ENTRADAS) janela.removeEventListener(x, parar, true); };
  for (const x of ENTRADAS) janela.addEventListener(x, parar, true);
  const prazo = janela.setTimeout(soltar, 15_000);
  return soltar;
}

/** Lê o recado uma vez só. */
export function pegarVolta(guarda: Pick<Storage, 'getItem' | 'removeItem'> | undefined): Volta | null {
  try {
    const texto = guarda?.getItem(CHAVE_VOLTA) ?? null;
    guarda?.removeItem(CHAVE_VOLTA);
    return lerVolta(texto);
  } catch { return null; }
}
