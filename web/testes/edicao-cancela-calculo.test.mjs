// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Opção D: uma edição nova na folha cancela a conta em andamento, pelo mesmo caminho do botão
// "Cancelar" (cancelar_calculo), e pede o cálculo da folha nova; o resultado velho não aparece por cima do novo.
// Sem janela: a janela e o motor são simulados com o que importa aqui (uma conta por vez, como a trava do
// MotorDaJanela; a serra leva os 10 s do orçamento numérico; o cancelar encerra a conta em andamento) e os relógios
// do node são de mentira (mock.timers), então o teste não espera os 10 s de verdade.
import { test, mock } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as F from '../src/folha.ts';

const SERRA = String.raw`\int_0^1\left(x-\frac{\operatorname{floor}\left(7x\right)}{7}\right)\mathrm{d}x=`; // integral(x-floor(7*x)/7; x; 0; 1)
const ORCAMENTO_MS = 10_000;  // motor/mc_motor/calculo.py, ORCAMENTO_NUMERICO
const CONTA_RAPIDA_MS = 80;
const CANCELAR_MS = 60;        // o motor olha o pedido de cancelar de 50 em 50 ms e encerra o trabalhador

/** A janela e o motor de mentira: guarda o que foi pedido e quando cada resposta saiu. */
function janelaDeMentira(relogio) {
  let fila = Promise.resolve();
  let atual = 0, ultimo = 0;
  const cancelados = new Set();
  const chamadas = [];
  const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
  const invoke = async (cmd, args) => {
    chamadas.push(cmd);
    if (cmd === 'cancelar_calculo') {
      if (atual === 0) return false;
      cancelados.add(atual);
      return true;
    }
    assert.equal(cmd, 'calcular_latex');
    const id = ++ultimo;
    const vez = fila.then(async () => {
      atual = id;
      const lenta = args.regioes.some((r) => r.latex === SERRA);
      const fim = relogio.agora + (lenta ? ORCAMENTO_MS : CONTA_RAPIDA_MS);
      try {
        while (relogio.agora < fim) {
          if (cancelados.has(id)) { await dormir(CANCELAR_MS); return { id, cancelado: true }; }
          await dormir(10);
        }
        return { id, resultado: { blocos: args.regioes.map((r) => ({ id: r.id, valor: r.latex === SERRA ? 'inconclusivo' : r.latex })) } };
      } finally {
        atual = 0;
      }
    });
    fila = vez.catch(() => {});
    return vez;
  };
  return { invoke, chamadas };
}

/** O recalcular da tela (Folha.svelte), resumido: o pedido mais novo é o que vale; um superado não mostra nada. */
function telaDeMentira(relogio) {
  // antes da opção D a tela chamava `calcular` direto; com ela, passa pela conta da tela, que cancela a anterior
  const conta = F.ContaDaTela ? new F.ContaDaTela() : null;
  const tela = { pedido: 0, mostrado: null, quando: null, mostrados: [] };
  tela.calcular = async (regioes) => {
    const meu = ++tela.pedido;
    const chave = JSON.stringify(regioes);
    try {
      const r = conta ? await conta.calcular(chave, regioes, {}) : await F.calcular(regioes, {});
      if (meu !== tela.pedido) return 'superado';
      tela.mostrado = F.lerResposta(r);
      tela.quando = relogio.agora;
      tela.mostrados.push(Object.keys(tela.mostrado).join(','));
      return 'ok';
    } catch (e) {
      if (meu !== tela.pedido) return 'superado';
      return e instanceof F.CalculoCancelado ? 'cancelado' : 'erro';
    }
  };
  return tela;
}

async function comRelogio(corpo) {
  mock.timers.enable({ apis: ['setTimeout'] });
  const relogio = { agora: 0 };
  const andar = async (ms) => {
    for (let feito = 0; feito < ms; feito += 10) {
      relogio.agora += 10;
      mock.timers.tick(10);
      for (let k = 0; k < 4; k++) await new Promise((r) => setImmediate(r));
    }
  };
  try {
    return await corpo(relogio, andar);
  } finally {
    mock.timers.reset();
    delete globalThis.__TAURI_INTERNALS__;
  }
}

const FOLHA_COM_SERRA = [{ id: 'a', x: 0, y: 0, latex: 'a:=2' }, { id: 's', x: 0, y: 10, latex: SERRA }];

test('D: edição que tira a serra durante a conta: o resultado novo chega bem antes dos 10 s', () => comRelogio(async (relogio, andar) => {
  const janela = janelaDeMentira(relogio);
  globalThis.__TAURI_INTERNALS__ = janela;
  const tela = telaDeMentira(relogio);
  const velha = tela.calcular(FOLHA_COM_SERRA);
  await andar(1000);
  const edicao = relogio.agora;
  const nova = tela.calcular([{ id: 'a', x: 0, y: 0, latex: 'a:=3' }]);
  await andar(ORCAMENTO_MS + 1000);
  assert.equal(await nova, 'ok');
  assert.equal(await velha, 'superado');
  const espera = tela.quando - edicao;
  assert.ok(espera < 1000, `o resultado novo levou ${espera} ms depois da edição (a serra prendia o motor)`);
  assert.deepEqual(tela.mostrados, ['a'], 'só o resultado da folha nova aparece');
  assert.equal(tela.mostrado.a.valor, 'a:=3');
  assert.ok(janela.chamadas.includes('cancelar_calculo'), 'a edição cancela pelo mesmo caminho do botão');
}));

test('D: edição em outra linha com a serra na folha: o resultado novo sai no orçamento dela, sem somar a conta velha', () => comRelogio(async (relogio, andar) => {
  globalThis.__TAURI_INTERNALS__ = janelaDeMentira(relogio);
  const tela = telaDeMentira(relogio);
  tela.calcular(FOLHA_COM_SERRA);
  await andar(3000);
  const edicao = relogio.agora;
  const nova = tela.calcular([{ id: 'a', x: 0, y: 0, latex: 'a:=5' }, FOLHA_COM_SERRA[1]]);
  await andar(2 * ORCAMENTO_MS + 1000);
  assert.equal(await nova, 'ok');
  const espera = tela.quando - edicao;
  // sem cancelar, a nova esperava os 7 s que faltavam da velha e mais os 10 s dela
  assert.ok(espera < ORCAMENTO_MS + 1000, `o resultado novo levou ${espera} ms depois da edição`);
  assert.equal(tela.mostrados.length, 1);
  assert.equal(tela.mostrado.a.valor, 'a:=5');
}));

test('D: sem edição nada muda: a serra termina, o resultado aparece e nada é cancelado', () => comRelogio(async (relogio, andar) => {
  const janela = janelaDeMentira(relogio);
  globalThis.__TAURI_INTERNALS__ = janela;
  const tela = telaDeMentira(relogio);
  const so = tela.calcular(FOLHA_COM_SERRA);
  await andar(1000);
  // o mesmo pedido de novo (Recalcular, ou o cálculo em dia do PDF): a folha é a mesma, a conta segue
  const mesma = tela.calcular(FOLHA_COM_SERRA.map((r) => ({ ...r })));
  await andar(2 * ORCAMENTO_MS + 1000);
  assert.equal(await so, 'superado');
  assert.equal(await mesma, 'ok');
  assert.ok(!janela.chamadas.includes('cancelar_calculo'), 'a mesma folha não cancela a conta');
  assert.equal(tela.mostrado.s.valor, 'inconclusivo');
}));

test('D: a conta de outra folha (aula, papel, agente) não é cancelada por uma edição', () => comRelogio(async (relogio, andar) => {
  const janela = janelaDeMentira(relogio);
  globalThis.__TAURI_INTERNALS__ = janela;
  const tela = telaDeMentira(relogio);
  const doAgente = F.calcular(FOLHA_COM_SERRA, {}); // o agente exporta outra folha, que tem a serra
  await andar(500);
  tela.calcular([{ id: 'a', x: 0, y: 0, latex: 'a:=1' }]); // espera a trava, atrás da conta do agente
  await andar(500);
  tela.calcular([{ id: 'a', x: 0, y: 0, latex: 'a:=2' }]);
  await andar(2 * ORCAMENTO_MS + 1000);
  const r = await doAgente;
  assert.equal(r.cancelado, undefined, 'a conta do agente terminou');
  assert.ok(!janela.chamadas.includes('cancelar_calculo'));
}));

test('D: a tela calcula pela conta que cancela (Folha.svelte)', () => {
  const fonte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8').replace(/\r\n/g, '\n');
  const i = fonte.indexOf('async function recalcular(');
  const corpo = fonte.slice(i, fonte.indexOf('\n  }\n', i));
  assert.match(corpo, /await contaDaTela\.calcular\(chave, regioes, opcoes\)/);
  assert.match(fonte, /const contaDaTela = new ContaDaTela\(\);/);
});
