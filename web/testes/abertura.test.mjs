// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o aviso da página à tela de abertura (src/abertura.ts) e a cor de fundo da janela igual
// à da folha (janela/src/main.rs e src/global.css), sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { avisarQuePintou } from '../src/abertura.ts';

const ler = (c) => readFileSync(new URL(`../../${c}`, import.meta.url), 'utf8');

test('abertura nativa ganha a primeira pintura antes da manutenção e do WebView2', () => {
  const main = ler('janela/src/main.rs').split('fn main() {')[1].split('fn rodar()')[0];
  const abrir = main.indexOf('abertura::mostrar(');
  assert.ok(abrir > 0);
  for (const chamada of ['exportar::pedido_nos_argumentos(', 'instalador::pedido(']) {
    assert.ok(main.includes(chamada) && main.indexOf(chamada) < abrir);
  }
  for (const chamada of ['instalador::conferir_instalacao()', 'sem_rede::perfil_do_webview2()']) {
    assert.ok(abrir < main.indexOf(chamada), chamada);
  }
  const nativa = ler('janela/src/abertura.rs');
  assert.match(nativa, /UpdateWindow\(h\);\s*let _ = pintou\.send\(\(\)\)/);
  assert.match(nativa, /recv_timeout\(/, 'uma falha na tela inicial não pode travar o restante');
  const laco = nativa.split('unsafe fn laco(')[1].split('unsafe extern')[0];
  assert.ok(laco.indexOf('ShowWindow(h,') < laco.indexOf('UpdateWindow(h);'));
  assert.ok(laco.indexOf('UpdateWindow(h);') < laco.indexOf('DwmSetWindowAttribute(h,'), 'D05 a borda pode esperar');
  assert.match(nativa, /abertura\.abrindo_motor_calculo/);
});

// A entrada real, trocando apenas os módulos que dependem de uma janela.
function executarEntrada(montar) {
  const codigo = ler('web/src/main.ts').replace(/^import .*;$/gm, '').replace(/^export default /m, 'return ');
  const iniciar = new Function('mount', 'App', 'document', 'avisarQuePintou', 'location', codigo);
  const tela = { filhos: ['montagem parcial'], avisos: 0, tentativas: 0 };
  const documento = {
    body: { replaceChildren(...filhos) { tela.filhos = filhos; } },
    createElement(tag) {
      return {
        tag, filhos: [], append(...filhos) { this.filhos.push(...filhos); },
        setAttribute(k, v) { this[k] = v; },
        addEventListener(k, fn) { this[k] = fn; },
      };
    },
  };
  tela.app = iniciar(montar, {}, documento, () => tela.avisos++, { reload() { tela.tentativas++; } });
  return tela;
}

test('a montagem normal entrega a aplicação e avisa uma vez', () => {
  const app = {};
  const tela = executarEntrada(() => app);
  assert.equal(tela.app, app);
  assert.equal(tela.avisos, 1);
  assert.deepEqual(tela.filhos, ['montagem parcial']);
});

test('se montar falhar, retira a abertura, explica e oferece nova tentativa sem expor o erro', () => {
  const tela = executarEntrada(() => { throw new Error('detalhe técnico reservado'); });
  assert.equal(tela.avisos, 1);
  assert.equal(tela.filhos.length, 1);
  const aviso = tela.filhos[0];
  assert.equal(aviso.role, 'alert');
  assert.match(aviso.filhos[0].textContent, /abrir o MC Livre/);
  assert.doesNotMatch(JSON.stringify(aviso), /reservado|montagem parcial/);
  const botao = aviso.filhos.find((n) => n.tag === 'button');
  assert.equal(botao.textContent, 'Tentar novamente');
  botao.click();
  assert.equal(tela.tentativas, 1);
});

test('avisa a janela dois quadros depois de montar', async () => {
  const chamados = [];
  const tauri = { invoke: (nome) => { chamados.push(nome); return Promise.resolve(); } };
  const fila = [];
  assert.equal(avisarQuePintou(tauri, (f) => fila.push(f)), true);
  assert.deepEqual(chamados, []);
  fila.shift()();
  assert.deepEqual(chamados, []);
  fila.shift()();
  assert.deepEqual(chamados, ['abertura_pronta']);
});

test('fora da janela não faz nada, e um erro da janela não sobe', async () => {
  assert.equal(avisarQuePintou(undefined, (f) => f()), false);
  const tauri = { invoke: () => Promise.reject(new Error('sem comando')) };
  assert.equal(avisarQuePintou(tauri, undefined), true);
  await new Promise((r) => setTimeout(r, 0));
});

test('a janela nasce na cor da folha e o comando existe na janela', () => {
  const main = ler('janela/src/main.rs');
  const m = main.match(/FUNDO_DA_FOLHA: \(u8, u8, u8\) = \(0x([0-9a-f]{2}), 0x([0-9a-f]{2}), 0x([0-9a-f]{2})\)/);
  assert.ok(m, 'FUNDO_DA_FOLHA em main.rs');
  const css = ler('web/src/global.css');
  const fundo = css.match(/html, body \{[^}]*background: #([0-9a-f]{6})/);
  assert.ok(fundo, 'fundo de html, body no global.css');
  assert.equal(m.slice(1, 4).join(''), fundo[1]);
  assert.match(main, /fn abertura_pronta\(\)/);
  assert.match(main, /generate_handler!\[[^\]]*abertura_pronta/);
  assert.match(ler('web/src/main.ts'), /avisarQuePintou\(\)/);
});
