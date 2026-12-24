// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o agente de IA no memorial aberto. A janela (janela/src/agente.rs) pega
// os pedidos que o servidor MCP deixa na pasta de dados; a folha (Folha.svelte) faz o trabalho pelas funções daqui:
// `ler` devolve o texto .mcl do que está na tela; `aplicar` troca a folha pelo texto novo numa entrada só do Desfazer,
// e recusa se o professor está editando uma região ou pausou o agente; `exportar` devolve o PDF, o PNG ou o SVG de um
// texto .mcl sem mudar a tela. Regras puras, testadas em testes/agente-aberto.test.mjs.

import { textoDoErro } from '../erroSistema.ts';

export type Acao = 'ler' | 'aplicar' | 'exportar';
export interface PedidoDoAgente {
  id: string; acao: Acao; ate?: number; caminho?: string; texto?: string; base?: string; resumo?: string;
  ids?: string[]; formato?: 'pdf' | 'png' | 'svg'; ppp?: number; fundo?: 'branco' | 'transparente'; nome?: string;
}

/** O que a folha sabe na hora do pedido. */
export interface EstadoDaFolha {
  caminhoAberto: string | null;   // o .mcl aberto na janela (caminho completo), ou nada
  pausado: boolean;               // o professor pausou o agente (selo da IA)
  editando: boolean;              // uma região em edição, um arrasto ou um laço
  ocupado: boolean;               // a folha está no meio de um PDF ou de outro pedido
  agora: number;                  // ms desde 1970
  somenteLeitura?: boolean;       // arquivo de uma versão mais nova do formato, aberto só para leitura
  docId?: string;                 // identidade do documento na tela (muda a cada Abrir, até do mesmo arquivo)
  revisao?: number;               // revisão da folha do documento (muda a cada edição, Desfazer ou lote)
  permitido?: boolean;            // o agente está ligado no nível 4 para este memorial
}

export const RECUSAS = {
  vencido: 'o pedido chegou depois do prazo; tente de novo',
  outro: 'esse memorial não está mais aberto na janela do MC Livre',
  pausado: 'o professor pausou o agente de IA no MC Livre; tente mais tarde',
  editando: 'o professor está editando uma região agora; tente de novo em alguns segundos',
  ocupado: 'a janela do MC Livre está ocupada com outro pedido; tente de novo em alguns segundos',
  mudou: 'o memorial mudou na janela enquanto o agente trabalhava; leia de novo e tente outra vez',
  trocou: 'outro memorial foi aberto na janela enquanto o agente trabalhava; leia de novo e tente outra vez',
  desligado: 'o agente de IA foi desligado no MC Livre enquanto trabalhava; tente mais tarde',
  leitura: 'este memorial é de uma versão mais nova do MC Livre e está aberto só para leitura',
  acao: 'pedido desconhecido',
} as const;

/** Mesmo arquivo? (o Windows não diferencia maiúsculas, e a barra pode vir de um jeito ou de outro) */
export function mesmoCaminho(a: string | null | undefined, b: string | null | undefined): boolean {
  if (!a || !b) return false;
  const n = (s: string) => s.replace(/\//g, '\\').replace(/\\+$/, '').toLowerCase();
  return n(a) === n(b);
}

/** A recusa de um pedido antes de mexer em qualquer coisa, ou null se ele pode seguir. */
export function recusaDoPedido(p: PedidoDoAgente, e: EstadoDaFolha): string | null {
  if (!['ler', 'aplicar', 'exportar'].includes(p.acao)) return RECUSAS.acao;
  if (typeof p.ate === 'number' && p.ate < e.agora) return RECUSAS.vencido;
  if (p.acao === 'exportar') {
    if (e.ocupado) return RECUSAS.ocupado;
    // o PDF troca a folha da tela por um instante: não no meio de uma edição (a imagem não mexe na tela)
    return p.formato === 'pdf' && e.editando ? RECUSAS.editando : null;
  }
  if (!mesmoCaminho(p.caminho, e.caminhoAberto)) return RECUSAS.outro;
  if (p.acao === 'ler') return null;
  if (e.somenteLeitura) return RECUSAS.leitura;
  if (e.pausado) return RECUSAS.pausado;
  if (e.editando) return RECUSAS.editando;
  if (e.ocupado) return RECUSAS.ocupado;
  return null;
}

/** A recusa de um pedido de aplicar na volta de uma espera (auditoria 4, B01): `antes` é o estado tirado antes da
 *  primeira espera. Outro documento na tela (outro arquivo ou o mesmo reaberto), outra revisão (edição à mão,
 *  Desfazer, outro lote), o agente pausado ou desligado, uma edição em curso: o pedido é recusado e o agente lê de
 *  novo. Quem chama confere isto logo antes de mexer no histórico, sem outra espera no meio. */
export function recusaNaVolta(p: PedidoDoAgente, antes: EstadoDaFolha, agora: EstadoDaFolha): string | null {
  const r = recusaDoPedido(p, agora);
  if (r) return r;
  if (!mesmoCaminho(antes.caminhoAberto, agora.caminhoAberto)) return RECUSAS.outro;
  if (antes.docId !== agora.docId) return RECUSAS.trocou;
  if (antes.revisao !== agora.revisao) return RECUSAS.mudou;
  if (antes.permitido !== agora.permitido || agora.permitido === false) return RECUSAS.desligado;
  return null;
}

const FEZ: Record<string, string> = {
  inserir_blocos: 'inseriu', editar_blocos: 'editou', definir_variavel: 'mudou uma variável em',
  mudar_unidade_resultado: 'mudou a unidade de', mover_para_lixeira: 'mandou para a lixeira', restaurar: 'restaurou',
};

/** O aviso discreto depois de uma mudança do agente na folha aberta. */
export function avisoDaMudanca(resumo: string | undefined, ids: string[] | undefined): string {
  const lista = (ids ?? []).filter((i) => typeof i === 'string').slice(0, 8);
  const quais = lista.length ? ` ${lista.length === 1 ? 'a região' : 'as regiões'} ${lista.join(', ')}${(ids?.length ?? 0) > 8 ? '…' : ''}` : ' a folha';
  return `O agente de IA ${FEZ[resumo ?? ''] ?? 'mudou'}${quais}. Ctrl+Z desfaz.`;
}

/** Bytes em base64 (a resposta vai num JSON). */
export function paraBase64(dados: Uint8Array | string): string {
  const bytes = typeof dados === 'string' ? new TextEncoder().encode(dados) : dados;
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

/** As funções da folha que atendem os pedidos. */
export interface Atendente {
  estado(): EstadoDaFolha;
  texto(): Promise<string>;
  /** Troca a folha pelo texto; devolve a recusa (texto) se, na volta da conversão, `recusaNaVolta` mandar parar. */
  aplicar(texto: string, p: PedidoDoAgente, antes: EstadoDaFolha): Promise<string | null | void>;
  exportar(p: PedidoDoAgente): Promise<{ bytes: Uint8Array | string; paginas?: number; marcasOcultas?: number }>;
}

/** Atende um pedido: devolve a resposta (nunca lança). */
export async function atender(p: PedidoDoAgente, a: Atendente): Promise<Record<string, unknown>> {
  try {
    const antes = a.estado(); // documento, destino e revisão de antes da primeira espera (auditoria 4, B01)
    const recusa = recusaDoPedido(p, antes);
    if (recusa) return { recusado: recusa };
    if (p.acao === 'ler') return { texto: await a.texto() };
    if (p.acao === 'aplicar') {
      if (typeof p.texto !== 'string') return { recusado: RECUSAS.acao };
      if (typeof p.base === 'string' && p.base !== await a.texto()) return { recusado: RECUSAS.mudou };
      const depois = recusaNaVolta(p, antes, a.estado()); // o professor pode ter editado ou trocado durante a conferência
      if (depois) return { recusado: depois };
      const naVolta = await a.aplicar(p.texto, p, antes); // confere de novo na volta da conversão
      if (naVolta) return { recusado: naVolta };
      return { ok: true };
    }
    const r = await a.exportar(p);
    return { base64: paraBase64(r.bytes), ...(r.paginas ? { paginas: r.paginas } : {}),
      ...(r.marcasOcultas ? { marcas_ocultas: r.marcasOcultas } : {}) };
  } catch (e) {
    return { recusado: `a janela não conseguiu: ${textoDoErro(e)}` };
  }
}

type Invocar = (comando: string, args?: unknown) => Promise<any>;

/** Pede à janela o próximo pedido e responde. Uma volta; quem chama repete (a folha, a cada 400 ms). */
export async function umaVolta(a: Atendente, invocar: Invocar): Promise<boolean> {
  const p = await invocar('agente_pedido') as PedidoDoAgente | null;
  if (!p || typeof p !== 'object' || typeof p.id !== 'string') return false;
  const resposta = await atender(p, a);
  await invocar('agente_responder', { id: p.id, resposta });
  return true;
}

/** Só a montagem da fórmula ainda original pode atualizar a grafia sem criar histórico.
 *  A entrega tardia de uma edição, mesmo sem foco, nunca tem essa origem. */
export function reescritaSemEntrada(atual: string, montadaDe: string | undefined): boolean {
  return montadaDe !== undefined && montadaDe === atual;
}
