// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// As fórmulas do ajuste que a folha recebe. A conta delas no motor está em motor/tests/test_ajuste_na_folha.py, que lê o LaTeX daqui.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { MODELOS, conferirAjuste, regioesDoAjuste, inserirAjuste } from '../src/folha/ajusteNaFolha.ts';
import { inserirDados } from '../src/folha/dadosNaFolha.ts';
import { lerTabela, montarSaida } from '../src/folha/tabelaDados.ts';
import { novaFolha, ordemDeCalculo } from '../src/folha/modelo.ts';

const serie = (nome, valores, unidade = '', titulo = '') => ({ nome, unidade, titulo, valores });
const T = serie('t', ['0', '0,5', '1', '1,5'], 's', 'Tempo (s)'), V = serie('V_out', ['8', '4,1', '2', '1,01'], 'mV', 'Tensão de saída (mV)');

test('recusa com motivo: poucos x, y que não serve para a exponencial, a mesma coluna', () => {
  assert.match(conferirAjuste('parabola', serie('x', ['1', '1', '2,0', '2']), V).recusa, /ao menos 3 valores diferentes de x; aqui há 2/);
  assert.match(conferirAjuste('reta', serie('x', ['1', '1,0']), V).recusa, /ao menos 2/);
  assert.match(conferirAjuste('exponencial', T, serie('y', ['1', '-2', '3', '4'])).recusa, /o 2º valor de y é -2/);
  assert.match(conferirAjuste('exponencial', T, serie('y', ['1', '2', '0', '4'])).recusa, /o 3º valor de y é 0/);
  assert.match(conferirAjuste('reta', T, T).recusa, /colunas diferentes/);
  assert.deepEqual(conferirAjuste('exponencial', T, V), { recusa: null, aviso: null });
  assert.match(conferirAjuste('parabola', serie('x', ['1', '2', '3']), serie('y', ['1', '5', '2'])).aviso, /R² = 1 não diz/);
});

test('coeficientes, função e gráfico, com nomes que a folha ainda não usa', () => {
  let [f] = inserirDados(novaFolha(), [1, 20, 20], montarSaida(...(() => { const l = lerTabela('t (s);V_out (mV)\n0;8\n0,5;4,1\n1;2\n1,5;1,01'); return [l, { como: 'vetores', colunas: l.colunas }]; })()).formulas);
  const r = regioesDoAjuste(f, 'exponencial', T, V);
  assert.equal(r[0].conteudo, 'ajuste_{Vout}:=\\operatorname{ajusteexp}\\left(t;V_{out}\\right)');
  assert.deepEqual(r.map((q) => q.tipo), ['formula', 'formula', 'formula', 'formula', 'formula', 'grafico']);
  assert.match(r.at(-1).conteudo, /pontos: t; V_out\nnome: dados/);
  assert.match(r.at(-1).conteudo, /rotulo_x: Tempo\nrotulo_y: Tensão de saída$/);
  const [g, ids] = inserirAjuste(f, r, f.regioes.map((q) => q.id));
  assert.deepEqual(ordemDeCalculo(g.regioes).slice(2).map((q) => q.id), ids);
  assert.ok(g.regioes.every((q) => q.y + q.h <= 297 - 15 + 0.01));
  assert.match(regioesDoAjuste(g, 'reta', T, V)[0].conteudo, /^ajuste_\{Vout2\}/); // o segundo ajuste não apaga o primeiro
  assert.match(regioesDoAjuste(g, 'reta', T, V)[4].conteudo, /^f_\{Vout2\}/);
});

test('o arquivo que o motor confere está em dia', () => {
  const casos = MODELOS.map((m) => ({ modelo: m.id, regioes: regioesDoAjuste(novaFolha(), m.id, T, V).map(({ tipo, conteudo }) => ({ tipo, conteudo })) }));
  const arquivo = new URL('./apoio/ajuste-na-folha.json', import.meta.url);
  if (process.env.GRAVAR) fs.writeFileSync(arquivo, JSON.stringify(casos, null, 1) + '\n');
  assert.deepEqual(JSON.parse(fs.readFileSync(arquivo, 'utf8')), casos);
});
