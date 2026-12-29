// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Em que idioma a tela abre e onde a escolha fica. No programa, quem sabe é a janela (janela/src/idioma.rs): ela guarda em
// preferencias.json, porque a tela de abertura vem antes da página. No navegador, para desenvolver, vale a escolha guardada
// nele ou o idioma dele. Testes: testes/idioma-da-tela.test.mjs.
import { ehIdioma, idiomaDoSistema, PADRAO, type Idioma } from './idioma.ts';

/** Sem o começo `mclivre.`, que conta como preferência antiga na escolha do estilo de fábrica (nivel.ts). */
export const CHAVE_IDIOMA = 'mclivre-idioma';

export async function idiomaAoAbrir(onde: any = globalThis): Promise<Idioma> {
  const janela = onde.__TAURI_INTERNALS__;
  if (janela) {
    try { const v = await janela.invoke('idioma_da_tela'); return ehIdioma(v) ? v : PADRAO; } catch { return PADRAO; }
  }
  if (!onde.document) return PADRAO; // testes sem tela
  try { const v = onde.localStorage?.getItem(CHAVE_IDIOMA); if (ehIdioma(v)) return v; } catch { /* sem armazenamento */ }
  return idiomaDoSistema(onde.navigator?.languages ?? []);
}

/** Guarda a escolha de Exibir → Idioma. Falha se a janela não conseguir gravar. */
export async function guardarIdioma(id: Idioma, onde: any = globalThis): Promise<void> {
  if (onde.__TAURI_INTERNALS__) await onde.__TAURI_INTERNALS__.invoke('escolher_idioma', { id });
  else onde.localStorage.setItem(CHAVE_IDIOMA, id);
}
