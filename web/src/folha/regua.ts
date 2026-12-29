// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Exibir → Régua (falta para a 1.0): uma régua em mm em cima e à esquerda de cada página, por fora da folha (não
// encobre o cabeçalho nem a margem e não vai para o papel), com a faixa da região selecionada (ou em edição) marcada
// nas duas. Desenho nosso: traço de 1 mm, maior a cada 5 mm, com o número a cada 10 mm. Regras puras, testadas sem
// janela em testes/regua.test.mjs; quem desenha é Folha.svelte.
import type { Regiao } from './modelo';

export const CHAVE_REGUA = 'mclivre.regua';
/** Exibir → Grade: ligada de fábrica, e a escolha fica guardada. */
export const CHAVE_GRADE = 'mclivre.grade';
export const lerGrade = (texto: string | null): boolean => texto !== 'nao';
/** Espessura da régua, mm (cabe no vão de 8 mm entre as páginas). */
export const ESPESSURA_REGUA = 5;

export function lerRegua(texto: string | null): boolean {
  return texto === 'sim';
}

export function gravarRegua(ligada: boolean): string {
  return ligada ? 'sim' : 'nao';
}

/** O tamanho do traço no mm `i`: 1 a cada mm, 2 a cada 5 mm, 3 a cada 10 mm (com o número). */
export function tamanhoDoTraco(i: number): 1 | 2 | 3 {
  return i % 10 === 0 ? 3 : i % 5 === 0 ? 2 : 1;
}

const ALTURA_TRACO: Record<1 | 2 | 3, number> = { 1: 1, 2: 1.8, 3: 2.6 };

/** O caminho SVG dos traços de uma régua de `comprimento` mm (coordenadas em mm). Na horizontal, os traços descem da
 *  borda de baixo (encostada na página) para cima; na vertical, saem da borda da direita para a esquerda. */
export function caminhoDaRegua(comprimento: number, vertical: boolean): string {
  const partes: string[] = [];
  const e = ESPESSURA_REGUA;
  for (let i = 0; i <= Math.floor(comprimento + 1e-9); i++) {
    const t = ALTURA_TRACO[tamanhoDoTraco(i)];
    partes.push(vertical ? `M${e} ${i}h${-t}` : `M${i} ${e}v${-t}`);
  }
  return partes.join('');
}

/** Os números da régua (a cada 10 mm, sem o zero), em mm. */
export function numerosDaRegua(comprimento: number): number[] {
  const n: number[] = [];
  for (let i = 10; i <= comprimento + 1e-9; i += 10) n.push(i);
  return n;
}

/** A faixa ocupada pelas regiões escolhidas numa página, em mm: [x0, x1, y0, y1], ou null se nenhuma está nela. */
export function faixaNaRegua(regioes: Regiao[], ids: string[], pagina: number): [number, number, number, number] | null {
  const escolhidas = regioes.filter((r) => r.pagina === pagina && ids.includes(r.id));
  if (!escolhidas.length) return null;
  return [Math.min(...escolhidas.map((r) => r.x)), Math.max(...escolhidas.map((r) => r.x + r.w)),
    Math.min(...escolhidas.map((r) => r.y)), Math.max(...escolhidas.map((r) => r.y + r.h))];
}
