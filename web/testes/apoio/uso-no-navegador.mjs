// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Leva C, o que atrapalhava quem digita na aula, no programa montado e com o motor de verdade: a conta presa na fração (C1), `5 m` com m definido (C2), o botão Raiz (C3), o Desfazer da linha apagada
// (C4), o Esc dentro do expoente (C6) [N.m] (C8), a conta que virou texto (C5), sen(30) (C7) e a linha que não se lê (C10). Uso: node testes/apoio/uso-no-navegador.mjs [web/dist] [língua] [itens, como C1,C4]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), lingua = 'pt-BR', so = ''] = process.argv.slice(2), roda = (c) => !so || so.split(',').includes(c), n = await comMotor(dist); let ruins = 0, total = 0;
const lay = ['en', 'zh'].includes(lingua) ? 'americano' : 'abnt2', PT = lingua === 'pt-BR';
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 330)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); n.limparMorta(); await dorme(90); };
const enter = () => tecla('Enter', 'Enter', 13), esc = () => tecla('Escape', 'Escape', 27), ctrl = (k) => tecla(k, `Key${k.toUpperCase()}`, k.toUpperCase().charCodeAt(0), 2);
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__f=0;window.__h=Date.now();T.invoke=async(c,a)=>{if(c==='idioma_da_tela')return '${lingua}';const m=c==='calcular_latex';if(m)window.__f++;try{return await i(c,a)}finally{if(m){window.__f--;window.__h=Date.now()}}}})()` });
const nova = async () => { await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await dorme(250); const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),k=r.width/210;return[r.x+30*k,r.y+30*k]})()`); await n.clicar(...p); await dorme(120); };
const digita = async (t) => { for (const c of t) { await n.digitar(lay, c); await dorme(10); } await dorme(60); };
const parada = async () => { await dorme(500); await n.ate(`!window.__f&&Date.now()-window.__h>350`, 60000); await dorme(150); };
const ver = () => n.js(`[...document.querySelectorAll('.pagina .regiao[data-id]')].map(e=>({f:[...e.querySelectorAll('math-field')].map(m=>m.value).join(' | '),nota:[...e.querySelectorAll('.nota')].map(x=>x.textContent.trim()).join(' / '),texto:e.querySelector('math-field')?'':e.innerText.trim()}))`);
const linhas = async (...ts) => { await nova(); for (const t of ts) { await digita(t); await enter(); } await parada(); return ver(); };
try {
  let r;
  if (roda('C1')) {
  for (const [t, onde] of [['x:=1/2+1/3', '+1/3'], ['h:=1/2*9*3^2', '9'], ['q:=2*3^2/2', '/2'], ['f(t):=t^2+3*t', '+3'], ['y:=12/3/2', '/2'], ['y:=100/2/5/2', '/5/2'], ['v:=5+x*sqrt(9)/2/3', '/3'], ['z:=1 / 2 ^ 2 + 1', '+1'], ['y:=sqrt(3^2+4^2)', '+4'], ['y:=(1/2+1/3)*2', '+1/3'], ['y:=max(2;2^3+1)', '+1'], ['y:=sqrt(9+16)', null], ['y:=sqrt((5-2)+(6-2))', null], ['y:=(1+2)*3', null], ['y:=2^(3+1)', null], ['y:=max(1/2;1/3)', null], ['y:=(1/2)+1', null], ['y:=2^3 +1', '+1'], ['y:=1/2 x', 'x'], ['y:=1/2 (3)', '(3)'], ['y:=1/sen x', null], ['y:=1 / 2', null], ['y:=8 [m]/2 [s]', null], ['y:=(12/3)/2', null], ['y:=12/(3/2)', null], ['z:=sqrt(9)+1', null], ['x:=1/2 +1/3', '+1/3'], ['x:=1/(2+1)', null], ['x:=x^2', null], ['x:=5+1/3', null]]) {
    const [r] = await linhas(t); certo(`C1 ${t}: ${onde ? 'avisa com o trecho' : 'sem aviso'}`, onde ? /→/.test(r.nota) && r.nota.includes(onde) : !/→/.test(r.nota), r);
  }
  }
  if (roda('C1b')) { // o aviso sai com qualquer jeito de terminar a linha
  const fora = async () => { const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+500,r.y+600]})()`); await n.clicar(...p); await dorme(150); }, tab = () => tecla('Tab', 'Tab', 9), ctrlEnter = () => tecla('Enter', 'Enter', 13, 2);
  for (const [t, onde] of [['y:=2^3+1', '+1'], ['y:=12/3/2', '/2'], ['y:=1/2+3', '+3']]) for (const [nome, jeitos] of [['Tab e Enter', [tab, enter]], ['Tab duas vezes e Enter', [tab, tab, enter]], ['clique fora', [fora]], ['Tab e clique fora', [tab, fora]], ['Ctrl+Enter', [ctrlEnter]]]) {
    await nova(); await digita(t); for (const j of jeitos) await j(); await parada(); [r] = await ver(); certo(`C1 ${t}, ${nome}: avisa`, /→/.test(r.nota) && r.nota.includes(onde), r);
  }
  for (const t of ['y:=2^(3+1)', 'y:=2^3', 'y:=5+1/3']) { await nova(); await digita(t); await tab(); await enter(); await parada(); [r] = await ver(); certo(`C1 ${t}, Tab e Enter: sem aviso`, !/→/.test(r.nota), r); }
  }
  if (roda('C1')) {
  r = await linhas('x:=1/2+1/3'); await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.regiao .capa,.regiao math-field').getBoundingClientRect();return[r.right-3,r.y+r.height/2]})()`), 2); await dorme(250); await enter(); await parada(); r = await ver(); certo('C1 entrar e apertar Enter de novo, sem mudar nada: o aviso fica enquanto a conta está presa', /→/.test(r[0].nota), r);
  }
  if (roda('lista')) { // a lista de sugestões fecha com o Enter: aberta, o clique na linha de baixo caía nela e punha tan() na conta
    await nova(); let abertas = 0; const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+120,r.y+90]})()`);
    for (const [k, t] of ['a:=3', 't:=4', 'v:=2+a*t', 'm:=2', 'F:=m*a', 'E:=m*a*t', 'D:=4*m*t', 'G:=a*m'].entries()) { await n.clicar(p[0], p[1] + k * 62); await n.digitar(lay, t[0]); await dorme(250); await n.digitar(lay, t.slice(1)); await n.especial('Enter', 13); await dorme(150); abertas += await n.js(`document.querySelectorAll('[role=listbox]').length`); }
    await parada(); r = await ver(); certo('a lista de sugestões fecha com o Enter', !abertas && r.length === 8 && r.every((x) => !/\\left\(/.test(x.f.split(' | ')[0])), [abertas, r.map((x) => x.f)]);
  }
  if (roda('C2')) {
  r = await linhas('m:=2', 'd:=5 m'); certo('C2 d:=5 m com m := 2: diz o que usou e como se escreve', /m = 2/.test(r[1].nota) && r[1].nota.includes('5 [m]'), r[1]);
  r = await linhas('m:=2', 'd:=5m'); certo('C2 5m, sem espaço: nada muda', !r[1].nota, r[1]); r = await linhas('d:=5 [m]'); certo('C2 5 [m]: nada muda', !r[0].nota, r[0]);
  }
  if (roda('C3')) {
  if (PT) { await nova(); await digita('2'); await dorme(250); const b = await n.js(`(()=>{const e=[...document.querySelectorAll('button')].find(b=>b.offsetParent&&/^raiz/i.test((b.title||b.getAttribute('aria-label')||'').trim()));if(!e)return null;const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2,e.title]})()`); if (b) await n.clicar(b[0], b[1]); await dorme(250); await digita('3'); const v = await n.js(`[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)?.value`); certo('C3 2, Raiz, 3: a raiz abre à direita', /^2\\sqrt\{?3\}?$/.test(v ?? ''), [b, v]); }
  }
  if (roda('C4')) {
  r = await linhas('a:=2'); await digita('b:=2*a+5'); await ctrl('a'); await tecla('Backspace', 'Backspace', 8); await esc(); await parada(); const some = await ver(); await ctrl('z'); await parada(); const volta = await ver();
  certo('C4 a linha apagada volta com um Ctrl+Z', some.length === 1 && volta.length === 2 && /a\+5/.test(volta[1].f), [some.length, volta.map((x) => x.f)]);
  await ctrl('y'); await parada(); certo('C4 o Ctrl+Y a tira de novo', (await ver()).length === 1, ''); await ctrl('z'); await dorme(200); await ctrl('z'); await parada(); r = await ver(); certo('C4 o segundo Ctrl+Z não leva a linha de cima', r.length === 1 && /^a:=2/.test(r[0].f), r.map((x) => x.f));
  await linhas('a:=2'); await digita('b:=2*a'); for (let k = 0; k < 9; k++) await tecla('Backspace', 'Backspace', 8); await esc(); await parada(); await ctrl('z'); await parada(); r = await ver(); certo('C4 também com Backspace até o fim', r.length === 2 && /2\\cdot a/.test(r[1].f), r.map((x) => x.f));
  }
  if (roda('C6')) {
  await nova(); await digita('2^3'); await esc(); await digita('+1='); await enter(); await parada(); r = await ver(); certo('C6 2^3, Esc, +1=: o primeiro Esc só sai do expoente', /^2\^\{?3\}?\+1=/.test(r[0]?.f ?? ''), r);
  await nova(); await digita('5'); await esc(); await digita('+1='); await enter(); await parada(); r = await ver(); certo('C6 5, Esc, +1=: nada some', /^5\+1=/.test(r[0]?.f ?? ''), r);
  }
  if (roda('C8')) {
  for (const [t, u] of [['4 [N.m]=', /N\\cdot\s*m/], ['4 [kN.m^2]=', /N\\cdot\s*m\^/], ['4 [kgf.m]=', /f\\cdot\s*m/]]) { [r] = await linhas(t); certo(`C8 ${t}`, u.test(r.f.replace(/\\mathrm\{([^{}]*)\}/g, '$1')) && !/_/.test(r.f) && !r.nota, r); }
  }
  if (roda('C5')) {
    r = await linhas('area total:=5', '2+2='); certo('C5 a conta que virou texto diz isso, e o nome que serve', /area_total/.test(r[0].nota + r[0].texto), r);
  }
  if (roda('C7')) {
    r = await linhas('sen(30)=', lay === 'abnt2' ? 'sen(30°)=' : 'sen(32)=', 'sen(31)='); // o ° não tem tecla no americano
    certo('C7 sen(30): em radiano, e como se escreve em grau', /30°/.test(r[0].nota) && !r[1].nota && !r[2].nota, r);
  }
  if (roda('C10')) {
    r = await linhas('3+', 'x'); const v = await n.js(`[...document.querySelectorAll('.pagina .regiao[data-id]')].map(e=>[e.classList.contains('sem-leitura'),e.title,getComputedStyle(e.querySelector('math-field')??e).borderBottomStyle])`); certo('C10 3+ fica sublinhado, com o motivo; o x, não', v[0][0] && v[0][1].length > 5 && v[0][2] === 'dotted' && !v[1][0], v);
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(4000)]); }
console.log(`uso, ${lingua}: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
