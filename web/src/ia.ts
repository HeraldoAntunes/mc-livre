// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// menu IA. A página só pede; quem confere e grava é o motor
// (motor/mc_motor/mcp/janela_ia.py), pelo comando `menu_ia` da janela. Testes: testes/ia.test.mjs.

export interface Nivel { nivel: number; nome: string; pronto: boolean }
export interface ConfigIa { permitido: boolean; nivel: number; pasta: string; pasta_existe: boolean; niveis: Nivel[] }
export interface LinhaRegistro { hora: string; ferramenta: string; arquivo: string; ids: string[] }
export interface Copia { copia: string; hora: string }
export interface MemorialMudado { arquivo: string; existe: boolean; copias: Copia[] }
export interface Mudancas { pasta: string; registro: LinhaRegistro[]; memoriais: MemorialMudado[] }

function janela(): any {
  const tauri = (globalThis as any).__TAURI_INTERNALS__;
  if (!tauri) throw new Error('fora da janela do MC Livre: o menu IA não está ligado');
  return tauri;
}

export async function pedirIa(acao: string, dados: Record<string, unknown> = {}): Promise<any> {
  const r = await janela().invoke('menu_ia', { acao, dados });
  if (r?.recusado) throw new Error(r.recusado);
  if (r?.erro_arquivo) throw new Error(r.erro_arquivo);
  return r;
}

export const lerConfigIa = (): Promise<ConfigIa> => pedirIa('config');
export const gravarConfigIa = (permitido: boolean, nivel: number, pasta: string): Promise<ConfigIa> =>
  pedirIa('gravar_config', { permitido, nivel, pasta });
export const lerMudancas = (arquivo?: string): Promise<Mudancas> => pedirIa('mudancas', arquivo ? { arquivo } : {});
export const desfazerMudanca = (arquivo: string, copia: string): Promise<{ desfeito: string; voltou_para: string }> =>
  pedirIa('desfazer', { arquivo, copia });
/** Menu IA → Pasta dos memoriais: a caixa de escolher pasta do Windows (janela/src/dialogo.rs). Devolve a pasta
 *  escolhida, ou null se a pessoa cancelou. */
export async function escolherPasta(inicial = ''): Promise<string | null> {
  return (await janela().invoke('escolher_pasta', { inicial })) ?? null;
}
export const lerRegistro = (): Promise<{ registro: LinhaRegistro[] }> => pedirIa('registro');

/** Quantas vezes o agente mudou o memorial (o Desfazer do professor não conta, nem o PDF e a imagem que o agente
 *  exportou: exportar não muda o memorial). */
export function vezesDoAgente(m: Mudancas, arquivo: string): number {
  return m.registro.filter((r) => r.arquivo === arquivo && !r.ferramenta.startsWith('desfazer')
    && !r.ferramenta.startsWith('exportar_')).length;
}

/** Aviso ao abrir um memorial que o agente mudou, ou '' se não mudou. */
export function avisoAoAbrir(m: Mudancas, arquivo: string): string {
  const n = vezesDoAgente(m, arquivo);
  if (!n) return '';
  return n === 1 ? 'O agente de IA mudou este memorial 1 vez.' : `O agente de IA mudou este memorial ${n} vezes.`;
}

/** Nome da ferramenta do agente em palavras do professor. */
export function oQueFez(ferramenta: string): string {
  const nomes: Record<string, string> = {
    criar_memorial: 'criou o memorial', inserir_blocos: 'inseriu blocos', editar_blocos: 'editou blocos',
    definir_variavel: 'mudou uma variável', mudar_unidade_resultado: 'mudou a unidade de um resultado',
    mover_para_lixeira: 'mandou para a lixeira', restaurar: 'restaurou da lixeira',
    desfazer_ultima_mudanca: 'desfez a última mudança',
    exportar_pdf: 'exportou o PDF', exportar_imagem: 'exportou uma imagem',
  };
  return nomes[ferramenta] ?? (ferramenta.startsWith('desfazer (professor') ? 'você desfez uma mudança' : ferramenta);
}
