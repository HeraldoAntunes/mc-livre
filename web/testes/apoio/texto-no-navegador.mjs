// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// a fórmula dentro de um texto. O número fica na escrita da folha, o clique abre o quadro dela, e mudar pelo quadro muda a conta. Edge sem janela, programa montado e motor de verdade. Não é da suíte rápida.
// Uso: node testes/apoio/texto-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-texto-'));
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const f = (id, y, t) => `::: formula {id=${id} x=20 y=${y} w=60 h=10}\n${t}\n:::\n\n`;
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const esc = () => tecla('Escape', 'Escape', 27), fim = () => tecla('End', 'End', 35), enter = () => tecla('Enter', 'Enter', 13);
async function abrir(corpo) {
  await n.cdp('Page.reload'); await dorme(900); n.limparMorta();
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{if(c==='calcular_latex')window.__fora++;const r=await i(c,a);if(c==='calcular_latex'){window.__fora--;window.__hora=Date.now();window.__p=a.regioes;window.__r=(r.resultado??r).blocos}return r}})()`);
  n.caixa.proximo = path.join(pasta, 'f.mcl'); fs.writeFileSync(n.caixa.proximo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + corpo);
  await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id=r1]')&&window.__r`); await dorme(400);
}
const editar = async (id, onde = 'math-field:not([readonly]),.campo-livre,textarea,[contenteditable]') => {
  await n.clicar(...await n.js(`(()=>{const c=document.querySelector('[data-id=${id}]'),e=c.querySelector(${JSON.stringify(onde)})??c,r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`), 2); await dorme(450); await fim();
};
const menu = async (item) => { await n.botao('Editar'); await n.botao(item); await dorme(120); };
/** latex: o que a fórmula k do texto guarda; mostra: o que ela desenha, com o resultado; aberto: o quadro está na tela; vai: o que o motor recebeu */
async function ver(k = 0) {
  await dorme(600); await n.ate(`window.__r&&!window.__fora&&Date.now()-window.__hora>250`);
  return n.js(`(()=>{const s=document.querySelectorAll('[data-id=t1] .formula-em-linha')[${k}],q=document.querySelector('.editor-formula math-field');return{latex:s?.dataset.latex??null,mostra:s?.querySelector('math-field')?.value??null,aberto:!!q,noQuadro:q?.value??null,nota:s?.querySelector('.nota')?.textContent??null}})()`);
}
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
const lugar = (sel, k = 0) => n.js(`(()=>{const r=document.querySelectorAll(${JSON.stringify(sel)})[${k}].getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`);
const FORM = '[data-id=t1] .formula-em-linha', TEXTO = (c) => `::: texto {id=t1 x=20 y=40 w=90 h=12}\n${c}\n:::\n`;
const clique = async (sel, vezes = 1, k = 0) => { await n.clicar(...await lugar(sel, k), vezes); await dorme(450); };
const limpa = async () => { await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await dorme(80); };
const F1 = f('r1', 20, 'a := 2');

try {
// com o texto fechado, o clique duplo abre o texto; com ele aberto, um clique na fórmula abre o quadro dela
await abrir(F1 + TEXTO('A soma [a+3=]{formula} no meio.')); let r = await ver(); certo('ao abrir, calcula', r, /5$/.test(r.mostra) && !r.aberto);
await clique(FORM, 2); r = await ver(); certo('clique duplo com o texto fechado abre o texto', r, !r.aberto && await n.js(`!document.querySelector('[data-id=t1] .capa')`)); await clique(FORM); r = await ver(); certo('e um clique abre o quadro', r, r.aberto);
await abrir(F1 + TEXTO('A soma [a+3=]{formula} no meio.')); await editar('t1', '[contenteditable]'); if ((await ver()).aberto) { await esc(); await editar('t1', '[contenteditable]'); }
await clique(FORM); r = await ver(); certo('texto aberto, um clique na fórmula', r, r.aberto && r.noQuadro?.includes('a+3'));
// mudar pelo quadro uma fórmula já escrita
await limpa(); await n.digitar('abnt2', 'a+10='); await enter(); r = await ver(); certo('mudar e Enter', r, /12$/.test(r.mostra) && !r.aberto && r.latex.includes('10'));
await clique(FORM); await limpa(); await n.digitar('abnt2', 'a*4='); await clique('[data-id=r1]'); r = await ver(); certo('mudar e clicar fora', r, /8$/.test(r.mostra) && !r.aberto);
await menu('Desfazer'); r = await ver(); certo('Desfazer: a tela e a conta voltam juntas', r, r.latex === 'a+3=' && /5$/.test(r.mostra)); // as mudanças seguidas de um texto voltam de uma vez
// o número na escrita da folha
for (const [t, latex, fim_] of [['1.234,5*2=', '1234{,}5', /2\{\.\}469$/], ['2.5*2=', '2{,}5', /5$/], ['1.234.567=', '1234567', /1\{\.\}234\{\.\}567$/]]) {
  await abrir(F1 + TEXTO('Vale [a=]{formula} aqui.')); await clique(FORM, 2); if (!(await ver()).aberto) await clique(FORM); await limpa(); await n.digitar('abnt2', t); await enter(); r = await ver();
  certo(`digitar ${t}`, r, r.latex?.includes(latex) && !r.latex.includes('mathord') && fim_.test(r.mostra));
}
await abrir(F1 + TEXTO('Vale [a=]{formula} aqui.')); await clique(FORM, 2); if (!(await ver()).aberto) await clique(FORM); await limpa(); await n.digitar('abnt2', '1.000='); await enter(); r = await ver(); certo('1.000 recusa com as duas leituras', r, /1000 .*1,000/.test(r.nota ?? ''));
await abrir(F1 + TEXTO('Vale [a=]{formula} aqui.')); await clique(FORM, 2); if (!(await ver()).aberto) await clique(FORM); await limpa(); await n.digitar('abnt2', '12 500='); await enter(); r = await ver(); certo('12 500 digitado recusa e ensina 12500', r, /12500/.test(r.nota ?? '') && !/=.*\d/.test(r.mostra));
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await n.fim(); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`fórmula no texto: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
