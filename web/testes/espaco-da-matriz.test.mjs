// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Numa matriz com frações, o denominador de uma linha encostava no numerador da de baixo (espacoDaMatriz.ts). A conta é feita
// pelo próprio MathLive, sem janela, na edição que ele dá para isso.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { darRespiroAsMatrizes, RESPIRO } from '../espacoDaMatriz.ts';

const ler = (nome) => readFileSync(new URL(`../node_modules/mathlive/${nome}`, import.meta.url), 'utf8');
const pasta = mkdtempSync(join(tmpdir(), 'mc-matriz-'));
test.after(() => rmSync(pasta, { recursive: true, force: true }));
const abrir = async (nome, codigo) => {
  const arquivo = join(pasta, nome);
  writeFileSync(arquivo, codigo);
  return (await import(pathToFileURL(arquivo).href)).convertLatexToMarkup;
};
const original = ler('mathlive-ssr.min.mjs');
const antes = await abrir('antes.mjs', original), depois = await abrir('depois.mjs', darRespiroAsMatrizes(original));

/** Altura total da fórmula, em em: a soma dos dois suportes que o MathLive põe na raiz. */
function altura(desenhar, latex) {
  const html = desenhar(latex);
  const alto = /ML__strut" style="[^"]*height:(-?[\d.]+)em/.exec(html), baixo = /ML__strut--bottom" style="[^"]*height:(-?[\d.]+)em/.exec(html);
  assert.ok(alto || baixo, html.slice(0, 300));
  return Number((baixo ?? alto)[1]);
}

/** Altura das linhas da matriz, sem o colchete. */
function conteudo(desenhar, latex) {
  const m = /ML__mtable"><span class="col-align-c"><span class="ML__vlist-t[^>]*><span class="ML__vlist-r"><span class="ML__vlist" style="height:([\d.]+)em"/.exec(desenhar(latex));
  assert.ok(m, latex);
  return 2 * (Number(m[1]) - 0.25); // a matriz é centrada no eixo, 0,25 acima da linha
}

test('cada linha com fração ganha o respiro, menos a última', () => {
  for (const [latex, linhas] of [
    ['\\begin{bmatrix}\\frac{1}{3}&\\frac{5}{8}\\\\\\frac{3}{8}&9\\end{bmatrix}', 1],
    ['\\begin{bmatrix}\\frac{1}{3}\\\\\\frac{2}{3}\\\\\\frac{4}{3}\\\\\\frac{5}{3}\\end{bmatrix}', 3],
    ['\\begin{vmatrix}\\frac{1}{3}&2\\\\3&\\frac{5}{8}\\end{vmatrix}', 1],
    ['\\begin{pmatrix}1\\\\\\sqrt{\\frac{3}{8}}\\\\2\\end{pmatrix}', 1],
  ])
  {
    const cresceu = conteudo(depois, latex) - conteudo(antes, latex);
    assert.ok(Math.abs(cresceu - linhas * RESPIRO) < 0.03, `${latex}: ${cresceu}`);
  }
});

test('o colchete cobre as frações, sem passar muito delas', () => {
  for (const nome of ['bmatrix', 'pmatrix', 'vmatrix'])
    for (const linhas of [2, 3, 4, 6]) {
      const latex = `\\begin{${nome}}${Array(linhas).fill('\\frac{1}{3}&\\frac{5}{8}').join('\\\\')}\\end{${nome}}`;
      const sobra = altura(depois, latex) - conteudo(depois, latex);
      assert.ok(sobra >= -0.02 && sobra < 0.75, `${latex}: ${sobra}`);
    }
});

test('sem fração, a fórmula sai idêntica', () => {
  for (const latex of [
    '\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}',
    '\\begin{bmatrix}x_{1}\\\\x_{2}\\\\y_{g}\\end{bmatrix}',
    '\\begin{bmatrix}0{,}5&-3\\\\\\sin(x)&10^{3}\\end{bmatrix}',
    '\\frac{1}{3}+\\frac{5}{8}',
    '\\begin{cases}\\frac{1}{3}&x>0\\\\\\frac{2}{3}&x<0\\end{cases}',
    '\\begin{bmatrix}\\frac{1}{3}&\\frac{5}{8}\\end{bmatrix}',
  ])
    assert.equal(depois(latex), antes(latex), latex);
});

test('as edições do MathLive que o pacote usa têm o trecho uma vez, e a falta dele para a montagem', () => {
  for (const nome of ['mathlive.min.mjs', 'mathlive.mjs']) assert.notEqual(darRespiroAsMatrizes(ler(nome)), ler(nome));
  assert.throws(() => darRespiroAsMatrizes('sem o trecho'), /apareceu 0 vezes/);
});
