// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT

import { comPrazo, PRAZO_FECHAR_MS } from '../src/folha/documento.ts';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { stripTypeScriptTypes } from 'node:module';
import { papelDaTecla, semAltGr } from '../src/teclado.ts';
import { FilaFormula, operacaoNaEntrada, digitarNaFormula, partirFila, MATRIZ_NA_FILA, PEDIR_MATRIZ } from '../src/teclasFormula.ts';
// as funções da Folha.svelte rodam aqui sem a tela: não há campo aberto a confirmar (confirmar.ts)
globalThis.confirmarEdicao = () => {}; globalThis.textoDaCopia = (d) => d?.getData('text/plain') ?? ''; globalThis.presosDaCopia = () => []; globalThis.presosDe = () => []; globalThis.noCampoDeLetras = () => ({});

// N03. Exercitar o código de captura da folha e a entrega ao editor, sem janela.
// O relógio só avança quando o teste libera um quadro, inclusive durante o foco.
const ler = nome => readFileSync(new URL('../src/folha/' + nome + '.svelte', import.meta.url), 'utf8');
const folha = ler('Folha'), regiao = ler('RegiaoFolha');
function trecho(s, nome) {
  const i = s.search(new RegExp('  (?:async )?function ' + nome + '\\('));
  assert.ok(i >= 0, nome);
  return s.slice(i, s.indexOf('\n  }', i) + 4);
}

function cenario(inicial='1') {
  const corpo = `
    const folha = {regioes:[{id:'a',tipo:'formula'},{id:'b',tipo:'formula'},
      {id:'t',tipo:'texto'},{id:'g',tipo:'grafico'},{id:'trancada',tipo:'formula'}]};
    let docId=1, editId=null, filas={}, selecao=[], ponto, situacao='', inicioEdicao=null;
    const presa=(_,r)=>r.id==='trancada', hist={cortar(){}}, soltarFoco=()=>{};
    const trancada=false, campoDaRegiao=()=>null; // sem campos do aluno (campos.test.mjs)
    const mostrarConstantes=false, noPapel=false, aula=null, painelIa=false, informacao=null,
      quadroAberto=()=>false, pergunta=null, ac=null, menuFaixa=null,
      editando=()=>false, atalhoDoEvento=e=>e.ctrlKey?'Ctrl+'+e.key:e.key, comandoDoAtalho=t=>t==='Ctrl+m'?'matriz':null;
    const document={body:{tagName:'BODY'},activeElement:null};
    const saida={a:inicial,b:'8'}, avisos=[], entregas=[], esperas=[], comandos=[], terminadas=[];
    const tick=()=>Promise.resolve(), setTimeout=fn=>esperas.push(fn);
    ${folha.match(/^  function semFila\(.*$/m)[0]}
    ${trecho(folha,'focoPreso')}
    ${trecho(folha,'entrar')}
    ${trecho(folha,'entradaDaFormula')}
    ${trecho(folha,'aguardarEntrada')}
    ${trecho(folha,'colarNaEntrada')}
    ${trecho(folha,'teclaAntes')}
    function preparar(id, liberarApos) {
      const regiao={id}, inserirAoAbrir=null, campoCru=null, caixa={contains:()=>false}, desmontada=false;
      let esperandoFoco=null;
      const editor={tagName:'MATH-FIELD',closest:()=>({dataset:{id}}),
        dispatchEvent:()=>avisos.push(id),blur:()=>{document.activeElement=null},
        focus:()=>{if (--liberarApos<0) document.activeElement=editor}};
      let cursor=saida[id].length,ancora=cursor;
      function executarNoEditor(cmd) {
        const [acao,tecla]=typeof cmd==='string'?[cmd]:cmd;
        comandos.push(acao);
        let a=Math.min(cursor,ancora),b=Math.max(cursor,ancora);
        if(acao==='selectAll'){ancora=0;cursor=saida[id].length;return;}
        if(acao==='moveToMathfieldStart'){cursor=ancora=0;return;}
        if(acao==='moveToMathfieldEnd'){cursor=ancora=saida[id].length;return;}
        if(acao.startsWith('extendSelection')||acao.startsWith('moveTo')) {
          cursor=Math.max(0,Math.min(saida[id].length,cursor+(/Backward|Previous/.test(acao)?-1:1)));
          if(!acao.startsWith('extend'))ancora=cursor;
          return;
        }
        if(a===b&&acao==='deleteBackward')a=Math.max(0,a-1);
        if(a===b&&acao==='deleteForward')b++;
        const texto=tecla??'';
        saida[id]=saida[id].slice(0,a)+texto+saida[id].slice(b);
        cursor=ancora=a+texto.length;
      }
      const campo={
        getMathField:()=>editor,
        abrirMatriz:()=>comandos.push('matriz'),
        focus:()=>editor.focus(), terminarSemFoco:()=>terminadas.push(id),
        digitar:txt=>digitarNaFormula({
          antes:()=>saida[id].slice(0,cursor), depois:()=>saida[id].slice(cursor),
          executeCommand:executarNoEditor
        },txt,{indice:false})
      };
      function saiu(k) { if (editId===k) editId=null; }
      function consumiu(k,resto) { semFila(k); entregas.push([k,resto]); }
      ${trecho(regiao,'focarEditor').replaceAll(/\bteclaInicial\b/g, '(filas[id] ?? null)').replaceAll(/\beditando\b/g,'(editId === id)')}
      entrar(id);
      return focarEditor();
    }
    function tecla(key,opts={}) {
      let bloqueada=false, parada=false;
      const alvo=document.activeElement||document.body;
      teclaAntes({key,target:alvo,preventDefault(){bloqueada=true},stopPropagation(){parada=true},...opts});
      if(!bloqueada && alvo.tagName==='MATH-FIELD' && key.length===1) saida[alvo.closest().dataset.id]+=key;
      return bloqueada && parada;
    }
    function colar(texto) {
      let bloqueada=false;
      colarNaEntrada({target:document.body,clipboardData:{getData:()=>texto},
        preventDefault(){bloqueada=true},stopPropagation(){}});
      return bloqueada;
    }
    return {preparar,entrar,tecla,aguardarEntrada,colar,saida,avisos,entregas,comandos,terminadas,filas:()=>filas,esperas:()=>esperas.length,foco:(a)=>{document.activeElement=a},
      quadro:async()=>{await tick();esperas.shift()?.();await tick()}};
  `;
  return new Function('digitarNaFormula','partirFila','MATRIZ_NA_FILA','PEDIR_MATRIZ','FilaFormula','operacaoNaEntrada','papelDaTecla','semAltGr','comPrazo','PRAZO_FECHAR_MS','inicial',
    stripTypeScriptTypes('function simular(){' + corpo + '}\n') + 'return simular()')(digitarNaFormula,partirFila,MATRIZ_NA_FILA,PEDIR_MATRIZ,FilaFormula,operacaoNaEntrada,papelDaTecla,semAltGr,comPrazo,PRAZO_FECHAR_MS,inicial);
}

for (const [inicial,teclas,fim] of [
  ['1',['2','Backspace','3'],'13'],
  ['1',['Backspace','9'],'9'],
  ['123',['ArrowLeft','Delete','4'],'124'],
  ['123',['Home','Delete','4','End','5'],'4235'],
  ['12',['Shift+ArrowLeft','9'],'19'],
  ['12',['Ctrl+a','9'],'9'],
  ['12',['ArrowLeft','Shift+ArrowRight','Backspace','4'],'14'],
  ['123',['ArrowLeft','ArrowLeft','Delete','Delete','ArrowRight','4'],'14'],
]) {
  test('O03. Operações antes do foco em '+inicial+' com '+teclas.join(' '),async()=>{
    const t=cenario(inicial),aberta=t.preparar('a',5);
    for(const cmd of teclas){
      const key=cmd.split('+').at(-1);
      assert.ok(t.tecla(key,{shiftKey:cmd.startsWith('Shift+'),ctrlKey:cmd.startsWith('Ctrl+')}),cmd);
    }
    for(let i=0;i<6;i++)await t.quadro();
    await aberta;
    assert.equal(t.saida.a,fim);
    assert.deepEqual(t.filas(),{});
    assert.equal(t.comandos.length,teclas.length);
  });
}

test('O03. A gravação espera o lote com seleção, colagem e correção',async()=>{
  const t=cenario(),aberta=t.preparar('a',2);
  t.tecla('a',{ctrlKey:true});
  assert.ok(t.colar('12'));
  t.tecla('Backspace');
  let salvo;
  const gravar=t.aguardarEntrada().then(()=>{salvo=t.saida.a});
  await t.quadro();
  assert.equal(salvo,undefined);
  t.tecla('3');
  await t.quadro();await t.quadro();
  await Promise.all([aberta,gravar]);
  assert.equal(salvo,'13');
  assert.deepEqual(t.comandos,['selectAll','insert','deleteBackward','typedText']);
  assert.equal(t.colar('4'),false);
});

test('O03. A matriz espera as operações que vieram antes do atalho',async()=>{
  const t=cenario(),aberta=t.preparar('a',0);
  t.tecla('2'); t.tecla('Backspace');
  assert.ok(t.tecla('m',{ctrlKey:true}));
  await aberta;
  assert.deepEqual(t.comandos,['typedText','deleteBackward','matriz']);
  assert.equal(t.saida.a,'1');
});

test('O03. Desfazer e refazer com digitação pendente chegam ao mesmo editor, na ordem',async()=>{
  const t=cenario(),aberta=t.preparar('a',0);
  t.tecla('2');
  for (const [key,shiftKey] of [['z',false],['y',false],['z',false],['z',true]]) {
    assert.ok(t.tecla(key,{ctrlKey:true,shiftKey}));
  }
  await aberta;
  assert.deepEqual(t.comandos,['typedText','undo','redo','undo','redo']);
});

test('O03. Uma sessão encerrada não executa novamente a mesma entrega após voltar ao campo',async()=>{
  const t=cenario(),a=t.preparar('a',5);
  t.tecla('2');
  await t.quadro();
  const b=t.preparar('b',1);
  t.tecla('7');
  const outra=t.preparar('a',0);
  t.tecla('Backspace'); t.tecla('3');
  for (let j=0;j<9;j++) await t.quadro();
  await Promise.all([a,b,outra]);
  assert.deepEqual(t.saida,{a:'13',b:'87'});
  assert.deepEqual(t.filas(),{});
});

for (const n of [0,1,2,5,7,20]) {
  test('N03. Uma única entrada, na ordem, com ' + n + ' tentativas de foco recusadas', async () => {
    const t=cenario(), aberta=t.preparar('a',n);
    for (const digito of '234567') { t.tecla(digito); await t.quadro(); }
    for(let i=0;i<n;i++) await t.quadro();
    await aberta;
    assert.equal(t.saida.a,'1234567');
    assert.deepEqual(t.filas(),{});
    assert.equal(t.tecla('8'),false);
    assert.equal(t.saida.a,'12345678');
    assert.deepEqual(t.avisos,['a']);
  });
}

test('N03. Sem tecla antecipada, não há edição artificial nem fila pendente',async()=>{
  const t=cenario();
  await t.preparar('a',0);
  assert.deepEqual(t.filas(),{});
  assert.deepEqual(t.avisos,[]);
  assert.equal(t.tecla('2'),false);
  assert.equal(t.saida.a,'12');
});

test('N03. A entrada de outra região não se mistura com as teclas já recebidas',async()=>{
  const t=cenario(), a=t.preparar('a',4);
  t.tecla('2'); await t.quadro();
  const b=t.preparar('b',1);
  t.tecla('9'); await t.quadro(); await t.quadro();
  await Promise.all([a,b]);
  assert.deepEqual(t.saida,{a:'12',b:'89'});
  assert.deepEqual(t.filas(),{});
});

test('N03. Texto, gráfico e seção protegida não interceptam teclas para uma fórmula',()=>{
  for(const id of ['t','g','trancada']) {
    const t=cenario();
    t.entrar(id);
    assert.equal(t.tecla('7'),false);
    assert.deepEqual(t.filas(),{});
  }
});

test('foco ainda na linha anterior: a próxima tecla vai para a fila da linha nova',async()=>{
  const t=cenario();
  const anterior={tagName:'MATH-FIELD',closest:()=>({dataset:{id:'a'}}),blur:()=>t.foco(null)};
  t.foco(anterior);
  const aberta=t.preparar('b',0);
  assert.ok(t.tecla('6'));
  await aberta;
  assert.deepEqual(t.saida,{a:'1',b:'86'});
});

for(const [tecla, fim] of [['Enter','\n'],['Escape','\u001b']]) test(tecla+' antes do foco: a próxima tecla já encontra a transição da linha concluída',async()=>{
  const t=cenario(), aberta=t.preparar('a',120);
  await t.quadro(); // editor montado, mas ainda recusando foco
  t.tecla('7');
  assert.ok(t.tecla(tecla));
  // Se a entrega ficar para o próximo temporizador, o clique em b
  // descarta o restante e uma tecla depois do Esc não reabre a.
  assert.deepEqual(t.entregas,[['a',[fim]]]);
  assert.deepEqual(t.filas(),{});
  const b=t.preparar('b',0);
  t.tecla('6');
  await t.quadro(); await Promise.all([aberta,b]);
  assert.deepEqual(t.saida,{a:'17',b:'86'});
  assert.deepEqual(t.entregas,[['a',[fim]],['b',null]]);
});

test('N03. Não desviar pesquisa, outro campo, composição nem atalhos',async()=>{
  const t=cenario(), aberta=t.preparar('a',1);
  for(const opts of [{target:{tagName:'INPUT'}},{target:{tagName:'TEXTAREA'}},
      {target:{tagName:'MATH-FIELD',closest:()=>({dataset:{id:'b'}})}},
      {isComposing:true},{ctrlKey:true},{altKey:true},{metaKey:true}]) {
    assert.equal(t.tecla('9',opts),false);
  }
  assert.ok(t.tecla('2'));
  assert.ok(t.tecla('Escape'));
  await t.quadro(); await aberta;
  assert.deepEqual(t.entregas,[['a',['\u001b']]]);
  assert.deepEqual(t.saida,{a:'12',b:'8'});
});

for (const n of [45,120]) test(`O foco demora ${n} tentativas: o que se digitou já entra, e o que se digita depois continua na fila, na ordem`,async()=>{
  const t=cenario(), aberta=t.preparar('a',n);
  for (const digito of '234567') { t.tecla(digito); await t.quadro(); }
  for(let i=0;i<30;i++) await t.quadro();
  assert.equal(t.saida.a,'1234567','sem esperar pelo foco');
  assert.deepEqual(Object.keys(t.filas()),['a'],'a fila continua aberta: é ela que guarda a tecla seguinte');
  assert.ok(t.tecla('8')); assert.ok(t.tecla('z',{ctrlKey:true}),'o Ctrl+Z é desta linha, e não da folha'); assert.ok(t.tecla('9'));
  for(let i=0;i<n;i++) await t.quadro();
  await aberta;
  assert.deepEqual(t.comandos.slice(-3),['typedText','undo','typedText']);
  assert.ok(t.saida.a.startsWith('12345678')); assert.ok(t.saida.a.endsWith('9'));
  assert.deepEqual(t.filas(),{}); assert.equal(t.tecla('0'),false,'com o foco no editor, a tecla já é dele');
});

test('O foco que nunca chega: a espera acaba com a edição, e nada se perde',async()=>{
  const t=cenario(), aberta=t.preparar('a',1e9);
  for(let i=0;i<40;i++) await t.quadro();
  t.tecla('2'); t.entrar('b');
  await t.quadro(); await t.quadro(); await aberta;
  assert.equal(t.saida.a,'12'); assert.equal(t.filas().a,undefined); assert.deepEqual(t.terminadas,['a']);
  assert.equal(t.esperas(),0,'ninguém fica tentando');
});

test('A pessoa escolheu outro lugar enquanto o foco não vinha: ele fica lá, e a linha com o que se digitou',async()=>{
  const t=cenario(), aberta=t.preparar('a',1e9), busca={tagName:'INPUT'};
  await t.quadro(); t.tecla('2'); t.foco(busca);
  await t.quadro(); await t.quadro(); await aberta;
  assert.equal(t.saida.a,'12'); assert.deepEqual(t.filas(),{}); assert.equal(t.esperas(),0); assert.equal(t.tecla('3',{target:busca}),false);
});

test('uma seta anterior pode levar o cursor para dentro da matriz antes do atalho', () => {
  for (const [key, shiftKey, altKey, esperado] of [
    ['Backspace', true, false, 'removeColumn'], ['Delete', true, false, 'removeRow'],
    ['Enter', false, true, 'addRowAfter'], ['Enter', true, true, 'addColumnAfter'],
  ]) {
    const feitos = [];
    const passos = [operacaoNaEntrada({key:'ArrowLeft'}), operacaoNaEntrada({key,shiftKey,altKey})];
    assert.ok(passos[1], esperado);
    digitarNaFormula({naMatriz:()=>feitos.length===1, executeCommand:c=>feitos.push(c)}, passos, {indice:false});
    assert.deepEqual(feitos, ['moveToPreviousChar', esperado]);
  }
});

test('Shift com Delete e Backspace fora de matriz mantém a edição comum', () => {
  const feitos = [];
  digitarNaFormula({naMatriz:()=>false, executeCommand:c=>feitos.push(c)},
    ['Delete','Backspace'].map(key=>operacaoNaEntrada({key,shiftKey:true})), {indice:false});
  assert.deepEqual(feitos, ['deleteForward','deleteBackward']);
});

test('Tab, à espera do foco, é a do editor',async()=>{
  const t=cenario(), aberta=t.preparar('a',3);
  assert.ok(t.tecla('Tab')); assert.ok(t.tecla('Tab',{shiftKey:true}));
  for(let i=0;i<5;i++) await t.quadro();
  await aberta; assert.deepEqual(t.comandos,['moveToNextGroup','moveToPreviousGroup']);
});
