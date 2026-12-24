// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Achados da auditoria externa da 1.0.0 na tela, sem janela. Triagem em docs/RESPOSTA-AUDITORIA-1.0.md.
// A lógica da troca de documento, da exportação e do PDF do agente mora em src/folha/Folha.svelte, que não monta no
// node: estes testes leem o código-fonte (como exportar-fechado.test.mjs) e conferem a forma que a correção precisa
// ter. Quem corrigir pode ajustar o nome que o teste procura, desde que a regra continue a mesma.
//
// `falhaEsperada` é o xfail estrito do pytest: passa enquanto o defeito existe e falha no dia em que ele some, para
// lembrar de trocar por `test` comum.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { recusaDoPedido } from '../src/folha/agenteAberto.ts';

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

/** O corpo de `function nome(` (ou `async function nome(`) em Folha.svelte: da chave no fim da linha da assinatura
 *  (o tipo de retorno pode ter chaves) até a que fecha. */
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

// ---------- B01: Desfazer depois de abrir outro memorial, e Salvar grava A no caminho de B ----------
// Corrigido: abrir, novo e recuperar passam por trocarDocumento, que zera o histórico, os resultados e o destino.

test('B01: abrir outro memorial não empilha a folha de antes no Desfazer da folha nova', () => {
  // aplicar() faz hist.fazer(): depois de abrir B, Ctrl+Z voltava o conteúdo de A, e alcaArquivo continuava sendo B
  assert.doesNotMatch(corpo('abrir'), /\baplicar\(/);
  assert.match(corpo('abrir'), /trocarDocumento\(/);
});

test('B01: novo memorial também começa com histórico próprio', () => {
  assert.doesNotMatch(corpo('novo'), /\baplicar\(/);
  assert.match(corpo('novo'), /trocarDocumento\(/);
});

test('B01: a troca de documento zera histórico, resultados e destino juntos', () => {
  const c = corpo('trocarDocumento');
  assert.match(c, /hist\.reiniciar\(/);
  assert.match(c, /semResultadosVelhos\(\)/);
  assert.match(c, /alcaArquivo\s*=\s*destino\.alca/);
  assert.match(c, /nomeArquivo\s*=\s*destino\.nome/);
});

test('B01: recuperar deixa o destino vazio (a primeira gravação pede Salvar como)', () => {
  // antes, recuperar() não mexia em alcaArquivo: com B aberto, o Ctrl+S seguinte gravava a folha recuperada em B
  const c = corpo('recuperar');
  assert.doesNotMatch(c, /\baplicar\(/);
  assert.match(c, /trocarDocumento\([\s\S]*\{\s*alca:\s*null/);
});

// ---------- B02: exportar antes do recálculo mistura fórmula nova e resultado velho ----------
// Corrigido: as quatro saídas esperam calculoEmDia(), que calcula a folha de agora sem esperar os 400 ms.

for (const nome of ['copiarComoImagem', 'salvarComoImagem', 'exportarPdf', 'imprimir']) {
  test(`B02: ${nome} espera o cálculo da folha atual antes de usar os resultados`, () => {
    const c = corpo(nome);
    assert.match(c, /await\s+calculoEmDia\s*\(/);
    // a espera vem antes de usar os resultados (imagem) ou de pôr a folha no papel (PDF e impressão)
    const usa = Math.min(...['imagemAtual(', 'comoNoPapel('].map((t) => c.indexOf(t)).filter((k) => k >= 0));
    assert.ok(c.indexOf('calculoEmDia') < usa, nome);
  });
}

test('B02: os resultados só valem para a folha que foi calculada, e o erro do motor não deixa sair o velho', () => {
  const r = corpo('recalcular');
  assert.ok(r.indexOf('chaveCalculada = chave') > r.indexOf('if (meu !== pedido) return "superado"'), 'só a resposta do último pedido');
  assert.doesNotMatch(r.slice(r.indexOf('catch')), /chaveCalculada\s*=/, 'falha não marca como calculada');
  const c = corpo('calculoEmDia');
  assert.match(c, /chaveDoCalculo\(folha\) === chaveCalculada/);
  assert.match(c, /clearTimeout\(espera\)/, 'sem esperar os 400 ms');
  assert.match(c, /=== "erro"\)[\s\S]{0,200}?throw/);
  assert.match(c, /await tick\(\)/, 'a tela pinta os resultados novos antes do PDF e da impressão');
  assert.match(corpo('semResultadosVelhos'), /chaveCalculada = null/);
});

test('B02: a espera de 400 ms entre a edição e o cálculo é a que o auditor descreveu', () => {
  assert.match(corpo('agendarCalculo'), /setTimeout\(recalcular,\s*400\)/);
});

// ---------- B05: fechar ou trocar de memorial sem garantir a última edição ----------

test('B05: fechar a janela espera a página guardar a última edição (prevent_close, com prazo)', () => {
  // antes, o CloseRequested da janela "folha" só guardava o lugar e saía; a recuperação esperava 1,5 s
  assert.match(mainRs, /prevent_close\(\)/);
  assert.match(mainRs, /mclivre-fechar/);
  assert.match(mainRs, /PRAZO_FECHAR/);
  assert.match(folhaSvelte, /addEventListener\("mclivre-fechar"/);
  assert.match(corpo('sairGuardando'), /comPrazo\(guardarCopia\(true\)/); // reauditoria, achado 4: a falha chega aqui
});

test('B05: abrir, novo e recuperar com mudanças não salvas perguntam antes', () => {
  for (const nome of ['abrir', 'novo', 'recuperar']) assert.match(corpo(nome), /podeTrocar\(\)/, nome);
  assert.match(corpo('podeTrocar'), /naoSalva/);
  // abrir lê e confere o arquivo novo antes de perguntar: falhou ou cancelou, a folha de agora fica
  const a = corpo('abrir');
  assert.ok(a.indexOf('deTextoComMarca') < a.indexOf('podeTrocar()'));
});

test('B05: a cópia de recuperação sai logo depois de cada mudança, pelo documento', () => {
  assert.match(corpo('folhaMudou'), /setTimeout\(guardarCopia,\s*ESPERA_RECUPERACAO_MS\)/);
  assert.match(corpo('guardarCopia'), /rec\.gravar\(docId,/);
  assert.match(corpo('guardarCopia'), /hist\.atual/); // nunca a folha emprestada ao papel ou ao PDF do agente
});

// ---------- B06: o PDF do agente para outro memorial e a edição no meio ----------
// Corrigido: pdfDe recebe o nome do memorial pedido, marca ocupado antes da primeira espera e volta a folha do
// documento (a do histórico), não uma cópia de antes da espera.

test('B06: pdfDe recebe o nome do memorial pedido (campos {titulo} e {arquivo} do PDF)', () => {
  // antes, pdfDe(f) usava valoresDosCampos, com o nomeArquivo do memorial da tela
  assert.match(folhaSvelte, /function pdfDe\(\s*f\s*:\s*Folha\s*,\s*nome\s*:\s*string/);
  assert.match(folhaSvelte, /return pdfDe\(f, String\(p\.nome/);
  assert.match(corpo('pdfDe'), /nomeDoPapel = nome;/);
  assert.match(folhaSvelte, /valoresDosCampos = \$derived\(\{ titulo: folha\.titulo \|\| nomeDosCampos, arquivo: nomeDosCampos/);
});

test('B06: pdfDe avisa que está ocupado antes da primeira espera', () => {
  // antes: guardava `antes = folha`, esperava o motor e só então marcava ocupado; a edição feita nessa espera sumia
  const c = corpo('pdfDe');
  const ocupado = c.search(/agenteOcupado\s*=|noPapel\s*=\s*true/);
  assert.ok(ocupado >= 0 && ocupado < c.indexOf('await'));
});

test('B06: a volta do PDF traz a folha do documento, e a folha emprestada não recebe edição', () => {
  const c = corpo('pdfDe');
  const fim = c.slice(c.indexOf('finally'));
  assert.match(fim, /folha = hist\.atual/);
  assert.doesNotMatch(c, /const antes = folha/);
  assert.match(corpo('aplicar'), /if \(noPapel\)[^\n]*return;/);
  assert.match(corpo('teclaAntes'), /if \(noPapel\) \{ e\.preventDefault\(\); e\.stopPropagation\(\); return; \}/);
});

test('B06: o pedido de PDF é recusado quando a edição já começou (a proteção que existe)', () => {
  const estado = { caminhoAberto: null, pausado: false, editando: true, ocupado: false, agora: 0 };
  assert.ok(recusaDoPedido({ acao: 'exportar', formato: 'pdf' }, estado));
  assert.equal(recusaDoPedido({ acao: 'exportar', formato: 'png' }, estado), null);
  assert.ok(recusaDoPedido({ acao: 'exportar', formato: 'pdf' }, { ...estado, editando: false, ocupado: true }));
});
