// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readFileSync } from 'node:fs';
import { montarSvg } from '../src/folha/copiaImagem.ts';
import { lerResposta } from '../src/folha.ts';
import { idDaFormulaNoTexto, formulaHtml, escreverTexto, htmlParaTexto } from '../src/folha/texto.ts';
import { resultadoNaAula } from '../src/folha/aula.ts';
import { variaveisDaFolha } from '../src/autocompletar.ts';

const alerta = '⚠ não conferido: divida o intervalo ou confira à mão';
const regiao = { id: 'r', tipo: 'formula', pagina: 1, x: 15, y: 20, w: 160, h: 20, conteudo: 'a=' };
const valor = { id: 'r', tipo: 'pergunta', valor_latex: '2', valor: '2', selo: alerta };
const svg = (r, b) => montarSvg([r], b, { fundo: 'branco' }).svg;
const fonte = nome => readFileSync(new URL('../src/folha/' + nome + '.svelte', import.meta.url), 'utf8');

test('selo junto da conta, inclusive na Aula, na substituição e na cópia da folha', () => {
  for (const selo of ['conferido', alerta, 'inconclusivo']) {
    const b = selo === 'inconclusivo' ? { id: 'r', erro: 'cálculo demorou demais', selo } : { ...valor, selo };
    const r = lerResposta({ resultado: { blocos: [b] } }).r;
    for (const revelada of [false, true]) {
      const mostrado = resultadoNaAula(r, { ...r, substituir: true, latex_substituida: '1+1' }, true, revelada);
      assert.ok(svg(regiao, { r: mostrado }).includes(selo), selo);
    }
  }
  assert.match(fonte('RegiaoFolha'), /class="selo-calculo"[^>]*>\s*\{doMotor\(resultado\.selo\)\}/);
  assert.doesNotMatch(fonte('RegiaoFolha'), /@media print[^]*selo-calculo[^{}]*\{[^}]*display: none/);
});

test('selo acompanha o texto em tela e imagem sem entrar no .mcl', () => {
  const texto = { ...regiao, tipo: 'texto', conteudo: 'Teste [a=]{formula}.' };
  const img = svg(texto, { [idDaFormulaNoTexto('r', 1)]: valor });
  assert.ok(img.includes(alerta));
  const html = formulaHtml('a=').replace('</span>', '<span class="selo-calculo">' + alerta + '</span></span>');
  assert.equal(escreverTexto(htmlParaTexto(html)), '[a=]{formula}');
  assert.match(fonte('TextoRico'), /textContent = doMotor\(b\.selo\)/);
});

test('selo de gráfico dependente fica visível no SVG', () => {
  const grafico = { escala_x: 'linear', escala_y: 'linear', series: [{ nome: 'v', x: [1, 2], y: [1, 2], modo: 'linha' }] };
  assert.ok(svg({ ...regiao, tipo: 'grafico' }, { r: { selo: alerta, grafico } }).includes(alerta));
});

const SEM_TEMPO = 'O tempo acabou antes de conferir este valor.';
const KELVIN = 'temperatura em °C convertida para kelvin';

test('o valor que o tempo não deixou conferir leva o aviso na conta, no texto, no gráfico, na ficha e na imagem', () => {
  const motor = readFileSync(new URL('../../motor/mc_motor/confirmar.py', import.meta.url), 'utf8');
  assert.match(motor, /SEM_TEMPO = diz\("confirmar\.\w+", /);
  assert.ok(motor.includes(`, "${SEM_TEMPO}")`));
  const b = { id: 'r', tipo: 'pergunta', valor_latex: '2', valor: '2', aviso: SEM_TEMPO };
  const texto = { ...regiao, tipo: 'texto', conteudo: 'Teste [a=]{formula}.' }, id = idDaFormulaNoTexto('r', 1);
  const grafico = { escala_x: 'linear', escala_y: 'linear', series: [{ nome: 'v', x: [1, 2], y: [1, 2], modo: 'linha' }] };
  assert.ok(svg(regiao, { r: b }).includes(SEM_TEMPO));
  assert.ok(svg(texto, { [id]: b }).includes(SEM_TEMPO));
  assert.equal(variaveisDaFolha([{ ...regiao, conteudo: 'a:=2' }], { r: '2' }, null, { r: { ...b, aviso: KELVIN } })[0].aviso, undefined);
  assert.ok(svg({ ...regiao, tipo: 'grafico' }, { r: { aviso: SEM_TEMPO, grafico } }).includes(SEM_TEMPO));
  assert.equal(variaveisDaFolha([{ ...regiao, conteudo: 'a:=2' }], { r: '2' }, null, { r: b })[0].aviso, SEM_TEMPO);
  assert.match(fonte('RegiaoFolha'), /class="nota"[^>]*>\{aviso\(resultado\)\}/);
  assert.match(fonte('TextoRico'), /marcas = marcasNoTexto\(b\);[^]*nota\.textContent = marcas\.nota/);
  assert.match(fonte('Autocompletar'), /\{atual.aviso\}/);
  const html = formulaHtml('a=').replace('</span>', '<span class="nota">' + SEM_TEMPO + '</span></span>');
  assert.equal(escreverTexto(htmlParaTexto(html)), '[a=]{formula}', 'o aviso não entra no .mcl');
});

test('o valor na ficha da variável também leva o aviso', () => {
  const [item] = variaveisDaFolha([{ ...regiao, conteudo: 'a:=2' }], { r: '2' }, null, { r: valor });
  assert.equal(item.selo, alerta);
  assert.match(fonte('Autocompletar'), /\{doMotor\(atual\.selo\)\}/);
});
