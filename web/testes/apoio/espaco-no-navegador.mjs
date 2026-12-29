// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A tecla espaço, desligada na 1.1 (ESPACO_SAI, em teclasFormula.ts): é só um espaço, e não tira o cursor do expoente, do denominador nem da raiz. Digitada no programa montado, nas cinco línguas e com o ^ morto do ABNT2. E C9: no tema escuro do Windows, as cores
// do trecho em edição são as mesmas do claro. Uso: node testes/apoio/espaco-no-navegador.mjs [web/dist] [línguas, com vírgula]
import path from 'node:path';
import { navegador, dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), linguas = 'pt-BR,en,es,ru,zh'] = process.argv.slice(2);
const n = await navegador(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 260)); };
await n.cdp('Page.enable'); await dorme(900);
const EDITOR = `[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)`, valor = () => n.js(`${EDITOR}?.value??null`);
const nova = async () => { await n.cdp('Page.reload'); await dorme(600); n.limparMorta(); const p = await n.js(`(async()=>{for(let i=0;i<200;i++){const f=document.querySelector('.pagina')?.getBoundingClientRect();if(f?.width)return[f.x,f.y];await new Promise(r=>setTimeout(r,50))}})()`); for (const type of ['mousePressed', 'mouseReleased']) await n.cdp('Input.dispatchMouseEvent', { type, x: p[0] + 150, y: p[1] + 150, button: 'left', clickCount: 1 }); };
const digita = async (lay, t) => { await n.digitar(lay, t[0]); await dorme(300); for (const c of t.slice(1)) { if (c === '▸') await n.especial('ArrowRight', 39); else await n.digitar(lay, c); await dorme(8); } await dorme(120); };
const limpo = (v) => (v ?? '').replace(/\\:|\s/g, '').replace(/\{(\w)\}/g, '$1');
// digitado, o que fica (sem os espaços)
const CASOS = [['x^2 +1', 'x^{2+1}'], ['x^2+1', 'x^{2+1}'], ['1/2 +1/3', '\\frac{1}{2+\\frac13}'], ['e^(2 + 1)', 'e^{\\left(2+1\\right)}'], ['1 / 2', '\\frac12'], ['x ^ 2', 'x^2'], ['(x + 1) / 2', '\\frac{\\left(x+1\\right)}{2}'], ['3 ! / 2', '\\frac{3!}{2}'],
  ['sqrt(2 +1', '\\sqrt{2+1}'], ['sqrt(3^2▸ +4^2 )+1', '\\sqrt{3^2+4^2}+1'], ['x^2 =', 'x^2='], ['x^2   ', 'x^2'], ['x^ 2', 'x^2'], ['x_1 +2', 'x_1+2'], ['3 [m^2 ]', '3\\left\\lbrackm^2\\right\\rbrack'], ['8 [m]/2 [s]', '8\\frac{\\left\\lbrackm\\right\\rbrack}{2\\left\\lbracks\\right\\rbrack}'], ['5 [m]', '5\\left\\lbrackm\\right\\rbrack']];
try {
  for (const lingua of linguas.split(',')) {
    await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__??={invoke:async()=>null},i=T.invoke;T.invoke=async(c,a)=>c==='idioma_da_tela'?'${lingua}':i(c,a)})()` });
    const lay = ['en', 'zh'].includes(lingua) ? 'americano' : 'abnt2', E = lingua === 'pt-BR' ? 'e' : 'and';
    for (const [t, fica] of lingua === 'pt-BR' ? CASOS : CASOS.slice(0, 6)) { await nova(); await digita(lay, t); const v = await valor(); certo(`${lingua} "${t}"`, limpo(v) === limpo(fica), v); }
    for (const [t, tem] of [[`x^2 ${E} y>1`, null], [`x^2▸ < 4 ${E} x > 0`, /x\^\{?2\}?.*<.*4.*(?:mathrm\{(?:e|and)\}|operatorname\{and\}).*x.*>.*0/]]) { if (!tem) continue; await nova(); await digita(lay, t); const v = await valor(); certo(`${lingua} "${t}": o conectivo continua`, tem.test(v ?? ''), v); }
  }
  // A2 da revisão: digitar, clicar em outro ponto do mesmo campo e digitar [ não apaga nada ali
  for (const [t, c, fica] of [['123+1/2 ', '[', /^1\\left\\lbrack/], ['123+x&', '&', /23/], ['123+c^a', 'm', /c\^\{?a/]]) {
    await nova(); for (const k of t) { if (k === '^') await n.tecla('abnt2', 'Quote', 1); else await n.digitar('abnt2', k); await dorme(k === '1' ? 200 : 10); } await dorme(100);
    const p = await n.js(`(()=>{const e=[...${EDITOR}.shadowRoot.querySelectorAll('.ML__cmr')].find(e=>/^123?/.test(e.textContent)||e.textContent==='1'),r=e.getBoundingClientRect(),w=r.width/e.textContent.length;return[r.x+w*1.05,r.y+r.height/2]})()`);
    for (const type of ['mousePressed', 'mouseReleased']) await n.cdp('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: 'left', clickCount: 1 }); await dorme(150); const onde = await n.js(`${EDITOR}.position`); await n.digitar('abnt2', c); await dorme(150);
    const v = await valor(); certo(`"${t}", clique depois do 1, "${c}": nada se apaga`, onde === 1 && fica.test(v) && ['1', '2', '3'].every((x) => v.includes(x)), [onde, v]);
  }
  const cores = async (esq) => { await n.cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: esq }] }); await nova(); await digita('abnt2', '1/(2'); return n.js(`(()=>{const m=${EDITOR},e=m.shadowRoot.querySelector('.ML__container')??m.shadowRoot.firstElementChild,s=getComputedStyle(e);return ['contains-highlight-background-color','text-highlight-background-color','selection-color','selection-background-color','caret-color','latex-color','placeholder-color','smart-fence-color','composition-background-color','composition-text-color'].map(k=>k+' '+s.getPropertyValue('--_'+k).trim())})()`); };
  const claro = await cores('light'), escuro = await cores('dark'); certo('tema escuro do Windows: as mesmas cores do claro', claro.length === 10 && claro.join() === escuro.join() && claro.every((c) => c.split(' ').length > 1), claro.filter((c, k) => c !== escuro[k]).map((c, k) => [c, escuro.find((d) => d.split(' ')[0] === c.split(' ')[0])]));
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(4000)]); }
console.log(`espaço: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
