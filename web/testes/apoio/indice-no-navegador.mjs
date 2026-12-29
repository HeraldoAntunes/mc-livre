// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ] que fecha o índice volta para a linha: u[1]+u[2] digitado direto. E o ] de unidade, de matriz e do meio de um índice não muda. Edge sem janela, com o motor de verdade.
// Uso: node testes/apoio/indice-no-navegador.mjs [web/dist] [idioma] [ms entre teclas, 20] [só esta conta]     ▸ seta para a direita, ◂ para a esquerda
import path from 'node:path'; import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), l = 'pt-BR', ms = '20', so] = process.argv.slice(2), ponto = ['en', 'zh'].includes(l), lay = ponto ? 'americano' : 'abnt2', n = await comMotor(dist); let ruins = 0, total = 0;
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const i=window.__TAURI_INTERNALS__.invoke;window.__f=0;window.__h=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{if(c==='idioma_da_tela')return '${l}';const m=c==='calcular_latex';if(m){window.__f++;window.__p=a}try{const r=await i(c,a);if(m)window.__r=(r.resultado??r).blocos;return r}finally{if(m){window.__f--;window.__h=Date.now()}}}})()` });
const tecla = async (key, vk) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code: key, windowsVirtualKeyCode: vk }); };
const digitar = async (t) => { for (const c of ponto ? t.replaceAll(';', ',') : t) { if (c === '▸') await tecla('ArrowRight', 39); else if (c === '◂') await tecla('ArrowLeft', 37); else await n.digitar(lay, c); await dorme(+ms); } };
const lugar = async (k) => { const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),m=r.width/210;return[r.x+m*${20 + 95 * (k % 2)},r.y+m*${20 + 17 * Math.floor(k / 2)}]})()`); await n.clicar(...p); await dorme(120); };
const limpo = (x) => String(x).replace(/\\left|\\right|\\[:;,! ]|\s/g, '').replace(/\\lbrack/g, '[').replace(/\\rbrack/g, ']').replace(/\\cdot/g, '*').replace(/\\mathrm\{(\w+)\}/g, '$1');
const CASOS = so ? [[so, null]] : [['u[1]+u[2]=', 7, 'u_{[1]}+u_{[2]}='], ['2*u[2]-1=', 7, '2*u_{[2]}-1='], ['u[w[1]]+1=', 5, 'u_{[w_{[1]}]}+1='], ['u[1]^2▸+1=', 10], ['u[1+1]*2=', 8], ['u[2]/2▸+1=', 3], ['max(u[1];u[2])=', 4], ['5[m]+2[m]=', 7], ['v:=[7|8]', null, 'v:=[7\\mid8]'], ['u[2]◂◂◂▸▸▸+1=', null]];
try {
  await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); await n.ate(`!!document.querySelector('.pagina')`); await dorme(2500);
  await lugar(0); await digitar('u:[3|4]'); await tecla('Enter', 13); await lugar(1); await digitar('w:[2|1]'); await tecla('Enter', 13);
  for (const [k, c] of CASOS.entries()) { await lugar(k + 2); await digitar(c[0]); await tecla('Enter', 13); await dorme(80); }
  await dorme(700); await n.ate(`!window.__f&&Date.now()-window.__h>900`, 60000);
  const r = await n.js(`window.__p.regioes.filter(q=>q.latex).map(q=>[q.y,q.x,q.latex,(window.__r.find(b=>b.id===q.id)||{}).valor??null,(window.__r.find(b=>b.id===q.id)||{}).erro??null])`), em = (k) => r.filter((q) => Math.abs(q[0] - 20 - 17 * Math.floor(k / 2)) < 8 && (q[1] > 90) === (k % 2 === 1))[0];
  for (const [k, [t, valor, forma]] of CASOS.entries()) { const q = em(k + 2), ok = q && (valor === null || Number(q[3]) === valor) && (!forma || limpo(q[2]) === forma) && (valor !== null || !q[4]); total++; if (!ok) ruins++; if (!ok || process.env.MC_TUDO) console.log(ok ? 'certo ' : 'ERRADO', t, JSON.stringify(q)); }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(4000)]); }
console.log(`índice, ${l}, ${ms} ms: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
