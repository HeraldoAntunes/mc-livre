// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A mesma folha nos cinco idiomas, no programa montado e com o motor de verdade: texto(2,5; 2) segue o decimal da língua, a comparação entre textos dá o mesmo, e
// o arquivo salvo é o mesmo. Uso: node testes/apoio/texto-na-lingua-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-texto-')), arquivo = path.join(pasta, 'f.mcl'), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0; const certo = (nome, ok, r) => { if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
const f = (id, y, t) => `::: formula {id=${id} x=20 y=${y} w=60 h=10}\n${t}\n:::\n\n`;
fs.writeFileSync(arquivo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + f('a', 20, 't := texto(2,5 [m]; 2)') + f('b', 35, 't =') + f('c', 50, 'juntar("L, "; t) =') + f('d', 65, 'texto(2,5; 1) == texto(5/2; 1) =') + f('e', 80, 't == "2,50 m" =') + f('g', 95, 'comprimento(t) ='));
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const i=window.__TAURI_INTERNALS__.invoke;window.__f=0;window.__h=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{if(c==='idioma_da_tela')return localStorage.getItem('prova-idioma')||'pt-BR';
  const m=c==='calcular_latex';if(m)window.__f++;try{return await i(c,a)}finally{if(m){window.__f--;window.__h=Date.now();window.__n=1}}}})()` });
const tecla = async (key, code, vk) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers: 2 }); };
const salvos = [];
try {
  for (const [l, texto] of [['pt-BR', '2,50 m'], ['en', '2.50 m'], ['es', '2,50 m'], ['zh', '2.50 m'], ['ru', '2,50 m'], ['pt-BR', '2,50 m']]) {
    await n.js(`localStorage.setItem('prova-idioma','${l}')`); n.caixa.proximo = arquivo; await n.cdp('Page.reload'); await dorme(1200); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`);
    await tecla('o', 'KeyO', 79); await n.ate(`document.querySelector('[data-id=g]')&&window.__n&&!window.__f&&Date.now()-window.__h>700&&document.querySelector('[data-id=g] .resultado')`, 60000); await dorme(300);
    const r = await n.js(`Object.fromEntries(['b','c','d','e','g'].map(i=>[i,(document.querySelector('[data-id='+i+'] .resultado math-field')?.value??'').replace(/\\\\text\\{"(.*)"\\}/,'$1').replace(/^=/,'')]))`);
    certo(`${l}: ${texto}`, r.b === texto && r.c === `L, ${texto}` && r.d === '1' && r.e === '1' && r.g === '6', r);
    n.caixa.gravado = {}; await tecla('s', 'KeyS', 83); for (let k = 0; k < 60 && !Object.keys(n.caixa.gravado).length; k++) await dorme(150); salvos.push(Object.values(n.caixa.gravado)[0] ?? '');
  }
  const contas = (x) => x.split('\n').filter((q) => /:=|=\s*$/.test(q)).join('\n'); certo('o arquivo salvo é o mesmo nos cinco', salvos[0].includes('texto(2,5 [m]; 2)') && salvos.every((x) => contas(x) === contas(salvos[0])), salvos.map((x) => x.split('\n').filter((q) => !salvos[0].split('\n').includes(q)).join(' ')));
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`texto na língua: ${ruins} erradas`); process.exit(ruins ? 1 : 0);
