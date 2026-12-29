// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// quando a fórmula vira texto.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { palavraComEspaco, textoDaFormula, converterTextosAntigos } from '../src/textoLivre.ts';

test('uma palavra e o espaço viram texto', () => {
  assert.equal(palavraComEspaco('teste\\:'), 'teste');
  assert.equal(palavraComEspaco('ação\\:'), 'ação');
  assert.equal(palavraComEspaco('a\\:'), null); // uma letra só pode ser o começo de uma conta
  assert.equal(palavraComEspaco('ab'), null);
  assert.equal(palavraComEspaco('a+b\\:'), null);
  assert.equal(palavraComEspaco('x_1\\:'), null);
});

test('frase escrita como fórmula vira texto ao sair', () => {
  assert.equal(textoDaFormula('teste\\:de\\:texto'), 'teste de texto');
  assert.equal(textoDaFormula('passo\\:2'), 'passo 2');
  assert.equal(textoDaFormula('teste'), null); // uma palavra só fica fórmula livre, sem aviso
  assert.equal(textoDaFormula('m\\:a'), null);
  assert.equal(textoDaFormula('a:=2'), null);
  assert.equal(textoDaFormula('34+5='), null);
});

test('arquivo antigo: frase gravada como fórmula abre como texto; o resto fica igual', () => {
  const antes = [
    { id: 'r1', tipo: 'formula', conteudo: 'teste\\:de\\:texto' },
    { id: 'r2', tipo: 'formula', conteudo: 'a:=2' },
    { id: 'r3', tipo: 'formula', conteudo: 'teste' },
    { id: 'r4', tipo: 'texto', conteudo: 'já era texto' },
  ];
  const depois = converterTextosAntigos(antes);
  assert.deepEqual(depois[0], { id: 'r1', tipo: 'texto', conteudo: 'teste de texto' });
  assert.equal(depois[1], antes[1]);
  assert.equal(depois[2], antes[2], 'uma palavra só fica fórmula, sem aviso (o motor diz livre)');
  assert.equal(depois[3], antes[3]);
});

test('função e espaço não é começo de frase: sen θ', () => {
  for (const f of ['sen', 'tg', 'raiz', 'ln']) assert.equal(palavraComEspaco(`${f}\\:`), null, f);
  assert.equal(palavraComEspaco('seno\\:'), 'seno');
  assert.equal(textoDaFormula('sen\\:x'), null);
  assert.equal(textoDaFormula('sen\\:x\\:cresce'), 'sen x cresce');
});

test('nome de função seguido de palavra comprida é texto: raiz quadrada, log natural', () => {
  assert.equal(textoDaFormula('raiz\\:quadrada'), 'raiz quadrada');
  assert.equal(textoDaFormula('log\\:natural'), 'log natural');
  for (const f of ['sen\\:beta', 'ln\\:2', 'raiz\\:x']) assert.equal(textoDaFormula(f), null, f);
});
test('2 raiz(9) digitado: o número e a função não são uma frase; 3 metros é', () => {
  for (const l of ['2\\:raiz', '2\\:sen', '2\\:tg\\:x']) assert.equal(textoDaFormula(l), null, l);
  assert.equal(textoDaFormula('3\\:metros'), '3 metros');
});
