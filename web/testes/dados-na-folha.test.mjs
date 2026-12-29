// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { inserirDados, resumoDosDados, vistaDosDados, alternarDados, nomesQueJaExistem, LINHAS_A_VISTA } from '../src/folha/dadosNaFolha.ts';
import { novaFolha, criarRegiao, ordemDeCalculo } from '../src/folha/modelo.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';
import { opcoesDoPedido } from '../src/folha/numeros.ts';
import { CATALOGO } from '../src/menus.ts';

const coluna = (nome, n, legenda = '') => ({ nome, latex: `${nome}:=\\begin{bmatrix}${Array.from({ length: n }, (_, k) => k).join('\\\\')}\\end{bmatrix}`, legenda, linhas: n, colunas: 1 });

test('as colunas entram lado a lado, dentro da página, na ordem', () => {
  const [f, ids] = inserirDados(novaFolha(), [1, 20, 20], [coluna('t', 5), coluna('V', 5, 'Tensão (V)'), ...'abcdefgh'.split('').map((n) => coluna(n, 5))]);
  assert.equal(ids.length, 10);
  assert.ok(f.regioes.every((r) => r.x + r.w <= 210 - 15 && r.y + r.h <= 297 - 15));
  assert.deepEqual(ordemDeCalculo(f.regioes).map((r) => r.id), ids);
  assert.equal(f.regioes[1].legenda, 'Tensão (V)');
  assert.equal(f.regioes[0].y, f.regioes[1].y);
});

test('coluna comprida entra resumida; a fórmula guarda tudo, e o pedido ao motor não muda', () => {
  const [f, [id]] = inserirDados(novaFolha(), [1, 20, 20], [coluna('t', 100)]);
  const r = f.regioes[0];
  assert.equal(r.conteudo.split('\\\\').length, 100);
  assert.equal(vistaDosDados(f, id), 'recolhidos');
  assert.deepEqual(resumoDosDados(r.conteudo), { latex: 't:=\\begin{bmatrix}0\\\\1\\\\2\\\\\\vdots\\\\99\\end{bmatrix}', escondidas: 96 });
  assert.deepEqual(opcoesDoPedido(f, id), {});
  assert.equal(vistaDosDados(alternarDados(f, id), id), 'abertos');
  assert.equal(vistaDosDados(alternarDados(alternarDados(f, id), id), id), 'recolhidos');
  const volta = arquivoParaFolha(JSON.parse(JSON.stringify(folhaParaArquivo(f))));
  assert.equal(vistaDosDados(volta, id), 'recolhidos');
});

test('sem a escolha gravada, nada se resume: folha antiga aparece como antes', () => {
  const [f, id] = criarRegiao(novaFolha(), 'formula', 1, 20, 20, coluna('t', 100).latex);
  assert.equal(vistaDosDados(f, id), null);
  assert.equal(resumoDosDados(coluna('t', LINHAS_A_VISTA).latex), null);
  assert.equal(resumoDosDados('x:=2'), null);
  assert.equal(resumoDosDados(`${coluna('t', 20).latex}+${coluna('t', 20).latex}`), null);
});

test('matriz comprida e nomes que já existem', () => {
  const m = `M:=\\begin{bmatrix}${Array.from({ length: 12 }, (_, k) => `${k}&${k * 2}`).join('\\\\')}\\end{bmatrix}`;
  assert.match(resumoDosDados(m).latex, /\\vdots&\\vdots\\\\11&22/);
  const [f] = criarRegiao(novaFolha(), 'formula', 1, 20, 20, 'V_{out} := 3');
  assert.deepEqual(nomesQueJaExistem(f, ['V_{out}', 't']), ['V_{out}']);
});

test('o comando está nos dois estilos, tem ícone, e a janela aceita os mesmos arquivos', () => {
  assert.ok(CATALOGO.tabela_dados && fs.existsSync(new URL('../icones/tabela.svg', import.meta.url)));
  const rust = fs.readFileSync(new URL('../../janela/src/dialogo.rs', import.meta.url), 'utf8');
  const caixa = fs.readFileSync(new URL('../src/folha/caixaArquivo.ts', import.meta.url), 'utf8');
  assert.match(rust, /"tabela" => [\s\S]*?&\["csv", "txt", "tsv", "xlsx"\]/);
  assert.match(caixa, /tabela: [^\n]*'\.csv', '\.txt', '\.tsv'\][^\n]*\['\.xlsx'\]/);
});

test('o papel e a imagem dizem quantas linhas ficaram recolhidas', () => {
  const ler = (n) => fs.readFileSync(new URL(`../src/folha/${n}`, import.meta.url), 'utf8');
  assert.match(ler('RegiaoFolha.svelte'), /\{#if resumo\}<span class="so-papel">\{textoDoResumo\(resumo\.escondidas\)\}/);
  assert.match(ler('Folha.svelte'), /conteudo: resumo\.latex, legenda: \[r\.legenda, textoDoResumo\(resumo\.escondidas\)\]/);
});
