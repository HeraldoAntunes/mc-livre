// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A faixa da aba que vai para a tabela, escrita como na planilha: B3:D20, B:D, 3:20 ou uma célula. O recorte é do texto que planilhaXlsx.ts
// monta (uma linha por linha da planilha, tabulação entre as colunas), e as linhas continuam com o número da planilha.
// Funções puras; testes em testes/faixa-planilha.test.mjs.
import { t } from '../textos.ts';
import { TabelaRecusada } from './tabelaDados.ts';

/** Colunas contadas de 1 (A é 1). */
export interface Faixa { deLinha: number; ateLinha: number; deColuna: number; ateColuna: number }

export function numeroDaColuna(letras: string): number { return [...letras.toUpperCase()].reduce((n, c) => n * 26 + c.charCodeAt(0) - 64, 0); }
export function letraDaColuna(n: number): string { let s = ''; for (; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + (n - 1) % 26) + s; return s; }

const PONTA = /^\$?([A-Z]{1,3})?\$?([1-9]\d{0,6})?$/i;

/** "B3:D20" -> os números. Vazia: a aba toda (null). Escrita de outro jeito, é recusada. As pontas podem vir trocadas. */
export function lerFaixa(escrita: string): Faixa | null {
  const limpa = escrita.replace(/\s+/g, '');
  if (!limpa) return null;
  const recusar = () => new TabelaRecusada(t('dados.faixa_como_escrever', { faixa: escrita.trim().slice(0, 24) }));
  const pontas = limpa.split(':').map((p) => (p ? PONTA.exec(p) : null));
  if (pontas.length > 2 || pontas.some((p) => !p)) throw recusar();
  const [a, b] = pontas.length === 2 ? pontas as RegExpExecArray[] : [pontas[0]!, pontas[0]!];
  // B:D e 3:20 valem; B3:D e B sozinho, não: metade da faixa estaria faltando
  if (!!a[1] !== !!b[1] || !!a[2] !== !!b[2] || (pontas.length === 1 && !(a[1] && a[2]))) throw recusar();
  const par = (x: number, y: number) => [Math.min(x, y), Math.max(x, y)];
  const [deLinha, ateLinha] = a[2] ? par(Number(a[2]), Number(b[2])) : [1, Infinity];
  const [deColuna, ateColuna] = a[1] ? par(numeroDaColuna(a[1]), numeroDaColuna(b[1])) : [1, Infinity];
  return { deLinha, ateLinha, deColuna, ateColuna };
}

/** O texto só com as células da faixa. `primeiraColuna`: a letra da primeira coluna do texto. */
export function recortar(texto: string, primeiraColuna: string, faixa: Faixa | null): { texto: string; primeiraColuna: string; colunas: number } {
  const linhas = texto.split('\n').map((l) => l.split('\t')), base = numeroDaColuna(primeiraColuna), largura = linhas[0].length;
  if (!faixa) return { texto, primeiraColuna, colunas: largura };
  const de = Math.max(0, faixa.deColuna - base), ate = Math.min(largura, faixa.ateColuna - base + 1);
  const dentro = linhas.slice(0, faixa.ateLinha).map((l, k) => (k + 1 < faixa.deLinha ? [] : l.slice(de, Math.max(de, ate))));
  if (!dentro.some((l) => l.some((c) => c.trim() !== ''))) throw new TabelaRecusada(t('dados.faixa_vazia'));
  return { texto: dentro.map((l) => l.join('\t')).join('\n'), primeiraColuna: letraDaColuna(base + de), colunas: ate - de };
}

/** A aba inteira, para mostrar no lugar da faixa: A1:D20. */
export function faixaInteira(texto: string, primeiraColuna: string): string {
  const linhas = texto.split('\n');
  return `${primeiraColuna}1:${letraDaColuna(numeroDaColuna(primeiraColuna) + linhas[0].split('\t').length - 1)}${linhas.length}`;
}
