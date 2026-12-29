// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A tabela da faixa cabe na página: a que não cabe ao lado vai para baixo da conta, a que chega no pé passa para a página seguinte, e a maior que a página rola. Nada fica atrás do rodapé, por cima
// de outra conta nem fora de ordem. No Edge sem janela, com o motor de verdade. Uso: node testes/apoio/tabela-na-pagina-no-navegador.mjs [web/dist] [pasta das fotos]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), fotos] = process.argv.slice(2), pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-tabpag-'));
const n = await comMotor(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, ok && !process.env.MC_TUDO ? '' : JSON.stringify(r)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__f=0;window.__n=0;window.__h=Date.now();T.invoke=async(c,a)=>{const m=c==='calcular_latex';if(m){window.__f++;window.__n++;window.__pedido=a}try{return await i(c,a)}finally{if(m){window.__f--;window.__h=Date.now()}}}})()` });
await n.cdp('Emulation.setDeviceMetricsOverride', { width: 1500, height: 1000, deviceScaleFactor: 1, mobile: false });
/** Em mm da página: a caixa de cada região, a do quadro da tabela, se ela rola e se está embaixo da conta. */
const ver = () => n.js(`(()=>[...document.querySelectorAll('.pagina')].flatMap((p,k)=>{const b=p.getBoundingClientRect(),mm=b.width/parseFloat(p.style.width),q=(r)=>[r.left-b.left,r.top-b.top,r.right-b.left,r.bottom-b.top].map(v=>Math.round(v/mm*10)/10);
  return [...p.querySelectorAll('.regiao[data-id]')].map(e=>{const t=e.querySelector('.resultado.tabela math-field'),r=e.querySelector('.rolo');return{id:e.dataset.id,pagina:k+1,caixa:q(e.getBoundingClientRect()),tabela:t?q(t.getBoundingClientRect()):null,
    rolo:r?q(r.getBoundingClientRect()):null,rola:!!r?.classList.contains('rola'),embaixo:!!e.querySelector('.linha-formula.embaixo'),altura:parseFloat(p.style.height),largura:parseFloat(p.style.width)}})}))()`);
const parado = async () => { await n.ate(`window.__n&&!window.__f&&Date.now()-window.__h>700`, 60000); let antes = ''; for (let k = 0; k < 20; k++) { const a = JSON.stringify(await ver()); if (a === antes) return; antes = a; await dorme(200); } throw new Error('a folha não para de se mexer'); };
async function abrir(nome, regioes) {
  const a = path.join(pasta, `${nome}.mcl`); fs.writeFileSync(a, `mc-livre 1\ntitulo: tabela\npapel: A4 retrato\n\n${regioes.map(([id, x, y, conta, mais = '']) => `::: formula {id=${id} x=${x} y=${y}${mais}}\n${conta}\n:::\n`).join('\n')}`);
  await n.cdp('Page.reload'); await dorme(500); n.limparMorta(); n.caixa.proximo = a; await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelectorAll('.regiao').length>=${regioes.length}`); await n.ate(`!!document.querySelector('.resultado.tabela math-field')`, 60000); await parado();
  if (fotos) { fs.mkdirSync(fotos, { recursive: true }); await n.foto(path.join(fotos, `${nome}.png`)); }
  return ver();
}
const MARGEM = 15, dentro = (r, folga = 0.6) => r.tabela?.[2] <= r.largura - MARGEM + folga && (r.rola ? r.rolo : r.tabela)[3] <= r.altura - MARGEM + 0.6;
const cobre = (a, b) => a.pagina === b.pagina && Math.min(a.caixa[2], b.caixa[2]) - Math.max(a.caixa[0], b.caixa[0]) > 1 && Math.min(a.caixa[3], b.caixa[3]) - Math.max(a.caixa[1], b.caixa[1]) > 1;
const livres = (r) => !r.some((a, k) => r.slice(k + 1).some((b) => cobre(a, b)));
const ordem = (r, ids) => { const o = [...r].sort((a, b) => a.pagina - b.pagina || a.caixa[1] - b.caixa[1] || a.caixa[0] - b.caixa[0]).map((q) => q.id); return ids.filter((x) => o.includes(x)).join() === o.join(); };
const IMPOSTO = '0,1*max(0; min(x; 3000) - 2000) + 0,2*max(0; x - 3000) =';
try {
  let r = await abrir('imposto', [['b1', 20, 20, 'x := 1000; 2000..6000'], ['b2', 20, 32, IMPOSTO], ['b3', 20, 45, 'k := 2']]), t = r.find((q) => q.id === 'b2');
  certo('a tabela do imposto vai para baixo da conta e cabe na página', t.embaixo && dentro(t), t); certo('e empurra a conta de baixo', livres(r) && ordem(r, ['b1', 'b2', 'b3']), r);
  r = await abrir('curta', [['b1', 20, 20, 'x := 1..5'], ['b2', 20, 32, 'x^2 =']]); t = r.find((q) => q.id === 'b2'); certo('a curta continua ao lado', !t.embaixo && dentro(t), t);
  r = await abrir('a-direita', [['b1', 20, 20, 'x := 1..5'], ['b2', 150, 32, 'x^2 + 3*x + 1 =']]); t = r.find((q) => q.id === 'b2'); certo('perto da borda direita, vai para baixo e fica no papel', t.embaixo && dentro(t, 7), t);
  r = await abrir('isolar', [['b1', 20, 20, 'isolar(a*sen(b*u + d)^2 = c; u) →'], ['b2', 20, 60, 'x := 1..3'], ['b3', 20, 70, 'x*2 =']]); t = r.find((q) => q.id === 'b1');
  certo('a resposta comprida em letras vai para baixo da conta, e cabe no papel', t.embaixo && t.rolo[2] <= t.largura - 4, t); certo('sem cobrir a de baixo', livres(r) && ordem(r, ['b1', 'b2', 'b3']), r);
  r = await abrir('pe', [['b1', 20, 20, 'x := -3..3'], ['b2', 20, 245, 'max(0; -2; x) ='], ['b3', 120, 245, 'c := 7'], ['b4', 20, 262, 'd := 8']]); t = r.find((q) => q.id === 'b2');
  certo('no pé da página, passa inteira para a seguinte', t.pagina === 2 && dentro(t), t); certo('com as de depois atrás dela, sem cobrir', livres(r) && ordem(r, ['b1', 'b2', 'b3', 'b4']), r);
  r = await abrir('comprida', [['b1', 20, 20, 'x := 1..45'], ['b2', 20, 60, 'x^2 ='], ['b3', 20, 250, 'c := 7']]); t = r.find((q) => q.id === 'b2');
  certo('45 linhas: a maior que a página fica onde está e rola, sem passar do pé', t.pagina === 1 && t.rola && dentro(t), t); certo('e não cobre ninguém', livres(r) && ordem(r, ['b1', 'b2', 'b3']), r);
  r = await abrir('comprida-no-pe', [['b1', 20, 20, 'x := 1..45'], ['b2', 20, 240, 'x^2 ='], ['b3', 20, 262, 'c := 7']]); t = r.find((q) => q.id === 'b2'); certo('sem lugar para umas linhas, passa para a seguinte', t.pagina === 2 && t.rola && dentro(t) && livres(r) && ordem(r, ['b1', 'b2', 'b3']), r);
  if (t.rola) {
    const ultima = await n.js(`(()=>{const o=document.querySelector('.rolo.rola');o.scrollTop=1e6;const m=o.querySelector('math-field').getBoundingClientRect(),q=o.getBoundingClientRect();return [m.bottom-q.bottom,m.top-q.top]})()`); certo('a última linha aparece ao rolar', ultima[0] <= 4 && ultima[1] < -10, ultima);
  }
  // digitada: o ponto de inserção e a conta seguinte ficam depois da tabela que passou de página
  await n.cdp('Page.reload'); await dorme(500); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x,r.y,r.width/210]})()`);
  const digita = async (texto) => { for (const c of texto) await n.digitar('abnt2', c); await tecla('Escape', 'Escape', 27); await tecla('Enter', 'Enter', 13); };
  await n.clicar(p[0] + 25 * p[2], p[1] + 25 * p[2]); await dorme(200); await digita('x:1..9'); await parado();
  await n.js(`document.scrollingElement.scrollTop=0;[...document.querySelectorAll('.pagina')][0].scrollIntoView({block:'end'});0`); await dorme(200);
  const q = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x,r.y,r.width/210]})()`); await n.clicar(q[0] + 25 * q[2], q[1] + 262 * q[2]); await dorme(200);
  for (const c of 'x*2=') await n.digitar('abnt2', c); await dorme(300); await tecla('Enter', 'Enter', 13); await parado(); for (const c of 'z:3') await n.digitar('abnt2', c); await tecla('Enter', 'Enter', 13); await parado();
  r = await ver(); t = r.find((x) => x.tabela); certo('digitada no pé: a tabela e a conta seguinte na página 2, em ordem', r.length === 3 && t?.pagina === 2 && dentro(t) && livres(r) && [...r].sort((a, b) => a.pagina - b.pagina || a.caixa[1] - b.caixa[1])[1] === t, r);
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`${total - ruins} de ${total} certos`); process.exit(ruins ? 1 : 0);
