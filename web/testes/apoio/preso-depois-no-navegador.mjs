// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O aviso da conta presa fica enquanto a conta continuar presa, faça o programa o que fizer com a linha: calcular e reescrever (abs, root, sum), trocar de notação e de idioma, dar outro nome a uma função, fechar e abrir a seção, apagar e
// desfazer. E some quando a pessoa conserta. Programa montado, motor de verdade, sempre depois de a conta terminar. Uso: node testes/apoio/preso-depois-no-navegador.mjs [web/dist]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist')); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 420)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const base=window.__TAURI_INTERNALS__.invoke;window.__fora=0;window.__hora=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{
  const g=localStorage;if(c==='idioma_da_tela')return g.getItem('prova-idioma')||'pt-BR';if(c==='escolher_idioma'){g.setItem('prova-idioma',a.id);return null}
  const lidas=()=>JSON.parse(g.getItem('prova-copia')||'[]'),outras=(d)=>lidas().filter(x=>x.doc!==d);if(c==='ler_recuperacao')return lidas();
  if(c==='gravar_recuperacao'){g.setItem('prova-copia',JSON.stringify([a,...outras(a.doc)]));return null}if(c==='descartar_recuperacao'){g.setItem('prova-copia',JSON.stringify(outras(a.doc)));return null}
  if(c!=='calcular_latex')return base(c,a);window.__fora++;try{return await base(c,a)}finally{window.__fora--;window.__r=1;window.__hora=Date.now()}}})()` });
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); await dorme(60); };
const calma = async () => { await dorme(900); await n.ate(`window.__r&&!window.__fora&&Date.now()-window.__hora>1200`, 90000); await dorme(250); };
const comando = async (id) => { const ok = await n.js(`(async()=>{const d=()=>new Promise(r=>setTimeout(r,80)),q=(i)=>document.querySelector('nav.menus [data-id="'+i+'"]'),sub=${JSON.stringify(id)}.startsWith('idioma_')?'idioma':${JSON.stringify(id)}.startsWith('notacao_')?'numeros':'';for(const t of document.querySelectorAll('nav.menus .titulo')){t.click();await d();if(sub&&q(sub)){q(sub).click();await d()}const b=q(${JSON.stringify(id)});if(b){b.click();return true}t.click();await d()}return false})()`); if (!ok) throw new Error('sem o comando ' + id); };
const ver = () => n.js(`[...document.querySelectorAll('.pagina .regiao[data-id]')].map(e=>({f:e.querySelector('math-field')?.value??'',nota:[...e.querySelectorAll('.nota')].map(x=>x.textContent.trim()).join(' | ')}))`), avisos = async () => (await ver()).filter((r) => /→/.test(r.nota)).length;
const digita = async (t, lay = 'abnt2') => { for (const c of t) { if (c === '▸') await n.especial('ArrowRight', 39); else await n.digitar(lay, c === '^' && lay === 'abnt2' ? '^ ' : c); await dorme(6); } };
async function folha(linhas, lingua = 'pt-BR') {
  await n.js(`localStorage.clear();sessionStorage.clear();localStorage.setItem('prova-idioma','${lingua}')`); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); const p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await dorme(250);
  for (const [j, t] of linhas.entries()) { await n.clicar(p[0] + 90, p[1] + 60 + j * 82); await digita(t[0], lingua === 'en' ? 'americano' : 'abnt2'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(200); await digita(t.slice(1), lingua === 'en' ? 'americano' : 'abnt2'); await n.especial('Enter', 13); await dorme(250); }
  await calma(); return p;
}
const abrir = async (k) => { const p = await n.js(`(()=>{const r=document.querySelectorAll('.pagina .regiao[data-id]')[${k}].querySelector('math-field').getBoundingClientRect();return[r.right-3,r.y+r.height/2]})()`); await n.clicar(...p, 2); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(200); await n.especial('End', 35); };
const CINCO = ['k:=4', 'abs(k^2-20)=', 'root(8;1/2+2)=', '(k^2+9)/5=', '(2,5^2+1)*2='];
try {
  await folha(['v:=36/3,6 [m/s]', 'F:=10 [N]', 'p:=F/2 [m^2]']);
  await comando('idioma_en'); await n.ate("performance.now()<9000&&document.querySelectorAll('.pagina .regiao[data-id]').length===3", 30000); await calma();
  const emIngles = await ver();
  certo('D27: unidade presa sobrevive à troca de idioma e de separador, só no número sem dimensão', await avisos() === 1 && /fraction/.test(emIngles[0].nota) && /3\.6/.test(emIngles[0].f), emIngles);
  await folha(CINCO); let r = await ver(); certo('a conta terminou, e o programa reescreveu abs e root: quatro avisos', await avisos() === 4 && /\\left\|/.test(r[1].f) && /\\sqrt\[/.test(r[2].f), r);
  for (const k of [1, 3]) { await abrir(k); await n.especial('Enter', 13); await dorme(300); } await calma(); certo('entrar na linha e sair sem mudar nada: o aviso fica', await avisos() === 4, await ver());
  await abrir(3); await digita('+1='.slice(0, 0)); await tecla('Escape', 'Escape', 27); await dorme(200); await tecla('Escape', 'Escape', 27); await calma(); certo('sair com o Esc: o aviso fica', await avisos() === 4, await ver());
  await tecla('Escape', 'Escape', 27); await tecla('a', 'KeyA', 65, 2); await comando('inserir_secao'); await calma(); const comSecao = await n.js(`!!document.querySelector('[title="Fechar a seção"],[aria-label="Fechar a seção"]')`);
  if (comSecao) { await n.js(`document.querySelector('[title="Fechar a seção"],[aria-label="Fechar a seção"]').click()`); await calma(); const fechada = (await ver()).length; await n.js(`document.querySelector('[title="Abrir a seção"],[aria-label="Abrir a seção"]').click()`); await calma(); certo('fechar e abrir a seção: os avisos voltam', fechada < 5 && await avisos() === 4, [fechada, await ver()]); } else certo('a seção foi criada', false, await ver());
  await folha(CINCO); await tecla('Escape', 'Escape', 27); await tecla('a', 'KeyA', 65, 2); await tecla('Delete', 'Delete', 46); await dorme(500); const vazia = (await ver()).length; await tecla('z', 'KeyZ', 90, 2); await calma(); certo('apagar as linhas e desfazer: os avisos voltam', vazia === 0 && await avisos() === 4, [vazia, await ver()]);
  await comando('notacao_ponto'); await n.ate(`performance.now()<9000&&document.querySelectorAll('.pagina .regiao[data-id]').length===5`, 30000); await calma(); r = await ver(); certo('ponto decimal: os avisos continuam', await avisos() === 4 && /2\.5/.test(r[4].f), r);
  await comando('idioma_en'); await n.ate(`performance.now()<9000&&document.querySelectorAll('.pagina .regiao[data-id]').length===5`, 30000); await calma(); r = await ver(); certo('em inglês: os avisos continuam, em inglês', await avisos() === 4 && r.filter((x) => /exponent|fraction/.test(x.nota)).length === 4, r);
  // o conserto da pessoa tira o aviso; o Desfazer o traz de volta
  const p = await folha(['k:=4', '(k^2+9)/5=']); await abrir(1); await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await digita('(k^2▸+9)/5='); await n.especial('Enter', 13); await calma(); r = await ver(); certo('consertada com a seta: sem aviso', await avisos() === 0 && /=5$|5/.test(r[1].f), r);
  await folha(['k:=4', '(k^2▸+9)/5=']); certo('digitada com a seta: sem aviso', await avisos() === 0, await ver());
  // outro nome na tela para a mesma função: a folha define media, e mean( volta a se escrever media(
  await folha(['k:=4', '(2^mean(k)+1)*3='], 'en'); const um = await avisos(); await n.clicar(p[0] + 90, p[1] + 420); await digita('m', 'americano'); await dorme(300); await digita('edia(x):=x', 'americano'); await n.especial('Enter', 13); await calma(); r = await ver(); certo('a tela muda o nome da função dentro do grupo preso: o aviso fica', um === 1 && r.filter((x) => /→/.test(x.nota)).length === 1, [um, r]);
  // matriz em grade (Ctrl+M): Tab e seta para baixo mudam de casa
  for (const [nome, sair] of [['Tab', ['Tab', 'Tab', 9]], ['seta para baixo', ['ArrowDown', 'ArrowDown', 40]]]) {
    await folha(['k:=4']); await n.clicar(p[0] + 90, p[1] + 200); await digita('M'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(250); await digita(':='); await tecla('m', 'KeyM', 77, 2); await dorme(400); await tecla('Enter', 'Enter', 13); await dorme(300);
    await digita('2^3+1'); await tecla(...sair); await digita('5'); await n.especial('Enter', 13); await calma(); r = await ver(); certo(`matriz em grade, 2^3+1 e ${nome}: avisa, e o 5 digitado logo antes do Enter fica`, /→/.test(r[1]?.nota ?? '') && /5/.test(r[1].f), r);
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`conta presa, depois: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
