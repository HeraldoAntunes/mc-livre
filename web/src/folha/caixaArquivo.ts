// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Abrir e salvar arquivos (prova no PC). Na janela, a caixa é a do próprio Windows, pela janela
// (janela/src/dialogo.rs): título nosso em português, e qualquer pasta da conta serve (a do WebView2 ficava presa numa
// pasta dentro de AppData, sem aviso). Fora da janela (navegador, para desenvolver), as caixas do navegador.
// A "alça" de um arquivo é { caminho, nome } na janela (cabe no IndexedDB dos Recentes) ou a do navegador.
// Testes: testes/caixa-arquivo.test.mjs.
import { t } from '../textos.ts';

export type TipoArquivo = 'mcl' | 'pdf' | 'png' | 'svg' | 'imagem' | 'tabela';
export interface AlcaDaJanela { caminho: string; nome: string }
export type Alca = AlcaDaJanela | any;

type Invocar = (comando: string, args?: unknown) => Promise<any>;

function invocarPadrao(): Invocar | null {
  const t = (globalThis as any).__TAURI_INTERNALS__;
  return t ? (c, a) => t.invoke(c, a) : null;
}

/** Os filtros das caixas do navegador (fora da janela). */
const ACEITA: Record<TipoArquivo, { description: string; accept: Record<string, string[]> }> = {
  mcl: { description: t('arquivo.memoria_calculo_mc_livre'), accept: { 'text/plain': ['.mcl'] } },
  pdf: { description: 'PDF', accept: { 'application/pdf': ['.pdf'] } },
  png: { description: t('arquivo.imagem_png'), accept: { 'image/png': ['.png'] } },
  svg: { description: t('arquivo.imagem_svg'), accept: { 'image/svg+xml': ['.svg'] } },
  imagem: { description: t('arquivo.imagem_png_jpg_svg'), accept: { 'image/png': ['.png'], 'image/jpeg': ['.jpg', '.jpeg'], 'image/svg+xml': ['.svg'] } },
  tabela: { description: t('arquivo.tabela_texto_csv'), accept: { 'text/csv': ['.csv', '.txt', '.tsv'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'] } },
};

export function daJanela(a: Alca): a is AlcaDaJanela {
  return !!a && typeof a === 'object' && typeof a.caminho === 'string' && typeof a.nome === 'string';
}

function cancelou(e: unknown): boolean {
  return e instanceof DOMException && e.name === 'AbortError';
}

/** Caixa de salvar. Devolve a alça escolhida, ou null se a pessoa cancelou. */
export async function escolherParaSalvar(tipo: TipoArquivo, sugerido: string, invocar = invocarPadrao()): Promise<Alca | null> {
  if (invocar) return (await invocar('escolher_arquivo', { salvar: true, tipo, sugerido })) ?? null;
  try {
    return await (globalThis as any).showSaveFilePicker({ suggestedName: sugerido, types: [ACEITA[tipo]] });
  } catch (e) { if (cancelou(e)) return null; throw e; }
}

/** Caixa de abrir. Devolve a alça escolhida, ou null se a pessoa cancelou. */
export async function escolherParaAbrir(tipo: TipoArquivo, invocar = invocarPadrao()): Promise<Alca | null> {
  if (invocar) return (await invocar('escolher_arquivo', { salvar: false, tipo, sugerido: '' })) ?? null;
  try {
    const [alca] = await (globalThis as any).showOpenFilePicker({ types: [ACEITA[tipo]], multiple: false });
    return alca;
  } catch (e) { if (cancelou(e)) return null; throw e; }
}

/** O nome do arquivo e os bytes dele. */
export async function lerDa(alca: Alca, invocar = invocarPadrao()): Promise<{ nome: string; bytes: Uint8Array }> {
  if (daJanela(alca)) {
    if (!invocar) throw new Error(t('arquivo.fora_janela_mc_livre'));
    const r = await invocar('ler_arquivo', { caminho: alca.caminho });
    return { nome: alca.nome, bytes: new Uint8Array(r) };
  }
  const arquivo = await alca.getFile();
  return { nome: arquivo.name, bytes: new Uint8Array(await arquivo.arrayBuffer()) };
}

/** O pedido de gravação num corpo só (janela/src/dialogo.rs, partir_pedido): tamanho do caminho, caminho e dados. */
export function pedidoDeGravacao(caminho: string, dados: string | Uint8Array): Uint8Array {
  const c = new TextEncoder().encode(caminho);
  const d = typeof dados === 'string' ? new TextEncoder().encode(dados) : dados;
  const corpo = new Uint8Array(4 + c.length + d.length);
  new DataView(corpo.buffer).setUint32(0, c.length, true);
  corpo.set(c, 4);
  corpo.set(d, 4 + c.length);
  return corpo;
}

/** Grava inteiro (texto ou bytes) e devolve o nome do arquivo. */
export async function gravarNa(alca: Alca, dados: string | Uint8Array, invocar = invocarPadrao()): Promise<string> {
  if (daJanela(alca)) {
    if (!invocar) throw new Error(t('arquivo.fora_janela_mc_livre'));
    await invocar('gravar_arquivo', pedidoDeGravacao(alca.caminho, dados));
    return alca.nome;
  }
  const escrita = await alca.createWritable(); // o WebView2 grava num temporário e troca ao fechar
  await escrita.write(dados);
  await escrita.close();
  return (await alca.getFile()).name;
}
