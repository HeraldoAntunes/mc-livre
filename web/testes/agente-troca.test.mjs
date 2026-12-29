// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Quarta auditoria externa, achado B01: um lote do agente de IA pedido para o memorial A, cuja conversão termina
// depois de o professor trocar para B (por Abrir ou por Recentes), não pode entrar no histórico de B. Na mesma espera
// também não pode passar por cima de uma edição à mão, de uma pausa, de uma reabertura do mesmo arquivo nem do agente
// desligado. As funções de abrir, salvar e o atendente do agente saem do próprio Folha.svelte (pelo nome, não pela
// linha) e rodam com o histórico, o leitor e o gravador do projeto e com `atender` de agenteAberto.ts. Só o disco, a
// caixa de arquivo e a conversão pelo motor são simulados, cada um com uma trava que o teste solta na hora certa.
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
import * as agente from '../src/folha/agenteAberto.ts';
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

/** O objeto `atendente` de Folha.svelte; o caminho aberto (um $derived na folha) vem da alça do arquivo. */
function objetoAtendente() {
  const ini = fonteSvelte.indexOf('const atendente: Atendente = {');
  const fim = fonteSvelte.indexOf('async function lerNivelDoAgente');
  assert.ok(ini > 0 && fim > ini, 'atendente não achado em Folha.svelte');
  const trecho = fonteSvelte.slice(ini, fim);
  assert.ok(trecho.includes('({ caminhoAberto,'), 'o estado do atendente mudou de forma; ajuste o teste');
  return trecho.replace('({ caminhoAberto,', '({ caminhoAberto: alcaArquivo?.caminho ?? null,');
}

const FUNCOES = ['folhaDoTexto', 'aplicar', 'folhaMudou', 'guardarCopia', 'agendarCalculo', 'semResultadosVelhos',
  'trocarDocumento', 'podeTrocar', 'lembrar', 'abrirRecente', 'abrir', 'gravarEmSerie', 'gravarEm', 'salvarComo', 'salvar'];

const corpoDoEnsaio = `
let folha = hist.atual, pedido = 0, resultados = {}, chaveCalculada = null, alcaArquivo = null, nomeArquivo = 'sem nome';
let selecao = [], editId = null, ponto = null, pendente = null, filas = {}, continuar = null, arrasto = null, retangulo = null;
const folhaTrancada = () => false; // a trava dos campos tem teste próprio (campos.test.mjs)
let edicaoFaixa = null, menuFaixa = null, absorverAte = 0, situacao = '', avisoAgente = '', noPapel = false;
let docId = novoDocId(), revisao = 0, revisaoSalva = 0, somenteLeitura = null, soExportar = false, erroSalvar = false;
let esperaRecuperacao, espera, pergunta = null, recentes = [], mostrarRecentes = false;
let descarteAutorizado = null, gravacoes = 0, filaDeGravacao = Promise.resolve();
let agentePausado = false, agenteOcupado = '', agenteNivel4 = true;
const ABSORVER_MS = 1000;
const naJanela = () => true, soltarFoco = () => {}, recalcular = () => {}, lerMudancas = async () => [];
const editando = () => false;
const avisoAoAbrir = () => '', cancelado = () => false, textoDoErro = (e) => String(e?.message ?? e);
const lembrarRecente = (l) => l, guardarAlca = () => {};
const lerAlca = async (nome) => ({ nome, caminho: nome }), daJanela = (a) => !!a?.caminho;
const paraTexto = async (f) => { await trava.serializa?.(); return JSON.stringify(f); };
const deTexto = async (s) => { await trava.agente?.(); return JSON.parse(s); };
const deTextoComMarca = async (s) => { await trava.conversao?.(); return { folha: JSON.parse(s), resposta: {} }; };
const escolherParaAbrir = async () => trava.arquivo, escolherParaSalvar = async () => null;
const lerDa = (a) => lerReal(a, async () => { await trava.leitura?.(); return new TextEncoder().encode(disco[a.nome]); });
const gravarNa = (a, txt) => gravarReal(a, txt, async (cmd, b) => {
  const n = new DataView(b.buffer, b.byteOffset).getUint32(0, true);
  await trava.escrita?.();
  disco[new TextDecoder().decode(b.slice(4, 4 + n))] = new TextDecoder().decode(b.slice(n + 4));
});
${FUNCOES.map(funcao).join('\n')}
${objetoAtendente()}
return {
  abrir, abrirRecente, salvar, atendente, perguntar: () => pergunta,
  editar: (t) => aplicar({ ...folha, titulo: t }),
  pausar: () => { agentePausado = true; },
  desligar: () => { agenteNivel4 = false; },
  estado: () => ({ tela: folha.titulo, destino: alcaArquivo?.nome ?? null, pendente: revisao !== revisaoSalva, situacao }),
};`.replaceAll('naoSalva', '(!somenteLeitura && revisao !== revisaoSalva)');

function tela() {
  const dados = (titulo) => JSON.stringify({ ...folhaParaArquivo(folhaNova()), titulo });
  const disco = { 'A.mcl': dados('A0'), 'B.mcl': dados('B0') };
  const trava = {};
  const rec = new Recuperacao({ gravar: async () => {}, descartar: async () => {} }, () => {});
  const hist = new Historico(folhaNova(), mesmaFolha);
  const deps = { ...agente, hist, rec, disco, trava, Historico, respeitarQuebras, mesmaFolha, converterNaAbertura,
    folhaNova, arquivoParaFolha, folhaParaArquivo, lerReal, gravarReal, novoDocId, marcaSomenteLeitura,
    ESPERA_RECUPERACAO_MS };
  const t = new Function(...Object.keys(deps), stripTypeScriptTypes(`function ensaio() {${corpoDoEnsaio}\n}`) + '\nreturn ensaio();')(...Object.values(deps));
  const titulo = (nome) => JSON.parse(disco[nome]).titulo;
  return { ...t, disco, trava, titulo };
}

const alca = (nome) => ({ nome, caminho: nome });
const segurar = () => { let soltar; const p = new Promise((ok) => { soltar = ok; }); return { soltar, esperar: () => p }; };

/** Segura a próxima chamada de `trava[alvo]` (uma vez só): `iniciou` resolve quando ela chega, `fim` a solta. */
function travar(t, alvo) {
  const porta = segurar(), chegou = segurar();
  t.trava[alvo] = async () => { t.trava[alvo] = null; chegou.soltar(); await porta.esperar(); };
  return { iniciou: chegou.esperar, fim: porta.soltar };
}

async function abrirPor(t, nome, por) {
  if (por === 'recentes') return t.abrirRecente(nome);
  t.trava.arquivo = alca(nome);
  return t.abrir();
}

/** O pedido do agente para A: trocar o título A0 por A3, com a base lida de A. */
async function pedidoParaA(t) {
  const base = await t.atendente.texto();
  const novo = JSON.stringify({ ...JSON.parse(base), titulo: 'A3' });
  return { id: 'p1', acao: 'aplicar', caminho: 'A.mcl', base, texto: novo, resumo: 'editar_blocos' };
}

/** Começa o pedido em A, segura a conversão do lote (deTexto), faz `meio` e então solta o lote. */
async function loteComInterferencia(meio) {
  const t = tela();
  await abrirPor(t, 'A.mcl', 'abrir');
  const p = await pedidoParaA(t);
  const texto = travar(t, 'serializa'), lote = travar(t, 'agente');
  const atendendo = agente.atender(p, t.atendente);
  await texto.iniciou();
  await meio(t, texto, lote);
  lote.fim();
  const retorno = await atendendo;
  const tela_ = t.estado();
  await t.salvar();
  return { t, retorno, tela: tela_ };
}

/** A troca de documento no meio da espera do lote (o roteiro do auditor): B entra antes de o lote de A terminar. */
const trocaNoMeio = (nome, por) => async (t, texto, lote) => {
  const leitura = travar(t, 'conversao');
  const abrindo = abrirPor(t, nome, por);
  await leitura.iniciou();
  texto.fim();
  await lote.iniciou();
  leitura.fim();
  await abrindo;
  assert.equal(t.estado().destino, nome);
};

for (const por of ['abrir', 'recentes']) {
  test(`B01: o lote de A que termina depois de B entrar (por ${por}) é recusado e B fica intacto`, async () => {
    const { t, retorno, tela: e } = await loteComInterferencia(trocaNoMeio('B.mcl', por));
    assert.ok(retorno.recusado, `o lote de A foi aceito em B: ${JSON.stringify(retorno)}`);
    assert.match(retorno.recusado, /leia de novo|não está mais aberto/);
    assert.equal(e.destino, 'B.mcl');
    assert.equal(e.tela, 'B0', 'B na tela com o conteúdo de A');
    assert.equal(t.titulo('B.mcl'), 'B0', 'Ctrl+S gravou em B o conteúdo de A');
    assert.equal(t.titulo('A.mcl'), 'A0');
  });
}

test('B01: reabrir o mesmo arquivo durante a espera do lote também recusa o lote', async () => {
  const { t, retorno, tela: e } = await loteComInterferencia(trocaNoMeio('A.mcl', 'abrir'));
  assert.ok(retorno.recusado, JSON.stringify(retorno));
  assert.match(retorno.recusado, /leia de novo/);
  assert.equal(e.tela, 'A0');
  assert.equal(t.titulo('A.mcl'), 'A0');
});

test('B01: uma edição à mão durante a espera do lote não é substituída', async () => {
  const { t, retorno, tela: e } = await loteComInterferencia(async (t, texto, lote) => {
    texto.fim(); await lote.iniciou(); t.editar('à mão');
  });
  assert.ok(retorno.recusado, JSON.stringify(retorno));
  assert.match(retorno.recusado, /leia de novo/);
  assert.equal(e.tela, 'à mão');
  assert.equal(t.titulo('A.mcl'), 'à mão');
});

test('B01: Pausar durante a espera do lote recusa o lote', async () => {
  const { t, retorno, tela: e } = await loteComInterferencia(async (t, texto, lote) => {
    texto.fim(); await lote.iniciou(); t.pausar();
  });
  assert.ok(retorno.recusado, JSON.stringify(retorno));
  assert.match(retorno.recusado, /pausou/);
  assert.equal(e.tela, 'A0');
  assert.equal(t.titulo('A.mcl'), 'A0');
});

test('B01: o agente desligado (fora do nível 4) durante a espera do lote recusa o lote', async () => {
  const { t, retorno, tela: e } = await loteComInterferencia(async (t, texto, lote) => {
    texto.fim(); await lote.iniciou(); t.desligar();
  });
  assert.ok(retorno.recusado, JSON.stringify(retorno));
  assert.equal(e.tela, 'A0');
  assert.equal(t.titulo('A.mcl'), 'A0');
});

test('B01, controle: sem interferência, A recebe o lote e B fica como estava', async () => {
  const { t, retorno, tela: e } = await loteComInterferencia(async (t, texto, lote) => {
    texto.fim(); await lote.iniciou();
  });
  assert.deepEqual(retorno, { ok: true });
  assert.equal(e.tela, 'A3');
  assert.equal(e.destino, 'A.mcl');
  assert.equal(t.titulo('A.mcl'), 'A3');
  assert.equal(t.titulo('B.mcl'), 'B0');
});
