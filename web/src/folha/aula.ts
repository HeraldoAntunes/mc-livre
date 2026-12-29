// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o Modo aula, a evolução do modo projetor (Exibir → Modo aula; o comando continua `projetor`). Regras puras,
// testadas sem janela (testes/tres-interfaces.test.mjs); a ligação com a tela está em Folha.svelte.
// - Começa sempre fora (não é lembrado). Ao entrar, guarda o ponto de retorno uma vez só e fecha a edição.
// - Etapas: as seções que o autor criou, na ordem da folha. Sem seção, a folha ampliada, sem etapas (não se inventa
//   uma sequência para o arquivo).
// - "Mostrar substituição" revela os valores seção por seção: um cálculo à parte, só para a tela da aula, com a
//   substituição ligada; a folha, o arquivo, o histórico (Desfazer) e os resultados de exportar não mudam.
// - Esc ou "Sair da aula" voltam ao ponto de retorno; se a região não existe mais, à mais próxima de onde estava.
import { t } from '../textos.ts';
import type { Folha, Regiao } from './modelo';
import type { Bloco } from '../folha';

export const CLASSE_AULA = 'aula';
/** O zoom mínimo da folha na aula (o mesmo do modo projetor de antes; nunca diminui o que já estava ampliado). */
export const ZOOM_AULA = 1.3;

export interface PontoDeRetorno {
  estilo: string;
  zoom: number;
  rolagem: [number, number];
  selecao: string[];
  editId: string | null;
  /** onde estava a região de referência (a em edição, ou a primeira selecionada), para achar a mais próxima */
  lugar: { pagina: number; y: number } | null;
}

export interface EstadoDaAula { etapa: number; mostrar: boolean }

/** Guarda o ponto de retorno só uma vez: entrar de novo, já na aula, não troca o ponto de partida. */
export function guardarRetorno(atual: PontoDeRetorno, jaGuardado: PontoDeRetorno | null): PontoDeRetorno {
  return jaGuardado ?? { ...atual, selecao: [...atual.selecao], rolagem: [atual.rolagem[0], atual.rolagem[1]] };
}

export function zoomDaAula(zoomAtual: number): number {
  return Math.max(zoomAtual, ZOOM_AULA);
}

export interface Etapa { id: string; titulo: string; pagina: number; y: number }

/** As etapas da aula: as seções do autor, na ordem da folha (página e altura). */
export function etapasDaFolha(f: Folha): Etapa[] {
  return f.regioes.filter((r) => r.tipo === 'secao').sort((a, b) => a.pagina - b.pagina || a.y - b.y || a.x - b.x)
    .map((r) => ({ id: r.id, titulo: r.conteudo || t('aula.secao'), pagina: r.pagina, y: r.y }));
}

/** A etapa seguinte (passo 1) ou a anterior (passo −1), sem passar das pontas. */
export function irParaEtapa(atual: number, passo: number, total: number): number {
  if (total <= 0) return 0;
  return Math.min(total - 1, Math.max(0, atual + passo));
}

/** As regiões com a substituição revelada até a etapa `etapa`: as de fora de qualquer seção e as das seções até ela.
 *  Sem seções, todas. */
export function regioesReveladas(f: Folha, etapa: number): Set<string> {
  const etapas = etapasDaFolha(f);
  const ate = new Set(etapas.slice(0, Math.max(0, etapa) + 1).map((e) => e.id));
  const secoes = new Set(etapas.map((e) => e.id));
  return new Set(f.regioes.filter((r) => r.tipo !== 'secao' && (!r.secao || !secoes.has(r.secao) || ate.has(r.secao))).map((r) => r.id));
}

/** O que a tela da aula mostra numa região: com "Mostrar substituição" desligado, o resultado de sempre; ligado, a
 *  substituição nas reveladas (do cálculo à parte) e nenhuma nas que ainda não chegaram. */
export function resultadoNaAula(base: Bloco | undefined, comSubstituicao: Bloco | undefined, mostrar: boolean,
  revelada: boolean): Bloco | undefined {
  if (!mostrar) return base;
  if (revelada) return comSubstituicao && !comSubstituicao.erro ? comSubstituicao : base;
  return base ? { ...base, substituir: false } : base;
}

/** O pedido do cálculo à parte da aula: o mesmo da folha, com a substituição ligada em toda fórmula. Não mexe em nada
 *  que entrou (devolve cópias). */
export function pedidoDaAula<R extends { latex?: string; substituir?: boolean }, O extends { substituir?: boolean }>(
  regioes: R[], opcoes: O): { regioes: R[]; opcoes: O } {
  return { regioes: regioes.map((r) => (r.latex !== undefined ? { ...r, substituir: true } : { ...r })), opcoes: { ...opcoes, substituir: true } };
}

/** A região para onde voltar: a mesma, se ainda existe; senão, a mais próxima do lugar guardado (a folha mudou na
 *  aula, por exemplo pelo agente). Sem região nenhuma, null. */
export function regiaoDeVolta(f: Folha, id: string | null, lugar: { pagina: number; y: number } | null): string | null {
  if (id && f.regioes.some((r) => r.id === id)) return id;
  if (!lugar) return null;
  const candidatas = f.regioes.filter((r) => r.tipo !== 'secao' && r.tipo !== 'quebra');
  if (!candidatas.length) return null;
  const distancia = (r: Regiao) => Math.abs(r.pagina - lugar.pagina) * 10000 + Math.abs(r.y - lugar.y);
  return candidatas.reduce((a, b) => (distancia(b) < distancia(a) ? b : a)).id;
}

/** A seleção de volta: as que ainda existem; se nenhuma, a mais próxima da primeira (quando havia seleção). */
export function selecaoDeVolta(f: Folha, ids: string[], lugar: { pagina: number; y: number } | null): string[] {
  const existem = ids.filter((id) => f.regioes.some((r) => r.id === id));
  if (existem.length || !ids.length) return existem;
  const perto = regiaoDeVolta(f, null, lugar);
  return perto ? [perto] : [];
}

/** O lugar de referência para a volta: a região em edição, ou a primeira selecionada. */
export function lugarDe(f: Folha, editId: string | null, selecao: string[]): { pagina: number; y: number } | null {
  const id = editId ?? selecao[0] ?? null;
  const r = id ? f.regioes.find((x) => x.id === id) : undefined;
  return r ? { pagina: r.pagina, y: r.y } : null;
}

/** Os comandos que valem na aula (o resto mudaria a folha ou abriria edição; a tecla não faz nada). Exportar, imprimir
 *  e copiar saem da aula antes (o papel nunca leva o zoom nem as etapas da aula). */
export const COMANDOS_NA_AULA: ReadonlySet<string> = new Set(['projetor', 'aumentar', 'diminuir', 'tamanho_normal', 'tela_cheia',
  'guia', 'atalhos', 'funcoes', 'sobre', 'licencas', 'salvar', 'exportar_pdf', 'imprimir', 'copiar_imagem', 'salvar_imagem',
  'recalcular', 'sair']);
export const SAEM_DA_AULA_ANTES: ReadonlySet<string> = new Set(['exportar_pdf', 'imprimir', 'copiar_imagem', 'salvar_imagem', 'sair']);

/** A tecla na aula: Esc sai; setas, Page Up e Page Down e espaço andam pelas etapas; S liga e desliga a substituição. */
export function teclaNaAula(e: { key: string; ctrlKey?: boolean; altKey?: boolean; metaKey?: boolean; shiftKey?: boolean }):
  'sair' | 'proxima' | 'anterior' | 'substituicao' | null {
  if (e.ctrlKey || e.altKey || e.metaKey) return null;
  if (e.key === 'Escape') return 'sair';
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown' || (e.key === ' ' && !e.shiftKey)) return 'proxima';
  if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp' || (e.key === ' ' && e.shiftKey)) return 'anterior';
  if (e.key === 's' || e.key === 'S') return 'substituicao';
  return null;
}
