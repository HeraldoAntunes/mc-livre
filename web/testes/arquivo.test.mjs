// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a folha da tela <-> a folha do arquivo (src/folha/arquivo.ts), sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { folhaParaArquivo, arquivoParaFolha } from '../src/folha/arquivo.ts';
import { criarRegiao, novaFolha } from '../src/folha/modelo.ts';
import { paraTexto, deTexto } from '../src/folha.ts';

const doArquivo = {
  titulo: 'Divisor', papel: 'Carta', orientacao: 'paisagem', criado_por: 'professor',
  cabecalho_extra: { cor_de_fundo: 'creme' }, outros_blocos: [{ tipo: 'lixeira', atributos: {}, conteudo: '' }],
  regioes: [
    { id: 'b2', tipo: 'formula', pagina: 1, x: 20, y: 40, w: 40, h: 10, conteudo: 'x:=2', legenda: 'tensão' },
    { id: 'r7', tipo: 'texto', pagina: 2, x: 20, y: 20, w: 60, h: 10, conteudo: 'Título' },
  ],
};

test('ida e volta sem perder o que a tela não usa', () => {
  const f = arquivoParaFolha(doArquivo);
  assert.equal(f.papel, 'Carta');
  assert.equal(f.orientacao, 'paisagem');
  assert.equal(f.regioes.length, 2);
  assert.deepEqual(folhaParaArquivo(f), doArquivo);
});

test('ids novos não repetem os do arquivo', () => {
  const f = arquivoParaFolha(doArquivo);
  assert.equal(f.proximo, 8);
  const [g, id] = criarRegiao(f, 'formula', 1, 100, 100);
  assert.equal(id, 'r8');
  assert.equal(folhaParaArquivo(g).regioes.length, 3);
});

test('folha nova vira arquivo vazio com papel e orientação', () => {
  const d = folhaParaArquivo(novaFolha());
  assert.deepEqual({ papel: d.papel, orientacao: d.orientacao, regioes: d.regioes }, { papel: 'A4', orientacao: 'retrato', regioes: [] });
});

test('o texto passa pelo motor (comandos da janela)', async () => {
  const chamadas = [];
  globalThis.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => {
    chamadas.push(cmd);
    return cmd === 'folha_para_texto' ? { id: 1, texto: 'mc-livre 1\n' } : { id: 2, folha: doArquivo };
  } };
  try {
    assert.equal(await paraTexto(folhaParaArquivo(novaFolha())), 'mc-livre 1\n');
    assert.deepEqual(await deTexto('mc-livre 1\n'), doArquivo);
    assert.deepEqual(chamadas, ['folha_para_texto', 'texto_para_folha']);
  } finally {
    delete globalThis.__TAURI_INTERNALS__;
  }
});

// Arquivo → Recentes (até 10, lembrados)
import { lerRecentes, lembrarRecente, esquecerRecente, MAX_RECENTES } from '../src/folha/arquivo.ts';

test('Recentes: o último no topo, sem repetir, no máximo 10', () => {
  let l = [];
  for (let k = 1; k <= 12; k++) l = lembrarRecente(l, `memorial-${k}.mcl`, `2026-12-14T10:${String(k).padStart(2, '0')}:00Z`);
  assert.equal(l.length, MAX_RECENTES);
  assert.equal(l[0].nome, 'memorial-12.mcl');
  assert.ok(!l.some((r) => r.nome === 'memorial-1.mcl'), 'o mais antigo saiu');
  l = lembrarRecente(l, 'memorial-5.mcl', 'agora');
  assert.equal(l[0].nome, 'memorial-5.mcl');
  assert.equal(l.filter((r) => r.nome === 'memorial-5.mcl').length, 1);
  assert.ok(!esquecerRecente(l, 'memorial-5.mcl').some((r) => r.nome === 'memorial-5.mcl'));
});

test('Recentes: lista guardada lida com cuidado', () => {
  assert.deepEqual(lerRecentes(null), []);
  assert.deepEqual(lerRecentes('lixo{'), []);
  assert.deepEqual(lerRecentes('{"nome":"a.mcl"}'), []);
  const l = lerRecentes(JSON.stringify([{ nome: 'a.mcl', quando: 'x' }, { nome: 'a.mcl' }, { nome: '..\\\\fora.mcl' },
    { nome: '' }, { nome: 3 }, ...Array.from({ length: 20 }, (_, k) => ({ nome: `m${k}.mcl` }))]));
  assert.equal(l.length, MAX_RECENTES);
  assert.deepEqual(l[0], { nome: 'a.mcl', quando: 'x' });
  assert.ok(!l.some((r) => r.nome.includes('\\')));
});

// a quebra de página volta do arquivo e vai para ele (antes, sumia ao abrir pela janela)
test('quebra de página na ida e volta', () => {
  const d = { ...doArquivo, papel: 'A4', orientacao: 'retrato', regioes: [...doArquivo.regioes,
    { id: 'r9', tipo: 'quebra', pagina: 1, x: 15, y: 60, conteudo: '' }] };
  const f = arquivoParaFolha(d);
  const q = f.regioes.find((r) => r.id === 'r9');
  assert.deepEqual([q.tipo, q.pagina, q.x, q.y, q.w, q.h], ['quebra', 1, 15, 60, 180, 4]);
  const volta = folhaParaArquivo(f).regioes.find((r) => r.id === 'r9');
  assert.deepEqual([volta.tipo, volta.pagina, volta.x, volta.y], ['quebra', 1, 15, 60]);
  assert.equal(f.proximo, 10);
});

test('salvar no campo de letras leva a escrita intacta ao mesmo leitor do cálculo', () => {
  const uma = (conteudo, tipo = 'formula') => folhaParaArquivo({ ...arquivoParaFolha(doArquivo), regioes: [{ id: 'r1', tipo, pagina: 1, x: 1, y: 1, w: 9, h: 9, conteudo }] }).regioes[0];
  const campo = '\\texttt{3/4 [in] =}';
  assert.equal(uma(campo).conteudo, campo);
  assert.equal('ao_sair' in uma(campo), false);
  for (const c of ['\\texttt{25/12/2031 =}', 'x:=2']) assert.equal('ao_sair' in uma(c), false, c); // a data continua recusada, e a fórmula comum não muda
  assert.equal('ao_sair' in uma('\\texttt{3/4 [in] =}', 'texto'), false);
});

test('2^{^{a}}, de quem apertou o ^ duas vezes, abre como 2^{a}; com dúvida, fica como está', async () => {
  const { semExpoenteNoVazio, arquivoParaFolha: abrir } = await import('../src/folha/arquivo.ts');
  for (const [antes, depois] of [['2^{^{a}}=', '2^{a}='], ['2^{^2}', '2^{2}'], ['x^{{}^{a+1}}', 'x^{a+1}'], ['x^{\\placeholder{}^{a}}', 'x^{a}'], ['2^{^{^{a}}}', '2^{a}'], ['e^{^{\\frac{1}{2}}}', 'e^{\\frac{1}{2}}'],
    ['2^{^{a}b}', '2^{^{a}b}'], ['2^{b^{a}}', '2^{b^{a}}'], ['2^{x^2}', '2^{x^2}'], ['a^{2}', 'a^{2}'], ['^{a}', '^{a}']]) assert.equal(semExpoenteNoVazio(antes), depois, antes);
  const regiao = (tipo) => ({ papel: 'A4', orientacao: 'retrato', regioes: [{ id: 'r1', tipo, x: 20, y: 20, w: 30, h: 8, conteudo: '2^{^{a}}=' }] });
  assert.equal(abrir(regiao('formula')).regioes[0].conteudo, '2^{a}=');
  assert.equal(abrir(regiao('texto')).regioes[0].conteudo, '2^{^{a}}=');
});
