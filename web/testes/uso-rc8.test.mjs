// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';

const ler = nome => readFileSync(new URL('../src/folha/' + nome + '.svelte', import.meta.url), 'utf8').replaceAll('\r', '');
const folha = ler('Folha');
function extrair(fonte, nome) {
  const inicio = fonte.indexOf('function ' + nome + '(');
  assert.notEqual(inicio, -1, nome);
  return stripTypeScriptTypes(fonte.slice(inicio, fonte.indexOf('\n  }', inicio) + 4));
}

test('Setas rolam só as sugestões e mantêm a ficha dentro da tela', () => {
  const fonte = ler('Autocompletar');
  const ajustar = new Function('window', extrair(fonte, 'ajustarLista') + ';return ajustarLista')({ innerWidth: 533, innerHeight: 420 });
  const lista = { scrollTop: 0, getBoundingClientRect: () => ({ top: 260, bottom: 535 }) };
  const caixa = { style: {}, offsetWidth: 400, offsetHeight: 275 };
  const linha = (top) => ({ getBoundingClientRect: () => ({ top, bottom: top + 21 }) });
  ajustar(caixa, lista, linha(668), 470, 260);
  assert.equal(lista.scrollTop, 154);
  assert.ok(parseFloat(caixa.style.left) + 400 <= 533);
  assert.ok(parseFloat(caixa.style.top) + 275 <= 420);
  ajustar(caixa, lista, linha(263), 20, 15);
  assert.equal(lista.scrollTop, 154);
  ajustar(caixa, lista, linha(106), 20, 15);
  assert.equal(lista.scrollTop, 0);
  assert.match(fonte, /\$effect\([\s\S]*lista\.children\[indice\]/);
});

test('Letras gregas abre a categoria e a paleta recolhida, sem rolar a folha', async () => {
  const paleta = ler('Paleta');
  const abrir = new Function('tick', 'grupos',
    'let recolhida = true, abaEscolhida = "geral"; ' + extrair(paleta, 'mostrarGregas') +
    ';return async () => { mostrarGregas(); await tick(); return [recolhida, abaEscolhida] }');
  const grupos = { scrollTop: 40, getBoundingClientRect: () => ({ top: 30 }),
    querySelector: seletor => seletor === '[data-grupo="gregas"]' ? { getBoundingClientRect: () => ({ top: 290 }) } : null };
  assert.deepEqual(await abrir(() => Promise.resolve(), grupos)(), [false, 'letras']);
  assert.equal(grupos.scrollTop, 300);
  assert.match(paleta, /data-grupo=\{g\.id\}/);
  assert.match(folha, /case "gregas":[^:]*paleta = [\s\S]{0,200}tick\(\).then\([^\n]+mostrarGregas\(\)/);
});

test('IA e Ajuda ficam dentro da janela e acima da aba da paleta, mesmo ao redimensionar', () => {
  const menus = ler('Menus');
  const posicionar = new Function(extrair(menus, 'posicionarLista') + ';return posicionarLista')();
  for (const [largura, origem] of [[533, 425], [683, 492], [1024, 492]]) {
    const menu = { style: {}, parentElement: { getBoundingClientRect: () => ({ left: origem, bottom: 48 }) }, offsetWidth: 306 };
    posicionar(menu, largura, 405);
    const x = origem + parseFloat(menu.style.left);
    assert.equal(x, Math.min(origem, largura - 310));
    assert.ok(x >= 0 && x + 306 <= largura && parseFloat(menu.style.maxHeight) <= 357);
  }
  assert.match(menus, /class="lista"[^>]*use:conterLista/);
  assert.match(menus, /\.lista \{[^}]*z-index: 4[1-9];/);
  assert.match(menus, /window\.addEventListener\("resize", ajustar\)/);
});

test('Ctrl+Z, Ctrl+S, Esc e Tab de Constantes não atuam na folha', () => {
  const efeitos = [];
  const teclado = new Function('executar',
    'const mostrarConstantes = true, noPapel = false, aula = false, atalhoDoEvento = e => e.key, editando = () => false,' +
    'document = {activeElement:null}, comandoDoAtalho = k => k; ' + extrair(folha, 'tecla') + extrair(folha, 'teclaAntes') +
    ';return {tecla, teclaAntes}')(id => { efeitos.push(id); return true; });
  for (const key of ['z', 's', 'Escape', 'Tab']) {
    const e = { key, ctrlKey: key.length === 1, preventDefault() {} };
    teclado.tecla(e);
    assert.deepEqual(efeitos, []);
    teclado.teclaAntes(e);
  }
  const quadro = ler('QuadroConstantes');
  assert.match(quadro, /showModal\(\)[\s\S]*pesquisa\.focus\(\)/);
  assert.match(quadro, /oncancel=/);
  assert.match(quadro, /dialogo\.close\(\)/);
  assert.match(extrair(folha, 'saiu'), /mostrarConstantes/);
  assert.match(extrair(folha, 'quadroAberto'), /mostrarConstantes/);
});

test('A barra de rolagem não pode ocupar a lateral da lista a 150%', () => {
  const menus = ler('Menus');
  const doc = { documentElement: { clientWidth: 516, clientHeight: 383 } };
  const win = { innerWidth: 533, innerHeight: 400, addEventListener() {}, removeEventListener() {} };
  class Observador { observe() {} disconnect() {} }
  const conter = new Function('window', 'document', 'ResizeObserver',
    extrair(menus, 'posicionarLista') + extrair(menus, 'conterLista') + ';return conterLista')(win, doc, Observador);
  const lista = { style: {}, offsetWidth: 306, parentElement: { getBoundingClientRect: () => ({ left: 425, bottom: 48 }) } };
  conter(lista).destroy();
  assert.equal(425 + parseFloat(lista.style.left) + 306, 512);
  assert.equal(48 + parseFloat(lista.style.maxHeight), 379);
});

test('Refazer continua disponível quando Desfazer remonta uma fórmula apagada', async () => {
  const { Historico } = await import('../src/folha/historico.ts');
  const { mudarConteudo } = await import('../src/folha/modelo.ts');
  const { reescritaSemEntrada } = await import('../src/folha/agenteAberto.ts');
  const hist = new Historico({ regioes: [{ id: 'g0', conteudo: '1+1=', x: 20 }] });
  const avisar = new Function('hist', 'mudarConteudo', 'reescritaSemEntrada', `
    let folha = hist.atual, editId = null, noPapel = false, absorverAte = 0;
    const trocarSemEntrada = nova => { folha = hist.substituir(nova); };
    const aplicar = (nova, chave) => { folha = hist.fazer(nova, chave); };
    ${extrair(folha, 'mudou')}
    return conteudo => { folha = hist.atual; mudou('g0', conteudo); };
  `)(hist, mudarConteudo, reescritaSemEntrada);
  for (let i = 0; i < 50; i++) {
    hist.fazer({ regioes: [{ ...hist.atual.regioes[0], x: 21 }] });
    hist.fazer({ regioes: [] });
    hist.desfazer();
    // MathField.setLatex avisa até na montagem, mesmo depois da janela de absorção.
    avisar('1+1=');
    assert.equal(hist.podeRefazer(), true, 'a montagem entrou no histórico');
    assert.deepEqual(hist.refazer().regioes, []);
    hist.desfazer();
    avisar('1+1=');
    assert.equal(hist.desfazer().regioes[0].x, 20);
  }
  avisar('2+2=');
  assert.equal(hist.atual.regioes[0].conteudo, '2+2=');
  assert.equal(hist.podeRefazer(), false, 'uma edição de verdade limpa o futuro');
  assert.equal(hist.desfazer().regioes[0].conteudo, '1+1=');
});
