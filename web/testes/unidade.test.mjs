// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A unidade escrita em texto vale o mesmo que digitada na fórmula (src/unidade.ts), em cada entrada da tela. apoio/unidade-da-tela.json guarda o que cada uma manda ao
// motor, e motor/tests/test_unidade_da_tela.py confere o valor. A digitação tecla por tecla está em teclas-formula.test.mjs e, no programa montado, em apoio/unidade-no-navegador.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { comoSeDigita, unidadesDaConta, unidadesDoGrafico } from '../src/unidade.ts';
import { colagemNaFormula } from '../src/colagem.ts';
import { cru } from '../src/folha/textoCru.ts';
import { conferirLista, escreverLista } from '../src/folha/campos.ts';
import { lerTabela, montarSaida, unidadeLatex } from '../src/folha/tabelaDados.ts';

const CATALOGO = new Set('A V W N m s g K °C °F Pa J Hz h min L rad C F S Ω mol % cal kgf in ft'.split(' '));
const tabela = (texto, unidade) => { const l = lerTabela(texto, {}, [], CATALOGO); return montarSaida(l, { como: 'vetores', colunas: l.colunas.map((c) => ({ usar: c.usar, nome: c.nome, unidade: unidade ?? c.unidade })) }).formulas.at(-1); };

/** O que cada entrada da tela manda ao motor para 0,8 da unidade `u`. */
export const entradas = (u) => {
  const lista = conferirLista([{ nome: 'a', valor: '0,8', unidade: u }, { nome: 'b', valor: '0,6', unidade: u }]).opcoes;
  return {
    'colar na fórmula': colagemNaFormula(`0,8 [${u}]`), 'colar a unidade do resultado': `x=${colagemNaFormula(`[${u}]`)}`, 'campo de letras': cru(unidadesDaConta(`0,8 [${u}]`)),
    'título da tabela': tabela(`k (${u})\n0,8\n0,6`).latex, 'unidade escrita no quadro': tabela('k\n0,8\n0,6', u).latex, 'unidade na célula': tabela(`T;k\n20;0,8 ${u}\n30;0,6 ${u}`).latex,
    'lista do campo': `k:=0{,}8${unidadeLatex(lista[0].unidade)}`, 'opções da lista': escreverLista(lista), 'linha do gráfico': unidadesDoGrafico(`variavel: x\nde: 0\nate: 1\npontos: 2\ncurva: 0,8 [${u}]*x\nunidade_y: ${u}`, ''),
  };
};

test('o que cada entrada manda ao motor', () => {
  const guardado = JSON.parse(readFileSync(new URL('apoio/unidade-da-tela.json', import.meta.url), 'utf8'));
  assert.ok(Object.keys(guardado).length >= 9);
  for (const [u, e] of Object.entries(guardado)) assert.deepEqual(entradas(u), e, u);
});

test('o que não tem produto depois da barra volta igual, e índice e vetor não são unidade', () => {
  for (const u of ['m/s', 'J/kg/K', 'W/(m·K)', 'kN·m', '1/K']) assert.equal(comoSeDigita(u), u);
  assert.equal(comoSeDigita('kg/m³'), 'kg/m^3');
  for (const c of ['v_[1/2*4]', '[1/2*x; 3]', '[1/2*4]', 'x/2*3']) assert.equal(unidadesDaConta(c), c);
});

test('a linha do gráfico que já estava na folha não muda de leitura; a que a pessoa escreve, sim', () => {
  const velha = 'curva: 1 [W/m*K]*x\nunidade_y: W/m*K';
  assert.equal(unidadesDoGrafico(velha, velha), velha);
  assert.equal(unidadesDoGrafico(`${velha}\ncurva: 2 [W/m·K]*x\nnome: k [W/m·K]`, velha), `${velha}\ncurva: 2 [W/(m*K)]*x\nnome: k [W/m·K]`);
});

test('algarismo depois da unidade no título é expoente; o nome da amostra não vira unidade', () => {
  const lida = (t) => { const l = lerTabela(`${t}\n1,5\n1,6`, {}, [], CATALOGO); return [l.colunas[0].unidade, l.avisos.length]; };
  for (const [t, u] of [['A (m2)', 'm^2'], ['V (cm3)', 'cm^3'], ['Q (m3/h)', 'm^3/h'], ['p (kgf/cm2)', 'kgf/cm^2'], ['a (m/s2)', 'm/s^2'], ['s (W/m2·K4)', 'W/(m^2*K^4)']]) assert.deepEqual(lida(t), [u, 0], t);
  assert.deepEqual(lida('Amostra (A2)'), ['', 1]);
});

test('a unidade que muda de leitura porque a pessoa mexeu na linha é dita, com a escrita da leitura de antes', async () => {
  const { unidadeRelida, barraDaUnidade } = await import('../src/unidade.ts');
  const antes = 'variavel: x\nde: 0\nate: 1\ncurva: 5 [W/m*K]*x\ncurva: 2 [J/kg]*x';
  assert.deepEqual(unidadeRelida(antes + '*1', antes), null, 'a outra linha não tem produto depois da barra');
  assert.deepEqual(unidadeRelida(antes.replace(']*x\n', ']*x*2\n'), antes), { escrita: 'W/m*K', agora: 'W/(m*K)', antes: '(W/m)*K' });
  assert.equal(unidadeRelida(antes, antes), null);
  assert.equal(unidadeRelida(antes + '\ncurva: 3 [N/m*s]*x', antes), null, 'a unidade nova não estava na folha: nada mudou de leitura');
  assert.equal(unidadeRelida(antes.replace('[W/m*K]*x', '[(W/m)*K]*x'), antes), null);
  assert.deepEqual(unidadeRelida('unidade_y: J/kg/s*K ', 'unidade_y: J/kg/s*K'), { escrita: 'J/kg/s*K', agora: 'J/(kg*s*K)', antes: '(J/kg/s)*K' });
  for (const u of ['(W/m)*K', '(J/kg/s)*K']) assert.equal(barraDaUnidade(u), u);
  assert.equal(unidadeRelida('rotulo_x: [W/m*K] b', 'rotulo_x: [W/m*K]'), null);
});
