// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Digita contas em inglês no programa montado, tecla por tecla, com o motor de verdade: confere a forma neutra que chega ao motor e o
// que a tela mostra. Uso: node testes/apoio/idioma-no-navegador.mjs [web/dist] [pasta para fotos]. MC_MOTOR aponta um motor com .venv.
import fs from 'node:fs'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), fotos = ''] = process.argv.slice(2);
const n = await comMotor(dist), ruins = [];
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const base=window.__TAURI_INTERNALS__.invoke;window.__TAURI_INTERNALS__.invoke=async(c,a)=>{
  if(c==='idioma_da_tela')return localStorage.getItem('prova-idioma')||'en';if(c==='ler_recuperacao')return JSON.parse(localStorage.getItem('prova-copia')||'[]');if(c==='gravar_recuperacao'){localStorage.setItem('prova-copia',JSON.stringify([a]));return null}if(c==='escolher_idioma'){localStorage.setItem('prova-idioma',a.id);return null}if(c==='calcular_latex')window.__regioes=a.regioes;return base(c,a)}})()` });
/** o que se digita, o que o motor recebe (sem espaços nem \\left \\right) e o que a tela mostra no resultado */
const CASOS = [
  ['1.5+2=', '1{,}5+2=', '3.5'],
  ['a:0.5', 'a:=0{,}5', null],
  ['max(1.5,2)=', '\\max(1{,}5;2)=', '2'],
  ['mean([1|2|4.5])=', '\\operatorname{media}(\\lbrack1\\mid2\\mid4{,}5\\rbrack)=', '2.5'],
  ['round(2.675;2)=', '\\operatorname{round}(2{,}675;2)=', '2.68'],
  ['if(3>2,1.5,0)=', '\\operatorname{se}(3>2;1{,}5;0)=', '1.5'],
  ['sqrt(2.25)=', '\\sqrt{2{,}25}=', '1.5'],
  ['number("2.5")=', null, null],
  ['x:1,000', 'x:=1;000', null, '1,000 is ambiguous'],
  ['log(1,024)=', null, null, 'the comma separated 1 and 024'],
  ['mean(1,200.50, 1,300.50)=', null, '125.75', 'the comma separated 1 and 200.50'], // quatro números: (1 + 200,5 + 1 + 300,5)/4
];
const limpo = (s) => s.replace(/\\operatorname\{([^}]*)\}/g, '$1').replace(/\\left|\\right|\\[:;,! ]|\s/g, '').replace(/\\(max|log)/g, '$1');
await n.cdp('Page.reload'); await n.ate(`document.querySelector('.pagina')&&window.__regioes&&true`); await dorme(2500);
const calmo = () => n.ate(`!/Calculating|Calculando/.test(document.body.innerText)`, 45000);
for (const [k, [texto]] of CASOS.entries()) {
  const p = await n.js(`(()=>{const q=document.querySelector('.pagina').getBoundingClientRect();return[q.x+${k % 2 ? 420 : 90},q.y+${90 + 62 * Math.floor(k / 2)}]})()`);
  await n.clicar(...p); await dorme(150);
  await n.digitar('americano', texto); await dorme(100);
  await n.especial('Enter', 13); await dorme(250);
}
await dorme(800); await calmo(); await dorme(600); await calmo();
const lidas = await n.js(`[...document.querySelectorAll('.pagina .regiao[data-id]')].map(e=>{const m=(window.__regioes||[]).find(x=>x.id===e.dataset.id);return{id:e.dataset.id,tela:e.querySelector('math-field')?.value,motor:m?.latex,valor:e.querySelector('.resultado math-field')?.value,nota:[...e.querySelectorAll('.nota')].map(x=>x.textContent).join(' | ')}}).filter(x=>x.tela)`);
for (const [k, [texto, neutro, valor, aviso]] of CASOS.entries()) {
  const r = lidas.find((x) => x.id === `r${k + 1}`) ?? {};
  const ok = r.tela && (neutro === null || limpo(r.motor ?? '') === limpo(neutro)) && (valor === null || limpo(r.valor ?? '').replace(/^=/, '') === valor) && (!aviso || r.nota.includes(aviso));
  console.log(ok ? 'ok    ' : 'FALHOU', texto, JSON.stringify(r)); if (!ok) ruins.push(texto);
}
// salvo em inglês, o arquivo é o de sempre; a tela volta ao português com as mesmas contas
n.caixa.proximo = 'C:\\\\prova.mcl'; await n.js(`document.querySelector('.barra [aria-label="Save"]').click()`); for (let i = 0; i < 60 && !Object.keys(n.caixa.gravado).length; i++) await dorme(150);
const mcl = Object.values(n.caixa.gravado)[0] ?? '';
const salvo = ['1,5+2 =', 'max(1,5; 2) =', 'media([1 | 2 | 4,5]) =', 'round(2,675; 2) =', 'se(3 > 2; 1,5; 0) ='].filter((x) => !mcl.replace(/ /g, '').includes(x.replace(/ /g, '')));
if (salvo.length) { ruins.push('arquivo'); console.log('FALHOU o arquivo', salvo, mcl.slice(0, 900)); } else console.log('ok     o arquivo salvo está na forma neutra');
if (fotos) { fs.mkdirSync(fotos, { recursive: true }); await n.foto(path.join(fotos, 'digitado-en.png')); }
await n.js(`document.querySelectorAll('nav.menus .titulo')[5].click()`); await dorme(120); await n.js(`document.querySelector('nav.menus [data-id="idioma"]').click()`); await dorme(120);
await n.js(`document.querySelector('nav.menus [data-id="idioma_pt-BR"]').click()`); await n.ate(`document.documentElement.lang==='pt-BR'&&document.querySelectorAll('.pagina .regiao[data-id]').length>5`); await dorme(1200);
const pt = await n.js(`[...document.querySelectorAll('.pagina .regiao math-field')].map(e=>e.value).join(' ')`);
if (!/1\{,\}5\+2=/.test(pt) || !/media/.test(pt) || /mean|1\.5/.test(pt)) { ruins.push('volta'); console.log('FALHOU a volta ao português', pt.slice(0, 400)); } else console.log('ok     de volta ao português, com vírgula e media');
await n.fim();
console.log(ruins.length ? `falharam ${ruins.length}: ${ruins.join(' ; ')}` : `todos os ${CASOS.length} certos`);
process.exit(ruins.length ? 1 : 0);
