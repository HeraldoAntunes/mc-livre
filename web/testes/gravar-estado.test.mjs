// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT

import {test} from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import {stripTypeScriptTypes} from 'node:module';
// as funções da Folha.svelte rodam aqui sem a tela: não há campo aberto a confirmar (confirmar.ts)
globalThis.confirmarEdicao = () => {};

const fonte = readFileSync(new URL('../src/folha/Folha.svelte',import.meta.url),'utf8');
function funcao(nome) {
  const inicio=fonte.search(new RegExp('  (?:async )?function '+nome+'\\('));
  assert.ok(inicio>0,nome);
  return fonte.slice(inicio,fonte.indexOf('\n  }',inicio)+4);
}

// Executa as funções reais com uma gravação controlada, sem janela nem arquivo.
function tela(escrever) {
  const codigo = `
  let docId="A",revisao=1,revisaoSalva=1,descarteAutorizado=null;
  let erroSalvar=false, mensagemSalvar="", situacao="",somenteLeitura=null, folha={}, alcaArquivo={}, nomeArquivo="A";
  let espera,esperaRecuperacao,editId,selecao,ponto,pendente,filas={},continuar,arrasto,retangulo,edicaoFaixa,menuFaixa,absorverAte;
  const hist={reiniciar:x=>x}, respeitarQuebras=x=>x, novoDocId=()=>"B",
    rec={descartar:()=>{}},semResultadosVelhos=()=>{},soltarFoco=()=>{},agendarCalculo=()=>{},ABSORVER_MS=0;
  const cancelado=()=>false,textoDoErro=e=>e.message,escolherParaSalvar=async()=>({}),recuperado=null,nomeParaSalvar=()=>'a.mcl';
  ${['trocarDocumento','salvarComo','salvar'].map(funcao).join('\n')}
  return {salvar,salvarComo,trocar:doc=>trocarDocumento({}, {nome:"B",alca:{},doc}),estado:()=>({erroSalvar,situacao})};
  `;
  return new Function('gravarEmSerie',stripTypeScriptTypes('function simular(){'+codigo+'}\n')+'return simular();')(escrever);
}
test('G04, Novo, Abrir e Recuperar não herdam a falha de gravação anterior',async()=>{
  for (const destino of [undefined,'B','recuperado']) {
    const t=tela(async()=>{throw new Error('arquivo ocupado')});
    assert.equal(await t.salvar(),false);
    assert.ok(t.estado().erroSalvar);
    t.trocar(destino);
    assert.equal(t.estado().erroSalvar,false);
    assert.doesNotMatch(t.estado().situacao,/arquivo ocupado/);
  }
});
test('G04, falha atrasada de A não escreve no estado de B',async()=>{
  for (const acao of ['salvar','salvarComo']) {
    let rejeitar;
    const t=tela(()=>new Promise((resolve,reject)=>{rejeitar=reject}));
    const acaoA=t[acao]();
    await new Promise(resolve=>setImmediate(resolve));
    t.trocar('B');
    rejeitar(new Error('arquivo ocupado'));
    assert.equal(await acaoA,false);
    assert.equal(t.estado().erroSalvar,false);
    assert.doesNotMatch(t.estado().situacao,/arquivo ocupado/);
  }
});
test('O erro continua legível durante o cálculo e o botão Cancelar permanece',()=>{
  const nota=fonte.split('{#if calculandoLongo}')[1].split('{:else')[0];
  assert.match(nota,/erroSalvar/);
  assert.match(nota,/Cancelar/);
});
