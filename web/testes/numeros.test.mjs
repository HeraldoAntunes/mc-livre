// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// casas decimais e notação (src/folha/numeros.ts), sem janela. O número de verdade é do motor
// (pytest); aqui, a escolha guardada na folha, o pedido e a prévia do quadro (regras do docs/FORMATO.md 3.1).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { novaFolha, criarRegiao } from '../src/folha/modelo.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';
import { lerCasas, lerNotacao, opcoesDaFolha, comOpcoesDaFolha, opcoesDaRegiao, comOpcoesDaRegiao, opcoesDoPedido,
  folhaDoPedido, previa, arredondar, PADRAO } from '../src/folha/numeros.ts';

test('casas de -6 a 15, inteiras; notação conhecida', () => {
  assert.equal(lerCasas(3), 3);
  assert.equal(lerCasas('-2'), -2);
  for (const v of ['', null, undefined, 16, -7, 2.5, 'dois']) assert.equal(lerCasas(v), null, String(v));
  assert.equal(lerNotacao('engenharia'), 'engenharia');
  assert.equal(lerNotacao('outra'), 'automatica');
});

test('escolha da folha: no cabeçalho, como texto, e volta do arquivo', () => {
  const f = novaFolha();
  assert.deepEqual(opcoesDaFolha(f), PADRAO);
  const g = comOpcoesDaFolha(f, { casas: 3, notacao: 'engenharia' });
  assert.deepEqual(g.extras.cabecalho_extra, { casas: '3', notacao: 'engenharia' });
  assert.deepEqual(opcoesDaFolha(arquivoParaFolha(folhaParaArquivo(g))), { casas: 3, notacao: 'engenharia' });
  assert.deepEqual(folhaDoPedido(g), { casas: 3, notacao: 'engenharia', substituir: false });
  // voltar ao padrão tira as chaves; outras chaves do cabeçalho ficam
  const h = comOpcoesDaFolha({ ...g, extras: { ...g.extras, cabecalho_extra: { ...g.extras.cabecalho_extra, substituir: 'sim' } } }, PADRAO);
  assert.deepEqual(h.extras.cabecalho_extra, { substituir: 'sim' });
  assert.equal(f.extras, undefined, 'a folha antiga fica intacta');
});

test('escolha da região: campos com tipo nas sobras, e "seguir a folha"', () => {
  const [f, id] = criarRegiao(novaFolha(), 'formula', 1, 20, 20, 'P=V\\cdot I');
  assert.equal(opcoesDaRegiao(f, id), null);
  const g = comOpcoesDaRegiao(f, id, { casas: 2, notacao: 'fixa' });
  assert.deepEqual(opcoesDaRegiao(g, id), { casas: 2, notacao: 'fixa' });
  assert.deepEqual(opcoesDoPedido(g, id), { casas: 2, notacao: 'fixa' });
  const arq = folhaParaArquivo(g);
  assert.equal(arq.regioes[0].casas, 2);
  assert.equal(arq.regioes[0].notacao, 'fixa');
  assert.deepEqual(opcoesDaRegiao(arquivoParaFolha(arq), id), { casas: 2, notacao: 'fixa' });
  const h = comOpcoesDaRegiao(g, id, null);
  assert.equal(opcoesDaRegiao(h, id), null);
  assert.deepEqual(opcoesDoPedido(h, id), {});
});

test('prévia: arredondamento meio para longe do zero e as quatro notações (FORMATO 3.1)', () => {
  assert.equal(arredondar(2.5, 0), 3);
  assert.equal(arredondar(-2.5, 0), -3);
  assert.equal(arredondar(2.675, 2), 2.68);
  assert.equal(arredondar(1250, -2), 1300);
  const P = (v, casas, notacao) => previa(v, { casas, notacao });
  assert.equal(P(2.5, 0, 'automatica'), '3');
  assert.equal(P(2.675, 2, 'automatica'), '2,68');
  assert.equal(P(2.5, 4, 'automatica'), '2,5', 'sem zeros sobrando');
  assert.equal(P(0.0001, 2, 'automatica'), '1e-4', 'o número sumiria');
  assert.equal(P(1 / 3, null, 'automatica'), '0,3333333333');
  assert.equal(P(2.5, 2, 'fixa'), '2,50');
  assert.equal(P(2.5, null, 'fixa'), '2,50', 'fixa sem casas: 2');
  assert.equal(P(1250, -2, 'fixa'), '1.300');
  assert.equal(P(12345.678, 2, 'cientifica'), '1,23e4');
  assert.equal(P(4700, null, 'engenharia'), '4,7 k');
  assert.equal(P(123456, 2, 'engenharia'), '123,46 k');
  assert.equal(P(0.000047, null, 'engenharia'), '47 μ');
});

// substituição e região desligada nos mesmos lugares das casas, e o que vai ao motor
import { mesmaEscalaLigada } from '../src/folha/graficoLinhas.ts';
import { substituirDaFolha, comSubstituirDaFolha, folhaNova, substituirDaRegiao, alternarSubstituir, regiaoDesligada,
  alternarDesligada } from '../src/folha/numeros.ts';

test('folha nova grava substituir: sim; sem a chave vale não', () => {
  assert.equal(substituirDaFolha(novaFolha()), false);
  const f = folhaNova();
  assert.equal(substituirDaFolha(f), true);
  assert.equal(folhaParaArquivo(f).cabecalho_extra.substituir, 'sim');
  assert.equal(substituirDaFolha(comSubstituirDaFolha(f, false)), false);
  assert.equal(folhaParaArquivo(comSubstituirDaFolha(f, false)).cabecalho_extra.substituir, 'nao');
  assert.deepEqual(folhaDoPedido(f), { substituir: true });
});

test('Mostrar a substituição alterna a região contra o que ela mostra agora', () => {
  const [f, id] = criarRegiao(folhaNova(), 'formula', 1, 20, 20, 'P=V\\cdot I=');
  assert.equal(substituirDaRegiao(f, id), null, 'segue a folha');
  const g = alternarSubstituir(f, id);
  assert.equal(substituirDaRegiao(g, id), false, 'a folha mostra: a região passa a não mostrar');
  assert.equal(substituirDaRegiao(alternarSubstituir(g, id), id), true);
  assert.deepEqual(opcoesDoPedido(g, id), { substituir: false });
  // vai para o arquivo como campo da região
  assert.equal(folhaParaArquivo(g).regioes[0].substituir, false);
});

test('Ctrl+Shift+D liga e desliga o cálculo da região; o motor recebe desligada', () => {
  const [f, id] = criarRegiao(folhaNova(), 'formula', 1, 20, 20, 'x:=2');
  assert.equal(regiaoDesligada(f, id), false);
  const g = alternarDesligada(f, id);
  assert.equal(regiaoDesligada(g, id), true);
  assert.deepEqual(opcoesDoPedido(g, id), { desligada: true });
  assert.equal(folhaParaArquivo(g).regioes[0].desligada, true);
  const h = alternarDesligada(g, id);
  assert.equal(regiaoDesligada(h, id), false);
  assert.deepEqual(opcoesDoPedido(h, id), {});
  assert.equal('desligada' in folhaParaArquivo(h).regioes[0], false, 'ligada de novo: a chave sai do arquivo');
  // as casas da região não apagam a substituição nem o desligado
  const k = comOpcoesDaRegiao(alternarSubstituir(g, id), id, { casas: 3, notacao: 'fixa' });
  assert.deepEqual(opcoesDoPedido(k, id), { casas: 3, notacao: 'fixa', substituir: false, desligada: true });
  assert.deepEqual(opcoesDoPedido(comOpcoesDaRegiao(k, id, null), id), { substituir: false, desligada: true });
});

test('A prévia não inventa casas nos exemplos do quadro nem desloca um quase empate', () => {
  for (const [v, casas, esperado] of [
    [4700, 6, '4.700,000000'], [1234.5678, 6, '1.234,567800'], [1234.5678, 15, '1.234,567800000000000'],
    [1.005, 2, '1,01'], [1.00499999999, 2, '1,00'], [0.000047, 15, '0,000047000000000'],
  ]) {
    assert.equal(previa(v, { casas, notacao: 'fixa' }), esperado);
    assert.equal(previa(-v, { casas, notacao: 'fixa' }), '-' + esperado);
  }
  assert.equal(previa(1234.5678, { casas: 15, notacao: 'automatica' }), '1.234,5678');
  assert.equal(previa(12345678901, { casas: null, notacao: 'automatica' }), '1,23456789e+10');
  assert.equal(arredondar(-1.005, 2), -1.01);
  assert.equal(arredondar(4700, 15), 4700);
});

test('a caixa Mesma escala mostra o que o motor faz', () => {
  const circulo = 'variavel: t\nde: 0\nate: 2π\ncurva: (cos(t); sin(t))', reta = 'curva: x^2', polar = 'polar: 1 + cos(θ)';
  assert.deepEqual([circulo, reta, polar].map((t) => mesmaEscalaLigada(t)), [true, false, true]);
  assert.equal(mesmaEscalaLigada(circulo + '\nmesma_escala: nao'), false);
  assert.equal(mesmaEscalaLigada(reta + '\nmesma_escala: sim'), true);
});
