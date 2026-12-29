// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O quadradinho do expoente e do índice, no programa montado, com a sequência que o Windows entrega: no ABNT2 o primeiro ^ chega só como keydown `Dead`, sem dizer o acento, e a letra vem depois, já
// acentuada (â) ou em dois caracteres (^^). O primeiro ^ já mostra o lugar; ^ ou _ de novo não abre outro; apagar e sair vazio não deixam resto; paleta e teclado dão o mesmo desenho e a mesma
// fórmula; no papel ele não sai. Uso: node testes/apoio/lugar-vazio-no-navegador.mjs [web/dist] [parte: teclas, lugar ou desenho] [pasta das fotos]
import fs from 'node:fs'; import path from 'node:path';
import { navegador, dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), parte = '', fotos] = process.argv.slice(2), roda = (p) => !parte || parte === p;
const n = await navegador(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 300)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); n.limparMorta(); await dorme(120); }; // o Windows solta o acento preso em qualquer tecla destas
/** O que o Windows entrega em ^ e Backspace: o acento solto, depois do keydown. */
const apagaComSobra = async () => { await n.cdp('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Backspace', code: 'Backspace', windowsVirtualKeyCode: 8 }); await n.cdp('Input.dispatchKeyEvent', { type: 'char', text: '^', key: '^' }); await n.cdp('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Backspace', code: 'Backspace', windowsVirtualKeyCode: 8 }); n.limparMorta(); await dorme(120); };
const MORTA = { abnt2: ['Quote', 1], portugal: ['Backslash', 1], alemanha: ['Backquote', 0], espanha: ['BracketLeft', 1], 'americano-int': ['Digit6', 1] };
// o que o navegador conta de cada teclado: a tecla sem o Shift. O deste PC é o que o Windows tem; na prova, o de cada um
const BASE = { abnt2: '~', portugal: '~', alemanha: '^', espanha: '`', 'americano-int': '6' };
let atual = 'abnt2';
await n.cdp('Page.enable'); await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `navigator.keyboard&&(navigator.keyboard.getLayoutMap=async()=>new Map([[sessionStorage.tecla??'Quote',sessionStorage.base??'~']]))` });
const EDITOR = `[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)`;
const ver = () => n.js(`(()=>{const m=${EDITOR};if(!m)return null;const q=[...m.shadowRoot.querySelectorAll('.mc-lugar')],s=q.find(e=>e.classList.contains('ML__selected'));return{v:m.value,q:q.length,cor:s?getComputedStyle(s,'::before').backgroundColor:null}})()`);
const nova = async (lay = 'abnt2') => {
  if (lay !== atual) { atual = lay; await n.js(`sessionStorage.tecla='${MORTA[lay][0]}';sessionStorage.base='${BASE[lay]}'`); }
  await n.cdp('Page.reload'); await dorme(700); n.limparMorta();
  const p = await n.js(`(async()=>{for(let i=0;i<200;i++){const f=document.querySelector('.pagina')?.getBoundingClientRect();if(f?.width)return[f.x,f.y];await new Promise(r=>setTimeout(r,50))}})()`);
  for (const type of ['mousePressed', 'mouseReleased']) await n.cdp('Input.dispatchMouseEvent', { type, x: p[0] + 200, y: p[1] + 150, button: 'left', clickCount: 1 });
};
const vazio = String.raw`\placeholder{}`, AZUL = 'rgb(216, 233, 253)';
await dorme(1200);
try {
  // o que se digita de cada jeito, com a tecla morta de verdade, e o que fica. `D` é a tecla do ^ (só o Dead); o resto é a tecla comum
  if (roda('teclas')) for (const lay of Object.keys(MORTA)) for (const [teclas, fica] of [['2Da', '2^{a}'], ['2DDa', '2^{a}'], ['2DD2', '2^{2}'], ['2DD a', '2^{a}'], ['xDe', 'x^{e}'], ['3Do', '3^{o}'], ['2DxD2', '2^{x^2}'], ['(a+b)DD2', String.raw`\left(a+b\right)^{2}`], ['[mDD2', String.raw`\left\lbrack m^{2}\right\rbrack `], ['2D a', '2^{a}'], ['Da', 'â']]) {
    if (lay !== 'abnt2' && !['2Da', '2DDa', '2DD2', '2DxD2'].includes(teclas)) continue; // os outros teclados: o que muda de um para o outro é a tecla do acento
    await nova(lay); let primeiro = null;
    for (const c of teclas) {
      if (c !== 'D') { await n.digitar(lay, c); await dorme(c === teclas[0] ? 350 : 30); continue; }
      await n.tecla(lay, ...MORTA[lay]);
      if (primeiro === null) { await dorme(60); primeiro = await ver(); }
    }
    await dorme(250); const f = await ver(), igual = (a, b) => (a ?? '').replace(/\\right\\rbrack\s*$/, '').replace(/[{}\s]/g, '') === b.replace(/\\right\\rbrack\s*$/, '').replace(/[{}\s]/g, '');
    certo(`${lay} ${teclas}`, igual(f?.v, fica), f?.v);
    if (teclas !== 'Da') certo(`${lay} ${teclas}: o primeiro ^ já mostra o quadradinho`, primeiro?.cor === AZUL, primeiro);
  }
  if (roda('lugar')) {
    const abre = { '^': async () => n.tecla('abnt2', 'Quote', 1), _: async () => n.digitar('abnt2', '_') };
    for (const s of ['^', '_']) {
      await nova(); for (const c of 'a+x') await n.digitar('abnt2', c); await dorme(350); await abre[s](); await dorme(120);
      let r = await ver(); certo(`${s}: quadradinho com destaque`, r.v === `a+x${s}{${vazio}}` && r.cor === AZUL, r);
      if (s === '^') await apagaComSobra(); else await tecla('Backspace', 'Backspace', 8); r = await ver(); certo(`${s}: apagar desfaz o lugar inteiro`, r.v === 'a+x' && !r.q, r);
      await abre[s](); await dorme(120); if (s === '_') { await n.digitar('abnt2', '_'); await dorme(100); r = await ver(); certo('__ é um índice só', r.v === `a+x_{${vazio}}`, r); }
      await n.digitar('abnt2', s === '^' ? 'b' : '1'); await dorme(150); r = await ver(); certo(`${s}: com algo dentro, sem o quadradinho`, !r.q && /[\^_]\{?[b1]\}?$/.test(r.v), r);
      await tecla('Backspace', 'Backspace', 8); r = await ver(); certo(`${s}: apagou o que havia dentro, o quadradinho volta`, r.cor === AZUL, r);
      for (const [nome, t] of [['direita', ['ArrowRight', 'ArrowRight', 39]], ['esquerda', ['ArrowLeft', 'ArrowLeft', 37]]]) {
        if (!(await ver()).q) { await tecla('End', 'End', 35); await abre[s](); await dorme(120); }
        await tecla(...t); r = await ver(); certo(`${s}: sair pela seta para a ${nome} não deixa resto`, r.v === 'a+x' && !r.q, r);
      }
      await tecla('End', 'End', 35); await abre[s](); await dorme(120);
      const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+500,r.y+500]})()`);
      for (const type of ['mousePressed', 'mouseReleased']) await n.cdp('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: 'left', clickCount: 1 });
      await dorme(400); const fora = await n.js(`[...document.querySelectorAll('.regiao math-field')].map(m=>m.value).join('|')`); certo(`${s}: clicar fora não deixa resto`, fora === 'a+x', fora);
      // a paleta: a mesma fórmula e o mesmo desenho
      await nova(); await n.digitar('abnt2', 'x'); await dorme(350); await abre[s](); await dorme(150); const doTeclado = await n.js(`${EDITOR}.shadowRoot.querySelector('.ML__latex').innerHTML.replace(/ data-atom-id="[^"]*"/g,'')`), v1 = (await ver()).v;
      await nova(); await n.digitar('abnt2', 'x'); await dorme(350); await n.js(`(()=>{const m=${EDITOR};m.executeCommand(['insert','#@${s}{#?}',{selectionMode:'placeholder'}])})()`); await dorme(150);
      const daPaleta = await n.js(`${EDITOR}.shadowRoot.querySelector('.ML__latex').innerHTML.replace(/ data-atom-id="[^"]*"/g,'')`), v2 = (await ver()).v; certo(`${s}: paleta e teclado, o mesmo desenho e a mesma fórmula`, v1 === v2 && doTeclado === daPaleta, [v1, v2]);
    }
    // o Desfazer passa pelo lugar vazio e volta
    await nova(); await n.digitar('abnt2', '2'); await dorme(350); await n.tecla('abnt2', 'Quote', 1); await dorme(100); await n.digitar('abnt2', 'b'); await dorme(150);
    const passos = []; for (let k = 0; k < 4; k++) { await tecla('z', 'KeyZ', 90, 2); passos.push((await ver())?.v ?? null); } certo('o Desfazer chega ao começo, sem ficar preso no quadradinho', passos.includes('2') && (passos.at(-1) === null || passos.at(-1) === ''), passos);
    // outro acento na mesma tecla morta: o lugar não fica
    await nova(); await n.digitar('abnt2', 'x'); await dorme(350); await n.tecla('abnt2', 'Quote', 0); await dorme(80); const til = await ver(); certo('o til não abre expoente', til.v === 'x' && !til.q, til);
  }
  if (roda('desenho')) {
    for (const [nome, latex] of [['fração', '\\frac{1}{#?}'], ['raiz', '\\sqrt{#?}'], ['limites', '\\sum_{#?=1}^{5}x'], ['integral', '\\int_{#?}^{1}x']]) {
      await nova(); await n.digitar('abnt2', 'x'); await dorme(300); await n.js(`${EDITOR}.executeCommand(['insert',${JSON.stringify(latex)},{selectionMode:'placeholder'}])`); await dorme(120); const r = await ver(); certo(`${nome}: o lugar ativo tem o mesmo destaque`, r.cor === AZUL, r);
    }
    await nova(); for (const c of '1/') await n.digitar('abnt2', c); await dorme(400); certo('1/ digitado: o denominador se destaca', (await ver()).cor === AZUL, await ver());
    for (const esquema of ['light', 'dark']) for (const zoom of [0.75, 1, 1.5]) for (const s of ['^', '_']) {
      await n.cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: esquema }] });
      await nova(); await n.js(`document.querySelector('.paginas').style.zoom='${zoom}'`); for (const c of s === '^' ? 'x+2' : 'x+v') await n.digitar('abnt2', c); await dorme(350);
      if (s === '^') await n.tecla('abnt2', 'Quote', 1); else await n.digitar('abnt2', '_'); await dorme(200);
      const c = await n.js(`(()=>{const m=${EDITOR},e=m.shadowRoot.querySelector('.mc-lugar').getBoundingClientRect(),r=m.getBoundingClientRect();return{w:e.width,h:e.height,x:r.x,y:r.y}})()`), r = await ver();
      certo(`${esquema}, ${zoom * 100}%, ${s}: à vista`, r.cor === AZUL && c.w >= 5 && c.h >= 7, [r.cor, c.w, c.h]);
      if (fotos && zoom === 1) fs.writeFileSync(path.join(fotos, `lugar-${s === '^' ? 'expoente' : 'indice'}-${esquema}.png`), Buffer.from((await n.cdp('Page.captureScreenshot', { format: 'png', clip: { x: c.x - 40, y: c.y - 30, width: 220, height: 90, scale: 3 } })).data, 'base64'));
    }
    // o cursor do quadradinho, com a mesma grossura em todos os níveis: a borda se ajusta ao ponto da tela, e a largura de 1,5 saía ora com 1, ora com 2
    const grossura = []; await n.cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });
    for (const t of ['x', '2^x', '2^x^x', '1/2^x', 'x+123']) {
      await nova(); for (const c of t) { if (c === '^') await n.tecla('abnt2', 'Quote', 1), await n.tecla('abnt2', 'Space', 0); else await n.digitar('abnt2', c); await dorme(c === t[0] ? 300 : 20); } await n.tecla('abnt2', 'Quote', 1); await dorme(150);
      const r = await n.js(`(()=>{const m=${EDITOR},s=document.createElement('style');s.textContent='.mc-lugar::after{animation:none!important}';m.shadowRoot.append(s);const r=m.shadowRoot.querySelector('.mc-lugar').getBoundingClientRect();return[r.x,r.y,r.width,r.height]})()`);
      const png = (await n.cdp('Page.captureScreenshot', { format: 'png', clip: { x: Math.floor(r[0]) - 2, y: Math.floor(r[1]) - 2, width: Math.ceil(r[2]) + 6, height: Math.ceil(r[3]) + 6, scale: 1 } })).data;
      grossura.push(await n.js(`(async()=>{const i=await createImageBitmap(new Blob([Uint8Array.from(atob('${png}'),(c)=>c.charCodeAt(0))])),c=new OffscreenCanvas(i.width,i.height),g=c.getContext('2d');g.drawImage(i,0,0);const d=g.getImageData(0,0,i.width,i.height).data;let m=0;for(let y=0;y<i.height;y++){let k=0;for(let x=0;x<i.width;x++){const o=(y*i.width+x)*4;if(d[o]<60&&d[o+1]<100&&d[o+2]<160&&d[o+2]>85)k++}m=Math.max(m,k)}return m})()`));
    }
    certo('o cursor do quadradinho tem a mesma grossura em todos os níveis', grossura.every((g) => g === grossura[0] && g > 0), grossura);
    await n.cdp('Emulation.setEmulatedMedia', { media: 'print' }); const papel = await n.js(`getComputedStyle(${EDITOR}.shadowRoot.querySelector('.mc-lugar'),'::before').display`); certo('no papel, o quadradinho não sai', papel === 'none', papel);
    await n.cdp('Emulation.setEmulatedMedia', { media: '' }); await nova(); for (const c of '1/2+1') await n.digitar('abnt2', c); await dorme(350);
    const cheio = await n.js(`(()=>{const m=${EDITOR},s=m.shadowRoot,d=s.querySelectorAll('.mc-trecho');if(d.length!==1)return d.length;const r=d[0].getBoundingClientRect(),b=[...s.querySelectorAll('.ML__cmr')].filter(e=>e.textContent.trim()).map(e=>e.getBoundingClientRect()).sort((p,q)=>p.top-q.top);return[b.slice(1).every(x=>x.left>=r.left-1&&x.right<=r.right+1&&x.top>=r.top-1),r.top>b[0].top+5]})()`); certo('1/2+1: o fundo claro pega tudo o que está embaixo, e não o de cima', cheio[0] === true && cheio[1] === true, cheio);
    await tecla('ArrowRight', 'ArrowRight', 39); certo('saiu da fração: o fundo some', await n.js(`${EDITOR}.shadowRoot.querySelectorAll('.mc-trecho').length`) === 0, '');
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(4000)]); }
console.log(`lugar vazio${parte && `, ${parte}`}: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
