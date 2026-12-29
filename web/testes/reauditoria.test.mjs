// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Segunda auditoria externa (reauditoria) na tela, sem janela. Triagem em
// docs/RESPOSTA-REAUDITORIA-1.0.md. A fila da recuperação (documento.ts) e o calcular (folha.ts) rodam de verdade,
// com a janela simulada; a troca de documento, o salvar e o fechar moram em src/folha/Folha.svelte, que não monta no
// node: esses testes leem o código-fonte (como auditoria-externa.test.mjs) e conferem a forma que a correção precisa
// ter. Quem corrigir pode ajustar o nome que o teste procura, desde que a regra continue a mesma.
//
// `falhaEsperada` é o xfail estrito do pytest (o mesmo de auditoria-externa.test.mjs): passa enquanto o defeito
// existe e falha no dia em que ele some, para lembrar de trocar por `test` comum. MCLIVRE_VER_FALHAS=1 imprime a
// falha de cada um.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { Recuperacao, comPrazo } from '../src/folha/documento.ts';
import { calcular, CalculoCancelado, ErroDoMotor } from '../src/folha.ts';

const folhaSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
const mainRs = readFileSync(new URL('../../janela/src/main.rs', import.meta.url), 'utf8');

class ErroDoTeste extends Error {}

function falhaEsperada(nome, achado, fn) {
  test(`${achado} (falha esperada até a correção): ${nome}`, async () => {
    let falhou = false;
    try { await fn(); } catch (e) {
      if (e instanceof ErroDoTeste) throw e; // o próprio teste se perdeu (função renomeada): não vale como falha esperada
      falhou = true;
      if (process.env.MCLIVRE_VER_FALHAS) console.log(`${achado}: ${nome}: ${e.message.split('\n')[0]}`);
    }
    if (!falhou) assert.fail(`${achado} passou: o defeito parece corrigido; troque falhaEsperada por test`);
  });
}

/** O corpo de `function nome(` (ou `async function nome(`) em Folha.svelte, da chave que abre até a que fecha. */
function corpo(nome) {
  const m = new RegExp(`function ${nome}(?:<[^>]*>)?\\(`).exec(folhaSvelte);
  if (!m) throw new ErroDoTeste(`função ${nome} não achada em Folha.svelte`);
  const i = /\{\s*\r?\n/.exec(folhaSvelte.slice(m.index)).index + m.index;
  let n = 0;
  for (let k = i; k < folhaSvelte.length; k++) {
    if (folhaSvelte[k] === '{') n++;
    else if (folhaSvelte[k] === '}' && --n === 0) return folhaSvelte.slice(i, k + 1);
  }
  throw new ErroDoTeste(`corpo de ${nome} sem fim`);
}

/** O trecho de `c` depois da primeira ocorrência de `marca` (que precisa existir). */
function depoisDe(c, marca, onde) {
  const i = c.search(marca);
  if (i < 0) throw new ErroDoTeste(`${marca} não achado em ${onde}`);
  return c.slice(i);
}

// ---------- reauditoria, achado 1: reabrir o próprio arquivo e escolher Salvar volta a versão antiga ----------
// abrir() lê o arquivo antes da pergunta (podeTrocar) e usa essa leitura mesmo quando a resposta "Salvar" acabou de
// gravar a edição nesse mesmo arquivo: a tela volta a A0 marcada como salva, e o Ctrl+S seguinte grava A0 sobre A1.

test('reauditoria, achado 1: abrir relê o arquivo quando o Salvar da pergunta gravou', () => {
  const c = corpo('abrir');
  const depois = depoisDe(c, /podeTrocar\(\)/, 'abrir');
  assert.ok(/lerDa\(|isSameEntry|mesmoArquivo|mesmaAlca/.test(depois),
    'depois da pergunta, abrir não confere se o destino salvo é o arquivo pedido nem relê os bytes');
  // relê se uma gravação terminou desde antes da primeira leitura (a ordem controlada está em abrir-trocar.test.mjs)
  assert.ok(c.indexOf('let gravacoesAntes = gravacoes;') < c.indexOf('await lerDa(alca)'), 'contador pego antes da leitura');
  assert.match(depois, /await filaDeGravacao;\s*if \(gravacoes === gravacoesAntes\) break;/);
  assert.match(corpo('gravarEm'), /await gravarNa\([^)]*\);\s*gravacoes\+\+;/);
});

// ---------- reauditoria, achado 2: a gravação de A que termina tarde muda o destino de B ----------
// gravarEm confere o documento antes de esperar a janela; o retorno de gravarNa muda nome, destino e revisão da folha
// que estiver na tela (já B), e o Ctrl+S seguinte grava B em A.

test('reauditoria, achado 2: gravarEm confere o documento depois da espera de gravarNa', () => {
  const depois = depoisDe(corpo('gravarEm'), /await gravarNa\(/, 'gravarEm');
  const muda = depois.search(/alcaArquivo\s*=/);
  const confere = depois.search(/docId/);
  assert.ok(confere >= 0 && confere < muda, 'alcaArquivo muda depois de gravarNa sem conferir docId de novo');
  // o retorno atrasado de A sai antes de mexer em nome, destino e revisão
  assert.match(depois, /if \(doc !== docId\) \{[^}]*return;\s*\}\s*nomeArquivo = nome;/);
});

test('reauditoria, achado 2: as gravações vão em série e levam o documento que as pediu (também o Salvar como)', () => {
  assert.match(corpo('gravarEmSerie'), /filaDeGravacao\.then\(\(\) => gravarEm\(alca, docPedido\)\)/);
  assert.match(corpo('gravarEm'), /if \(doc !== docPedido\) throw/);
  assert.match(corpo('salvar'), /gravarEmSerie\(alcaArquivo, docId\)/);
  const comoC = corpo('salvarComo');
  assert.ok(comoC.search(/const doc = docId/) < comoC.search(/await escolherParaSalvar/), 'o documento é o de antes da caixa');
  assert.match(comoC, /gravarEmSerie\(alca, doc\)/);
  assert.doesNotMatch(folhaSvelte.replace(/async function gravarEm\(/, ''), /[^.\w]gravarEm\(alca(Arquivo)?\)/, 'ninguém grava fora da fila');
});

test('reauditoria, achado 2: a conferência de antes da espera continua (a parte que o auditor viu funcionar)', () => {
  const c = corpo('gravarEm');
  assert.match(c.slice(0, c.search(/await gravarNa\(/)), /doc !== docId/);
});

// ---------- reauditoria, achado 3: edição feita durante a gravação da pergunta é descartada ----------
// podeTrocar devolve o true de salvar(), que confirma a escrita da revisão A1; uma edição A2 feita no meio fica fora
// do arquivo, e trocarDocumento descarta a cópia de recuperação até a revisão de agora (A2).

test('reauditoria, achado 3: podeTrocar confere a revisão depois de salvar antes de deixar trocar', () => {
  const depois = depoisDe(corpo('podeTrocar'), /r === "salvar"/, 'podeTrocar');
  assert.ok(/revisaoSalva|naoSalva/.test(depois), 'depois de salvar, podeTrocar não confere se houve edição nova');
  assert.match(depois, /if \(!\(await salvar\(\)\)\) return false;\s*(\/\/[^\n]*\s*)*if \(naoSalva\) \{\s*situacao = "[^"]+";\s*return false;/,
    'edição nova durante o Salvar: a troca é cancelada com aviso');
});

test('reauditoria, achado 3: a troca descarta a cópia só até a revisão salva, nunca até a de agora', () => {
  const c = corpo('trocarDocumento');
  assert.doesNotMatch(c, /rec\.descartar\(docAntes,\s*revAntes\)/, 'trocarDocumento descarta até a revisão de agora');
  // só o "Não salvar" explícito libera a revisão que não foi salva
  assert.match(c, /descarteAutorizado\?\.doc === docAntes \? Math\.max\(descarteAutorizado\.rev, revisaoSalva\) : revisaoSalva/);
  const p = corpo('podeTrocar');
  assert.equal((folhaSvelte.match(/descarteAutorizado = \{/g) ?? []).length, 1, 'um lugar só autoriza o descarte');
  assert.ok(p.search(/descarteAutorizado = \{ doc: docId, rev: revisao \}/) > p.search(/r === "salvar"/), 'só depois do Salvar e do Cancelar');
});

// ---------- reauditoria, achado 4: a janela sai mesmo quando a cópia de recuperação falhou ----------
// A fila captura o erro da gravação e termina resolvida; sairGuardando ignora o resultado do prazo; a janela fecha
// pelo próprio prazo de 5 s de qualquer jeito.

const gravadorQueFalha = { gravar: async () => { throw new Error('disco cheio'); }, descartar: async () => {} };

test('reauditoria, achado 4: a falha da cópia chega a quem fecha (o prazo não diz "gravou")', async () => {
  const avisos = [];
  const rec = new Recuperacao(gravadorQueFalha, (m) => avisos.push(m));
  const gravou = await comPrazo(rec.gravar('d1', 'A.mcl', 1, async () => 'mc-livre 1\n'), 3000);
  assert.equal(avisos.length, 1); // o aviso aparece (isso já funciona)
  assert.equal(gravou, false, 'a gravação falhou, mas comPrazo devolveu true: o fechamento segue');
  // a fila continua: tentar de novo com o disco de volta grava e devolve true
  let ok = false;
  const rec2 = new Recuperacao({ gravar: async () => { if (!ok) throw new Error('disco cheio'); }, descartar: async () => {} });
  assert.equal(await comPrazo(rec2.gravar('d1', 'A.mcl', 1, async () => 'x'), 3000), false);
  ok = true;
  assert.equal(await comPrazo(rec2.gravar('d1', 'A.mcl', 1, async () => 'x'), 3000), true, 'Tentar de novo grava a mesma revisão');
});

test('reauditoria, achado 4: sairGuardando só chama sair com a cópia gravada ou descarte explícito', () => {
  const c = corpo('sairGuardando');
  assert.doesNotMatch(c, /^\s*await comPrazo\(/m, 'o resultado de comPrazo é ignorado');
  assert.match(c, /const gravou = await comPrazo\(guardarCopia\(true\), PRAZO_FECHAR_MS\);\s*if \(gravou && revisao === rev\) break;/);
  assert.match(c, /if \(gravou\) continue;/, 'edição nova durante a gravação: guarda de novo');
  assert.match(c, /if \(r === "sair"\) break;/);
  assert.match(c, /if \(r === "ficar"\) \{\s*try \{ await invocar\("fechar_pagina", \{ cuidando: false \}\)/);
  assert.ok(c.search(/invocar\("fechar_pagina", \{ cuidando: true \}\)/) < c.search(/comPrazo/), 'a página responde antes de gravar');
  assert.equal((c.match(/invocar\("sair"\)/g) ?? []).length, 1, 'um lugar só chama sair, depois do laço');
  assert.match(folhaSvelte, /Tentar de novo<\/button>[\s\S]*Salvar como<\/button>[\s\S]*Sair mesmo assim<\/button>[\s\S]*Não sair<\/button>/);
});

test('reauditoria, achado 4: a janela não fecha sozinha pelo prazo quando a página não confirmou a cópia', () => {
  const i = mainRs.search(/CloseRequested/);
  if (i < 0) throw new ErroDoTeste('CloseRequested não achado em main.rs');
  const trecho = mainRs.slice(i, i + 1200);
  assert.doesNotMatch(trecho, /PRAZO_FECHAR/, 'o temporizador de saída do Rust fecha depois de 5 s em qualquer caso');
  // o prazo só fecha com a página sem resposta (o teste cargo testes_fechar confere a regra)
  assert.match(mainRs, /fn prazo_fecha\(agora: Fechamento\) -> bool \{\s*agora == Fechamento::EsperandoPagina\s*\}/);
  assert.match(mainRs, /fn fechar_pagina\(cuidando: bool\)/);
  assert.match(mainRs, /generate_handler!\[[^\]]*fechar_pagina/);
});

test('reauditoria, achado 4: comPrazo devolve false quando o prazo vence e a fila sem falha devolve true', async () => {
  assert.equal(await comPrazo(new Promise(() => {}), 20), false);
  const rec = new Recuperacao({ gravar: async () => {}, descartar: async () => {} });
  assert.equal(await comPrazo(rec.gravar('d1', 'A.mcl', 1, async () => 'mc-livre 1\n'), 3000), true);
});

// ---------- reauditoria, achado 7: falha geral do motor marcada como cálculo em dia ----------
// O motor responde {"erro_arquivo"} sem resultado (regiões demais, id repetido); calcular devolve a resposta como se
// fosse boa, e recalcular grava chaveCalculada: calculoEmDia libera PDF, imagem, cópia e impressão com a folha vazia.

async function comJanela(resposta, fn) {
  const antes = globalThis.__TAURI_INTERNALS__;
  globalThis.__TAURI_INTERNALS__ = { invoke: async () => resposta };
  try { return await fn(); } finally { globalThis.__TAURI_INTERNALS__ = antes; }
}

test('reauditoria, achado 7: erro global do motor não vira cálculo em dia', async () => {
  // a correção pode morar em calcular (lança) ou em recalcular (não marca a chave): qualquer das duas vale
  let lancou = false;
  await comJanela({ id: 1, erro_arquivo: 'regiões inválidas' }, async () => {
    try { await calcular([]); } catch { lancou = true; }
  });
  if (lancou) return;
  const c = corpo('recalcular');
  const marca = c.search(/chaveCalculada\s*=\s*chave/);
  const confere = c.search(/erro_arquivo/);
  assert.ok(confere >= 0 && confere < marca,
    'calcular devolve a resposta de erro e recalcular marca chaveCalculada (situacao só mostra o texto)');
});

test('reauditoria, achado 7: calcular lança ErroDoMotor no erro do pedido inteiro, e o erro de uma fórmula segue no bloco dela', async () => {
  for (const resposta of [{ id: 1, erro_arquivo: 'regiões demais' }, { id: 1, erro_arquivo: '' }, null]) {
    await comJanela(resposta, async () => {
      await assert.rejects(calcular([]), (e) => e instanceof ErroDoMotor, JSON.stringify(resposta));
    });
  }
  const comErroLocal = { id: 1, resultado: { blocos: [{ id: 'a', erro: 'nome desconhecido' }] } };
  await comJanela(comErroLocal, async () => { assert.deepEqual(await calcular([]), comErroLocal); });
  // na tela: o erro geral não marca a chave, aparece como erro, e a saída espera o cálculo em dia
  const r = corpo('recalcular');
  const ramo = r.slice(r.indexOf('} catch (e) {'), r.indexOf('} finally {'));
  assert.doesNotMatch(ramo, /chaveCalculada =|resultados =/);
  assert.match(ramo, /e instanceof ErroDoMotor \? `Não consegui calcular: \$\{e\.message\}\.`/);
  assert.match(corpo('calculoEmDia'), /if \(\(await recalcular\(\)\) === "erro"\)[\s\S]{0,200}?throw/);
  for (const [nome, saida] of [['exportarPdf', /gerarPdf|gravarNa/], ['copiarComoImagem', /copiarImagemPelaJanela/],
    ['salvarComoImagem', /gravarNa/], ['imprimir', /print\(|imprimirFolha|janela\.print|window\.print/]]) {
    const c = corpo(nome);
    const espera = c.search(/await calculoEmDia\(\)/), sai = c.slice(espera).search(saida);
    assert.ok(espera >= 0 && sai > 0, `${nome}: a saída vem depois de calculoEmDia (que lança no erro do motor)`);
  }
});

test('reauditoria, achado 7: cancelamento e resposta boa seguem certos', async () => {
  await comJanela({ id: 1, cancelado: true }, async () => {
    await assert.rejects(calcular([]), CalculoCancelado);
  });
  const boa = { id: 1, resultado: { blocos: [] } };
  await comJanela(boa, async () => { assert.deepEqual(await calcular([]), boa); });
});
