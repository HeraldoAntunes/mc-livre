// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Falta para a 1.0: a tabela de uma faixa longa quebra de página no PDF e na impressão. A região é uma só na tela;
// no papel, a folha é trocada por uma cópia (Folha.svelte, comoNoPapel, sem passo no Desfazer) em que a tabela que
// passa do fim da área útil fica só com as linhas que cabem, e o resto continua no topo da página seguinte (quantas
// páginas precisar), com o título das colunas repetido; o que já estava no topo daquela página desce para depois do
// pedaço. A altura de cada linha vem da altura medida da região (título mais linhas). Testes em
// testes/tabela-paginas.test.mjs.
import { empurrarAbaixo, tamanhoPagina, type Folha, type Regiao } from './modelo.ts';
import type { Fatia } from './resultado.ts';

export interface PedacoDaTabela { origem: string; fatia: Fatia; continuacao: boolean; embaixo?: boolean }

/** O que se mede na tela antes do papel, em mm: a altura de uma linha de valor, a do título com as folgas, o que há acima da tabela dentro da região (a conta, quando a tabela vai embaixo dela) e se ela vai embaixo. A altura da
 *  região não serve quando a tabela é maior que a página, porque na tela ela rola. */
export interface MedidaDaTabela { linha: number; titulo: number; acima: number; embaixo: boolean }

/** O id do pedaço `k` (2, 3...) da tabela da região `id`: nunca colide com os ids da folha (`r1`, `r2`...). */
export function idDoPedaco(id: string, k: number): string {
  return `${id}~${k}`;
}

/** A folha do papel e os pedaços de cada tabela. `linhas[id]` é quantas linhas de valor a tabela da região mostra
 *  (resultado.ts, linhasDaTabela); regiões sem tabela, ou que cabem, ficam como estão. */
export function partirTabelas(f: Folha, linhas: Record<string, number>, medidas: Record<string, MedidaDaTabela | undefined> = {}): { folha: Folha; pedacos: Record<string, PedacoDaTabela> } {
  const [, altura] = tamanhoPagina(f);
  const fundo = altura - f.margem;
  const pedacos: Record<string, PedacoDaTabela> = {};
  const ordem = f.regioes.filter((r) => r.tipo === 'formula' && (linhas[r.id] ?? 0) > 0)
    .sort((a, b) => a.pagina - b.pagina || a.y - b.y || a.x - b.x).map((r) => r.id);
  let g = f;
  for (const id of ordem) {
    const r = g.regioes.find((q) => q.id === id)!;
    const n = linhas[id];
    const m = medidas[id], linhaMm = m?.linha ?? r.h / (n + 1), titulo = m?.titulo ?? linhaMm, acima = m?.acima ?? 0; // sem medida: o título e as linhas de valor dividem a altura
    if (r.y + Math.max(r.h, acima + titulo + n * linhaMm) <= fundo + 0.5 || linhaMm <= 0) continue;
    const cabem = Math.min(n, Math.floor((fundo - r.y - acima - titulo) / linhaMm + 1e-6));
    if (cabem < 1) continue; // nem uma linha cabe: a região fica inteira (a de antes já a levava para a outra página)
    pedacos[id] = { origem: id, fatia: [0, cabem], continuacao: false, ...(m ? { embaixo: m.embaixo } : {}) };
    g = { ...g, regioes: g.regioes.map((q) => (q.id === id ? { ...q, h: acima + titulo + cabem * linhaMm } : q)) };
    const porPagina = Math.max(1, Math.floor((fundo - g.margem - titulo) / linhaMm + 1e-6));
    let de = cabem, pagina = r.pagina + 1, k = 2;
    while (de < n) {
      const q = Math.min(n - de, porPagina);
      const pedaco: Regiao = { id: idDoPedaco(id, k), tipo: 'formula', pagina, x: r.x, y: g.margem, w: r.w, h: titulo + q * linhaMm,
        conteudo: r.conteudo };
      pedacos[pedaco.id] = { origem: id, fatia: [de, de + q], continuacao: true, ...(m ? { embaixo: m.embaixo } : {}) };
      g = empurrarAbaixo({ ...g, regioes: [...g.regioes, pedaco] }, [pedaco.id], true);
      de += q;
      pagina++;
      k++;
    }
  }
  return { folha: g, pedacos };
}
