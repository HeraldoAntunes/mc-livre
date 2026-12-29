// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Sexta auditoria externa, D04: a resposta de uma conta pedida antes de uma edição chegava nos 400 ms entre a
// edição e o início da conta nova (agendarCalculo) e entrava na tela como se fosse da folha de agora. O número do
// pedido só mudava quando a conta nova começava. As funções saem do próprio Folha.svelte (pelo nome, não pela linha)
// e rodam aqui com o histórico e o modelo do projeto; a janela e o motor são simulados, com a entrega de cada
// resposta na hora que o teste escolhe, e os relógios são de mentira (mock.timers).
import { test, mock } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { ContaDaTela, CalculoCancelado, ErroDoMotor, RegioesDemais, lerResposta, cancelarCalculo } from '../src/folha.ts';
import { Historico } from '../src/folha/historico.ts';
import { mudarConteudo, respeitarQuebras, criarRegiao, mesmaFolha, itensDoMotor } from '../src/folha/modelo.ts';
import { opcoesDoPedido, folhaDoPedido, folhaNova } from '../src/folha/numeros.ts';
import { formulasDoTexto, idDaFormulaNoTexto, PASSO_DA_FORMULA_NO_TEXTO } from '../src/folha/texto.ts';
import { reescritaSemEntrada } from '../src/folha/agenteAberto.ts';
// as funções da Folha.svelte rodam aqui sem a tela: não há campo aberto a confirmar (confirmar.ts)
globalThis.confirmarEdicao = () => {}; globalThis.noCampoDeLetras = () => ({}); globalThis.separarAoAbrir = false;

const fonteSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

// O motor só devolve a simplificação depois da ação escolhida pelo teste.
function simplificacaoPendente() {
  const [f, id] = criarRegiao(folhaNova(), 'formula', 1, 20, 20, 'x+x');
  const [inicial, outra] = criarRegiao(f, 'formula', 1, 20, 45, '42=');
  const criar = new Function('inicial', 'id', 'outra', 'mudarConteudo', 'Historico', 'folhaNova',
    `
      const document = { activeElement: null }, selecao = [id], soltarFoco = () => {}, textoDoErro = String;
      let docId = 'A', revisao = 0, folha = inicial, situacao = '', noPapel = false;
      const hist = new Historico(folha);
      const aplicar = f => { folha = hist.fazer(f); revisao++; };
      const controle = Promise.withResolvers();
      const simplificar = () => controle.promise;
      ${stripTypeScriptTypes(funcao('simplificarAtual'))}
      return { pendente: simplificarAtual(), ...controle, hist,
        editar() { aplicar(mudarConteudo(folha, outra, '77=')); },
        desfazer() { folha = hist.desfazer(); revisao++; },
        abrir() { docId = 'B'; folha = hist.reiniciar(folhaNova()); situacao = 'Outro documento'; },
        estado: () => [folha.regioes.map(r => r.conteudo), situacao],
      };
    `);
  return criar(inicial, id, outra, mudarConteudo, Historico, folhaNova);
}

test('A simplificação que chega depois de uma edição ou de Ctrl+Z não refaz nem apaga nada', async () => {
  for (const desfazer of [false, true]) {
    const t = simplificacaoPendente();
    t.editar();
    if (desfazer) t.desfazer();
    t.resolve('2x');
    await t.pendente;
    assert.deepEqual(t.estado()[0], ['x+x', desfazer ? '42=' : '77=']);
    assert.equal(t.hist.podeRefazer(), desfazer);
  }
});

test('Resposta antiga, inclusive erro, não escreve em outro documento', async () => {
  for (const erro of [false, true]) {
    const t = simplificacaoPendente();
    t.abrir();
    if (erro) t.reject(new Error('erro antigo')); else t.resolve('2x');
    await t.pendente;
    assert.deepEqual(t.estado(), [[], 'Outro documento']);
    assert.equal(t.hist.podeDesfazer(), false);
  }
});

test('A resposta da revisão atual entra em um só passo do histórico', async () => {
  const t = simplificacaoPendente();
  t.resolve('2x');
  await t.pendente;
  assert.deepEqual(t.estado()[0], ['2x', '42=']);
  t.desfazer();
  assert.deepEqual(t.estado()[0], ['x+x', '42=']);
  assert.equal(t.hist.podeDesfazer(), false);
});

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

const FUNCOES = ['aplicar', 'folhaMudou', 'trocarSemEntrada', 'agendarCalculo', 'mudou', 'chaveDoCalculo', 'mudouDesde', 'recalcular',
  'regioesDoCalculo'];

const corpoDoEnsaio = `
const folhaTrancada = () => false; // a trava tem teste próprio (campos.test.mjs)
let folha = hist.atual, noPapel = false, situacao = '', revisao = 0, pedido = 0, espera, esperaRecuperacao;
let calculandoLongo = false, calculando = false, erroCalculo = false, resultados = {}, editId = ida, absorverAte = 0;
let chaveCalculada = null, regioesDemais = false;
const contaDaTela = new ContaDaTela();
const MOSTRAR_CANCELAR_MS = 1000, ESPERA_RECUPERACAO_MS = 60000;
function guardarCopia() {}
${FUNCOES.map(funcao).join('\n')}
return {
  recalcular,
  editar: (a) => mudou(ida, 'a:=' + a),
  estado: () => ({ valor: resultados[idb]?.valor_latex ?? null, emDia: chaveDoCalculo(folha) === chaveCalculada, calculando }),
};`;

/** Uma tela com a:=2 e a+1= (ids da folha de verdade). */
function tela() {
  const [base, ida] = criarRegiao(folhaNova(), 'formula', 1, 20, 20, 'a:=2');
  const [inicial, idb] = criarRegiao(base, 'formula', 1, 20, 48, 'a+1=');
  const hist = new Historico(inicial, mesmaFolha);
  const deps = { hist, ida, idb, ContaDaTela, CalculoCancelado, ErroDoMotor, RegioesDemais, lerResposta, cancelarCalculo,
    mudarConteudo, respeitarQuebras, itensDoMotor, opcoesDoPedido, folhaDoPedido, reescritaSemEntrada, formulasDoTexto,
    idDaFormulaNoTexto, PASSO_DA_FORMULA_NO_TEXTO };
  return new Function(...Object.keys(deps), stripTypeScriptTypes(`function ensaio() {${corpoDoEnsaio}\n}`) + '\nreturn ensaio();')(...Object.values(deps));
}

/** A janela de mentira: cada pedido fica na fila até o teste mandar responder (com a conta feita de verdade). */
function janelaDeMentira() {
  const fila = [];
  const invoke = (cmd, args) => {
    if (cmd === 'cancelar_calculo') { fila.at(-1)?.responder({ cancelado: true }); return Promise.resolve(true); }
    assert.equal(cmd, 'calcular_latex');
    return new Promise((ok) => {
      const a = Number(args.regioes.find((r) => r.latex.startsWith('a:='))?.latex.slice(3));
      const blocos = args.regioes.map((r) => r.latex === 'a+1='
        ? { id: r.id, tipo: 'pergunta', valor_latex: String(a + 1) }
        : { id: r.id, tipo: 'definicao', valor_latex: String(a) });
      const pedido = { a, responder: ok, fim: () => ok({ resultado: { blocos } }) };
      fila.push(pedido);
    });
  };
  return { invoke, fila };
}

const ciclo = async (ms) => { mock.timers.tick(ms); for (let i = 0; i < 5; i++) await new Promise((r) => setImmediate(r)); };

for (const atraso of [200, 399, 400, 401, 500]) {
  test(`a resposta da folha de antes que chega ${atraso} ms depois da edição não entra como atual (auditoria 6, D04)`, async () => {
    mock.timers.enable({ apis: ['setTimeout'] });
    const janela = janelaDeMentira();
    globalThis.__TAURI_INTERNALS__ = { invoke: janela.invoke };
    try {
      const t = tela();
      const antigo = t.recalcular(); // a primeira conta, sem resultado anterior na tela
      await ciclo(0);
      assert.equal(janela.fila.length, 1);
      t.editar(5);
      await ciclo(atraso);
      janela.fila[0].fim(); // a resposta da folha com a:=2 chega agora
      await ciclo(0);
      const r = await antigo;
      const e = t.estado();
      assert.notEqual(e.valor, '3', `a resposta velha (3) entrou na folha que já tem a:=5 (retorno ${r})`);
      assert.equal(e.emDia, false);
      if (atraso < 400) await ciclo(400 - atraso);
      await ciclo(0);
      const nova = janela.fila.at(-1);
      assert.equal(nova.a, 5, 'a conta da folha nova não foi pedida');
      nova.fim();
      await ciclo(0);
      assert.deepEqual(t.estado(), { valor: '6', emDia: true, calculando: false });
    } finally {
      mock.timers.reset();
      delete globalThis.__TAURI_INTERNALS__;
    }
  });
}

test('sem edição, a resposta entra e o indicador desliga (controle do D04)', async () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  const janela = janelaDeMentira();
  globalThis.__TAURI_INTERNALS__ = { invoke: janela.invoke };
  try {
    const t = tela();
    const p = t.recalcular();
    await ciclo(0);
    janela.fila[0].fim();
    assert.equal(await p, 'ok');
    assert.deepEqual(t.estado(), { valor: '3', emDia: true, calculando: false });
  } finally {
    mock.timers.reset();
    delete globalThis.__TAURI_INTERNALS__;
  }
});

test('a edição desfeita antes da resposta volta à mesma folha: a resposta vale (controle do D04)', async () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  const janela = janelaDeMentira();
  globalThis.__TAURI_INTERNALS__ = { invoke: janela.invoke };
  try {
    const t = tela();
    const p = t.recalcular();
    await ciclo(0);
    t.editar(5);
    t.editar(2);
    await ciclo(100);
    janela.fila[0].fim();
    assert.equal(await p, 'ok');
    assert.equal(t.estado().valor, '3');
    assert.equal(t.estado().emDia, true);
  } finally {
    mock.timers.reset();
    delete globalThis.__TAURI_INTERNALS__;
  }
});
