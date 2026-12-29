// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Campos do aluno e a trava da folha (src/folha/campos.ts). O que o motor faz com o campo está em motor/tests/test_campos.py.
import test from 'node:test';
import assert from 'node:assert/strict';
import { partes, juntar, campoDaRegiao, marcarCampo, escolher, conferirLista, lerLista, escreverLista, folhaTrancada, comTrava, soMudaCampos,
  campoSeguinte, porNoCampo, comUnidadeDentro, unidadeEmTexto, PARADOS_NA_TRAVA, VAZIO } from '../src/folha/campos.ts';
import { criarRegiao, mudarConteudo, apagar, mover, ordemDeCalculo, mudarLegenda, mudarTipo, criarSecao } from '../src/folha/modelo.ts';
import { folhaNova, alternarDesligada, comOpcoesDaFolha, comOpcoesDaRegiao, opcoesDoPedido } from '../src/folha/numeros.ts';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';
import { CATALOGO } from '../src/menus.ts';

const KG = '\\left\\lbrack \\mathrm{kg}\\right\\rbrack ';
const OPS = [{ nome: 'aço', valor: '7850', unidade: 'kg/m^3' }, { nome: 'alumínio', valor: '2700,5', unidade: 'kg/m^3' }];
function base() {
  let f = folhaNova(), m, d, r;
  [f, m] = criarRegiao(f, 'formula', 1, 20, 20, 'm:=2' + KG);
  [f, d] = criarRegiao(f, 'formula', 1, 20, 40, '\\rho:=1');
  [f, r] = criarRegiao(f, 'formula', 1, 20, 60, 'm/\\rho=');
  f = marcarCampo(f, m, { tipo: 'livre', opcoes: [] }, false);
  f = marcarCampo(f, d, { tipo: 'lista', opcoes: OPS }, true);
  return { f, m, d, r };
}

test('as partes da definição; o que não é definição de um nome não serve de campo', () => {
  assert.deepEqual(partes('m:=2' + KG), { nome: 'm:=', valor: '2', unidade: KG });
  assert.deepEqual(partes(`m_{max}:=${VAZIO}${KG}`), { nome: 'm_{max}:=', valor: '', unidade: KG });
  assert.deepEqual(partes(`x:=2${KG}+3${KG}`), { nome: 'x:=', valor: `2${KG}+3${KG}`.trim(), unidade: '' });
  assert.equal(partes('v:=\\begin{bmatrix}1\\\\2\\end{bmatrix}').unidade, '');
  assert.equal(partes('y:=v_{\\left\\lbrack 1\\right\\rbrack}').unidade, '');
  for (const t of ['x=', 'f\\left(x\\right):=2', 'v_{\\left\\lbrack 1\\right\\rbrack}:=2', 'x^2\\to', 'f:=x\\to', ':=2']) assert.equal(partes(t), null, t);
  assert.equal(juntar(partes('m:=2' + KG), ' '), `m:=${VAZIO}${KG}`);
});

test('marcar, deixar em branco, escolher na lista e desmarcar', () => {
  const { f, m, d } = base();
  assert.equal(f.regioes[0].conteudo, 'm:=2' + KG);
  assert.equal(marcarCampo(f, m, { tipo: 'livre', opcoes: [] }, true).regioes[0].conteudo, `m:=${VAZIO}${KG}`);
  assert.equal(f.regioes[1].conteudo, `\\rho:=${VAZIO}`);
  assert.equal(campoDaRegiao(f, d).escolha, null);
  const g = escolher(f, d, 'alumínio');
  assert.equal(g.regioes[1].conteudo, '\\rho:=2700{,}5\\left\\lbrack \\mathrm{kg/m^3}\\right\\rbrack ');
  assert.equal(campoDaRegiao(g, d).escolha, 'alumínio');
  assert.equal(escolher(g, d, null).regioes[1].conteudo, `\\rho:=${VAZIO}`);
  const volta = arquivoParaFolha(JSON.parse(JSON.stringify(folhaParaArquivo(g))));
  assert.deepEqual(campoDaRegiao(volta, d), campoDaRegiao(g, d));
  assert.equal(campoDaRegiao(marcarCampo(g, d, null, false), d), null);
  assert.deepEqual(opcoesDoPedido(g, d), { campo: 'lista', opcoes: 'aço = 7850 [kg/m^3] | alumínio = 2700,5 [kg/m^3]', escolha: 'alumínio' }); // o motor confere
  assert.deepEqual(opcoesDoPedido(g, m), { campo: 'livre' });
  for (const t of [`\\text{''falta preencher''}\\cdot1`, '\\text{"falta preencher"}\\cdot 1', '\\text{“falta preencher”}\\times 1']) assert.equal(partes('m:=' + t).valor, '', t); // MathLive e motor
  for (const t of ['\\text{"falta preencher"}', '\\text{"falta preencher"}\\cdot 2']) assert.notEqual(partes('m:=' + t).valor, '');
});

test('a lista: nome, número e unidade; número de duas leituras é recusado', () => {
  assert.deepEqual(lerLista(escreverLista(OPS)), OPS);
  const um = (valor, nome = 'a', unidade = '') => conferirLista([{ nome, valor, unidade }, { nome: 'z', valor: '1', unidade: '' }]);
  assert.equal(um('2.5').opcoes[0].valor, '2,5');
  assert.equal(um('-1,5e-3', 'a', '[kPa]').opcoes[0].unidade, 'kPa');
  assert.match(um('1.234').erro, /duas leituras/);
  assert.match(um('abc').erro, /Opção 1: "abc" é texto/);
  assert.match(um('').erro, /falta o valor/);
  assert.match(um('2', '').erro, /falta o nome/);
  assert.match(um('2', 'z').erro, /já está na lista/);
  assert.match(um('2', 'a|b').erro, /não pode ter/);
  assert.match(conferirLista([OPS[0]]).erro, /ao menos duas/);
  assert.equal(conferirLista([...OPS, { nome: '', valor: '', unidade: '' }]).erro, null);
});

test('trancada: o campo muda, e nada mais', () => {
  const { f, m, d, r } = base(), t = comTrava(f, true);
  assert.ok(folhaTrancada(t) && !folhaTrancada(f) && !folhaTrancada(comTrava(t, false)));
  assert.ok(soMudaCampos(t, mudarConteudo(t, m, 'm:=37' + KG)));
  assert.ok(soMudaCampos(t, mudarConteudo(t, m, `m:=${VAZIO}${KG}`)));
  const g = escolher(t, d, 'aço');
  assert.ok(soMudaCampos(t, g) && soMudaCampos(g, escolher(g, d, 'alumínio')) && soMudaCampos(g, escolher(g, d, null)));
  const nao = {
    'outro nome no campo': mudarConteudo(t, m, 'n:=37' + KG), 'outra unidade': mudarConteudo(t, m, 'm:=37'), 'campo vira conta': mudarConteudo(t, m, 'm='),
    'valor fora da lista': mudarConteudo(t, d, '\\rho:=5'), 'fórmula comum': mudarConteudo(t, r, 'm='), apagar: apagar(t, [m]), mover: mover(t, [m], 20, 0),
    criar: criarRegiao(t, 'formula', 1, 100, 100, 'x:=1')[0], legenda: mudarLegenda(t, m, 'oi'), tipo: mudarTipo(t, m, 'texto', 'oi'), seção: criarSecao(t, [m], [1, 20, 20])[0],
    desligar: alternarDesligada(t, r), 'casas da folha': comOpcoesDaFolha(t, { casas: 2, notacao: 'fixa' }), 'casas do campo': comOpcoesDaRegiao(t, m, { casas: 2, notacao: 'fixa' }),
    papel: { ...t, papel: 'Carta' }, título: { ...t, titulo: 'x' }, trava: comTrava(t, false), 'mudar a lista': marcarCampo(t, d, { tipo: 'lista', opcoes: OPS.slice(0, 1) }, true),
    desmarcar: marcarCampo(t, m, null, false), 'escolha sem mudar o valor': { ...g, regioes: t.regioes, extras: g.extras } === t ? null : apagar(g, [r]),
  };
  for (const [nome, depois] of Object.entries(nao)) assert.ok(!soMudaCampos(t, depois), nome);
});

test('campo sem unidade: o aluno escreve a unidade dele', () => {
  let [f, id] = criarRegiao(folhaNova(), 'formula', 1, 20, 20, 'F:=1');
  f = marcarCampo(f, id, { tipo: 'livre', opcoes: [] }, true);
  assert.ok(soMudaCampos(f, mudarConteudo(f, id, 'F:=12\\left\\lbrack \\mathrm{N}\\right\\rbrack ')));
});

test('unidade escrita no campo que já tem unidade: sem número, com o motivo, e a unidade da fórmula fica', () => {
  const p = partes('m:=250' + KG), g = (t) => `${t}\\left\\lbrack \\mathrm{g}\\right\\rbrack`;
  for (const t of [g('250'), g('5\\:'), '250\\:\\left\\lbrack g\\right\\rbrack', '250 [g]', '250\\lbrack g', g('2+3'), '250' + KG]) {
    const r = porNoCampo(p, t);
    assert.equal(r.conteudo, `m:=${VAZIO}${KG}`, t);
    assert.equal(r.motivo, 'escreva só o número; a unidade aqui é kg', t);
  }
  for (const t of ['3:=4', '3\\to']) assert.match(porNoCampo(partes('m:=2'), t).motivo, /só o valor/, t);
  for (const t of ['250', '10^{2}', '50\\%', '\\frac{1}{2}', '-3']) assert.deepEqual(porNoCampo(p, t), { conteudo: 'm:=' + t + KG, motivo: null }, t);
  for (const [t, v] of [['2+3', '\\left(2+3\\right)'], ['6/2', '\\left(6/2\\right)'], ['6\\div 2', '\\left(6\\div 2\\right)'], ['\\left(6/2\\right)', '\\left(6/2\\right)'], ['\\frac{6/2}{3}', '\\frac{6/2}{3}']]) {
    assert.equal(porNoCampo(p, t).conteudo, 'm:=' + v + KG, t); // 6/2 [kg] colado é 3 kg, e não 6/(2 kg)
  }
  assert.equal(porNoCampo(partes('m:=2'), '6/2').conteudo, 'm:=6/2');
  assert.deepEqual(porNoCampo(p, ''), { conteudo: `m:=${VAZIO}${KG}`, motivo: null });
});

test('no campo sem unidade na fórmula, a do aluno entra letra por letra e pode ser trocada', () => {
  let c = `m:=${VAZIO}`;
  for (const t of ['2', '2\\left\\lbrack k\\right\\rbrack', '2\\left\\lbrack kg\\right\\rbrack', '2\\left\\lbrack g\\right\\rbrack', '3']) {
    const r = porNoCampo(comUnidadeDentro(partes(c)), t);
    assert.deepEqual(r, { conteudo: 'm:=' + t, motivo: null });
    c = r.conteudo;
    assert.equal(comUnidadeDentro(partes(c)).valor, t);
  }
  assert.equal(porNoCampo(comUnidadeDentro(partes('m:=2' + KG)), '').conteudo, `m:=${VAZIO}`);
});

test('a unidade da fórmula, como o aviso a escreve', () => {
  const u = (t) => unidadeEmTexto(`\\left\\lbrack ${t}\\right\\rbrack `);
  assert.equal(u('\\mathrm{kg/m^3}'), 'kg/m^3');
  assert.equal(u('\\frac{\\mathrm{m}}{\\mathrm{s}^{2}}'), 'm/s^2');
  assert.equal(u('\\mathrm{k\\Omega }'), 'kΩ');
  assert.equal(u('\\mathrm{N\\cdot m}'), 'N·m');
  assert.match(porNoCampo({ nome: 'm:=', valor: '2', unidade: '\\left\\lbrack \\sqrt{\\mathrm{m}}\\right\\rbrack ' }, '2[g]').motivo, /já está na fórmula/);
});

test('Enter vai ao campo seguinte; os comandos parados existem no catálogo', () => {
  let { f, m, d, r } = base(), z;
  [f, z] = criarRegiao(f, 'formula', 1, 20, 80, 'z:=1');
  f = marcarCampo(f, z, { tipo: 'livre', opcoes: [] }, true);
  assert.equal(campoSeguinte(f, ordemDeCalculo(f.regioes), m), z);
  assert.equal(campoSeguinte(f, ordemDeCalculo(f.regioes), z), null);
  for (const id of PARADOS_NA_TRAVA) assert.ok(CATALOGO[id] || id === 'inserir_grafico3d', id);
});

test('a conta no campo entra inteira antes da unidade', () => {
  const por = (u, v) => porNoCampo(partes(`T:=1\\left\\lbrack ${u}\\right\\rbrack `), v).conteudo.slice(3).replace(/\\left\\lbrack.*/, '');
  for (const v of ['2\\cdot 3', '2+3', '2\\left(3\\right)', '2a', '25\\pm1', '6/2']) assert.equal(por('°C', v), `\\left(${v}\\right)`, v); // 2·3 [°C] era 2 × 3 °C, 552,3 K
  for (const v of ['2+3', '20-5', '25\\pm1', '6/2']) assert.equal(por('kg', v), `\\left(${v}\\right)`, v);
  for (const v of ['5', '-5', '1{,}5', '\\frac{6}{2}', '-\\frac{1}{2}', '2^{3}', 'a', '\\left(2\\cdot 3\\right)']) assert.equal(por('°C', v), v, v);
  for (const v of ['2\\cdot 3', '1{,}5e-1', '50\\%']) assert.equal(por('kg', v), v, v);
});
