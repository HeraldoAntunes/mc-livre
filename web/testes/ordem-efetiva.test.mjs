// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import assert from 'node:assert/strict';
import * as m from '../src/folha/modelo.ts';
import { Historico } from '../src/folha/historico.ts';

const r = (id, x, y, conteudo, tipo = 'formula') => ({ id, tipo, pagina: 1, x, y, w: 35, h: 9, conteudo });
const folha = (...regioes) => ({ ...m.novaFolha(), regioes, proximo: 10 });

test('legenda não inicia faixa, inclusive ao desfazer e refazer a seção', () => {
  const f = folha(r('a', 20, 20, 'q:=12'), r('b', 20, 35, 'r:=3'), r('c', 135, 263, 'Vazão', 'texto'),
    r('d', 80, 264, 'q*r='), r('e', 20, 266, 'q:=7'));
  const [g, s] = m.criarSecao(f, ['b'], [1, 20, 35]);
  assert.ok(s);
  const hist = new Historico(f, m.mesmaFolha);
  for (const v of [f, hist.fazer(g), hist.desfazer(), hist.refazer(), m.alternarSecao(g, s)]) {
    assert.deepEqual(m.ordemDoMotor(v), ['a', 'b', 'e', 'd']);
  }
  assert.deepEqual(m.ordemDoMotor(m.mover(f, ['e'], 0, 8, false)), ['a','b','d','e']);
});

test('trechos de duas caixas na mesma abscissa não se separam por medida ou paginação', () => {
  const t = '[q=]{formula} e [r=]{formula}';
  const f = folha(r('a', 20, 250, t, 'texto'), r('b', 20, 251, t, 'texto'), r('c', 90, 255, 'q:=2'));
  const ids = ['a~f1', 'b~f1', 'a~f2', 'b~f2', 'c'];
  assert.deepEqual(m.ordemDoMotor(f), ids);
  for (const g of [m.medir(f, 'a', 45, 35), m.separarCobertas(f), m.inserirQuebra(f, 1, 240)[0]]) {
    assert.deepEqual(m.ordemDoMotor(g), ids);
  }
});


test('a região com id terminado em ~f1 é dona das suas opções e não é um trecho', () => {
  const f = folha(r('a', 20, 20, 'q:=12'), r('r~f1', 20, 40, 'q:=7'), r('c', 20, 60, 'q*3='),
    r('t~f2', 20, 75, '[q=]{formula}', 'texto'));
  const enviados = m.itensDoMotor(f, (item) => ({ desligada: item.id === 'r~f1' }));
  assert.equal(enviados[1].desligada, true);
  assert.equal(Object.hasOwn(enviados[3], 'desligada'), false);
  assert.deepEqual(m.ordemDeLeitura(f), ['a', 'r~f1', 'c', 't~f2']);
  assert.deepEqual(m.ordemDoMotor(f), ['a', 'r~f1', 'c', 't~f2~f1']);
});

test('o destino de um texto capaz de receber fórmula respeita a seção trancada', () => {
  const f = folha(r('a', 20, 20, 'q:=12'), r('b', 20, 35, 'r:=3'),
    { ...r('s', 15, 55, 'S', 'secao'), trancada: true }, { ...r('u', 20, 105, 'r*q='), secao: 's' });
  for (const valor of ['', 'Vazão', '[q:=7]{formula}']) {
    const [g, id] = m.criarRegiao(f, 'texto', 1, 110, 80, valor);
    assert.equal(m.foraDaOrdem(f, g, [id]), true);
    const [h, n] = m.criarRegiao(f, 'texto', 1, 110, 140, valor);
    assert.equal(m.foraDaOrdem(f, h, [n]), false);
    assert.equal(m.foraDaOrdem(h, m.mover(h, [n], 0, -60), [n]), true);
  }
});

test('a abertura não converte texto antigo quando a conversão inverte as outras contas', async () => {
  const texto = await import('../src/textoLivre.ts');
  const f = folha(r('a', 20, 20, 'q:=12'), r('b', 135, 63, 'Vazao\\:total'),
    r('d', 80, 64, 'q*3='), r('e', 20, 66, 'q:=7'));
  const abrir = (v) => texto.converterNaAbertura(v);
  assert.deepEqual(m.ordemDoMotor(abrir(f)).filter(id => id !== 'b'), ['a', 'd', 'e']);
  assert.equal(abrir(folha(f.regioes[1])).regioes[0].tipo, 'texto');
});

test('ao medir, o deslocamento de uma faixa usa o décimo de milímetro que será salvo', () => {
  const f = folha(r('a', 20, 30, 'q:=12'), r('b', 20, 45.2, 'Vazão', 'texto'),
    r('d', 120, 46.8, 'q*3='), r('e', 60, 64.1, 'q:=7'));
  f.regioes.forEach(q => { q.w = 26; });
  const g = m.medir(f, 'a', 26, 30);
  assert.equal(m.cobre(g.regioes[0], g.regioes[1]), false);
  const salvo = { ...g, regioes: g.regioes.map(q => ({ ...q, y: Math.round(q.y * 10) / 10 })) };
  assert.deepEqual(m.ordemDoMotor(g), ['a', 'd', 'e']);
  assert.deepEqual(m.ordemDoMotor(salvo), m.ordemDoMotor(g));
});

test('o ponto de inserção acompanha o deslocamento no mesmo décimo que vai para o arquivo', () => {
  const f = folha(r('a', 20, 30, 'q:=12'), r('b', 20, 45.2, 'Vazão', 'texto'), r('e', 60, 64.1, 'q:=7'));
  const g = m.medir(f, 'a', 26, 30);
  const p = m.pontoDepoisDaMedida(f, g, [1, 120, 46.8]);
  assert.deepEqual(p, [1, 120, 61.6]);
  const [h, id] = m.criarRegiao(g, 'formula', ...p, 'q*3=', [26, 9], false);
  // Na rc.5 o gabarito era a, e, id porque 64,1 - 61,6 em binário
  // dá menos de 2,5. Em décimos são 25 exatos, portanto faixas distintas.
  assert.deepEqual(m.ordemDoMotor(h), ['a', id, 'e']);
});

test('reabrir seção após salvar conserva o espaço da conta entre textos com trechos intercalados', () => {
  const t = '[q=]{formula} e [r=]{formula}';
  const f = folha({ ...r('s', 15, 30, 'Dados', 'secao'), h: 7, w: 180 },
    { ...r('u', 20, 40, 'q:=7'), secao: 's' }, r('a', 20, 50, t, 'texto'), r('b', 20, 51, t, 'texto'));
  const fechada = m.alternarSecao(f, 's');
  const salva = { ...fechada, regioes: fechada.regioes.map(({ recuo, ...v }) => v) };
  const g = m.alternarSecao(m.comRecuos(salva, m.recuosParaTexto(fechada)), 's');
  assert.deepEqual(m.ordemDoMotor(g), m.ordemDoMotor(f));
  assert.ok(!g.regioes[0].fechada && g.regioes.slice(2).every(x => !m.cobre(g.regioes[1], x)));
});

test('uma edição recusada não cria histórico e a folha manda o editor reler o conteúdo', () => {
  const t = '[q=]{formula} e [r=]{formula}';
  const f = folha(r('a', 80, 51, t, 'texto'), r('b', 80, 52.6, t, 'texto'));
  const [g, id] = m.criarRegiao(f, 'formula', 1, 15, 50, '', m.CAIXA_MINIMA, false);
  const tentativa = m.mudarConteudo(g, id, 'q:=7');
  assert.equal(tentativa, g);
  const codigo = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');
  const ini = codigo.indexOf('  function aplicar(nova: Folha');
  const trecho = codigo.slice(ini, codigo.indexOf('\n  }', ini) + 4);
  const executar = new Function('folha', 'nova', 'chave', `
    let voltas = 0, noPapel = false, avisos = 0;
    function avisarMudancaDeOrdem() { avisos++; }
    ${stripTypeScriptTypes(trecho)}
    aplicar(nova, chave);
    return [avisos, voltas];
  `);
  assert.deepEqual(executar(g, tentativa, 'conteudo:' + id), [1, 1]);
});

test('a distância de 2,5 mm entre posições gravadas separa faixas em toda a página', () => {
  for (let decimos = 100; decimos < 2800; decimos++) {
    const topo = decimos / 10;
    for (const intervalo of [24, 25, 26]) {
      const y = (decimos + intervalo) / 10;
      const f = folha(r('a', 80, topo, 'q='), r('b', 20, y, 'q:=7'));
      assert.deepEqual(m.ordemDoMotor(f), intervalo < 25 ? ['b', 'a'] : ['a', 'b']);
    }
  }
});

test('arrastar até a margem da folha Carta conserva a ordem do arquivo antes de salvar', () => {
  const f = { ...m.novaFolha('Carta', 'retrato'), regioes: [
    r('a', 20, 20, 'q:=17'), r('d', 80, 252, 'q*4='), { ...r('e', 20, 150, 'q:=6'), h: 9.9 },
  ] };
  const g = m.mover(f, ['e'], 0, 104.4);
  assert.equal(g.regioes[2].y, 254.5);
  assert.deepEqual(m.ordemDoMotor(g), ['a', 'd', 'e']);
  for (const papel of ['Carta', 'A4']) {
    for (let h = 70; h < 220; h++) {
      const prova = { ...f, papel, regioes: [f.regioes[0], { ...f.regioes[2], h: h / 10 }] };
      const rodape = Math.round((m.tamanhoPagina(prova)[1] - prova.margem) * 10 - h) / 10;
      const v = m.mover(prova, ['e'], 0, rodape - 150 - 0.01);
      const y = v.regioes[1].y;
      assert.equal(y, Math.round(y * 10) / 10);
    }
  }
});
