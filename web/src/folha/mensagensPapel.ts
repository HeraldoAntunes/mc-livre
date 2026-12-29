// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Que mensagens das contas saem no PDF e na impressão (Arquivo → Configurar página). A tela mostra sempre todas, e
// nenhum nível muda o cálculo. A escolha fica no cabeçalho do arquivo (`mensagens_pdf`), ao lado de `secoes_pdf`.
// Funções puras, testadas em testes/mensagens-papel.test.mjs.

import { t } from '../textos.ts';
import { aviso, soInforma, type ComMensagens } from '../mensagens.ts';

export type MensagensNoPapel = 'todas' | 'importantes' | 'nenhuma';
export const NIVEIS_DE_MENSAGENS: readonly { valor: MensagensNoPapel; nome: string }[] = [
  { valor: 'todas', nome: t('papel.todas') }, { valor: 'importantes', nome: t('papel.so_importantes') }, { valor: 'nenhuma', nome: t('papel.nenhuma') },
];

export interface BlocoComMarcas extends ComMensagens {
  valor?: string | null; valor_latex?: string | null; grafico?: unknown;
  selo?: string | null;
}

const temResultado = (b: BlocoComMarcas) => !!(b.valor || b.valor_latex || b.grafico);

/** A escolha guardada na folha. Sem a chave, ou com um valor que este programa não conhece, saem todas. */
export function mensagensDoPapel(folha: { extras?: unknown }): MensagensNoPapel {
  const v = (folha.extras as any)?.cabecalho_extra?.mensagens_pdf;
  return v === 'importantes' || v === 'nenhuma' ? v : 'todas';
}

export function comMensagensDoPapel<F extends { extras?: unknown }>(folha: F, valor: string): F {
  const extras = (folha.extras ?? {}) as Record<string, any>;
  const cab = { ...(extras.cabecalho_extra ?? {}) };
  if (valor === 'importantes' || valor === 'nenhuma') cab.mensagens_pdf = valor; else delete cab.mensagens_pdf;
  return { ...folha, extras: { ...extras, cabecalho_extra: cab } };
}

/** O aviso da região só informa? Precisa haver resultado, nenhum erro e só avisos da lista. */
export function soInformativo(b: BlocoComMarcas | undefined): boolean {
  if (!b?.aviso || b.erro || !temResultado(b)) return false;
  return soInforma(b);
}

/** O que a fórmula dentro de um texto mostra ao lado dela: o motivo da falha ou o aviso, como a fórmula solta. */
export function marcasNoTexto(b: BlocoComMarcas | undefined): { nota: string; informativa: boolean } {
  return { nota: b ? aviso(b) : '', informativa: soInformativo(b) };
}

export interface MarcasOcultas { total: number; naoConferidos: number; erros: number; avisos: number }

/** As marcas que o nível tira do papel. Um resultado sem valor conta como erro; um número com selo diferente de
 *  conferido, como não conferido. */
export function marcasOcultas(blocos: (BlocoComMarcas | undefined)[], nivel: MensagensNoPapel): MarcasOcultas {
  const m: MarcasOcultas = { total: 0, naoConferidos: 0, erros: 0, avisos: 0 };
  if (nivel === 'todas') return m;
  for (const b of blocos) {
    if (!b) continue;
    const informa = soInformativo(b), falhou = !!b.erro || (!!b.aviso && !temResultado(b));
    if (b.selo === 'conferido') m.total++;
    if (informa) m.total++;
    if (nivel !== 'nenhuma') continue;
    if (b.selo && b.selo !== 'conferido') { m.total++; if (!falhou) m.naoConferidos++; }
    if (falhou) { m.total++; m.erros++; } else if (b.aviso && !informa) { m.total++; m.avisos++; }
  }
  return m;
}

/** O que dizer antes de sair um papel sem marcas, ou null se não há nada importante escondido. */
export function avisoAntesDoPapel(m: MarcasOcultas): string | null {
  const partes = [[m.naoConferidos, 'papel.nao_conferidos'], [m.erros, 'papel.erros'], [m.avisos, 'papel.avisos']] as const;
  const ditas = partes.filter(([n]) => n > 0).map(([n, chave]) => t(chave, { n }));
  if (!ditas.length) return null;
  const lista = ditas.length === 1 ? ditas[0] : `${ditas.slice(0, -1).join(', ')} e ${ditas.at(-1)}`;
  return t('papel.sem_marca', { lista }, m.naoConferidos + m.erros + m.avisos);
}

/** A classe do <html> enquanto o papel é montado (regras em src/global.css). */
export const CLASSE_DO_PAPEL: Readonly<Record<MensagensNoPapel, string>> = {
  todas: '', importantes: 'papel-importantes', nenhuma: 'papel-sem-mensagens',
};
