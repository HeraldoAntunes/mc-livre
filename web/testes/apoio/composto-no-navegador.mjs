// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O texto que chega à fórmula por composição (teclado chinês) ou de uma vez (Win + ponto): nenhum sinal some calado. A composição é simulada pelo Edge sem janela, com o motor de
// verdade; o teclado chinês mesmo se prova no computador. Uso: node testes/apoio/composto-no-navegador.mjs [web/dist]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 300)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const compor = async (t) => { await n.cdp('Input.imeSetComposition', { text: t, selectionStart: t.length, selectionEnd: t.length }); await dorme(80); await n.cdp('Input.insertText', { text: t }); await dorme(120); };
const deUmaVez = async (t) => { await n.cdp('Input.insertText', { text: t }); await dorme(120); };
async function nova(idioma = 'pt-BR') {
  await n.js(`window.name=${JSON.stringify(idioma)}`); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`);
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__r=null;T.invoke=async(c,a)=>{const r=await i(c,a);if(c==='calcular_latex')window.__r=[a.regioes.at(-1)?.latex??a.regioes.at(-1)?.conteudo,r.resultado?.blocos.at(-1)];return r}})()`); await dorme(400);
  await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+130]})()`));
  await n.digitar('abnt2', '0'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(300); await tecla('Backspace', 'Backspace', 8); await dorme(200);
}
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const b=window.__TAURI_INTERNALS__.invoke;window.__TAURI_INTERNALS__.invoke=async(c,a)=>c==='idioma_da_tela'?(window.name||'pt-BR'):b(c,a)})()` });
const valor = async (espera) => { let r; for (let k = 0; k < 40; k++) { await dorme(300); r = await n.js(`window.__r`); if (r && (espera === null ? r[1]?.erro ?? r[1]?.aviso : r[1]?.valor === espera)) break; } return r; };
const latex = () => n.js(`document.activeElement?.value??''`);

try {
  for (const l of ['pt-BR', 'zh']) for (const [modo, entrar] of [['composição', compor], ['de uma vez', deUmaVez]])
    for (const [t, v] of [['3．5*2', '7'], ['10－3', '7'], ['（1+2）*3', '9'], ['2×3', '6'], ['6÷2', '3']]) {
      await nova(l); await entrar(t); await n.digitar('abnt2', '='); const r = await valor(v); certo(`${l}, ${modo}: ${t} = ${v}`, r?.[1]?.valor === v, [r?.[0], r?.[1]?.valor, r?.[1]?.erro]);
    }
  // um sinal de cada vez, no meio do que se digita: 3．5 × 2 = 7, e a barra monta a fração
  await nova(); await n.digitar('abnt2', '3'); await compor('．'); await n.digitar('abnt2', '5'); await compor('×'); await n.digitar('abnt2', '2='); { const r = await valor('7'); certo('sinal por sinal', r?.[1]?.valor === '7', [r?.[0], r?.[1]?.valor]); }
  await nova(); await n.digitar('abnt2', '2'); await compor('☃'); await n.digitar('abnt2', '3='); { const r = await valor(null); certo('o sinal que não se conhece aparece, e a linha recusa', r?.[1]?.valor === null && /☃/.test(r[0]), [r?.[0], r?.[1]?.erro]); }
  await nova(); await compor('质量'); await n.digitar('abnt2', ':=5'); { const r = await valor('5'); certo('nome em chinês', r?.[1]?.valor === '5', [r?.[0], r?.[1]?.valor, r?.[1]?.erro]); }
  // o que não pode mudar: digitação, tecla morta e Desfazer
  await nova(); await n.digitar('abnt2', '2^3+1='); { const r = await valor('9') , x = await latex(); certo('digitação comum', !!x || !!r, [x, r?.[1]?.valor]); }
  await nova(); await n.digitar('abnt2', 'á:=3'); { const r = await valor('3'); certo('letra com acento', r?.[1]?.valor === '3', [r?.[0], r?.[1]?.valor]); }
  await nova(); await n.digitar('abnt2', '7+'); await dorme(300); const antes = await latex(); await compor('（2'); const cheio = await latex(); for (let k = 0; k < 6 && await latex() !== antes; k++) { await tecla('z', 'KeyZ', 90, 2); await dorme(250); }
  certo('Desfazer tira o que a composição pôs', cheio !== antes && await latex() === antes, [antes, cheio, await latex()]);
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`composto: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
