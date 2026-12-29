// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Colar do Word: o HTML da área de transferência traz o sobrescrito e o subscrito que o texto puro perde. O programa montado, com o motor de verdade e um HTML com a forma do que o Word escreve (o Word mesmo não é aberto aqui).
// Uso: node testes/apoio/word-no-navegador.mjs [web/dist] [língua] [só as que têm este trecho]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist')); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 300)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const b=window.__TAURI_INTERNALS__.invoke;window.__TAURI_INTERNALS__.invoke=async(c,a)=>{if(c==='idioma_da_tela')return sessionStorage.lingua||'pt-BR';const r=await b(c,a);if(c==='calcular_latex')window.__r=[a.regioes.at(-1)?.latex??a.regioes.at(-1)?.conteudo,r.resultado?.blocos.at(-1)];return r}})()` });
const colar = (x) => n.js(`(()=>{const d=new DataTransfer(),h=${JSON.stringify(x)};d.setData('text/html','<html><head><style>p{margin:0}</style></head><body><!--StartFragment--><p class=MsoNormal><span lang=PT-BR>'+h+'</span></p><!--EndFragment--></body></html>');const e=new DOMParser().parseFromString(h,'text/html');d.setData('text/plain',e.body.textContent);document.activeElement.dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))})()`);
try {
  for (const lingua of (process.argv[3] ?? 'pt-BR,en').split(',')) for (const [x, v] of [['2*10<sup>3</sup>', '2000'], ['5<sup>2</sup> + 1', '26'], ['(1+2)<sup>2</sup>*2', '18'], ['2<sup>1+2</sup>', '8'], ['10<sup>&#8722;3</sup>*5', '0,005'], ['8 [m]/2 [s<sup>2</sup>]', '4'], ['30<sup>o</sup>', null], ['10<sup>3</sup>500', null], ['1010<sub>2</sub>', null]].filter(([x]) => !process.argv[4] || x.includes(process.argv[4]))) for (const jeito of ['campo aberto', 'tecla e cola']) {
    await n.js(`sessionStorage.lingua='${lingua}'`); await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await dorme(250);
    await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+130]})()`));
    await n.digitar('abnt2', '1'); if (jeito === 'campo aberto') { await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(250); }
    await n.digitar('abnt2', '*'); await colar(x); await dorme(250); await n.especial('End', 35); await n.digitar('abnt2', '='); let r;
    for (let k = 0; k < 75; k++) { await dorme(200); r = await n.js('window.__r'); if (r && (v === null ? /=/.test(r[0]) && r[1]?.valor == null && r[1]?.erro : r[1]?.valor === v)) break; }
    certo(`${lingua}, ${jeito}: 1*${x}= ${v ?? 'recusa'}`, v === null ? r?.[1]?.valor == null && !!r?.[1]?.erro : r?.[1]?.valor === v, [r?.[0], r?.[1]?.valor, r?.[1]?.erro]);
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`word: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
