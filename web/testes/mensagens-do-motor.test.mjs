// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// As mensagens do motor pelo código (src/mensagens.ts): em português saem como o motor escreveu; em outra língua, traduzidas, também
// as de dentro dos campos; e o que a tela decide pela mensagem é o mesmo com o código e com o texto.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { aviso, codigos, dizer, doMotor, erroDoPedido, soInforma } from '../src/mensagens.ts';
import { criarT } from '../src/idioma.ts';
import { emLingua } from './apoio/em-lingua.mjs';

const cat = (l) => JSON.parse(readFileSync(new URL(`../../idiomas/${l}/motor.json`, import.meta.url), 'utf8'));
const PT = cat('pt-BR'), EN = cat('en'), en = criarT({ 'pt-BR': PT, en: EN }, 'en');
const m = (codigo, texto, campos) => ({ codigo, texto, ...(campos ? { campos } : {}) });
const zero = m('matrizes.divisao_zero', 'divisão por zero');
const juntas = [m('linear.esperava', "esperava ')'", { texto: "')'" }), '. ', m('dicas.falta_fechar_parentese', PT['dicas.falta_fechar_parentese'] ?? 'x')];

test('em português, as partes refazem o texto do motor', () => {
  assert.equal(dizer([zero, '; ', m('unidades.temperatura_convertida_kelvin', 'temperatura em °C convertida para kelvin')]), 'divisão por zero; temperatura em °C convertida para kelvin');
  assert.match(dizer(juntas), /^esperava '\)'\. /);
  assert.equal(dizer([m('nao.existe', 'fica o texto do motor')]), 'fica o texto do motor');
});

test('em inglês, também o que está dentro de um campo', () => {
  assert.equal(dizer([zero], en), EN['matrizes.divisao_zero']);
  const curva = m('grafico.curva3d_falhou', "curva3d 'x': divisão por zero", { texto: "'x'", erro: { partes: [zero] } });
  assert.equal(dizer([curva], en), `curve3d 'x': ${EN['matrizes.divisao_zero']}`);
  assert.deepEqual(codigos([curva]), ['grafico.curva3d_falhou', 'matrizes.divisao_zero']);
});

test('o texto solto se acha pelo catálogo; o desconhecido volta como veio', () => {
  assert.equal(doMotor('inconclusivo', en), EN['selos.inconclusivo']);
  assert.equal(doMotor('inconclusivo'), 'inconclusivo');
  assert.equal(doMotor('nome da pessoa', en), 'nome da pessoa');
});

test('a dica da tela é a mesma pelo código e pelo texto', () => {
  const casos = [['divisão por zero', [zero]], ['unidades que não combinam: comprimento + tempo', [m('unidades.nao_unidades_combinam', '', { dims: 'comprimento', sinal: '+', dims2: 'tempo' })]],
    ['a unidade pedida (kg) não combina com o resultado (comprimento)', [m('unidades.nao_unidade_pedida_combina_resultado', '', { pedida: 'kg', dims: 'comprimento' })]], ['a base não é número', null]];
  for (const [texto, partes] of casos) assert.equal(aviso({ erro: texto, erro_partes: partes }), aviso({ erro: texto }), texto);
  assert.match(aviso({ erro: 'divisão por zero', erro_partes: [zero] }), /Revise o denominador/);
  assert.equal(aviso({ aviso: 'divisão por zero; outro', aviso_partes: [zero, '; outro'] }), 'divisão por zero; outro');
  assert.equal(aviso(undefined), '');
});

test('o aviso que só informa', () => {
  const k = m('unidades.temperatura_convertida_kelvin', 'temperatura em °C convertida para kelvin'), e = m('calculo.lido_com_e.euler', 'lido como potência de 10: 2e+1 é 20');
  assert.equal(soInforma({ aviso: `${k.texto}; ${e.texto}`, aviso_partes: [k, '; ', e] }), true);
  assert.equal(soInforma({ aviso: `${k.texto}; ${e.texto}` }), true);
  assert.equal(soInforma({ aviso: `${k.texto}; ${zero.texto}`, aviso_partes: [k, '; ', zero] }), false);
});

test('o erro do pedido inteiro', () => {
  assert.equal(erroDoPedido({ erro_arquivo: 'regiões demais (o limite é 10.000)', erro_arquivo_partes: [m('cli.regioes_demais', 'regiões demais (o limite é 10.000)')] }), 'regiões demais (o limite é 10.000)');
  assert.equal(erroDoPedido({ erro: 'x' }, 'erro'), 'x');
});

// o que o motor manda de verdade: motor/tests/test_mensagens.py confere a mesma lista
const ERROS = JSON.parse(readFileSync(new URL('apoio/erros-de-leitura.json', import.meta.url), 'utf8'));
for (const lingua of ['pt-BR', 'en', 'es', 'zh', 'ru']) {
  test(`${lingua}: o erro de leitura da fórmula sai na língua da tela`, async () => {
    const tela = await emLingua('mensagens.ts', lingua), textoDe = (p) => p.map((x) => (typeof x === 'string' ? x : x.texto)).join('');
    for (const [latex, partes] of ERROS) {
      const erro = textoDe(partes), dito = tela.aviso({ erro, erro_partes: partes });
      assert.doesNotMatch(dito, /\{\w+\}|undefined|\[object/, latex);
      if (lingua === 'pt-BR') assert.equal(dito, erro);
      else for (const p of partes) if (typeof p === 'object') assert.ok(!dito.includes(p.texto), `${latex}: ${dito}`);
    }
  });
}
