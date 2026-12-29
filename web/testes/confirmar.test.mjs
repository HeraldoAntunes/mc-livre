// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O campo que só entrega o texto ao perder o foco: a entrega antes de salvar, uma vez só. No programa: apoio/confirmar-no-navegador.mjs.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
import { digitouNoCampo, mudouOCampo, saiuDoCampo, confirmarCampos, CONFIRMAR } from '../src/folha/confirmar.ts';

function campo(value, type = 'text') { const c = Object.assign(new EventTarget(), { value, type, tagName: 'INPUT', isConnected: true, entregas: [] }); c.addEventListener('change', () => c.entregas.push(c.value)); return c; }
const digitar = (c, v) => { c.value = v; digitouNoCampo({ target: c }); };
/** O "change" que o navegador manda ao sair do campo: passa ou é barrado? */
const sair = (c) => { let barrado = false; mudouOCampo({ target: c, isTrusted: true, stopImmediatePropagation: () => { barrado = true; } }); saiuDoCampo({ target: c }); return barrado; };
const janela = new EventTarget();

test('entrega o que está digitado, e a saída do campo não entrega de novo', () => {
  const c = campo(''); digitar(c, 'Meu título'); confirmarCampos(janela);
  assert.deepEqual(c.entregas, ['Meu título']);
  confirmarCampos(janela); assert.equal(c.entregas.length, 1, 'salvar duas vezes entrega uma');
  assert.equal(sair(c), true);
  digitar(c, 'Outro'); confirmarCampos(janela); digitar(c, 'Outro 2');
  assert.equal(sair(c), false, 'o que se digitou depois de salvar entra ao sair');
});

test('sem nada digitado, com a caixa de marcar ou com o campo que já saiu da tela, não há entrega', () => {
  const c = campo('x'); confirmarCampos(janela); assert.deepEqual(c.entregas, []);
  const m = campo('on', 'checkbox'); digitar(m, 'on'); confirmarCampos(janela); assert.deepEqual(m.entregas, []);
  const f = campo(''); digitar(f, 'a'); f.isConnected = false; confirmarCampos(janela); assert.deepEqual(f.entregas, []);
  const s = campo(''); digitar(s, 'a'); assert.equal(sair(s), false); confirmarCampos(janela); assert.deepEqual(s.entregas, [], 'o navegador já entregou');
});

test('o mesmo texto, digitado de novo depois de sair e desfazer, entra', () => {
  const c = campo(''); digitar(c, 'T'); confirmarCampos(janela); sair(c); digitar(c, 'T'); assert.equal(sair(c), false);
});

test('parou de digitar: a entrega é pedida uma vez, e a digitação corrida não a adianta', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const { vigiarCampos, PAUSA_MS } = await import('../src/folha/confirmar.ts'), j = new EventTarget(); let vezes = 0;
  const desligar = vigiarCampos(j, () => vezes++), letra = () => j.dispatchEvent(new Event('input'));
  letra(); t.mock.timers.tick(PAUSA_MS - 1); letra(); t.mock.timers.tick(PAUSA_MS - 1); assert.equal(vezes, 0);
  t.mock.timers.tick(1); assert.equal(vezes, 1); t.mock.timers.tick(60_000); assert.equal(vezes, 1);
  letra(); desligar(); t.mock.timers.tick(PAUSA_MS); assert.equal(vezes, 1);
});

test('quem edita fora de um input ouve o pedido, e toda saída da folha o faz', () => {
  let pedidos = 0; janela.addEventListener(CONFIRMAR, () => pedidos++); confirmarCampos(janela); assert.equal(pedidos, 1);
  const ler = (a) => fs.readFileSync(new URL(`../src/folha/${a}`, import.meta.url), 'utf8').replaceAll('\r', '');
  const folha = ler('Folha.svelte');
  for (const f of ['podeTrocar', 'gravarEm', 'salvarComo', 'sairGuardando', 'calculoEmDia', 'trocarIdioma']) assert.match(new RegExp(`async function ${f}\\([\\s\\S]*?\\n  }\\n`).exec(folha)[0], /confirmarEdicao\(\)/, f);
  for (const a of ['EdicaoFaixa.svelte', 'TextoRico.svelte']) assert.match(ler(a), /addEventListener\(CONFIRMAR, confirmar\)/, a);
});

test('a folha apara o espaço, e o campo continua como se digitou, com o cursor no lugar; ao sair, mostra o que ficou', () => {
  const c = campo(''); Object.assign(c, { selectionStart: 2, selectionEnd: 2, selectionDirection: 'none', setSelectionRange(a, b) { c.cursor = [a, b]; } });
  digitar(c, 'Viga '); confirmarCampos(janela, () => { c.value = c.value.trim(); });
  assert.deepEqual([c.entregas, c.value, c.cursor], [['Viga '], 'Viga ', [2, 2]]);
  saiuDoCampo({ target: c }); assert.equal(c.value, 'Viga');
  digitar(c, 'Viga '); confirmarCampos(janela, () => { c.value = 'Viga'; }); digitar(c, 'Viga biapoiada'); assert.equal(sair(c), false); assert.equal(c.value, 'Viga biapoiada');
});
