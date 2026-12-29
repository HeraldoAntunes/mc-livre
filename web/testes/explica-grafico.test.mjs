// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Por que um pedaço do gráfico ficou vazio (src/folha/explicaGrafico.ts). Os dados saíram do motor (apoio/gerar-explica-grafico.py).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { causaCerta } from '../src/folha/explicaGrafico.ts';
import { desenharGrafico, quadroDoGrafico } from '../src/folha/desenhoGrafico.ts';

const G = JSON.parse(fs.readFileSync(new URL('./apoio/explica-grafico.json', import.meta.url), 'utf8'));
const diz = (n) => { const { explicacao: e, embaixo } = quadroDoGrafico(G[n]); return { vazios: e.vazios.map((v) => [v.de, v.ate, v.linhas.slice(1).join(': ')]), tudo: e.tudo?.join(' ') ?? null, cortes: e.cortes.join(), embaixo }; };
const NEG = 'raiz de número negativo';

test('o trecho sem valor, com a beirada exata do domínio e a causa', () => {
  for (const n of ['raiz', 'raiz sem amostra em zero', 'ao contrário']) assert.deepEqual(diz(n), { vazios: [[-4, 0, `de −4 a 0: ${NEG}`]], tudo: null, cortes: '', embaixo: '' }, n);
  assert.deepEqual(diz('milímetro').vazios, [[-4, 0, `de −4 a 0 mm: ${NEG}`]]); // a beirada vem em metros do motor
  assert.deepEqual(diz('função da folha').vazios, [[-4, 1, 'de −4 a 1']]); // sem causa: ela está dentro da função da pessoa
});

test('o que não cabe no vazio vai para baixo do eixo', () => {
  assert.equal(diz('raiz no meio').embaixo, `sem valor de −1 a 1: ${NEG}`);
  assert.match(diz('arco seno').embaixo, /^sem valor de −2 a −1; sem valor de 1 a 2: arco seno/);
  assert.equal(diz('vazio estreito').embaixo, `sem valor de −0,5 a 0: ${NEG}`);
});

test('gráfico todo vazio, escala log e limites', () => {
  assert.match(diz('raiz toda vazia').tudo, /nenhum ponto deste intervalo: raiz de número negativo/);
  assert.equal(diz('sem valor nenhum').tudo, 'A conta não tem valor real em nenhum ponto deste intervalo.');
  assert.match(diz('escala log').vazios[0][2], /número maior que zero/);
  assert.match(diz('log toda vazia').tudo, /escala log/);
  assert.match(diz('fora do quadro').tudo, /fora do quadro\. Confira y mín\., y máx\./);
  assert.equal(diz('cortada').cortes, 'y máx. 20');
  assert.equal(diz('atravessa').tudo, null); // nenhuma amostra dentro, mas a curva passa pelo quadro
  assert.match(diz('nome desconhecido').tudo, /Veja o aviso/);
});

test('onde não há o que explicar, nada muda', () => {
  for (const n of ['inteira', 'polo', 'duas curvas', 'incerta', 'paramétrica']) {
    assert.deepEqual(diz(n), { vazios: [], tudo: null, cortes: '', embaixo: '' }, n);
    assert.ok(!desenharGrafico(G[n]).includes('class="porque"'), n);
  }
  assert.deepEqual(diz('duas vazias').vazios.map((v) => v[2]), ['de −4 a 0']); // duas causas: não escolhe uma
});

test('a causa só é dita quando é a única possível', () => {
  for (const [t, c] of [['sqrt(x)', NEG], ['2*sqrt(x^2-1)+3', NEG], ['raiz(4-x)*sen(x)', NEG], ['ln(x)+log(x+1)', 'logaritmo só de número maior que zero']]) assert.equal(causaCerta(t, 'x'), c, t);
  for (const t of ['sqrt(x)/a', 'a*sqrt(x)', 'sqrt(x)+ln(x)', '1/x', 'f(x)', 'x^0,5', 'x^(-1)', 'sqrt(x)*i', 'se(x<0; 1; sqrt(x))', 'x(2)', 'x^2', 'tan(sqrt(x))', 'v_[1]*sqrt(x)']) assert.equal(causaCerta(t, 'x'), null, t);
});

test('o texto entra escapado, não encosta na legenda e sai do papel com as mensagens', () => {
  const svg = desenharGrafico({ ...G.cortada, series: [{ ...G.cortada.series[0], nome: '<b>' }] });
  assert.ok(!svg.includes('<b>'));
  const css = fs.readFileSync(new URL('../src/global.css', import.meta.url), 'utf8');
  assert.match(css, /papel-importantes \.regiao \.grafico \.porque, html\.papel-sem-mensagens \.regiao \.grafico \.porque \{ display: none; \}/);
});

test('a integral que não existe: o motivo vem do motor, mesmo com a continuidade incerta', () => {
  const x = [-2, -1, 0, 1, 2, 3], y = [1, null, null, null, 2, 3], base = { escala_x: 'linear', escala_y: 'linear' };
  const motivos = { 1: 'a integral não existe', 2: 'a integral não existe', 3: 'a integral não existe' };
  const s = { nome: 'integral(1/(x+t); x; 0; 1)', tipo: 'funcao', x, y, modo: 'linha', tracado: { trechos: [[0, 0], [4, 4], [5, 5]], incerto: true, indefinidos: [1, 2, 3] } };
  const vazios = (serie) => quadroDoGrafico({ ...base, series: [serie] }).explicacao.vazios.map((v) => v.linhas.join(': '));
  assert.deepEqual(vazios({ ...s, motivos }), ['sem valor: de perto de −1 a perto de 1: a integral não existe']);
  assert.deepEqual(vazios(s), []); // sem o motivo, a curva incerta segue só com o aviso
  assert.deepEqual(vazios({ ...s, motivos: { ...motivos, 3: 'a integral não se confirma' } }), []);
});

test('o aviso da onda rápida sai pelo código e cabe na largura do gráfico', async () => {
  const { desenharGrafico } = await import('../src/folha/desenhoGrafico.ts');
  const texto = 'Onda rápida demais. O desenho pode enganar. Use pontos: 1000.';
  const serie = { nome: 'y', tipo: 'funcao', modo: 'linha', x: [0, 1, 2], y: [0, 1, 0], tracado: { trechos: [[0, 2]], aviso: 'outro texto', aviso_partes: [{ codigo: 'dominio_grafico.onda_rapida', texto, campos: { falta: 1000 } }] } };
  const d = { tipo: 'grafico', titulo: '', escala_x: 'linear', escala_y: 'linear', series: [serie], avisos: [], nome_x: 't', unidade_x: '', unidade_y: '', grade: true };
  const linha = (largura) => new RegExp(`<text[^>]*>${texto}</text>`).exec(desenharGrafico(d, largura, 320))[0];
  assert.doesNotMatch(linha(480), /font-size/);
  assert.ok(Number(/font-size="([\d.]+)"/.exec(linha(300))[1]) < 9);
});
