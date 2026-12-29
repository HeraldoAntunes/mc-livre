// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { stripTypeScriptTypes } from 'node:module';
import { Historico } from '../src/folha/historico.ts';
import { mudarConteudo } from '../src/folha/modelo.ts';
import { reescritaSemEntrada } from '../src/folha/agenteAberto.ts';
import { FilaFormula } from '../src/teclasFormula.ts';
import { comPrazo, PRAZO_FECHAR_MS, PRAZO_GRAVAR_MS } from '../src/folha/documento.ts';
// as funções da Folha.svelte rodam aqui sem a tela: não há campo aberto a confirmar (confirmar.ts)
globalThis.confirmarEdicao = () => {};

// Usar as funções reais da folha. Controlar somente relógio, janelas e disco.
const ler = nome => readFileSync(new URL('../src/'+nome+'.svelte', import.meta.url),'utf8');
const fonte = ler('folha/Folha');
function funcao(nome) {
  const inicio=fonte.search(new RegExp('  (?:async )?function '+nome+'\\('));
  assert.ok(inicio>=0,nome);
  return fonte.slice(inicio,fonte.indexOf('\n  }',inicio)+4);
}
function abrir(tempo, foco, prazo = comPrazo) {
  const hist=new Historico({regioes:[{id:'g0',tipo:'formula',conteudo:'a:=1'},{id:'g2',tipo:'formula',conteudo:'3+1='}]});
  const pendente=fonte.match(/const naoSalva = \$derived\(([\s\S]*?)\);/)[1];
  const codigo=`
    let folha=hist.atual, editId=foco, docId='unico', revisao=1,revisaoSalva=1,
        folhaTrancada=()=>false,noPapel=false,pergunta=null,somenteLeitura=null,soExportar=false,esperaRecuperacao,
        alcaArquivo={},nomeArquivo="A",filas={},descarteAutorizado=null,situacao='',erroSalvar=false,gravacoes=0;
    let disco='a:=1',copia=null,calculos=0;
    const Date={now:()=>tempo},absorverAte=2000,naJanela=()=>true,agendarCalculo=()=>calculos++,
      respeitarQuebras=f=>f,ESPERA_RECUPERACAO_MS=1,setTimeout=()=>1,clearTimeout=()=>{},
      paraTexto=f=>f.regioes[0].conteudo,folhaParaArquivo=f=>f,lembrar=()=>{},
      gravarNa=async(_,t)=>{disco=t;return 'A'},
      rec={gravar:async(d,n,rev,texto)=>{copia=await texto()},esperar:async()=>{},descartar:async()=>{copia=null}};
    ${['mudou','aplicar','folhaMudou','trocarSemEntrada','podeTrocar','gravarEm','guardarCopia','aguardarEntrada'].map(funcao).join('\n')}
    return {
      enviar:mudou,
      aguardar:f=>{filas.g0=f;},
      concluir:()=>{filas.g0.concluir(); delete filas.g0;},
      estado:()=>({pendente:(${pendente}),revisao,disco,copia,calculos,situacao}),
      mudarDocumento:()=>{docId='outro';},
      salvar:()=>gravarEm(alcaArquivo,docId), guardar:()=>guardarCopia(true),
      trocar:async()=>{const p=podeTrocar();pergunta?.responder('cancelar');return await p;}
    };
  `.replaceAll(/\bnaoSalva\b/g, '('+pendente+')');
  const criar=new Function('tempo','foco','hist','mudarConteudo','reescritaSemEntrada','comPrazo','PRAZO_FECHAR_MS','PRAZO_GRAVAR_MS',
      stripTypeScriptTypes('function montar(){'+codigo+'}\n')+'return montar();');
  return {...criar(tempo,foco,hist,mudarConteudo,reescritaSemEntrada,prazo,PRAZO_FECHAR_MS,PRAZO_GRAVAR_MS),hist};
}
for (const espera of [0,52,159,410,1999,2000,2001,3100]) {
  for (const foco of ['g0','g2',null]) {
    test('Edição aos '+espera+' ms, foco '+foco+' preserva revisão, histórico e recuperação',async()=>{
      const t=abrir(espera,foco);
      t.enviar('g0','a:=13');
      t.enviar('g0','a:=13'); // o mesmo input não entra duas vezes
      assert.equal(t.estado().pendente,true);
      assert.equal(t.estado().revisao,2);
      assert.equal(t.estado().calculos,1);
      assert.equal(await t.trocar(),false,'Cancelar precisa preservar a edição');
      await t.guardar();
      assert.equal(t.estado().copia,'a:=13');
      assert.equal(t.estado().disco,'a:=1');
      await t.salvar();
      assert.equal(t.estado().disco,'a:=13');
      assert.equal(t.estado().pendente,false);
      assert.equal(await t.trocar(),true);
      assert.equal(t.hist.desfazer().regioes[0].conteudo,'a:=1');
      assert.equal(t.hist.refazer().regioes[0].conteudo,'a:=13');
      assert.equal(t.hist.atual.regioes[1].conteudo,'3+1=');
    });
  }
}
test('Salvar durante a troca de região espera a edição e registra a revisão certa',async()=>{
  const t=abrir(52,'g2');
  t.aguardar(new FilaFormula('2'));
  assert.equal(t.estado().pendente,true);
  const fim=t.salvar();
  await Promise.resolve();
  assert.equal(t.estado().disco,'a:=1');
  t.enviar('g0','a:=12');
  t.concluir();
  await fim;
  assert.equal(t.estado().disco,'a:=12');
  assert.equal(t.estado().pendente,false);
  assert.equal(t.hist.desfazer().regioes[0].conteudo,'a:=1');
});
test('Montagem legítima não suja a folha nem cria passo, mesmo quando demorada',async()=>{
  for(const tempo of [0,1999,3100]){
    const t=abrir(tempo,null);
    t.enviar('g0','a:=1','a:=1');
    t.enviar('g0','a:= 1','a:=1');
    assert.equal(t.hist.atual.regioes[0].conteudo,'a:= 1');
    assert.equal(t.hist.podeDesfazer(),false);
    assert.equal(t.estado().pendente,false);
    await t.guardar();
    assert.equal(t.estado().copia,null);
    assert.equal(await t.trocar(),true);
  }
});
test('Reescrita atrasada não apaga uma edição nem desfaz a de outra região',()=>{
  const t=abrir(52,'g2');
  t.enviar('g0','a:=12');
  t.enviar('g2','4+1=');
  t.enviar('g0','a:= 1','a:=1');
  assert.deepEqual(t.hist.atual.regioes.map(r=>r.conteudo),['a:=12','4+1=']);
  assert.deepEqual(t.hist.desfazer().regioes.map(r=>r.conteudo),['a:=12','3+1=']);
  assert.equal(t.hist.desfazer().regioes[0].conteudo,'a:=1');
});

// Um computador lento pode levar mais que o prazo de fechar a janela para entregar as teclas ao campo.
// O relógio do teste anda quando o próprio teste manda.
function relogio() {
  let agora=0; const marcados=[];
  return {
    comPrazo:(p,ms)=>new Promise(ok=>{
      const m={em:agora+ms,ok:()=>ok(false)}; marcados.push(m);
      p.then(()=>{marcados.splice(marcados.indexOf(m),1);ok(true)},()=>ok(false));
    }),
    andar:async ms=>{
      agora+=ms;
      for(const m of marcados.filter(m=>m.em<=agora)){marcados.splice(marcados.indexOf(m),1);m.ok()}
      for(let i=0;i<20;i++) await Promise.resolve();
    },
  };
}
test('Salvar pedido cedo fica pendente e conclui quando a fórmula recebe as teclas',async()=>{
  const c=relogio(), t=abrir(52,'g0',c.comPrazo);
  t.aguardar(new FilaFormula('2'));
  let fim=null; t.salvar().then(()=>fim='gravou',e=>fim=String(e.message));
  await c.andar(PRAZO_FECHAR_MS+10);
  assert.equal(fim,null,'o pedido não pode ser perdido');
  assert.match(t.estado().situacao,/pendente/i);
  assert.doesNotMatch(t.estado().situacao,/^Salvo/);
  assert.equal(t.estado().pendente,true);
  assert.equal(t.estado().disco,'a:=1');
  await c.andar(4000);
  t.enviar('g0','a:=13'); t.concluir();
  await c.andar(0);
  assert.equal(fim,'gravou');
  assert.equal(t.estado().disco,'a:=13');
  assert.equal(t.estado().pendente,false);
  assert.match(t.estado().situacao,/^Salvo/);
});
test('Salvar que nunca recebe as teclas é recusado com aviso e não grava',async()=>{
  const c=relogio(), t=abrir(52,'g0',c.comPrazo);
  t.aguardar(new FilaFormula('2'));
  let fim=null; t.salvar().then(()=>fim='gravou',e=>fim=String(e.message));
  await c.andar(PRAZO_FECHAR_MS); await c.andar(PRAZO_GRAVAR_MS);
  assert.match(fim,/ainda não recebeu as teclas/);
  assert.equal(t.estado().disco,'a:=1');
  assert.equal(t.estado().pendente,true);
});
test('Um pedido de salvar que esperava não atinge o memorial aberto depois',async()=>{
  const c=relogio(), t=abrir(52,'g0',c.comPrazo);
  t.aguardar(new FilaFormula('2'));
  let fim=null; t.salvar().then(()=>fim='gravou',e=>fim=String(e.message));
  await c.andar(PRAZO_FECHAR_MS);
  t.mudarDocumento(); t.concluir();
  await c.andar(0);
  assert.match(fim,/memorial mudou/);
  assert.equal(t.estado().disco,'a:=1');
});
test('A cópia de recuperação e o fechamento conservam o prazo curto',async()=>{
  const c=relogio(), t=abrir(52,'g0',c.comPrazo);
  t.aguardar(new FilaFormula('2'));
  let fim=null; t.guardar().then(()=>fim='guardou',e=>fim=String(e.message));
  await c.andar(PRAZO_FECHAR_MS);
  assert.match(fim,/ainda não recebeu as teclas/);
});
