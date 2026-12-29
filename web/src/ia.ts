// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// menu IA. A página só pede; quem confere e grava é o motor
// (motor/mc_motor/mcp/janela_ia.py), pelo comando `menu_ia` da janela. Testes: testes/ia.test.mjs.
import { t } from './textos.ts';
import { erroDoPedido } from './mensagens.ts';

export interface Nivel { nivel: number; nome: string; pronto: boolean }
export interface ConfigIa { permitido: boolean; nivel: number; pasta: string; pasta_existe: boolean; niveis: Nivel[] }
export interface LinhaRegistro { hora: string; ferramenta: string; arquivo: string; ids: string[] }
export interface Copia { copia: string; hora: string }
export interface MemorialMudado { arquivo: string; existe: boolean; copias: Copia[] }
export interface Mudancas { pasta: string; registro: LinhaRegistro[]; memoriais: MemorialMudado[] }

function janela(): any {
  const tauri = (globalThis as any).__TAURI_INTERNALS__;
  if (!tauri) throw new Error(t('ia.fora_janela_mc_livre_menu'));
  return tauri;
}

export async function pedirIa(acao: string, dados: Record<string, unknown> = {}): Promise<any> {
  const r = await janela().invoke('menu_ia', { acao, dados });
  if (r?.recusado) throw new Error(r.recusado);
  if (r?.erro_arquivo) throw new Error(erroDoPedido(r));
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
  return t('ia.mudou_vezes', { n });
}

/** Nome da ferramenta do agente em palavras do professor. */
export function oQueFez(ferramenta: string): string {
  const nomes: Record<string, string> = {
    criar_memorial: t('ia.criou_memorial'), inserir_blocos: t('ia.inseriu_blocos'), editar_blocos: t('ia.editou_blocos'),
    definir_variavel: t('ia.mudou_variavel'), mudar_unidade_resultado: t('ia.mudou_unidade_resultado'),
    mover_para_lixeira: t('ia.mandou_lixeira'), restaurar: t('ia.restaurou_lixeira'),
    desfazer_ultima_mudanca: t('ia.desfez_ultima_mudanca'),
    exportar_pdf: t('ia.exportou_pdf'), exportar_imagem: t('ia.exportou_imagem'),
  };
  return nomes[ferramenta] ?? (ferramenta.startsWith('desfazer (professor') ? t('ia.voce_desfez_mudanca') : ferramenta);
}
