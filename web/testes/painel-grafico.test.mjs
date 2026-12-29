// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Prova no PC, ao editar um gráfico (2D ou 3D), o painel fazia a região crescer e empurrava a de
// baixo para a página seguinte, e ela não voltava. Agora o painel flutua fora do fluxo da região (position: absolute),
// então a medida da região (o ResizeObserver mede a caixa) é só o gráfico, e a folha não muda ao entrar nem ao sair.
// Sem janela; a prova na janela de verdade está em (86).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { novaFolha, criarRegiao, medir } from '../src/folha/modelo.ts';

const regiao = readFileSync(new URL('../src/folha/RegiaoFolha.svelte', import.meta.url), 'utf8');

test('o painel do gráfico e as linhas ficam num quadro flutuante dentro da região', () => {
  const bloco = /<div class="painel-grafico"[^>]*>([\s\S]*?)<\/div>\s*\{\/if\}/.exec(regiao);
  assert.ok(bloco, 'o quadro .painel-grafico existe, só em edição');
  assert.match(bloco[1], /<EditorGrafico /, 'o painel está dentro do quadro');
  assert.match(bloco[1], /aria-label="Linhas do gráfico"/, 'a caixa das linhas também');
  // o quadro está dentro da região (o foco que sai para ele não encerra a edição: caixa.contains)
  assert.match(regiao, /bind:this=\{caixa\}[\s\S]*class="painel-grafico"/);
});

test('o quadro do painel sai do fluxo: não entra na medida da região', () => {
  const css = /\.painel-grafico \{([^}]*)\}/.exec(regiao);
  assert.ok(css, 'há estilo para o quadro');
  assert.match(css[1], /position: absolute/);
  assert.match(css[1], /top: 100%/, 'logo abaixo do gráfico');
  assert.match(css[1], /z-index: \d+/, 'por cima do que vem abaixo');
  assert.match(regiao, /@media print[\s\S]*\.painel-grafico \{ display: none|@media print[\s\S]*\.painel-grafico[^{]*\{ display: none !important/,
    'fora do papel');
});

test('a medida igual à de antes não muda a folha (a de baixo fica no lugar ao entrar e ao sair)', () => {
  let f = novaFolha();
  let g, b;
  [f, g] = criarRegiao(f, 'grafico', 1, 20, 20, 'curva: x');
  [f, b] = criarRegiao(f, 'formula', 1, 20, 120, 'a := 1');
  f = medir(f, g, 127, 85);
  const yAntes = f.regioes.find((r) => r.id === b).y;
  const paginaAntes = f.regioes.find((r) => r.id === b).pagina;
  // em edição, o gráfico mede o mesmo (o painel é flutuante): a folha é a mesma, sem passo no desfazer
  assert.equal(medir(f, g, 127, 85), f);
  assert.equal(f.regioes.find((r) => r.id === b).y, yAntes);
  assert.equal(f.regioes.find((r) => r.id === b).pagina, paginaAntes);
});

test('o painel cabe no quadro: a linha de cada curva quebra, e o grupo não alarga além dos 120 mm', () => {
  const painel = readFileSync(new URL('../src/folha/EditorGrafico.svelte', import.meta.url), 'utf8');
  assert.match(painel, /\.editor \{[^}]*width: 120mm/);
  assert.match(/fieldset \{([^}]*)\}/.exec(painel)[1], /min-width: 0/, 'o fieldset não cresce até o conteúdo');
  assert.match(/\.curva \{([^}]*)\}/.exec(painel)[1], /flex-wrap: wrap/, 'a linha da curva quebra');
});

// falta para a 1.0: perto do fim da página o quadro abre do lado que cabe; e o memorial antigo não encolhe ao abrir
test('o quadro do painel abre do lado que cabe na área visível', async () => {
  const { ladoDoPainel, areaVisivel } = await import('../src/folha/painelGrafico.ts');
  const limite = { top: 0, bottom: 1000 };
  assert.equal(ladoDoPainel({ top: 100, bottom: 400 }, limite, 500), 'abaixo', 'cabe embaixo');
  assert.equal(ladoDoPainel({ top: 600, bottom: 900 }, limite, 500), 'acima', 'perto do fim: abre por cima');
  assert.equal(ladoDoPainel({ top: 300, bottom: 700 }, limite, 500), 'abaixo', 'não cabe em lado nenhum: o de mais espaço (empate, embaixo)');
  assert.equal(ladoDoPainel({ top: 450, bottom: 800 }, limite, 500), 'acima');
  // a área visível é a página cortada pela janela
  assert.deepEqual(areaVisivel({ top: -200, bottom: 1500 }, 900), { top: 0, bottom: 900 });
  assert.deepEqual(areaVisivel({ top: 50, bottom: 700 }, 900), { top: 50, bottom: 700 });
  assert.match(regiao, /class:acima=\{ladoPainel === "acima"\}/);
  assert.match(regiao, /\.painel-grafico\.acima \{ top: auto; bottom: 100%/);
});

test('o gráfico fora da edição não encolhe pela medida (memorial antigo com o painel medido dentro)', () => {
  let f = novaFolha();
  let g;
  [f, g] = criarRegiao(f, 'grafico', 1, 20, 20, 'curva: x');
  f = medir(f, g, 127, 150); // como a versão de antes gravava, com o painel dentro
  assert.equal(medir(f, g, 127, 85, false), f, 'ao abrir: nada muda');
  assert.equal(medir(f, g, 127, 160, false).regioes.find((r) => r.id === g).h, 160, 'crescer, cresce');
  assert.equal(medir(f, g, 127, 85, true).regioes.find((r) => r.id === g).h, 85, 'em edição, encolhe');
  assert.match(regiao, /medida\(regiao\.id, r\.width \/ k, r\.height \/ k, regiao\.tipo !== "grafico" \|\| editando\)/);
});
