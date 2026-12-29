// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Terceira auditoria externa, achados 1 e 2 (perda de edição ao abrir e ao trocar de documento), com a ordem das
// respostas controlada. As funções de abrir, salvar e trocar saem do próprio Folha.svelte (pelo nome, não pela
// linha) e rodam aqui com o histórico, a fila de recuperação, o leitor de arquivo e o gravador do projeto. Só o disco,
// a caixa de arquivo e a conversão pelo motor são simulados, cada um com uma trava que o teste solta na hora certa.
// O relógio da cópia de recuperação é o de verdade (ESPERA_RECUPERACAO_MS).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { stripTypeScriptTypes } from 'node:module';
import { Historico } from '../src/folha/historico.ts';
import { respeitarQuebras, mesmaFolha } from '../src/folha/modelo.ts';
import { converterNaAbertura } from '../src/textoLivre.ts';
import { folhaNova } from '../src/folha/numeros.ts';
import { arquivoParaFolha, folhaParaArquivo } from '../src/folha/arquivo.ts';
import { lerDa as lerReal, gravarNa as gravarReal } from '../src/folha/caixaArquivo.ts';
import { novoDocId, marcaSomenteLeitura, Recuperacao, ESPERA_RECUPERACAO_MS } from '../src/folha/documento.ts';
// as funções da Folha.svelte rodam aqui sem a tela: não há campo aberto a confirmar (confirmar.ts)
globalThis.confirmarEdicao = () => {};

const fonteSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

/** `[async ]function nome(...) {...}` inteira, de Folha.svelte. */
function funcao(nome) {
  const m = new RegExp(`(?:async )?function ${nome}\\(`).exec(fonteSvelte);
  if (!m) throw new Error(`função ${nome} não achada em Folha.svelte`);
  const i = fonteSvelte.indexOf('{', fonteSvelte.indexOf(')', m.index));
  let n = 0;
  for (let k = i; k < fonteSvelte.length; k++) {
    if (fonteSvelte[k] === '{') n++;
    else if (fonteSvelte[k] === '}' && --n === 0) return fonteSvelte.slice(m.index, k + 1);
  }
  throw new Error(`corpo de ${nome} sem fim`);
}

const FUNCOES = ['aplicar', 'folhaMudou', 'guardarCopia', 'agendarCalculo', 'semResultadosVelhos', 'trocarDocumento',
  'podeTrocar', 'lembrar', 'abrir', 'gravarEmSerie', 'gravarEm', 'salvarComo', 'salvar'];

const corpoDoEnsaio = `
let folha = hist.atual, pedido = 0, resultados = {}, chaveCalculada = null, alcaArquivo = null, nomeArquivo = 'sem nome';
let selecao = [], editId = null, ponto = null, pendente = null, filas = {}, continuar = null, arrasto = null, retangulo = null;
const folhaTrancada = () => false; // a trava dos campos tem teste próprio (campos.test.mjs)
let edicaoFaixa = null, menuFaixa = null, absorverAte = 0, situacao = '', avisoAgente = '', noPapel = false;
let docId = novoDocId(), revisao = 0, revisaoSalva = 0, somenteLeitura = null, soExportar = false, erroSalvar = false;
let esperaRecuperacao, espera, pergunta = null, recentes = [];
let descarteAutorizado = null, gravacoes = 0, filaDeGravacao = Promise.resolve();
const ABSORVER_MS = 1000;
const naJanela = () => true, soltarFoco = () => {}, recalcular = () => {}, lerMudancas = async () => [];
const avisoAoAbrir = () => '', cancelado = () => false, textoDoErro = (e) => String(e?.message ?? e);
const lembrarRecente = (l) => l, guardarAlca = () => {};
const paraTexto = async (f) => JSON.stringify(f);
const deTextoComMarca = async (s) => { await trava.conversao?.(); return { folha: JSON.parse(s), resposta: {} }; };
const escolherParaAbrir = async () => null, escolherParaSalvar = async () => null;
const lerDa = (a) => lerReal(a, async () => { await trava.leitura?.(); return new TextEncoder().encode(disco[a.nome]); });
const gravarNa = (a, txt) => gravarReal(a, txt, async (cmd, b) => {
  const n = new DataView(b.buffer, b.byteOffset).getUint32(0, true);
  await trava.escrita?.();
  disco[new TextDecoder().decode(b.slice(4, 4 + n))] = new TextDecoder().decode(b.slice(n + 4));
});
${FUNCOES.map(funcao).join('\n')}
return {
  abrir, salvar, perguntar: () => pergunta,
  editar: (t) => aplicar({ ...folha, titulo: t }),
  estado: () => ({ tela: folha.titulo, destino: alcaArquivo?.nome ?? null, pendente: revisao !== revisaoSalva, situacao }),
};`.replaceAll('naoSalva', '(!somenteLeitura && revisao !== revisaoSalva)');

/** Uma tela nova, com disco e recuperação na memória. `trava.X` é uma função assíncrona que o teste troca para
 *  segurar a leitura, a conversão ou a escrita. */
function tela() {
  const dados = (titulo) => JSON.stringify({ ...folhaParaArquivo(folhaNova()), titulo });
  const disco = { 'A.mcl': dados('A0'), 'B.mcl': dados('B0') };
  const copias = {};
  const trava = {};
  const rec = new Recuperacao({
    gravar: async (d, n, t) => { copias[d] = JSON.parse(t).titulo; },
    descartar: async (d) => { delete copias[d]; },
  }, () => {});
  const hist = new Historico(folhaNova(), mesmaFolha);
  const deps = { hist, rec, disco, trava, Historico, respeitarQuebras, mesmaFolha, converterNaAbertura, folhaNova,
    arquivoParaFolha, folhaParaArquivo, lerReal, gravarReal, novoDocId, marcaSomenteLeitura, ESPERA_RECUPERACAO_MS };
  const t = new Function(...Object.keys(deps), stripTypeScriptTypes(`function ensaio() {${corpoDoEnsaio}\n}`) + '\nreturn ensaio();')(...Object.values(deps));
  const titulo = (nome) => JSON.parse(disco[nome]).titulo;
  return { ...t, disco, copias, trava, rec, titulo };
}

const alca = (nome) => ({ nome, caminho: nome });
const segurar = () => { let soltar; const p = new Promise((ok) => { soltar = ok; }); return { soltar, esperar: () => p }; };
const vez = () => new Promise((ok) => setImmediate(ok));
const aguardar = (ms) => new Promise((ok) => setTimeout(ok, ms));
async function responder(t, r) {
  for (let i = 0; i < 20 && !t.perguntar(); i++) await vez();
  assert.ok(t.perguntar(), 'a pergunta de mudança não salva não apareceu');
  t.perguntar().responder(r);
  await vez();
}

test('a escrita que termina durante a primeira leitura da reabertura não volta a versão de antes (auditoria 3, achado 1)', async () => {
  const t = tela();
  const A = alca('A.mcl');
  await t.abrir(A);
  t.editar('A1');
  const escrita = segurar(); t.trava.escrita = escrita.esperar;
  const salvando = t.salvar();
  await vez();
  const conversao = segurar(); t.trava.conversao = conversao.esperar;
  const abrindo = t.abrir(A); // a primeira leitura pega A0 e a conversão fica presa
  await vez(); await vez();
  escrita.soltar(); await salvando; t.trava.escrita = null;
  assert.equal(t.titulo('A.mcl'), 'A1');
  conversao.soltar(); t.trava.conversao = null;
  await abrindo;
  assert.equal(t.estado().tela, 'A1', JSON.stringify(t.estado()));
  await t.salvar();
  await t.salvar();
  assert.equal(t.titulo('A.mcl'), 'A1', 'dois Ctrl+S depois da reabertura');
  assert.equal(t.estado().tela, 'A1');
});

test('reabrir com a leitura falhando deixa a tela como estava', async () => {
  const t = tela();
  const A = alca('A.mcl');
  await t.abrir(A);
  t.editar('A1');
  await t.salvar();
  t.trava.leitura = async () => { throw new Error('disco fora'); };
  await t.abrir(A);
  t.trava.leitura = null;
  assert.equal(t.estado().tela, 'A1');
  assert.match(t.estado().situacao, /Não consegui abrir/);
});

test('edição feita durante a segunda leitura de B não some (auditoria 3, achado 2)', async () => {
  const t = tela();
  await t.abrir(alca('A.mcl'));
  t.editar('A2');
  const abrindo = t.abrir(alca('B.mcl'));
  const leitura = segurar();
  for (let i = 0; i < 20 && !t.perguntar(); i++) await vez();
  t.trava.leitura = leitura.esperar; // a primeira leitura já passou: a releitura de B fica presa
  await responder(t, 'salvar'); // grava A2
  await vez(); await vez();
  assert.equal(t.titulo('A.mcl'), 'A2');
  t.editar('A3');
  await aguardar(42);
  leitura.soltar(); t.trava.leitura = null;
  await abrindo;
  await aguardar(ESPERA_RECUPERACAO_MS + 150);
  await t.rec.esperar();
  const e = t.estado();
  const a3 = e.tela === 'A3' || Object.values(t.copias).includes('A3') || t.titulo('A.mcl') === 'A3';
  assert.ok(a3, `A3 sumiu: ${JSON.stringify({ e, copias: t.copias, A: t.titulo('A.mcl') })}`);
  assert.equal(e.tela, 'A3', 'a troca para e A continua na tela');
  assert.match(e.situacao, /mudou/);
});

test('edição durante a segunda leitura depois do prazo da cópia também fica', async () => {
  const t = tela();
  await t.abrir(alca('A.mcl'));
  t.editar('A2');
  const abrindo = t.abrir(alca('B.mcl'));
  const leitura = segurar();
  for (let i = 0; i < 20 && !t.perguntar(); i++) await vez();
  t.trava.leitura = leitura.esperar;
  await responder(t, 'salvar');
  await vez(); await vez();
  assert.equal(t.titulo('A.mcl'), 'A2');
  t.editar('A3');
  await aguardar(ESPERA_RECUPERACAO_MS + 100); // a cópia de A3 já foi gravada
  leitura.soltar(); t.trava.leitura = null;
  await abrindo;
  await t.rec.esperar();
  assert.equal(t.estado().tela, 'A3');
  assert.ok(Object.values(t.copias).includes('A3'), JSON.stringify(t.copias));
});

test('controle: sem edição no meio, abrir B depois de salvar A troca normalmente', async () => {
  const t = tela();
  await t.abrir(alca('A.mcl'));
  t.editar('A2');
  const abrindo = t.abrir(alca('B.mcl'));
  await responder(t, 'salvar');
  await abrindo;
  assert.equal(t.estado().tela, 'B0');
  assert.equal(t.estado().destino, 'B.mcl');
  assert.equal(t.titulo('A.mcl'), 'A2');
});
