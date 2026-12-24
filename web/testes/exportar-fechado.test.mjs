// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Depois: PDF e imagem pelo agente com o MC Livre fechado (a janela só de exportar, janela/src/exportar.rs)
// e o Ctrl+Z que volta a outro memorial sem mostrar os resultados do de agora. Sem janela.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const folhaSvelte = readFileSync(new URL('../src/folha/Folha.svelte', import.meta.url), 'utf8');

test('Ctrl+Z para outro memorial: sai o resultado dos ids que mudaram de conteúdo, fica o dos iguais', async () => {
  const { resultadosQueSeguem } = await import('../src/folha/resultado.ts');
  const tabela = { id: 'b2', tabela: { linhas: 80, colunas: [] } };
  const res = { b1: { id: 'b1' }, b2: tabela, 'b3~f1': { id: 'b3~f1' }, b4: { id: 'b4' } };
  const agora = [
    { id: 'b1', tipo: 'formula', conteudo: 'a:=3' },
    { id: 'b2', tipo: 'formula', conteudo: 'k:=1..80' },
    { id: 'b3', tipo: 'texto', conteudo: 'texto com [LaTeX]{b:=2a}' },
    { id: 'b4', tipo: 'formula', conteudo: 'c=' },
  ];
  const outro = [
    { id: 'b1', tipo: 'formula', conteudo: 'a:=3' },        // igual: o resultado segue
    { id: 'b2', tipo: 'texto', conteudo: 'outro memorial' }, // mesmo id, outro tipo: sai (a tabela de 80 linhas)
    { id: 'b3', tipo: 'texto', conteudo: 'outro texto' },   // texto mudou: a fórmula dele sai
  ];                                                        // b4 sumiu: sai
  const r = resultadosQueSeguem(res, agora, outro);
  assert.equal(r.tirou, true);
  assert.deepEqual(Object.keys(r.resultados), ['b1']);
  const mesmo = resultadosQueSeguem(res, agora, agora.map((x) => ({ ...x })));
  assert.equal(mesmo.tirou, false);
  assert.equal(mesmo.resultados, res, 'nada mudou: o mesmo objeto (sem redesenho)');
});

test('desfazer e refazer passam a folha de antes para limpar os resultados velhos e o cálculo que ainda vinha', () => {
  assert.match(folhaSvelte, /function desfazer\(\) \{ (?:if \(noPapel\) return; )?const antes = folha; folha = hist\.desfazer\(\); depoisDoHistorico\(antes\); \}/);
  assert.match(folhaSvelte, /function refazer\(\) \{ (?:if \(noPapel\) return; )?const antes = folha; folha = hist\.refazer\(\); depoisDoHistorico\(antes\); \}/);
  const i = folhaSvelte.indexOf('function depoisDoHistorico(antes: Folha)');
  const corpo = folhaSvelte.slice(i, folhaSvelte.indexOf('\n  }', i));
  assert.match(corpo, /resultadosQueSeguem\(resultados, antes\.regioes, folha\.regioes\)/);
  assert.match(corpo, /if \(seguem\.tirou\) \{ pedido\+\+; resultados = seguem\.resultados; \}/);
});

test('modo de exportar: um pedido e fecha, sem ler nem gravar a cópia de recuperação do professor', () => {
  assert.match(folhaSvelte, /invocar\("modo_exportar"\)/);
  assert.match(folhaSvelte, /if \(!v\) lerRecuperacao\(\)/, 'a recuperação só é lida fora do modo de exportar');
  // a cópia sai por guardarCopia (auditoria B05), que não grava no modo de exportar
  const grava = folhaSvelte.indexOf('function guardarCopia(');
  assert.ok(grava >= 0, 'guardarCopia');
  assert.match(folhaSvelte.slice(grava, grava + 200), /if \(soExportar \|\|.*\) return/, 'nem gravada');
  assert.match(folhaSvelte, /while \(await umaVolta\(atendente, invocar\)\) \{\s*if \(await modo\) \{ clearInterval\(vigia\); await invocar\("sair"\); return; \}/);
});

test('a janela de exportar nasce fora da tela, sem barra de tarefas, sem foco e com perfil próprio', () => {
  const main = readFileSync(new URL('../../janela/src/main.rs', import.meta.url), 'utf8');
  const i = main.indexOf('fn criar_exportadora');
  const corpo = main.slice(i, main.indexOf('\n}\n', i));
  for (const item of ['lugar_ao_nascer', 'longe_das_telas', 'set_position', '.skip_taskbar(true)', '.focused(false)', '.focusable(false)', '.decorations(false)',
    'argumentos_do_webview', 'data_directory', '"exportar"']) assert.ok(corpo.includes(item), `falta ${item}`);
  assert.doesNotMatch(corpo, /\.visible\(false\)/, 'escondida, o WebView2 não nasce (0x80070578)');
  const principal = main.slice(main.indexOf('fn main()'), main.indexOf('fn rodar()'));
  assert.ok(principal.indexOf('pedido_nos_argumentos') < principal.indexOf('instalador::pedido()'),
    'o modo de exportar vem antes do instalador e da tela de abertura');
  assert.match(main, /aquecer\(\)\.is_err\(\) && !so_exportar/, 'sem caixa de aviso do motor no modo de exportar');
  // o fechar espera a página (auditoria B05) só fora do modo de exportar; o lugar só se guarda fora dele
  assert.match(main, /if !exportar::ligado\(\) && agora == Fechamento::Aberta \{ guardar_lugar\(w\); \}/, 'não troca o lugar guardado da janela do professor');
  assert.match(main, /fn ao_pedir_fechar[^{]*\{\s*if rotulo != "folha" \|\| so_exportar \{ return \(AoFechar::Fechar, agora\); \}/, 'a janela de exportar não espera nem guarda o lugar');
});
