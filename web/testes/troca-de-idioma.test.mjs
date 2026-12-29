// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Exibir → Idioma: o submenu, e a folha que volta depois de a página se carregar de novo (src/folha/trocaDeIdioma.ts). Todos
// os módulos daqui abrem em inglês, com uma janela de mentira, para pegar texto traduzido usado como dado.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

globalThis.__TAURI_INTERNALS__ = { invoke: async (c) => (c === 'idioma_da_tela' ? 'en' : null) };
const { t } = await import('../src/textos.ts');
const menus = await import('../src/menus.ts'), { menusDoNivel } = await import('../src/nivel.ts');
const { escreverVolta, lerVolta, pegarVolta, CHAVE_VOLTA } = await import('../src/folha/trocaDeIdioma.ts');
const { arquivoParaFolha, folhaParaArquivo } = await import('../src/folha/arquivo.ts');
const { tamanhoPagina } = await import('../src/folha/modelo.ts');
const { RECUSAS, atender } = await import('../src/folha/agenteAberto.ts');
const { doMotor } = await import('../src/mensagens.ts');
const { marcaSomenteLeitura } = await import('../src/folha/documento.ts');
const { idiomasDoMenu } = await import('../src/idioma.ts');
delete globalThis.__TAURI_INTERNALS__;
const MOTOR = JSON.parse(readFileSync(new URL('../../idiomas/pt-BR/motor.json', import.meta.url), 'utf8'));
const folha = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

test('o submenu Idioma está nos dois estilos e nos dois níveis, com os nomes das próprias línguas', () => {
  assert.equal(t.idioma, 'en');
  for (const estilo of ['classica', 'profissional']) for (const nivel of ['basico', 'completo']) {
    const m = menusDoNivel(menus.menusDoEstilo(estilo), nivel), sub = m.find((x) => x.nome === 'View').itens.find((i) => i.id === 'idioma');
    assert.equal(sub.rotulo, 'Language');
    assert.deepEqual(sub.submenu.map((i) => [i.id, i.rotulo]), [['idioma_pt-BR', 'Português (Brasil)'], ['idioma_en', 'English'], ['idioma_es', 'Español (experimental)'], ['idioma_zh', '中文 (实验性)'], ['idioma_ru', 'Русский (экспериментально)']]);
    assert.equal(m.some((x) => x.nome === 'AI'), nivel === 'completo', 'o Básico esconde o menu da IA também em inglês');
  }
  assert.equal(menus.idiomaDoComando('idioma_pt-BR'), 'pt-BR');
  for (const x of ['idioma_fr', 'idioma', 'salvar', 'idioma_']) assert.equal(menus.idiomaDoComando(x), null, x);
  assert.deepEqual(idiomasDoMenu().map((i) => i.id), ['pt-BR', 'en', 'es', 'zh', 'ru']);
  assert.match(folha, /\{#if avisoExperimental && !aula\}[\s\S]{0,120}t\('idioma\.experimental'\)/, 'a tradução sem revisão avisa');
});

test('em inglês, o papel do arquivo continua Carta', () => {
  const f = arquivoParaFolha({ papel: 'Carta', regioes: [] });
  assert.deepEqual(tamanhoPagina(f), [215.9, 279.4]);
  assert.equal(folhaParaArquivo(f).papel, 'Carta');
  assert.match(folha, /<option value="Carta">\{t\('folha\.carta'\)\}/);
  assert.doesNotMatch(folha, /<option>\{t\(/, 'opção sem value grava o texto traduzido');
});

test('em inglês, o agente continua lendo em português, e a tela traduz o motor', async () => {
  for (const r of Object.values(RECUSAS)) assert.notEqual(r, '');
  assert.match(RECUSAS.pausado, /professor pausou/);
  const r = await atender({ id: 'x', acao: 'ler', caminho: 'a' }, { estado: () => { throw new Error('x'); } });
  assert.match(r.recusado, /^a janela não conseguiu/);
  assert.match(doMotor('divisão por zero'), /division by zero/i);
});

test('em inglês, o motivo de só abrir para leitura sai do código', () => {
  const resposta = { folha: { somente_leitura: true, motivo_somente_leitura: 'x' }, motivo_partes: [{ codigo: 'main.nada', texto: 'texto do motor' }] };
  assert.equal(marcaSomenteLeitura(resposta), 'Texto do motor.', 'código que o catálogo não tem: o texto do motor');
  const chave = Object.keys(MOTOR).find((k) => MOTOR[k].includes('só para leitura') && MOTOR[k].includes('{versao}'));
  assert.match(marcaSomenteLeitura({ ...resposta, motivo_partes: [{ codigo: chave, texto: 'x', campos: { versao: 2 } }] }), /^This file .*version 2.*read-only/);
});

test('a tecla com nome traduzido abre o que a tabela diz', () => {
  const tecla = menus.atalhoDoEvento({ key: ' ', ctrlKey: true });
  assert.equal(tecla, 'Ctrl+Space');
  assert.equal(menus.atalhoDaFormula(tecla)?.acao.modo, 'tudo');
});

const VOLTA = { doc: 'dabc-000001', nome: 'viga.mcl', alca: { caminho: 'C:\\m\\viga.mcl', nome: 'viga.mcl' }, salva: true, zoom: 1.5, grade: false, rolagem: [0, 340] };
test('o recado de uma página para a outra vai e volta, e se lê uma vez só', () => {
  assert.deepEqual(lerVolta(escreverVolta(VOLTA)), VOLTA);
  assert.deepEqual(lerVolta(escreverVolta({ ...VOLTA, doc: null, alca: null })), { ...VOLTA, doc: null, alca: null });
  assert.equal(lerVolta(escreverVolta({ ...VOLTA, alca: { getFile() {} } })).alca, null, 'a alça do navegador não passa');
  const guarda = new Map([[CHAVE_VOLTA, escreverVolta(VOLTA)]]), s = { getItem: (k) => guarda.get(k) ?? null, removeItem: (k) => guarda.delete(k) };
  assert.deepEqual(pegarVolta(s), VOLTA);
  assert.equal(pegarVolta(s), null);
  assert.equal(pegarVolta(undefined), null);
  assert.equal(pegarVolta({ getItem() { throw new Error('bloqueado'); }, removeItem() {} }), null);
});

test('recado estragado não vale', () => {
  for (const x of [null, '', '{', '[]', '7', '{"nome":3}', JSON.stringify({ ...VOLTA, doc: '../x' }), JSON.stringify({ ...VOLTA, doc: undefined })]) assert.equal(lerVolta(x), null, String(x));
  assert.deepEqual(lerVolta(escreverVolta({ ...VOLTA, presos: [['r1', 'expoente', '+9', 'x'], ['r2', 'outro', '+9', 'x'], ['r3']] })).presos, [['r1', 'expoente', '+9', 'x']]);
  const v = lerVolta(JSON.stringify({ ...VOLTA, zoom: 99, rolagem: 'x', salva: 'sim' }));
  assert.deepEqual([v.zoom, v.rolagem, v.salva], [3, [0, 0], false]);
});

test('a troca guarda a folha antes de recarregar, e a falha não recarrega', () => {
  const f = folha.slice(folha.indexOf('async function trocarIdioma('), folha.indexOf('async function voltarDoIdioma('));
  const ordem = ['aguardarEntrada()', 'gravarRecuperacao(', 'guardarIdioma(id)', 'sessionStorage.setItem(CHAVE_VOLTA', 'location.reload()', '} catch (e)'].map((x) => f.indexOf(x));
  assert.ok(ordem.every((x, i) => x > 0 && (!i || x > ordem[i - 1])), String(ordem));
  assert.match(f, /if \(revisao === rev\) break;/, 'edição no meio do caminho');
  assert.match(folha, /mensagemSalvar : situacao \|\| avisoDoIdioma\}/, 'a conta que termina limpa a situação, e não este aviso');
});

test('enquanto a folha volta da troca, tecla e clique não começam outro documento', async () => {
  const { segurarEntrada, escreverVolta } = await import('../src/folha/trocaDeIdioma.ts');
  const ouvintes = new Map(), janela = { addEventListener: (n, f, c) => { assert.equal(c, true); ouvintes.set(n, f); }, removeEventListener: (n) => ouvintes.delete(n), setTimeout: () => 1, clearTimeout: () => {} };
  segurarEntrada({ getItem: () => null }, janela)(); assert.equal(ouvintes.size, 0, 'sem troca, nada fica parado');
  const soltar = segurarEntrada({ getItem: () => escreverVolta({ doc: null, nome: 'a', alca: null, salva: true, zoom: 1, grade: true, rolagem: [0, 0] }) }, janela);
  let parou = 0; ouvintes.get('keydown')({ preventDefault: () => parou++, stopImmediatePropagation: () => parou++ }); assert.equal(parou, 2);
  soltar(); assert.equal(ouvintes.size, 0);
});
