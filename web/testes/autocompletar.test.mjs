// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// autocompletar (src/autocompletar.ts), sem janela. O catálogo de verdade vem do motor (test_catalogo.py).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { palavraAntesDoCursor, sugestoes, fechaSemInserir, nomeSimples, variaveisDaFolha , listaAindaVale } from '../src/autocompletar.ts';

const CAT = [
  { nome: 'T', tipo: 'unidade', inserir: '[T]', titulo: 'tesla', descricao: 'densidade de fluxo', busca: ['T', 'tesla'] },
  { nome: 'TeV', tipo: 'unidade', inserir: '[TeV]', titulo: 'teraelétron-volt', descricao: 'energia', busca: ['TeV'] },
  { nome: 'tan', tipo: 'funcao', inserir: '\\tan', titulo: 'tan', descricao: 'tangente', busca: ['tan', 'tg'] },
  { nome: 'tanh', tipo: 'funcao', inserir: '\\tanh', titulo: 'tanh', descricao: 'tangente hiperbólica', busca: ['tanh', 'tgh'] },
  { nome: 'm', tipo: 'unidade', inserir: '[m]', titulo: 'metro', descricao: 'comprimento', busca: ['m', 'metro'] },
  { nome: 'M', tipo: 'unidade', inserir: '[M]', titulo: 'M', descricao: 'x', busca: ['M'] },
  { nome: 'm_e', tipo: 'constante', inserir: 'm_e', titulo: 'm_e', descricao: 'massa do elétron', busca: ['m_e'] },
  { nome: 'sin', tipo: 'funcao', inserir: '\\sin', titulo: 'sin', descricao: 'seno', busca: ['sin', 'sen'] },
];

test('a palavra antes do cursor', () => {
  assert.equal(palavraAntesDoCursor('x:=2\\cdot te'), 'te');
  assert.equal(palavraAntesDoCursor('t'), 't');
  assert.equal(palavraAntesDoCursor('2\\cdot'), '', 'comando do editor não conta');
  assert.equal(palavraAntesDoCursor('R_{ou'), '', 'índice não se completa');
  assert.equal(palavraAntesDoCursor('x+'), '');
  assert.equal(palavraAntesDoCursor(''), '');
});

test('já na primeira letra, e o que começa igual vem primeiro', () => {
  assert.deepEqual(sugestoes(CAT, 't').map((i) => i.nome), ['tan', 'tanh', 'T', 'TeV']);
  assert.deepEqual(sugestoes(CAT, 'te').map((i) => i.nome), ['T', 'TeV']);
  assert.deepEqual(sugestoes(CAT, 'tes').map((i) => i.nome), ['T']);
  assert.deepEqual(sugestoes(CAT, 'm').map((i) => i.nome).slice(0, 3), ['m', 'm_e', 'M']);
  assert.deepEqual(sugestoes(CAT, 'sen').map((i) => i.nome), ['sin'], 'apelido em português encontra');
  assert.deepEqual(sugestoes(CAT, 'zz'), []);
  assert.equal(sugestoes(CAT, 't', 2).length, 2);
});

test('espaço e operador fecham sem inserir; letra e Tab não', () => {
  for (const t of [' ', '+', '-', '*', '/', '^', '=', '(', ')', ';']) assert.ok(fechaSemInserir(t), t);
  for (const t of ['a', 'Tab', 'Enter', 'ArrowDown', '2']) assert.ok(!fechaSemInserir(t), t);
});

test('variáveis da folha, sem a região em edição e sem função do usuário', () => {
  const regioes = [
    { id: 'a', tipo: 'formula', conteudo: 'R_{2}:=4{,}7' }, { id: 'b', tipo: 'formula', conteudo: '\\alpha:=3' },
    { id: 'c', tipo: 'formula', conteudo: 'f\\left(x\\right):=x^2' }, { id: 'd', tipo: 'formula', conteudo: 'V_{s}:=1' },
    { id: 'e', tipo: 'texto', conteudo: 'x:=1' },
  ];
  const v = variaveisDaFolha(regioes, { a: '4{,}7' }, 'd');
  assert.deepEqual(v.map((i) => i.nome), ['R_2', 'α']);
  assert.equal(v[0].definicao, 'R_{2}=4{,}7');
  assert.equal(v[0].inserir, 'R_{2}');
  assert.deepEqual(sugestoes([...v, ...CAT], 'R').map((i) => i.nome), ['R_2']);
});

test('nome simples a partir do LaTeX', () => {
  assert.equal(nomeSimples('V_{\\mathrm{out}}'), 'V_out');
  assert.equal(nomeSimples('\\Delta'), 'Δ');
});

// Ctrl+E (lista de funções, com busca) e Ctrl+Espaço (autocompletar à força)
import { itensDaLista } from '../src/autocompletar.ts';

test('Ctrl+E: todas as funções, em ordem; a palavra digitada filtra', () => {
  assert.deepEqual(itensDaLista(CAT, '', 'funcoes').map((i) => i.nome), ['sin', 'tan', 'tanh']);
  assert.deepEqual(itensDaLista(CAT, 'ta', 'funcoes').map((i) => i.nome), ['tan', 'tanh']);
  assert.deepEqual(itensDaLista(CAT, 'sen', 'funcoes').map((i) => i.nome), ['sin']);
  assert.deepEqual(itensDaLista(CAT, 'zz', 'funcoes'), []);
});

test('Ctrl+Espaço abre mesmo sem palavra; o modo normal não', () => {
  assert.equal(itensDaLista(CAT, '', 'normal').length, 0);
  const tudo = itensDaLista(CAT, '', 'tudo');
  assert.ok(tudo.length > 0 && tudo.length <= 8);
  assert.equal(tudo[0].tipo, 'funcao');
  assert.deepEqual(itensDaLista(CAT, 'te', 'tudo').map((i) => i.nome), ['T', 'TeV']);
});

// falta para a 1.0: as funções do usuário definidas acima entram na lista
test('funções do usuário f(x) definidas acima da região em edição', async () => {
  const { funcoesDaFolha } = await import('../src/autocompletar.ts');
  const regioes = [
    { id: 'a', tipo: 'formula', conteudo: 'f\\left(x\\right):=x^2', pagina: 1, x: 20, y: 20 },
    { id: 'b', tipo: 'formula', conteudo: 'P_{dis}\\left(V;R\\right):=\\frac{V^2}{R}', pagina: 1, x: 20, y: 30 },
    { id: 'c', tipo: 'formula', conteudo: 'R_{2}:=4{,}7', pagina: 1, x: 20, y: 40 },
    { id: 'e', tipo: 'formula', conteudo: '', pagina: 1, x: 20, y: 50 }, // a região em edição
    { id: 'd', tipo: 'formula', conteudo: 'g\\left(t\\right):=2\\cdot t', pagina: 1, x: 20, y: 60 }, // abaixo: fora
    { id: 'h', tipo: 'texto', conteudo: 'h(x):=1', pagina: 1, x: 20, y: 10 },
  ];
  const f = funcoesDaFolha(regioes, 'e');
  assert.deepEqual(f.map((i) => i.nome), ['f', 'P_dis']);
  assert.equal(f[0].tipo, 'funcao');
  assert.equal(f[0].inserir, 'f\\left(#?\\right)');
  assert.equal(f[1].inserir, 'P_{dis}\\left(#?;#?\\right)');
  assert.equal(f[1].titulo, 'P_dis(V; R)');
  assert.equal(f[0].definicao, 'f\\left(x\\right):=x^2');
  assert.deepEqual(funcoesDaFolha(regioes, null).map((i) => i.nome), ['f', 'P_dis', 'g'], 'sem região em edição: todas');
  // entra na lista ao digitar, antes das funções prontas de nome mais longo
  assert.deepEqual(sugestoes([...f, ...CAT], 'f').map((i) => i.nome), ['f']);
  assert.equal(sugestoes([...f, ...CAT], 'P').map((i) => i.nome)[0], 'P_dis');
  // a variável não vira função, e a função não vira variável
  assert.deepEqual(variaveisDaFolha(regioes, {}, 'e').map((i) => i.nome), ['R_2']);
});

test('a lista pedida antes de o catálogo chegar só vale na mesma palavra', () => {
  for (const [antes, agora] of [['3\\cdot ar', '3\\cdot ar'], ['3\\cdot ar', '3\\cdot arc'], ['3\\cdot ', '3\\cdot a'], ['', '']]) assert.ok(listaAindaVale(antes, agora), agora);
  for (const [antes, agora] of [['3\\cdot ar', '3\\cdot arc\\cdot2+7'], ['3\\cdot ar', '3\\cdot arc+'], ['a', ''], ['3\\cdot ', '3\\cdot a+b'], ['ab', 'xy']]) assert.ok(!listaAindaVale(antes, agora), agora);
});

test('o Enter só insere o que se escolheu com a seta para cima ou para baixo; para o lado, Home e End fecham', async () => {
  const { teclaNaLista } = await import('../src/autocompletar.ts');
  assert.equal(teclaNaLista('Enter', false), 'fechar'); assert.equal(teclaNaLista('Enter', true), 'inserir');
  for (const andou of [true, false]) { assert.equal(teclaNaLista('Tab', andou), 'inserir'); assert.equal(teclaNaLista('ArrowDown', andou), 'descer'); assert.equal(teclaNaLista('ArrowUp', andou), 'subir');
    for (const x of ['ArrowLeft', 'ArrowRight', 'Home', 'End', ' ', '+', ';', ')', '=']) assert.equal(teclaNaLista(x, andou), 'fechar', x); assert.equal(teclaNaLista('a', andou), null); }
});
test('os argumentos da função que a linha define', async () => {
  const { argumentosDaLinha } = await import('../src/autocompletar.ts'), nomes = (x) => argumentosDaLinha(x).map((i) => i.nome);
  assert.deepEqual(nomes('f\\left(m\\right):=2\\cdot m'), ['m']); assert.deepEqual(nomes('q\\left(x;\\:y_{1};\\theta\\right):=x'), ['x', 'y_1', 'θ']);
  for (const x of ['m', 'f\\left(m\\right)', 'f\\left(3\\right):=2', 'x:=f\\left(m\\right)', 'E:=m\\cdot g']) assert.deepEqual(nomes(x), [], x);
  assert.equal(itensDaLista([...argumentosDaLinha('f(m):=m'), { nome: 'm', tipo: 'unidade', busca: ['m'] }], 'm', 'normal')[0].tipo, 'variavel');
});

// o editor diz só as letras quando o cursor está dentro de uma parte: a palavra não atravessa a barra, o expoente, o índice, a raiz, o limite nem a célula
test('a palavra fica na parte em que o cursor está', async () => {
  const { textoAntesDoCursor } = await import('../src/autocompletar.ts');
  // `pecas`: o que o editor devolve em cada posição, medido nele; '' é a entrada de uma parte
  const palavra = (pecas, lugar, antes = pecas.join('')) => palavraAntesDoCursor(textoAntesDoCursor({ position: pecas.length, getValue: (de, ate) => (de === 0 && ate === pecas.length && ate !== 1 ? antes : pecas[de]), _mathfield: { model: { at: () => lugar } } }));
  const em = (parentBranch, type) => ({ parentBranch, parent: { type } });
  assert.equal(palavra(['Q', ':', '=', '', 'm', '', 'V'], em('below', 'genfrac')), 'V', 'm/V');
  assert.equal(palavra(['', 'a', 'b', '', 'c', 'd'], em('below', 'genfrac')), 'cd');
  assert.equal(palavra(['', 'm', ''], em('below', 'genfrac')), '', 'denominador ainda vazio');
  assert.equal(palavra(['e', '', 'x'], em('superscript', 'subsup')), 'x');
  assert.equal(palavra(['v', '', 'm', 'a'], em('subscript', 'subsup')), '', 'índice não se completa');
  assert.equal(palavra(['', 'n', '', 'x'], em('body', 'surd')), 'x', 'raiz com índice');
  assert.equal(palavra(['', 'a', '', 'b'], em('superscript', 'extensible-symbol')), 'b', 'limite da integral');
  assert.equal(palavra(['', 'a', '', 'b'], em([0, 1], 'array')), 'b', 'célula');
  assert.equal(palavra(['2', '\\cdot', 't', 'e'], em('body', 'root'), '2\\cdot te'), 'te');
  assert.equal(palavra(['\\degree', 'C'], em('body', 'root'), '°C'), '°C'); assert.equal(palavra(['\\Omega', 'm'], em('body', 'root'), 'Ωm'), 'Ωm');
  assert.equal(palavra(['t'], em('body', 'root')), 't'); assert.equal(palavra([], undefined), '');
});

test('D29: dentro da unidade min é minuto e a lista não oferece funções nem variáveis', async () => {
  const { itensDaLista } = await import('../src/autocompletar.ts');
  const itens = ['funcao', 'variavel', 'unidade'].map(tipo => ({ tipo, nome: 'min', busca: ['min'] }));
  assert.deepEqual(itensDaLista(itens, 'min', 'normal', true).map(i => i.tipo), ['unidade']);
  assert.deepEqual(itensDaLista(itens, 'min', 'normal').map(i => i.tipo), ['variavel', 'funcao', 'unidade']);
});

test('D29: Tab sai da unidade, preserva atribuição de vetor, índice e seleção', async () => {
  const { fimDaUnidade } = await import('../src/teclasFormula.ts');
  const fim = (antes, opcoes = {}) => {
    const unidade = { type: 'leftright', leftDelim: '[', branch: () => [{ type: 'first' }], parent: { type: 'root' }, parentBranch: opcoes.ramo };
    const pai = opcoes.parentese ? { type: 'leftright', leftDelim: '(', parent: unidade } : unidade;
    const model = { at: () => ({ parent: pai }), position: 4, offsetOf: a => a === unidade ? 8 : 3, selectionIsCollapsed: !opcoes.selecao };
    return fimDaUnidade({ _mathfield: { model }, getValue: () => antes });
  };
  for (const antes of ['x:=', 'a==', 'a>=', 'a<=', '', 'f(']) assert.equal(fim(antes), null, antes);
  for (const antes of ['x=', '12', '2=', '3\\:']) assert.equal(fim(antes), 8, antes);
  assert.equal(fim('3', { parentese: true }), 8);
  assert.equal(fim('u', { ramo: 'subscript' }), null);
  assert.equal(fim('3', { selecao: true }), null);
});

test('uma unidade inteira conserva a escala com e sem colchetes', async () => {
  const item = (nome, tipo = 'unidade') => ({ nome, titulo: nome, tipo, busca: [nome], inserir: nome });
  const pares = ['mPa MPa', 'mW MW', 'mN MN', 'mJ MJ', 'mHz MHz', 'mΩ MΩ', 'MV mV', 'MA mA',
    'Mg mg', 'Mm mm', 'ML mL', 'Ms ms', 'mS ms', 'MS ms', 'nS ns', 'pA Pa', 'Mbar mbar', 'cV cv',
    'kH kHz', 'ps psi', 'l lm', 'MH MHz', 'GH GHz'];
  for (const par of pares) {
    const [escrito, outro] = par.split(' ');
    for (const dentro of [true, false]) {
      const lista = itensDaLista([item(outro)], escrito, 'normal', dentro);
      assert.equal(lista[0]?.nome, escrito, par);
      assert.ok(lista.some(i => i.nome === outro), 'escolha explícita disponível');
    }
  }
  for (const par of ['KPa kPa', 'KW kW', 'KN kN', 'Kg kg', 'Km km', 'KHz kHz', 'KWh kWh', 'KΩ kΩ', 'gHz GHz', 'PF pF', 'PA Pa']) {
    const [escrito, correto] = par.split(' ');
    assert.equal(itensDaLista([item(correto)], escrito, 'normal', true)[0]?.nome, correto, par);
  }
  for (const tipo of ['variavel','funcao']) {
    assert.equal(itensDaLista([item('mPa', tipo), item('MPa')], 'mPa', 'normal')[0].tipo, tipo);
    assert.equal(itensDaLista([item('mPa', tipo), item('MPa')], 'mPa', 'normal', true)[0].tipo, 'unidade');
  }
});

test('o cursor no meio da unidade considera as letras do mesmo ramo à direita', async () => {
  const { fimDoNome } = await import('../src/autocompletar.ts');
  const itens = [{ value:'m' }, { value:'P' }, { value:'a' }, {type:'subsup'}, {value:'X'}];
  itens.forEach((x,i) => x.rightSibling = itens[i+1]);
  const campo = {position:0, _mathfield:{model:{at: k => itens[k], offsetOf: a => itens.indexOf(a)}}};
  assert.deepEqual(fimDoNome(campo), { fim: 2, resto: 'Pa' });
});

test('a letra grega no LaTeX também pertence ao símbolo', async () => {
  const { textoAntesDoCursor } = await import('../src/autocompletar.ts');
  for (const [nome, pedacos] of [['mΩ',['m','\\Omega ']],['μPa',['\\mu ','P','a']],['μF',['\\mu ','F']]]) {
    const valor = textoAntesDoCursor({ position: pedacos.length, getValue: (de,ate) => pedacos.slice(de,ate).join('') });
    assert.equal(palavraAntesDoCursor(valor), nome);
  }
});

test('D33: parâmetros de várias letras e nomes de aula vencem a unidade depois de operador', async () => {
  const { argumentosDaLinha, aposNumero, podeCompletar } = await import('../src/autocompletar.ts');
  const nomes = 'dT pV pH kA mS Vm Pm cd min max ms kB hf'.split(' ');
  const parametros = argumentosDaLinha('g\\left(' + nomes.join(';') + '\\right):=x');
  assert.deepEqual(parametros.map(i => i.nome), nomes);
  for (const nome of nomes) {
    const u = {nome, tipo:'unidade', busca:[nome]};
    assert.equal(itensDaLista([...parametros, u], nome, 'normal', false, false)[0].tipo, 'variavel');
    assert.equal(itensDaLista([u], nome, 'normal', false, false)[0], u, 'preserva a unidade original do catálogo');
    assert.equal(itensDaLista([u], nome, 'normal', false, true)[0].tipo, 'unidade');
  }
  for (const texto of ['3\\:dT', '1{,}5\\:dT', '3dT']) assert.ok(aposNumero(texto,'dT'), texto);
  for (const texto of ['3\\cdot dT', 'f(dT', 'q:=dT','dT','a2\\:dT']) assert.ok(!aposNumero(texto,'dT'), texto);
  for (const [palavra, nome] of [['Nm','nm'],['mpa','MPa'],['KPa','kPa'],['mhz','MHz'],['mw','MW']]) {
    assert.ok(!podeCompletar({nome,tipo:'unidade'},palavra));
  }
  assert.ok(podeCompletar({nome:'gcd',tipo:'funcao'}, 'm'));
  assert.ok(podeCompletar({nome:'Margem',tipo:'variavel'}, 'mar'));
  assert.ok(podeCompletar({nome:'sqrt',tipo:'funcao'}, 'sqr'));
  for (const [palavra, nome] of [['at','atm'],['mmH','mmHg'],['kP','kPa']]) assert.ok(podeCompletar({nome,tipo:'unidade'},palavra));
});

test('Tab depois da unidade no fim do denominador sai da fração sem selecioná-la', async () => {
  const { fimDaUnidade } = await import('../src/teclasFormula.ts');
  const parent = { type:'genfrac', parent:{ type:'root' } };
  const atual = { type:'leftright', leftDelim:'[', parent, parentBranch:'below' };
  const model = { selectionIsCollapsed:true, position:8, at: () => atual, offsetOf:a=> a===parent ? 9 : 2 };
  const campo = { _mathfield: { model }, value: 'fracao' };
  assert.equal(fimDaUnidade(campo), 9);
  atual.parentBranch = 'above';
  assert.equal(fimDaUnidade(campo), null);
  atual.parentBranch = 'below';
  atual.rightSibling = { value: 'x' };
  assert.equal(fimDaUnidade(campo), null);
});

test('D33: o número anterior precisa estar no mesmo ramo do editor que a palavra', async () => {
  const { aposNumero } = await import('../src/autocompletar.ts');
  const campo = atomo => ({ position: 5, _mathfield: { model: { at: () => atomo } } });
  assert.equal(aposNumero('3kA', 'kA', campo({ type: 'first' })), false, '3 sobre kA');
  assert.equal(aposNumero('3kA', 'kA', campo({ type: 'mord', value: '3' })), true);
  assert.equal(aposNumero('3kA', 'kA', campo({ type: 'space', leftSibling: {type:'first'} })), false);
});

test('D34: a lista original prevalece, com proteção da unidade válida em posição de valor', async () => {
  const { aposNumero, podeCompletar } = await import('../src/autocompletar.ts');
  const item = (nome, tipo = 'unidade') => ({ nome, tipo, busca: [nome] });
  const grupo = [item('N'),item('N_A','constante'),item('h'),item('hypot','funcao'),item('Pa')];
  for (const nome of ['N','h','Pa']) assert.equal(itensDaLista(grupo, nome, 'normal', false, false)[0].nome, nome);
  assert.deepEqual(itensDaLista([], 'l', 'normal', false, true), [], 'símbolo sem prefixo não antecipa o catálogo');
  assert.equal(itensDaLista([], 'mPa', 'normal', false, true)[0].nome, 'mPa');
  const nomes = [item('mSeca','variavel'),item('ms')];
  assert.equal(itensDaLista(nomes,'mS','normal',false,true)[0].nome,'mSeca');
  assert.equal(itensDaLista(nomes,'mS','normal',true,true)[0].nome,'mS');
  for (const [apelido, nome] of [['sen','sin'],['tg','tan'],['raiz','sqrt']]) assert.ok(podeCompletar(item(nome,'funcao'),apelido));
  const campo = a => ({ position:10, _mathfield:{model:{at:()=>a}} });
  for (const a of [{value:'3'}, {type:'genfrac'}, {type:'surd'}, {type:'leftright', leftDelim:'('},
    {type:'subsup', branch:()=>[{type:'first'},{value:'3'}],leftSibling:{value:'0'}}])
    assert.ok(aposNumero('2\\cdot3\\:mPa','mPa',campo(a)));
});

test('D34: Ctrl+E mantém o filtro de funções ao apertar Tab sobre h', () => {
  const itens = [{ nome:'h', tipo:'unidade', busca:['h'] }, { nome:'hypot', tipo:'funcao', busca:['hypot'] }];
  assert.equal(itensDaLista(itens, 'h', 'funcoes')[0].nome, 'hypot');
  assert.equal(itensDaLista(itens, 'h', 'normal')[0].nome, 'h');
});
