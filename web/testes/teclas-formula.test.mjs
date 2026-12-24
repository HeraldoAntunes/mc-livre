// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// as teclas dentro da fórmula (src/teclasFormula.ts e a tabela ATALHOS_FORMULA de src/menus.ts), sem
// janela. O editor (MathField.svelte) só aplica o que estas regras dizem.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { trocaGrega, acaoDoPonto, atalhoDoEventoNaFormula, LATINA_PARA_GREGA, partirFila, MATRIZ_NA_FILA } from '../src/teclasFormula.ts';
import { LATEX_UNIDADE, LATEX_DERIVADA, LATEX_INTEGRAL, comandoDoAtalho, atalhoDoEvento } from '../src/menus.ts';

const web = join(dirname(fileURLToPath(import.meta.url)), '..');

const tecla = (key, extra = {}) => atalhoDoEventoNaFormula({ key, ...extra });

test('a tabela da fórmula: cada tecla faz o que a tabela diz', () => {
  assert.deepEqual(tecla('\\').acao, { tipo: 'inserir', latex: '\\sqrt{#0}' });
  assert.deepEqual(tecla('\\', { ctrlKey: true }).acao, { tipo: 'inserir', latex: '\\sqrt[#?]{#0}' });
  assert.deepEqual(tecla('g', { ctrlKey: true }).acao, { tipo: 'grega' });
  assert.deepEqual(tecla('=', { ctrlKey: true }).acao, { tipo: 'inserir', latex: '\\equiv ' });
  assert.deepEqual(tecla('+', { ctrlKey: true, shiftKey: true }).acao, { tipo: 'inserir', latex: '\\equiv ' });
  assert.deepEqual(tecla("'").acao, { tipo: 'inserir', latex: LATEX_UNIDADE });
  assert.deepEqual(tecla('e', { ctrlKey: true }).acao, { tipo: 'lista', modo: 'funcoes' });
  assert.deepEqual(tecla(' ', { ctrlKey: true }).acao, { tipo: 'lista', modo: 'tudo' });
  assert.deepEqual(tecla('?', { shiftKey: true }).acao, { tipo: 'inserir', latex: LATEX_DERIVADA });
  assert.deepEqual(tecla('&', { shiftKey: true }).acao, { tipo: 'inserir', latex: LATEX_INTEGRAL });
  assert.deepEqual(tecla('.').acao, { tipo: 'ponto' });
  assert.deepEqual(tecla(':').acao, { tipo: 'inserir', latex: ':=' });
  assert.deepEqual(tecla('*').acao, { tipo: 'inserir', latex: '\\cdot' });
  // o mesmo LaTeX que o motor lê e que a paleta insere
  assert.equal(LATEX_DERIVADA, '\\frac{\\mathrm{d}}{\\mathrm{d}x}#0');
  assert.equal(LATEX_INTEGRAL, '\\int_{#?}^{#?}#0\\,\\mathrm{d}x');
});

test('teclas que seguem para o editor', () => {
  for (const [k, x] of [['a', {}], ['2', {}], ['/', {}], ['^', {}], ['z', { ctrlKey: true }],
    ['Enter', {}], ['Tab', {}], ['Dead', {}], [' ', {}]]) assert.equal(tecla(k, x), undefined, k);
  // o `_` passou a ser da tabela: abre o índice com as letras uma a uma, como o `.`
});

test('Ctrl+G troca a letra antes do cursor pela grega, e de volta', () => {
  assert.equal(trocaGrega('x:=2\\cdot a'), '\\alpha');
  assert.equal(trocaGrega('w'), '\\omega');
  assert.equal(trocaGrega('D'), '\\Delta');
  assert.equal(trocaGrega('q'), '\\theta');
  assert.equal(trocaGrega('2\\cdot\\alpha'), 'a', 'grega volta a latina');
  assert.equal(trocaGrega('\\Omega '), 'W');
  assert.equal(trocaGrega('\\cdot'), null, 'comando que não é letra');
  assert.equal(trocaGrega('2'), null);
  assert.equal(trocaGrega('\\mathrm{m}'), null);
  assert.equal(trocaGrega(''), null);
  assert.equal(trocaGrega('j'), null, 'letra sem grega própria');
  // toda grega da tabela volta para a sua letra
  for (const [l, g] of Object.entries(LATINA_PARA_GREGA)) assert.equal(trocaGrega(g), l, g);
});

test('ponto depois de letra ou nome vira índice; depois de algarismo, vírgula', () => {
  assert.equal(acaoDoPonto('v'), 'subscrito');
  assert.equal(acaoDoPonto('P:=V'), 'subscrito');
  assert.equal(acaoDoPonto('2\\cdot\\sigma'), 'subscrito');
  assert.equal(acaoDoPonto('12'), 'virgula');
  assert.equal(acaoDoPonto('x:=3{,}1'), 'virgula');
  assert.equal(acaoDoPonto('x+'), null);
  assert.equal(acaoDoPonto(''), null);
  assert.equal(acaoDoPonto('v_{ma'), null, 'já dentro do índice');
  assert.equal(acaoDoPonto('R_1'), null);
  assert.equal(acaoDoPonto('v_{max}'), null);
  assert.equal(acaoDoPonto('2\\left\\lbrack \\mathrm{k'), null, 'dentro da unidade');
  assert.equal(acaoDoPonto('2\\left\\lbrack \\mathrm{kN}\\right\\rbrack \\cdot L'), 'subscrito');
  assert.equal(acaoDoPonto('\\cdot'), null);
});

import { teclaNoIndice } from '../src/teclasFormula.ts';

test('com o índice aberto pelo ponto, letras entram, espaço e operador fecham', () => {
  assert.equal(teclaNoIndice({ key: 'm' }), 'letra');
  assert.equal(teclaNoIndice({ key: '2' }), 'letra');
  assert.equal(teclaNoIndice({ key: ' ' }), 'sair');
  for (const k of [':', '=', '+', '*', '/', '^', '(', ';']) assert.equal(teclaNoIndice({ key: k }), 'sair-e-seguir', k);
  assert.equal(teclaNoIndice({ key: 'ArrowRight' }), 'nada');
  assert.equal(teclaNoIndice({ key: 'z', ctrlKey: true }), 'nada');
});

import { passosAteDepoisDoDx } from '../src/teclasFormula.ts';

test('= logo antes do dx da integral pula o dx', () => {
  assert.equal(passosAteDepoisDoDx('\\,dx'), 3);
  assert.equal(passosAteDepoisDoDx('\\,\\mathrm{d}t'), 3);
  assert.equal(passosAteDepoisDoDx('\\,d\\theta'), 3);
  assert.equal(passosAteDepoisDoDx('+1\\,dx'), 0, 'o cursor não está no fim do corpo');
  assert.equal(passosAteDepoisDoDx(''), 0);
});

// a regra de cada tecla mora em teclaNaFormula, e as teclas guardadas antes de a fórmula abrir
// (digitação rápida no ponto) passam por ela também. Um editor de mentira guarda o LaTeX com o cursor no fim.
import { teclaNaFormula, semPontoDigitado, digitarNaFormula } from '../src/teclasFormula.ts';

function editorFalso() {
  let texto = '';
  let abertos = 0;
  return {
    get texto() { return texto + '}'.repeat(abertos); },
    antes: () => texto,
    depois: () => '',
    executeCommand(c) {
      const [nome, arg] = Array.isArray(c) ? c : [c];
      if (nome === 'insert' || nome === 'typedText') texto += arg;
      else if (nome === 'moveToSubscript') { texto += '_{'; abertos++; }
      else if (nome === 'moveAfterParent') { texto += '}'; abertos--; }
      else if (nome === 'deleteBackward') texto = texto.slice(0, -1);
    },
  };
}

function digitar(t) {
  const ed = editorFalso();
  digitarNaFormula(ed, t, { indice: false });
  return semPontoDigitado(ed.texto);
}

test('teclas guardadas antes de a fórmula abrir seguem as regras da fórmula (R.1:4.7)', () => {
  assert.equal(digitar('R.1:4.7'), 'R_{1}:=4{,}7');
  assert.equal(digitar('v.max:12.5+R.sin*2'), 'v_{max}:=12{,}5+R_{sin}\\cdot2');
  assert.equal(digitar('x:2'), 'x:=2');
});

test('o ponto com três algarismos depois fica marcado, para o motor mostrar as duas leituras', () => {
  assert.equal(digitar('1.000='), '1\\mathord{,}000=');
  assert.equal(digitar('x:12.345+0.125'), 'x:=12\\mathord{,}345+0{,}125');
  assert.equal(semPontoDigitado('1{,}234\\mathord{,}56='), '1{,}234\\mathord{,}56=');
  assert.equal(digitar('1.000.000+2='), '1000000+2=');
  assert.equal(semPontoDigitado('x:=2.5+1.000'), 'x:=2{,}5+1\\mathord{,}000'); // colado
  assert.equal(semPontoDigitado('1\\mathord{,}234{,}56='), '1234{,}56=');
  assert.equal(semPontoDigitado('1\\mathord{,}234\\mathord{,}'), '1\\mathord{,}234\\mathord{,}'); // ainda digitando
  for (const [t, quer] of [['12.5=', '12{,}5='], ['3.1416=', '3{,}1416='], ['1234.567=', '1234{,}567='], ['1.0005=', '1{,}0005='], ['1.=', '1{,}=']]) assert.equal(digitar(t), quer);
  assert.equal(semPontoDigitado('1{,}000='), '1{,}000='); // a vírgula digitada é vírgula
});

test('o _ abre o índice com as letras uma a uma (v_max não vira \\max)', () => {
  assert.deepEqual(tecla('_', { shiftKey: true }).acao, { tipo: 'indice' });
  assert.equal(digitar('v_max:3'), 'v_{max}:=3');
  assert.equal(digitar('P_sin+1'), 'P_{sin}+1');
  // com nada antes, o editor faz o de sempre
  const ed = editorFalso();
  assert.equal(teclaNaFormula(ed, { key: '_' }, { indice: false }).tipo, 'seguir');
});

test('teclaNaFormula: lista, grega e tecla comum', () => {
  const ed = editorFalso();
  assert.deepEqual(teclaNaFormula(ed, { key: 'e', ctrlKey: true }, { indice: false }), { tipo: 'lista', modo: 'funcoes' });
  assert.equal(teclaNaFormula(ed, { key: 'a' }, { indice: false }).tipo, 'seguir');
  ed.executeCommand(['typedText', 'a']);
  assert.equal(teclaNaFormula(ed, { key: 'g', ctrlKey: true }, { indice: false }).tipo, 'tratada');
  assert.equal(ed.texto, '\\alpha');
});

// ----, etapa 5: matriz, índice com colchete, →, aspas e faixa ----
import { latexDaMatriz, setaNoFim, colcheteAbreIndice, LATEX_INDICE, LATEX_TEXTO, PEDIR_MATRIZ } from '../src/teclasFormula.ts';

function campoFalso(inicial = '', extra = {}) {
  const { depois = '', ...resto } = extra;
  const c = { texto: inicial, cmds: [], antes() { return this.texto; }, depois: () => depois, ...resto,
    executeCommand(cmd) {
      this.cmds.push(cmd);
      const [nome, arg] = Array.isArray(cmd) ? cmd : [cmd];
      if (nome === 'insert' || nome === 'typedText') this.texto += arg;
      else if (nome === 'deleteBackward') this.texto = /(\\mathord)?\{,\}$/.test(this.texto) ? this.texto.replace(/(\\mathord)?\{,\}$/, '') : this.texto.endsWith('=') ? this.texto.slice(0, -1) : this.texto.slice(0, -1);
      else if (nome === 'moveToSubscript') this.texto += '_';
    } };
  return c;
}

test('Ctrl+M: o quadro da matriz e o bmatrix que o motor lê', () => {
  assert.deepEqual(tecla('m', { ctrlKey: true }).acao, { tipo: 'matriz' });
  assert.deepEqual(teclaNaFormula(campoFalso(), { key: 'm', ctrlKey: true }, { indice: false }), { tipo: 'matriz' });
  assert.equal(latexDaMatriz(2, 3), '\\begin{bmatrix}#?&#?&#?\\\\#?&#?&#?\\end{bmatrix}');
  assert.equal(latexDaMatriz(1, 1), '\\begin{bmatrix}#?\\end{bmatrix}');
  assert.equal(latexDaMatriz(0, 99), latexDaMatriz(1, 10), 'de 1 a 10 linhas e colunas');
  assert.ok(PEDIR_MATRIZ.startsWith('\u0000'), 'o pedido do quadro nunca é LaTeX de verdade');
});

test('linha e coluna da matriz só valem dentro dela', () => {
  for (const [k, m, cmd] of [['Enter', { altKey: true }, 'addRowAfter'], ['Enter', { altKey: true, shiftKey: true }, 'addColumnAfter'],
    ['Delete', { shiftKey: true }, 'removeRow'], ['Backspace', { shiftKey: true }, 'removeColumn']]) {
    const dentro = campoFalso('', { naMatriz: () => true });
    assert.equal(teclaNaFormula(dentro, { key: k, ...m }, { indice: false }).tipo, 'tratada', cmd);
    assert.deepEqual(dentro.cmds, [cmd]);
    const fora = campoFalso('', { naMatriz: () => false });
    assert.equal(teclaNaFormula(fora, { key: k, ...m }, { indice: false }).tipo, 'seguir', `${cmd} fora da matriz`);
  }
});

test('[ depois de um nome abre o índice v[i]; em outro lugar é o colchete de sempre', () => {
  assert.ok(colcheteAbreIndice('v'));
  assert.ok(colcheteAbreIndice('x:=\\alpha'));
  assert.ok(!colcheteAbreIndice('5'), 'depois de algarismo: unidade');
  assert.ok(!colcheteAbreIndice('x='), 'depois do =');
  assert.ok(!colcheteAbreIndice('5\\left\\lbrack \\mathrm{k'), 'dentro de uma unidade');
  const c = campoFalso('v');
  assert.equal(teclaNaFormula(c, { key: '[' }, { indice: false }).tipo, 'tratada');
  assert.equal(c.texto, `v_${LATEX_INDICE}`);
  assert.equal(teclaNaFormula(campoFalso('2'), { key: '[' }, { indice: false }).tipo, 'seguir');
});

test('Ctrl+. põe o → no fim: troca o = da pergunta, vale numa definição, não repete', () => {
  assert.equal(setaNoFim('(a+b)^2='), 'trocar');
  assert.equal(setaNoFim('f\\left(x\\right):=x^2+c'), 'pôr');
  assert.equal(setaNoFim('a+b\\to '), 'nada');
  assert.equal(setaNoFim('a:='), 'pôr', 'o := não é o = da pergunta');
  assert.equal(setaNoFim('a\\:='), 'trocar', 'o espaço do editor (\\:) antes do = não faz um :=');
  assert.equal(setaNoFim('a\\::='), 'pôr');
  const c = campoFalso('a+b=');
  assert.equal(teclaNaFormula(c, { key: '.', ctrlKey: true }, { indice: false }).tipo, 'tratada');
  assert.equal(c.cmds[0], 'moveToMathfieldEnd');
  assert.equal(c.texto, 'a+b\\to ');
  const d = campoFalso('f:=x^2');
  teclaNaFormula(d, { key: '.', ctrlKey: true }, { indice: false });
  assert.equal(d.texto, 'f:=x^2\\to ');
});

test('aspas abrem o texto e, dentro dele, fecham', () => {
  const c = campoFalso('t:=', { noTexto: () => false });
  assert.equal(teclaNaFormula(c, { key: '"' }, { indice: false }).tipo, 'tratada');
  assert.equal(c.texto, `t:=${LATEX_TEXTO}`);
  assert.deepEqual(c.cmds.at(-1), 'moveToPreviousChar');
  // dentro do texto, com a aspa do fim logo depois (o MathLive a grava como '' do TeX): passa por ela e volta à conta
  const d = campoFalso('t:=\\text{\'\'abc}', { noTexto: () => true, depois: "\\text{''}" });
  assert.equal(teclaNaFormula(d, { key: '"' }, { indice: false }).tipo, 'tratada');
  assert.deepEqual(d.cmds, ['moveToNextChar', ['switchMode', 'math']]);
  // no meio do texto, a aspa é só uma letra
  const e = campoFalso('t:=\\text{\'\'a', { noTexto: () => true, depois: '\\text{b\'\'}' });
  assert.equal(teclaNaFormula(e, { key: '"' }, { indice: false }).tipo, 'seguir');
});

test('faixa: o segundo ponto depois do algarismo vira … (0..10, 0;0.5..2)', () => {
  assert.equal(acaoDoPonto('x:=0{,}'), 'faixa');
  // o editor de verdade apaga a vírgula `{,}` num passo só (conferido no navegador embutido): o falso faz o mesmo
  const ed = (t) => { const c = campoFalso(); digitarNaFormula(c, t, { indice: false }); return semPontoDigitado(c.texto); };
  assert.equal(ed('x:0..10'), 'x:=0\\ldots 10');
  assert.equal(ed('x:0;0.5..2'), 'x:=0;0{,}5\\ldots 2');
});

// prova no PC: Ctrl+M logo depois de "M:" abria a matriz numa fórmula nova embaixo
test('fila de teclas: o Ctrl+M rápido entra na fórmula que está nascendo e abre o quadro da matriz depois das teclas', () => {
  assert.deepEqual(partirFila('M:'), { agora: 'M:', matriz: false, resto: null });
  assert.deepEqual(partirFila(`M:${MATRIZ_NA_FILA}`), { agora: 'M:', matriz: true, resto: null });
  assert.deepEqual(partirFila(`M:${MATRIZ_NA_FILA}23\n`), { agora: 'M:', matriz: true, resto: null }, 'o depois é do quadro');
  assert.deepEqual(partirFila('a:1\nb'), { agora: 'a:1', matriz: false, resto: '\nb' });
  assert.deepEqual(partirFila(`a:1\nM:${MATRIZ_NA_FILA}`), { agora: 'a:1', matriz: false, resto: '\nM:' });
  assert.deepEqual(partirFila('x\u001b'), { agora: 'x', matriz: false, resto: '\u001b' });
  // a folha põe o Ctrl+M na fila (menus.ts: Ctrl+M é a matriz) e a região abre o quadro
  const folha = readFileSync(join(web, 'src', 'folha', 'Folha.svelte'), 'utf8');
  assert.match(folha, /comandoDoAtalho\(atalhoDoEvento\(e\), false\) === "matriz"\) fila\.passos\.push\(MATRIZ_NA_FILA\)/);
  assert.equal(comandoDoAtalho(atalhoDoEvento({ key: 'm', ctrlKey: true }), false), 'matriz');
  const regiao = readFileSync(join(web, 'src', 'folha', 'RegiaoFolha.svelte'), 'utf8');
  assert.match(regiao, /if \(matriz && editando\) campo\.abrirMatriz\(\);/);
});

// falta para a 1.0: `[` depois de um nome com subscrito (R_2[) também é índice
test('[ depois de R_2 ou V_{max} abre o índice num segundo subscrito', async () => {
  const { colcheteDepoisDeSubscrito } = await import('../src/teclasFormula.ts');
  for (const a of ['R_2', 'R_{2}', 'x:=R_{2}', 'V_{max}', 'V_{\\mathrm{max}}', '\\alpha_{0}', 'R_2 '])
    assert.ok(colcheteDepoisDeSubscrito(a), a);
  for (const a of ['R', '5', 'R_{2', 'v_{\\left\\lbrack 2\\right\\rbrack}', 'x^{2}', '2_1', '5\\left\\lbrack \\mathrm{k_2', 'R_{2}+'])
    assert.ok(!colcheteDepoisDeSubscrito(a), a);
  const c = campoFalso('R_{2}');
  assert.equal(teclaNaFormula(c, { key: '[' }, { indice: false }).tipo, 'tratada');
  assert.equal(c.texto, 'R_{2}_{\\left\\lbrack #?\\right\\rbrack}', 'o motor lê R_2_{[i]} como índice de R_2');
  assert.ok(!c.cmds.includes('moveToSubscript'), 'não entra no subscrito do nome');
  // o caso de antes (v[) não mudou
  const v = campoFalso('v');
  teclaNaFormula(v, { key: '[' }, { indice: false });
  assert.equal(v.texto, `v_${LATEX_INDICE}`);
});

test('x == 3 escrito com espaços guarda os dois iguais; o = digitado depois de := continua engolido', () => {
  const igual = { key: '=', ctrlKey: false, metaKey: false, altKey: false, shiftKey: false };
  for (const antes of ['x\\:=', 'x\\:\\:=', 'se\\left(x\\:=', 'x=']) assert.equal(teclaNaFormula(campoFalso(antes), igual, { indice: false }).tipo, 'seguir', antes);
  for (const antes of ['x:=', 'x\\::=', 'x:= ']) assert.equal(teclaNaFormula(campoFalso(antes), igual, { indice: false }).tipo, 'tratada', antes);
});
