// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// com o cursor na fórmula, Desfazer e Refazer mudam a tela junto com a folha, e quem sai do campo vê o que a folha tem.
// `x == 3`, `x <= 3`... digitados com espaços. Edge sem janela, programa montado e motor de verdade. Não é da suíte rápida.
// Uso: node testes/apoio/desfazer-no-navegador.mjs [web/dist] [desfazer|teclas]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-desfaz-')), parte = process.argv[3];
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
/** tela: o que o editor da região mostra; vai: o que o motor recebeu dela; F: o último resultado */
async function ver(id = 'r2') {
  await dorme(600); await n.ate(`window.__r&&!window.__fora&&Date.now()-window.__hora>250`);
  return n.js(`(()=>{const c=document.querySelector('[data-id=${id}]'),m=c&&[...c.querySelectorAll('math-field')].find(e=>!e.readOnly),i=window.__p.findIndex(q=>q.id==='${id}');return{tela:m?.value??c?.textContent.trim()??null,vai:window.__p[i]?.latex??null,F:window.__r.at(-1)?.valor??null,erro:window.__r[i]?.erro??window.__r[i]?.aviso??null}})()`);
}
const limpa = (t) => (t ?? '').replace(/\\left|\\right|\\mathrm|\\:|\\cdot|[\s{}*]/g, '').replaceAll('\\lbrack', '[').replaceAll('\\rbrack', ']');
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
const igual = (r, F) => limpa(r.tela) === limpa(r.vai) && (F === undefined || r.F === F);
const BASE = f('r1', 20, 'm := 5 [kg]') + f('r2', 40, 'F := m * 2') + f('r3', 60, 'F * 3 =');

try {
  if (parte !== 'teclas') {
    await abrir(BASE); await editar('r2'); await n.digitar('abnt2', '+7 [kg]'); { const r = await ver(); certo('escrito +7 [kg]', r, igual(r, '51')); }
    await menu('Desfazer'); { const r = await ver(); certo('Editar, Desfazer', r, igual(r, '30') && !/7/.test(r.tela)); }
    await menu('Refazer'); { const r = await ver(); certo('Editar, Refazer', r, igual(r, '51') && /7/.test(r.tela)); }
    await menu('Desfazer'); await esc(); { const r = await ver(); certo('Desfazer e Esc', r, igual(r, '30') && !/7/.test(r.tela)); }
    await n.clicar(900, 800); { const r = await ver(); certo('clicar fora', r, igual(r, '30')); }
    // seguir digitando depois do Desfazer: vale o que está na tela
    await editar('r2'); await n.digitar('abnt2', '+1 [kg]'); await dorme(200); await menu('Desfazer'); await editar('r2'); await n.digitar('abnt2', '+3 [kg]'); { const r = await ver(); certo('desfazer e digitar', r, igual(r, '39')); }
    // pelo teclado, com o cursor na fórmula: a tela e a conta andam juntas a cada passo
    await abrir(BASE); await editar('r2'); await n.digitar('abnt2', '+7 [kg]'); for (let k = 0; k < 3; k++) { await tecla('z', 'KeyZ', 90, 2); await dorme(80); } { const r = await ver(); certo('três Ctrl+Z', r, igual(r)); }
    for (let k = 0; k < 2; k++) { await tecla('y', 'KeyY', 89, 2); await dorme(80); } { const r = await ver(); certo('dois Ctrl+Y', r, igual(r)); }
    // dois Desfazer seguidos, um em cada região
    await abrir(BASE); await editar('r1'); await tecla('a', 'KeyA', 65, 2); await n.digitar('abnt2', 'm:8 [kg]'); await enter(); await dorme(200); await editar('r2'); await n.digitar('abnt2', '+7 [kg]');
    await menu('Desfazer'); await menu('Desfazer'); { const r = await ver(), s = await ver('r1'); certo('dois Desfazer', [r, s], igual(r, '30') && igual(s) && limpa(s.tela) === 'm:=5[kg]'); }
    await menu('Refazer'); await menu('Refazer'); { const r = await ver(); certo('dois Refazer', r, igual(r, '69')); }
    // digitar depressa, com o cálculo chegando no meio, não perde tecla nem pula o cursor
    await abrir(BASE); await editar('r2'); for (const c of '+1 [kg]+2 [kg]+3 [kg]') { await n.digitar('abnt2', c); await dorme(110); } { const r = await ver(); certo('digitar com o cálculo chegando', r, igual(r, '48')); }
    await n.digitar('abnt2', '+4 [kg]'); await enter(); { const r = await ver(); certo('última tecla e Enter', r, igual(r, '60')); }
    // campo do aluno
    await abrir(f('r1', 20, 'm := 5 [kg]\ncampo: livre') + f('r2', 40, 'F := m * 2') + f('r3', 60, 'F * 3 =')); await editar('r1', '.campo-livre'); await n.digitar('abnt2', '5'); await dorme(300); await menu('Desfazer');
    { const r = await ver('r1'); certo('campo do aluno, Desfazer', r, r.tela === '5' && r.F === '30'); } await menu('Refazer'); { const r = await ver('r1'); certo('campo do aluno, Refazer', r, r.tela === '55' && r.F === '330'); }
    await editar('r1', '.campo-livre'); await n.digitar('abnt2', ' [g]'); await dorme(300); await menu('Desfazer'); { const r = await ver('r1'); certo('campo do aluno, desfazer o recusado', r, r.tela === '55' && r.F === '330' && !r.erro); }
    // texto aberto, gráfico aberto e a região que o Desfazer apaga
    await abrir(BASE + '::: texto {id=r4 x=20 y=90 w=60 h=10}\nola\n:::\n'); await editar('r4'); await n.digitar('abnt2', 'zz'); await dorme(400); await menu('Desfazer'); await dorme(300);
    { const t = () => n.js(`document.querySelector('[data-id=r4] [contenteditable]').textContent.trim()`), t1 = await t(); certo('texto aberto', t1, t1 === 'ola');
      await n.digitar('abnt2', 'b'); await dorme(300); const t2 = await t(); certo('texto: digitar depois de desfazer', t2, t2 === 'olab'); await menu('Desfazer'); await menu('Refazer'); const t3 = await t(); certo('texto: Refazer', t3, t3 === 'olab'); }
    // gráfico aberto: o texto das linhas acompanha
    await abrir(BASE + '::: grafico {id=r4 x=20 y=90 w=120 h=80}\nvariavel: x\nde: 0\nate: 3\ncurva: x^2\n:::\n'); await n.clicar(...await n.js(`(()=>{const r=document.querySelector('[data-id=r4]').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`), 2); await dorme(600);
    if (await n.js(`(()=>{const t=document.querySelector('[data-id=r4] textarea');if(!t)return false;t.focus();t.setSelectionRange(t.value.length,t.value.length);return true})()`)) { await n.cdp('Input.insertText', { text: '+1' }); await dorme(300); await menu('Desfazer'); const t = await n.js(`document.querySelector('[data-id=r4] textarea')?.value??'fechou'`); certo('linhas do gráfico', t, !/\+1/.test(t)); }
    else console.log('  gráfico: sem linhas à vista neste nível');
    await abrir(BASE); { const p = await n.js(`(()=>{const f=document.querySelector('.pagina').getBoundingClientRect();return[f.x+300,f.y+500]})()`); await n.clicar(...p); await dorme(200); }
    await n.digitar('abnt2', 'z:4'); await dorme(500); { const antes = await n.js(`document.querySelectorAll('.regiao').length`); for (let k = 0; k < 4 && await n.js(`document.querySelectorAll('.regiao').length`) === antes; k++) await menu('Desfazer');
      const r = await ver(); certo('desfazer apaga a região aberta', [antes, await n.js(`document.querySelectorAll('.regiao').length`), r], antes === 4 && igual(r, '30') && await n.js(`document.querySelectorAll('.regiao').length`) === 3); }
  }
  if (parte !== 'desfazer') {
    await abrir(f('r1', 20, 'x := 3') + f('r2', 40, 'x ='));
    for (const [t, F] of [['x == 3 =', '1'], ['x==3=', '1'], ['x == 4 =', '0'], ['se(x == 3; 1; 0) =', '1'], ['x <= 3 =', '1'], ['x >= 4 =', '0'], ['x <> 4 =', '1'], ['x < 3 =', '0'], ['x > 2 e x == 3 =', '1'], ['se(x >= 3; 5; 7) =', '5'], ['x + 1 =', '4'], ['x  == 3 =', '1']]) {
      await editar('r2'); await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await n.digitar('abnt2', t); const r = await ver(); certo(t, r, r.F === F && !r.erro);
    }
    await editar('r2'); await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await n.digitar('abnt2', 'y := 2'); { const r = await ver(); certo('y := 2', r, limpa(r.vai) === 'y:=2'); }
    await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await n.digitar('abnt2', '2 + 3 ='); await tecla('.', 'Period', 190, 2); { const r = await ver(); certo('2 + 3 = e Ctrl+.', r, /\\to\s*$/.test(r.vai) && !/=/.test(r.vai) && r.F === '5'); }
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await n.fim(); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
