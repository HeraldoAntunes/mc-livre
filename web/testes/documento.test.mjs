// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A troca de documento e a cópia de recuperação (auditoria B01 e B05): src/folha/documento.ts e o histórico novo.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Recuperacao, novoDocId, docIdValido, marcaSomenteLeitura, AVISO_SOMENTE_LEITURA, copiasGuardadas, comPrazo,
  ESPERA_RECUPERACAO_MS, PRAZO_FECHAR_MS } from '../src/folha/documento.ts';
import { Historico } from '../src/folha/historico.ts';

/** Um gravador de mentira: guarda as cópias num mapa; `atraso` segura cada gravação. */
function gravador(atraso = 0) {
  const disco = new Map();
  const log = [];
  return {
    disco, log,
    async gravar(doc, nome, texto) { if (atraso) await new Promise((r) => setTimeout(r, atraso)); disco.set(doc, { nome, texto }); log.push(`g ${doc} ${texto}`); },
    async descartar(doc) { disco.delete(doc); log.push(`d ${doc}`); },
  };
}

test('B01: o histórico reiniciado não volta ao memorial de antes', () => {
  const h = new Historico('A0');
  h.fazer('A1');
  h.fazer('A2');
  h.desfazer();
  h.reiniciar('B0');
  assert.equal(h.atual, 'B0');
  assert.equal(h.podeDesfazer(), false);
  assert.equal(h.podeRefazer(), false);
  assert.equal(h.desfazer(), 'B0'); // Ctrl+Z depois de abrir B fica em B
  h.fazer('B1');
  assert.equal(h.desfazer(), 'B0');
  assert.equal(h.desfazer(), 'B0');
});

test('B05: a cópia de A não é sobrescrita pela de B', async () => {
  const g = gravador();
  const r = new Recuperacao(g);
  r.gravar('da', 'A.mcl', 1, async () => 'texto A');
  r.gravar('db', 'B.mcl', 1, async () => 'texto B');
  await r.esperar();
  assert.deepEqual(g.disco.get('da'), { nome: 'A.mcl', texto: 'texto A' });
  assert.deepEqual(g.disco.get('db'), { nome: 'B.mcl', texto: 'texto B' });
});

test('B05: uma gravação velha que chega depois não passa por cima da nova', async () => {
  const g = gravador();
  const r = new Recuperacao(g);
  let soltar;
  const lenta = new Promise((ok) => { soltar = ok; });
  r.gravar('d', '', 1, async () => { await lenta; return 'rev 1'; });
  r.gravar('d', '', 2, async () => 'rev 2');
  r.gravar('d', '', 1, async () => 'rev 1 de novo');
  soltar();
  await r.esperar();
  assert.equal(g.disco.get('d').texto, 'rev 2');
});

test('B05: uma resposta tardia não recria a cópia descartada (salvou ou não salvar)', async () => {
  const g = gravador(5);
  const r = new Recuperacao(g);
  r.gravar('d', '', 3, async () => 'rev 3');
  r.descartar('d', 3);        // salvou na revisão 3
  r.gravar('d', '', 3, async () => 'rev 3 atrasada');
  await r.esperar();
  assert.equal(g.disco.has('d'), false);
  r.gravar('d', '', 4, async () => 'rev 4'); // editou depois de salvar: a cópia volta
  await r.esperar();
  assert.equal(g.disco.get('d').texto, 'rev 4');
});

test('B05: salvar a revisão 3 não apaga a cópia da 4, feita durante a gravação', async () => {
  const g = gravador();
  const r = new Recuperacao(g);
  r.gravar('d', '', 4, async () => 'rev 4');
  r.descartar('d', 3);
  await r.esperar();
  assert.equal(g.disco.get('d').texto, 'rev 4');
});

test('B05: falha ao gravar a cópia aparece para o professor', async () => {
  const avisos = [];
  const r = new Recuperacao({ async gravar() { throw new Error('disco cheio'); }, async descartar() {} }, (m) => avisos.push(m));
  await assert.rejects(r.gravar('d', '', 1, async () => 't'), /disco cheio/); // reauditoria, achado 4: quem espera fica sabendo
  assert.equal(avisos.length, 1);
  assert.match(avisos[0], /recuperação: disco cheio/);
  // a fila continua depois da falha
  const g = gravador();
  const r2 = new Recuperacao({ gravar: async (...a) => { if (a[2] === 'ruim') throw new Error('x'); return g.gravar(...a); }, descartar: g.descartar });
  r2.gravar('d', '', 1, async () => 'ruim').catch(() => {});
  r2.gravar('d', '', 2, async () => 'bom');
  await r2.esperar();
  assert.equal(g.disco.get('d').texto, 'bom');
});

test('B05: espera curta e prazo de fechar menor que o da janela', () => {
  assert.ok(ESPERA_RECUPERACAO_MS <= 500, 'a janela de perda é de no máximo meio segundo');
  assert.ok(PRAZO_FECHAR_MS < 5000, 'a janela fecha sozinha em 5 s (PRAZO_FECHAR, main.rs)');
});

test('comPrazo devolve true quando termina e false quando passa do prazo', async () => {
  assert.equal(await comPrazo(Promise.resolve(), 50), true);
  assert.equal(await comPrazo(new Promise(() => {}), 10), false);
  assert.equal(await comPrazo(Promise.reject(new Error('x')), 50), false);
});

test('identificador do documento: novo a cada chamada e no formato que a janela aceita', () => {
  const a = novoDocId(), b = novoDocId();
  assert.notEqual(a, b);
  for (const d of [a, b, novoDocId(0, () => 0), novoDocId(8.64e15, () => 0.999999)]) assert.ok(docIdValido(d), d);
  for (const d of ['', 'A', 'a/b', '..\\x', 'x'.repeat(41), 3, null]) assert.equal(docIdValido(d), false, String(d));
});

test('cópias guardadas: lista da janela, formato antigo e lixo', () => {
  assert.deepEqual(copiasGuardadas([{ doc: 'd1', nome: 'a.mcl', texto: 'mc-livre 1' }, { doc: '../x', texto: 't' }, { doc: 'd2', nome: '', texto: 'mc-livre 1' }]),
    [{ doc: 'd1', nome: 'a.mcl', texto: 'mc-livre 1' }, { doc: 'd2', nome: 'sem nome', texto: 'mc-livre 1' }]);
  assert.deepEqual(copiasGuardadas('mc-livre 1\n'), [{ doc: 'antiga', nome: 'sem nome', texto: 'mc-livre 1\n' }]);
  assert.deepEqual(copiasGuardadas(null), []);
  assert.deepEqual(copiasGuardadas(''), []);
});

test('somente leitura: a marca do motor, na resposta ou na folha', () => {
  assert.equal(marcaSomenteLeitura({ folha: {} }), null);
  assert.equal(marcaSomenteLeitura({ somente_leitura: false, folha: {} }), null);
  assert.equal(marcaSomenteLeitura({ somente_leitura: true }), AVISO_SOMENTE_LEITURA);
  assert.equal(marcaSomenteLeitura({ folha: { somente_leitura: true } }), AVISO_SOMENTE_LEITURA);
  assert.equal(marcaSomenteLeitura({ somente_leitura: 'versão 2 do formato' }), 'versão 2 do formato');
  assert.equal(marcaSomenteLeitura({ somente_leitura: { motivo: 'mc-livre 2' } }), 'mc-livre 2');
  // a forma do motor (formato.py): a marca e o motivo dentro da folha
  assert.equal(marcaSomenteLeitura({ folha: { somente_leitura: true, motivo_somente_leitura: 'este arquivo é da versão 2 do formato' } }),
    'Este arquivo é da versão 2 do formato.');
});

test('somente leitura: o agente não grava na folha aberta, mas lê e exporta', async () => {
  const { recusaDoPedido, RECUSAS } = await import('../src/folha/agenteAberto.ts');
  const e = { caminhoAberto: 'C:\\m\\a.mcl', pausado: false, editando: false, ocupado: false, agora: 0, somenteLeitura: true };
  assert.equal(recusaDoPedido({ acao: 'aplicar', caminho: 'C:\\m\\a.mcl' }, e), RECUSAS.leitura);
  assert.equal(recusaDoPedido({ acao: 'ler', caminho: 'C:\\m\\a.mcl' }, e), null);
  assert.equal(recusaDoPedido({ acao: 'exportar', formato: 'png' }, e), null);
  assert.equal(recusaDoPedido({ acao: 'aplicar', caminho: 'C:\\m\\a.mcl' }, { ...e, somenteLeitura: false }), null);
});

test('somente leitura na folha: Salvar e Salvar como desligados, sem cópia de recuperação, marca no salvar', async () => {
  const { readFileSync } = await import('node:fs');
  const f = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  const corpo = (nome) => { const i = f.indexOf(`function ${nome}(`); return f.slice(i, f.indexOf('\n  }\n', i)); };
  assert.match(corpo('salvar'), /if \(somenteLeitura\) \{ situacao = somenteLeitura; return false; \}/);
  assert.match(corpo('salvarComo'), /if \(somenteLeitura\) \{ situacao = somenteLeitura; return false; \}/);
  assert.match(corpo('guardarCopia'), /somenteLeitura \|\|/);
  assert.match(corpo('gravarEm'), /somente_leitura: true/);
  assert.match(f, /salvar: !!somenteLeitura/); // a barra se monta do catálogo: o Salvar desliga só para leitura
  assert.match(corpo('abrir'), /somenteLeitura: marcaSomenteLeitura\(resposta\)/);
});

test('o Salvar sugere o nome do arquivo de onde veio a cópia recuperada; senão, o título', async () => {
  const { nomeParaSalvar } = await import('../src/folha/documento.ts'), { lerGrade } = await import('../src/folha/regua.ts');
  assert.equal(nomeParaSalvar('Viga: aula 3', null), 'Viga_ aula 3.mcl');
  assert.equal(nomeParaSalvar('Viga', 'minha aula.mcl'), 'minha aula.mcl');
  assert.equal(nomeParaSalvar(undefined, null), 'memorial.mcl');
  assert.deepEqual([null, 'sim', 'nao'].map(lerGrade), [true, true, false]); // a grade é ligada de fábrica
});
