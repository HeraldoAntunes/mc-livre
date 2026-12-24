// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula dentro do texto diz por que não deu resultado, como a fórmula solta: na tela, no papel e na imagem.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { marcasNoTexto, marcasOcultas } from '../src/folha/mensagensPapel.ts';
import { montarSvg } from '../src/folha/copiaImagem.ts';

const ler = (p) => readFileSync(new URL(p, import.meta.url), 'utf8').replace(/\r/g, '');
const rico = ler('../src/folha/TextoRico.svelte'), css = ler('../src/global.css');
const KELVIN = 'temperatura em °C convertida para kelvin';

test('o motivo é o da fórmula solta: erro, aviso ou só informação', () => {
  assert.deepEqual(marcasNoTexto({ aviso: 'w ainda não foi definido acima' }), { nota: 'w ainda não foi definido acima', informativa: false });
  assert.match(marcasNoTexto({ erro: 'divisão por zero' }).nota, /divisão por zero/);
  assert.deepEqual(marcasNoTexto({ valor: '293', aviso: KELVIN }), { nota: KELVIN, informativa: true });
  assert.deepEqual(marcasNoTexto({ valor: '2', selo: 'conferido' }), { nota: '', informativa: false });
  assert.deepEqual(marcasNoTexto(undefined), { nota: '', informativa: false });
});

test('a tela põe o motivo junto da fórmula, com as classes que o papel já esconde por nível', () => {
  assert.match(rico, /marcasNoTexto\(b\)/);
  assert.match(rico, /className = marcas\.informativa \? "nota informativa" : "nota"/);
  assert.match(rico, /nota\.textContent = marcas\.nota/, 'texto, nunca HTML');
  assert.match(css, /html\.papel-sem-mensagens \.regiao \.nota/);
  assert.match(css, /html\.papel-importantes \.regiao \.nota\.informativa/);
  assert.equal(marcasOcultas([{ aviso: 'w ainda não foi definido acima' }], 'nenhuma').erros, 1, 'a contagem continua a mesma');
});

test('a imagem também leva o motivo', () => {
  const r = [{ id: 't1', tipo: 'texto', pagina: 1, x: 20, y: 20, w: 150, h: 10, conteudo: 'Vale [w=]{formula} aqui.' }];
  const { svg } = montarSvg(r, { 't1~f1': { tipo: 'pergunta', aviso: 'w ainda não foi definido acima' } }, { fundo: 'branco' });
  assert.match(svg.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' '), /ainda não foi definido/);
});
