// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Colar texto numa fórmula, no programa montado e com o motor de verdade: o número tem de ser o da conta colada, ou a linha recusa. E as teclas ² e ³ do ABNT2.
// Edge sem janela. Não é da suíte rápida. Uso: node testes/apoio/colagem-no-navegador.mjs [web/dist] [0/3 faz um terço]
import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist')), [parte, partes] = (process.argv[3] ?? '0/1').split('/').map(Number);
let ruins = 0, total = 0;
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const enter = () => tecla('Enter', 'Enter', 13);
/** [o que se digita antes, o que se cola, o que se digita depois, o valor (null: recusa)] */
const PROVAS = [['x:', '200*10% + 5', '', '25'], ['x:', '6,02·10^23', '', '6{,}02\\cdot10^{23}'], ['', '2^10', '=', '1024'], ['', '10^12', '=', '1000000000000'], ['x:', '2 1/2', '', null], ['x:', '12 50', '', null], ['', '3\n4', '=', null],
  ['', '2–1', '=', '1'], ['', '10⁻³', '=', '0{,}001'], ['', '√(16)', '=', '4'], ['', '2,5*10^-6', '*10^6→=', '2{,}5'], ['', '200*(1 + 10%)', '=', '220'], ['1+', '(2+4)/(5-2)', '=', '3'], ['', '1/2x', '=', null],
  ['', '1.234,56*2', '=', '2469{,}12'], ['', '2^3^2', '=', '512'], ['', 'sqrt(9)+max(1; 2)', '=', '5'], ['', '\\frac{1}{2}+10%', '=', '0{,}6'], ['', '$x^2$', '', ''], ['', '5 [m/s²]*2 [s]', '=', '10\\,\\frac{\\mathrm{m}}{\\mathrm{s}}'],
  ['', '1 = 1', '', null], ['2*', '3', '+1=', '7'], ['', '[1; 2 | 3; 4]*[1 | 1]', '=', '\\begin{bmatrix}3\\\\7\\end{bmatrix}'], ['', 'se(2 > 1; 10; 20)', '=', '10'], ['', '10%', '=', '0{,}1'],
  ['', '3,0·108', '=', null], ['', '12·10-6*2*50', '=', null], ['', '4π·10-7', '=', null], ['', '200·109', '=', null], ['', '9,8·10−2*2', '=', null], ['', '200*109', '=', '21800'], ['', '10² 500', '=', null], ['', '√16 500', '=', null], ['', '1/2 500', '=', null], ['', '1/1 000', '=', '0{,}001'], ['x:', '1,6×10−19', '', null], ['', '3*105', '=', '315'], ['', '(120,00) + 20', '=', null], ['x:', '(120,00)', '', null], ['2*', '(3,50)', '=', '7'],
  ['4²', null, '/2=', '8'], ['2³', null, '=', '8'], ['6[m³', null, '/h]=[m³/h]', '6\\,\\frac{\\mathrm{m}^{3}}{\\mathrm{h}}']];
try {
  for (const [k, [antes, cola, depois, valor]] of PROVAS.entries()) {
    if (k % partes !== parte) continue;
    await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await n.pedir({ catalogo: true }); // o motor já atendeu os pedidos da abertura
    await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__r=null;T.invoke=async(c,a)=>{const r=await i(c,a);if(c==='calcular_latex')window.__r=[a.regioes.at(-1)?.latex,r.resultado?.blocos.at(-1)];return r}})()`); await dorme(300);
    await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+130]})()`));
    const digitar = async (t) => { for (const [j, p] of t.split('→').entries()) { if (j) await tecla('ArrowRight', 'ArrowRight', 39); if (p) await n.digitar('abnt2', p); } };
    if (antes) await digitar(antes); else { await n.digitar('abnt2', '0'); await dorme(250); await tecla('Backspace', 'Backspace', 8); }
    await dorme(300);
    await n.ate(`document.activeElement?.tagName === 'MATH-FIELD'`); // a colagem vai para onde está o cursor
    if (cola !== null) { await n.colar(cola); await dorme(150); }
    await digitar(depois); await dorme(100); await enter();
    let latex, b, ok = false;
    for (let k = 0; k < 24 * Number(process.env.MC_ESPERA ?? 3) && !ok; k++) { // o último cálculo pode demorar com o computador ocupado
      await dorme(k ? 400 : 900);
      [latex, b] = await n.js(`window.__r`) ?? [];
      ok = valor === '' ? /x\^\{?2/.test(latex ?? '') : valor === null ? !!b && b.valor === null && !!(b.erro ?? b.aviso) : b?.valor_latex === valor || latex?.endsWith(valor) && !b?.erro;
    }
    total++; if (!ok) ruins++;
    console.log(ok ? 'certo ' : 'ERRADO', JSON.stringify([antes, cola, depois]), latex, '=>', b?.valor_latex, b?.erro ?? b?.aviso ?? '');
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`colagem: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
