// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Digitar com Enter, com o resultado chegando depois do Enter: a linha seguinte nasce abaixo dele, seja matriz, tabela, fração, gráfico ou texto de
// várias linhas, e a folha recalculada empurra as de baixo. Edge sem janela, programa montado e motor de verdade. Não é da suíte rápida.
// Uso: node testes/apoio/altura-no-navegador.mjs [web/dist] [--so matrizes,tabela...] ou [--posicoes a.mcl b.mcl ...] (só abre e escreve onde cada região ficou)
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), ...resto] = process.argv.slice(2);
const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-altura-'));
const n = await comMotor(dist);
let ruins = 0, total = 0;
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const enter = () => tecla('Enter', 'Enter', 13), esc = () => tecla('Escape', 'Escape', 27);
/** o Enter dentro de um texto: leva o caractere, como a tecla de verdade */
const quebra = async () => { await n.cdp('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: '\r' }); await n.cdp('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13 }); };
/** Espera a conta acabar e as medidas pararem. */
async function calma() {
  await dorme(500); await n.ate(`!window.__fora&&Date.now()-window.__hora>350`);
  for (let antes = '', k = 0; k < 20; k++) { const agora = JSON.stringify(await caixas()); if (agora === antes) return; antes = agora; await dorme(120); }
}
const caixas = () => n.js(`(()=>{const ps=[...document.querySelectorAll('.pagina')],k=ps[0].getBoundingClientRect().width/210,u=(v)=>Math.round(v*10)/10;return[...document.querySelectorAll('.pagina .regiao[data-id]')].map(c=>{const pg=c.closest('.pagina'),p=pg.getBoundingClientRect(),r=c.getBoundingClientRect();return{id:c.dataset.id,pagina:ps.indexOf(pg)+1,x:u((r.left-p.left)/k),y:u((r.top-p.top)/k),x2:u((r.right-p.left)/k),y2:u((r.bottom-p.top)/k)}})})()`);
async function nova(arquivo) {
  await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`);
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{const m=c==='calcular_latex';if(m)window.__fora++;try{return await i(c,a)}finally{if(m){window.__fora--;window.__hora=Date.now()}}}})()`);
  if (arquivo) { n.caixa.proximo = arquivo; await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id]')`); await calma(); return; }
  await dorme(300);
  await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+130]})()`));
}
const escrever = (corpo) => { const a = path.join(pasta, 'f.mcl'); fs.writeFileSync(a, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + corpo); return a; };
/** A linha com o Enter logo atrás: o resultado chega com o ponto já na linha de baixo. */
const linha = async (t) => { await n.digitar('abnt2', t); await enter(); await calma(); };
async function conferir(nome, quantas, alta) {
  await calma(); const c = await caixas(), erros = [];
  if (c.length !== quantas) erros.push(`${c.length} regiões, e não ${quantas}`);
  if (alta && !c.some((r) => r.y2 - r.y >= alta)) erros.push('nada cresceu: a prova não prova');
  for (const a of c) for (const b of c) if (a !== b && a.pagina === b.pagina && a.y <= b.y && b.y < a.y2 - 0.2 && a.x < b.x2 && b.x < a.x2 && (a.y < b.y || a.id < b.id)) erros.push(`${b.id} por cima de ${a.id}`);
  const lugar = (r) => r.pagina * 1000 + r.y, ordem = [...c].sort((a, b) => lugar(a) - lugar(b)).map((r) => +r.id.slice(1));
  if (ordem.some((v, i) => i && v < ordem[i - 1])) erros.push('ordem ' + ordem);
  total++; if (erros.length) ruins++; console.log(erros.length ? 'ERRADO' : 'certo ', nome, erros.join('; ') || c.map((r) => `${r.id} ${r.y}-${r.y2}`).join(', '));
}

try {
if (resto[0] === '--posicoes') {
  for (const a of resto.slice(1)) { await nova(path.resolve(a)); console.log(path.basename(a), JSON.stringify(await caixas())); }
} else {
  const f = (id, y, t) => `::: formula {id=${id} x=25 y=${y} w=40 h=9}\n${t}\n:::\n\n`;
  const PROVAS = {
    matrizes: async () => { for (const t of ['raizes(x^2 -5*x+6;x)=', '[1;2|3;4]*[5;6|7;8]=', '[1;2|3;4|5;6]=', '20*5=']) await linha(t); return [4, 13]; },
    tabela: async () => { for (const t of ['x:=1..6', 'x^2=', '20*5=']) await linha(t); return [3, 20]; },
    fração: async () => { for (const t of ['1/2/3/4=', '(1/2)/(3/4)=', '20*5=']) await linha(t); return [3, 10]; },
    // a linha seguinte já existe quando o resultado chega
    'sem-pausa': async () => { for (const t of ['[1;2|3;4]*[5;6|7;8]=', '[1;2|3;4|5;6]=', '20*5=']) { await n.digitar('abnt2', t); await enter(); await dorme(60); } return [3, 13]; },
    texto: async () => {
      await linha('2+2='); await n.digitar('abnt2', '"'); await dorme(400);
      for (const t of ['primeira linha', 'segunda linha', 'terceira linha', 'quarta linha']) { await n.digitar('abnt2', t); await quebra(); }
      await esc(); await n.botao('Fórmula', '.barra'); await dorme(400); await linha('20*5='); return [3, 18];
    },
    gráfico: async () => { await linha('2+2='); await n.digitar('abnt2', '@'); await dorme(600); await esc(); await calma(); await n.botao('Fórmula', '.barra'); await dorme(400); await linha('20*5='); return [3, 60]; },
    // `a` vira matriz, e a consulta de baixo cresce
    recalcular: async () => {
      await nova(escrever(f('r1', 35, 'a := 2') + f('r2', 45, 'a =') + f('r3', 55, '20*5 =')));
      await n.clicar(...await n.js(`(()=>{const r=document.querySelector('[data-id=r1]').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`), 2); await dorme(450);
      await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await linha('a:=[1;2|3;4|5;6]'); return [3, 13];
    },
  };
  const so = resto[0] === '--so' ? resto[1].split(',') : Object.keys(PROVAS);
  for (const p of so) { if (p !== 'recalcular') await nova(); await conferir(p, ...await PROVAS[p]()); }
}
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
if (resto[0] !== '--posicoes') console.log(`altura do resultado: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
