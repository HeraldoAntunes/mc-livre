// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// telas de Ajuda (src/ajuda.ts), sem janela. A lista de verdade vem do motor (pedido `ajuda`,
// conferido em motor/tests/test_catalogo.py e em janela/src/motor.rs); aqui, dados sintéticos no mesmo formato.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { markdownSimples, indiceDoGuia, gruposDeFuncoes, filtrarFuncoes, unidadesPorDimensao, prefixos, ancora } from '../src/ajuda.ts';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..', '..');

const FUNCOES = { grupos: {
  'trigonométricas': [{ nome: 'sin', argumentos: 'x', apelidos: ['sen'], exemplo: 'sin(30°) = 0,5' }, { nome: 'cos', argumentos: 'x', apelidos: [] }],
  'inteiros e combinatória': [{ nome: 'gcd', argumentos: 'a; b', apelidos: ['mdc'], exemplo: 'mdc(12; 18) = 6' }],
  'cálculo numérico': [{ nome: 'derivada', uso: 'derivada(expressão; x; x0)', exemplo: 'derivada(x^3; x; 2) = 12' }],
  'vazio': [],
}, regras: 'argumentos separados por ;' };
const UNIDADES = { unidades: [
  { nome: 'm', dimensao: 'm', aceita_prefixo: true }, { nome: 'ft', dimensao: 'm', aceita_prefixo: false },
  { nome: 'g', dimensao: 'kg', aceita_prefixo: true }, { nome: 'Ω', dimensao: 'ohm', aceita_prefixo: true },
], prefixos: { m: '1/1000', k: '1000', M: '1000000', 'μ': '1/1000000' } };

test('funções por grupo, com uso montado dos argumentos', () => {
  const g = gruposDeFuncoes(FUNCOES);
  assert.deepEqual(g.map((x) => x.grupo), ['trigonométricas', 'inteiros e combinatória', 'cálculo numérico']);
  assert.equal(g[0].funcoes[0].uso, 'sin(x)');
  assert.equal(g[2].funcoes[0].uso, 'derivada(expressão; x; x0)');
  assert.deepEqual(gruposDeFuncoes(null), []);
});

test('busca sem acento e pelos apelidos', () => {
  const g = gruposDeFuncoes(FUNCOES);
  assert.deepEqual(filtrarFuncoes(g, 'mdc').flatMap((x) => x.funcoes.map((f) => f.nome)), ['gcd']);
  assert.deepEqual(filtrarFuncoes(g, 'SEN').flatMap((x) => x.funcoes.map((f) => f.nome)), ['sin']);
  assert.deepEqual(filtrarFuncoes(g, 'calculo').map((x) => x.grupo), ['cálculo numérico'], 'nome do grupo sem acento');
  assert.equal(filtrarFuncoes(g, '').length, 3);
  assert.deepEqual(filtrarFuncoes(g, 'zzz'), []);
});

test('unidades por grandeza, com busca, e prefixos do maior para o menor', () => {
  assert.deepEqual(unidadesPorDimensao(UNIDADES).map((g) => [g.dimensao, g.unidades.map((u) => u.nome)]),
    [['m', ['m', 'ft']], ['kg', ['g']], ['ohm', ['Ω']]]);
  assert.deepEqual(unidadesPorDimensao(UNIDADES, 'OHM').map((g) => g.dimensao), ['ohm']);
  assert.deepEqual(prefixos(UNIDADES).map((p) => p.simbolo), ['M', 'k', 'm', 'μ']);
});

test('guia: markdown simples e seguro', () => {
  const html = markdownSimples('<!-- x -->\n# Guia\n\n> em construção\n\n## A folha\n\nTexto **forte** e `código` <script>alert(1)</script>.\n\n- um\n  continua\n- dois\n\n| a | b |\n|---|---|\n| 1 | 2 |\n');
  assert.ok(!html.includes('<script'), 'HTML de fora não passa');
  assert.ok(html.includes('&lt;script&gt;'));
  assert.ok(!html.includes('<!--'));
  assert.match(html, /<h2 id="g-guia">Guia<\/h2>/);
  assert.match(html, /<h3 id="g-a-folha">A folha<\/h3>/);
  assert.match(html, /<b>forte<\/b>/);
  assert.match(html, /<code>código<\/code>/);
  assert.match(html, /<li>um continua<\/li><li>|<li>um continua<\/li>\n<li>dois<\/li>/);
  assert.match(html, /<table><thead><tr><th>a<\/th><th>b<\/th><\/tr><\/thead><tbody><tr><td>1<\/td><td>2<\/td><\/tr><\/tbody><\/table>/);
  assert.match(html, /<blockquote>em construção<\/blockquote>/);
  assert.equal(ancora('Números e arredondamento'), 'g-numeros-e-arredondamento');
});

test('guia: o docs/GUIA-DE-USO.md do projeto abre inteiro, com índice', () => {
  const guia = readFileSync(join(raiz, 'docs', 'GUIA-DE-USO.md'), 'utf8');
  const html = markdownSimples(guia);
  const indice = indiceDoGuia(guia);
  assert.ok(indice.length >= 3);
  for (const s of indice) assert.ok(html.includes(`id="${s.id}"`), s.titulo);
  assert.ok(!/<(script|img|a |iframe)/i.test(html));
  // prova no PC: o guia que o usuário abre não diz mais que está em construção
  assert.ok(!/em constru/i.test(guia), 'o guia ainda diz "em construção"');
});

test('Barras verticais das quatro fórmulas do guia ficam dentro das células', () => {
  const guia = readFileSync(join(raiz, 'docs', 'GUIA-DE-USO.md'), 'utf8');
  const linhas = markdownSimples(guia).match(/<tr>.*?<\/tr>/g);
  for (const [fn, n] of [['resolverlin([2', 3], ['resolver([x + y', 3], ['raizes(x^2', 3], ['regressao(x; y)', 2]]) {
    const linha = linhas.find(l => l.includes(fn));
    assert.ok(linha, fn);
    assert.equal(linha.match(/<td>/g).length, n, fn);
    assert.ok(linha.includes(' | ') && !linha.includes('\\|'), fn);
  }
});

test('Os caminhos da Ajuda correspondem aos comandos da Clássica e da Profissional', async () => {
  const { menusDoEstilo } = await import('../src/menus.ts');
  const guia = readFileSync(join(raiz, 'docs', 'GUIA-DE-USO.md'), 'utf8').replace(/\s+/g, ' ');
  for (const estilo of ['classica', 'profissional']) {
    const menus = menusDoEstilo(estilo);
    for (const id of ['desligar_regiao', 'mostrar_substituicao', 'casas', 'simbolico']) {
      const menu = menus.find(m => m.itens.some(i => i.id === id));
      const item = menu.itens.find(i => i.id === id);
      const caminho = menu.nome + ' → ' + item.rotulo;
      assert.ok(guia.includes(caminho), caminho);
    }
  }
  assert.doesNotMatch(guia, /\*\*A barra\*\* mostra só ícones/);
});
