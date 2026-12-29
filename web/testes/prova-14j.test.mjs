// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Achados da prova com janel (seção "Prova final e ").
// Sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const folhaSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

/** O corpo de uma função do Folha.svelte, do nome até a próxima função de mesmo recuo. */
function corpo(nome) {
  const i = folhaSvelte.search(new RegExp(`\\n  (async )?function ${nome}\\(`));
  assert.ok(i >= 0, `achei ${nome}`);
  const fim = folhaSvelte.slice(i + 1).search(/\n  (async )?function /);
  return folhaSvelte.slice(i, fim < 0 ? undefined : i + 1 + fim);
}

test('abrir outro memorial não mostra os resultados do de antes (ids repetidos empurravam regiões)', () => {
  const sem = corpo('semResultadosVelhos');
  assert.match(sem, /pedido\+\+/, 'o cálculo da folha velha que ainda vinha não cai na nova');
  assert.match(sem, /resultados = \{\}/);
  // auditoria B01: abrir, novo e recuperar passam pelo caminho único trocarDocumento, que limpa antes de pôr a folha
  for (const nome of ['novo', 'abrir', 'recuperar']) assert.match(corpo(nome), /trocarDocumento\(/, nome);
  const t = corpo('trocarDocumento');
  const limpa = t.indexOf('semResultadosVelhos()');
  const poe = t.indexOf('hist.reiniciar(');
  assert.ok(limpa >= 0 && limpa < poe, 'limpa os resultados antes de pôr a folha nova');
});

test('autocompletar: a função da folha com nome de duas letras ou mais (\\operatorname) aparece na lista', async () => {
  const { funcoesDaFolha, itensDaLista } = await import('../src/autocompletar.ts');
  const regioes = [
    { id: 'b1', tipo: 'formula', conteudo: '\\operatorname{fq}\\left(x\\right):=x^{2}+1', pagina: 1, x: 20, y: 20 },
    { id: 'b2', tipo: 'formula', conteudo: '\\operatorname{tensao}\\left(r;k\\right):=r\\cdot k', pagina: 1, x: 20, y: 40 },
    { id: 'r9', tipo: 'formula', conteudo: 'fq', pagina: 1, x: 30, y: 100 },
  ];
  const f = funcoesDaFolha(regioes, 'r9');
  assert.deepEqual(f.map((i) => i.titulo), ['fq(x)', 'tensao(r; k)']);
  assert.equal(f[0].inserir, '\\operatorname{fq}\\left(#?\\right)', 'insere como o editor escreve');
  assert.deepEqual(itensDaLista(f, 'fq', 'normal').map((i) => i.nome), ['fq']);
});

test('o aviso "o agente mudou este memorial" não conta o PDF nem a imagem que o agente exportou', async () => {
  const { vezesDoAgente, avisoAoAbrir } = await import('../src/ia.ts');
  const linha = (ferramenta) => ({ hora: '2026-12-14T22:00:00', ferramenta, arquivo: 'texto.mcl', ids: [] });
  const m = { pasta: 'x', memoriais: [], registro: [linha('exportar_pdf'), linha('exportar_imagem')] };
  assert.equal(vezesDoAgente(m, 'texto.mcl'), 0);
  assert.equal(avisoAoAbrir(m, 'texto.mcl'), '');
  m.registro.push(linha('inserir_blocos'));
  assert.equal(avisoAoAbrir(m, 'texto.mcl'), 'O agente de IA mudou este memorial 1 vez.');
});

test('o selo do agente fica à esquerda: à direita cobria os últimos botões da paleta', () => {
  const regra = /\.selo-ia \{([^}]*)\}/.exec(folhaSvelte)?.[1] ?? '';
  assert.match(regra, /left: \.8rem/);
  assert.doesNotMatch(regra, /right:/);
});

test('PDF do agente de um memorial fechado: as regiões emprestadas se medem antes de imprimir', async () => {
  // a regra: medida o arquivo (h = 10 mm), a tabela de 80 linhas não se parte; medida a região como na tela, sim
  const { novaFolha, criarRegiao, medir } = await import('../src/folha/modelo.ts');
  const { partirTabelas } = await import('../src/folha/tabelaPaginas.ts');
  let [f] = criarRegiao(novaFolha(), 'formula', 1, 20, 40, 'x^2=');
  const id = f.regioes[0].id;
  f = { ...f, regioes: f.regioes.map((r) => ({ ...r, h: 10 })) };
  assert.deepEqual(partirTabelas(f, { [id]: 80 }).pedacos, {}, 'sem medir, nada a partir (o que saía na prova)');
  const medida = medir(f, id, 40, 521);
  assert.ok(Object.keys(partirTabelas(medida, { [id]: 80 }).pedacos).length >= 2);
  // no Folha.svelte: a medida vale na folha emprestada, e as páginas contam a folha do papel
  assert.match(folhaSvelte, /if \(medirEmprestada\) \{ folha = passar\(medir\(folha, id, w, h, podeEncolher\)\); return; \}/);
  const pdf = corpo('pdfDe');
  assert.ok(pdf.indexOf('medirEmprestada = true') < pdf.indexOf('folha = f;'), 'mede desde que a folha chega');
  assert.ok(pdf.indexOf('medirEmprestada = false') < pdf.indexOf('comoNoPapel('), 'para de medir antes de partir a tabela');
  assert.match(pdf, /nPaginas = impressas; return b;/);
  assert.match(pdf, /return \{ bytes, paginas: nPaginas, marcasOcultas: ocultasNoPapel \}/);
});
