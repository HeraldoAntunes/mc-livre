// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Coluna de dados no programa montado, com o motor de verdade: uma coluna de dados aberta abaixo de uma seção criada pelo menu. Ela passa no máximo uma página, e a conta ao lado (max(A) * 2) não volta para o A := 1
// de cima. Criar, fechar, abrir, salvar e reabrir; e a folha já salva com a página 10.000. Uso: node testes/apoio/secao-alta-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-secalta-')), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 400)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const f = (id, x, y, t, mais = '') => `::: formula {id=${id}${mais} x=${x} y=${y} w=40 h=8}\n${t}\n:::\n\n`;
const topo = 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n';
const parada = async () => { await dorme(900); await n.ate(`!window.__fora&&Date.now()-window.__hora>900`, 60000); await dorme(400); };
async function abrir(texto) {
  const arquivo = path.join(pasta, 'f.mcl'); fs.writeFileSync(arquivo, texto); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); n.caixa.proximo = arquivo;
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{const m=c==='calcular_latex';if(m)window.__fora++;try{const r=await i(c,a);if(m)window.__r=(r.resultado??r).blocos;return r}finally{if(m){window.__fora--;window.__hora=Date.now()}}}})()`);
  await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id=md]')&&window.__r`); await parada();
}
const ver = () => n.js(`(()=>{const b=(window.__r??[]).find(b=>b.id==='md'),l={};[...document.querySelectorAll('.pagina')].forEach((p,i)=>p.querySelectorAll('.regiao[data-id]').forEach(e=>{l[e.dataset.id]=[i+1,parseFloat(e.style.top),Math.round(e.getBoundingClientRect().height/p.getBoundingClientRect().width*210)]}));return{valor:b?.valor??null,l,paginas:document.querySelectorAll('.pagina').length}})()`);
const meio = (s) => n.js(`(()=>{const e=document.querySelector(${JSON.stringify(s)});e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`);
const seta = async () => { await n.clicar(...await meio('.de-secao .seta')); await parada(); };
const salvar = async () => { n.caixa.gravado = {}; await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 60 && !Object.keys(n.caixa.gravado).length; k++) await dorme(200); return Object.values(n.caixa.gravado).at(-1) ?? ''; };
const semSecao = (l) => JSON.stringify(Object.entries(l).filter(([id]) => ['a1', 'A', 'md'].includes(id)).sort());

try {
  for (const linhas of [36, 60]) {
    await abrir(topo + f('a1', 20, 20, 'A := 1') + f('t', 20, 32, 't := 3') + f('A', 20, 45, `A := [${Array.from({ length: linhas }, (_, i) => i + 1).join(' | ')}]\ndados: abertos`) + f('md', 90, 45, 'max(A) * 2 ='));
    let v = await ver(); const certoE = String(2 * linhas), alta = v.l.A[2];
    certo(`${linhas} linhas (${alta} mm): começa em ${certoE}`, v.valor === certoE, v);
    await n.clicar(...await meio('[data-id=t]')); await dorme(400);
    await n.js(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Inserir');b?.click();return !!b})()`); await dorme(400);
    const achou = await n.js(`(()=>{const b=[...document.querySelectorAll('button,[role=menuitem]')].find(b=>/^Criar seção/.test(b.textContent.trim()));b?.click();return b?.textContent.trim()??[...document.querySelectorAll('[role=menuitem]')].map(b=>b.textContent.trim())})()`);
    await dorme(400); await tecla('Escape', 'Escape', 27); await parada();
    const g = await ver(); certo(`${linhas}: seção criada, no máximo uma página a mais, ${certoE}`, g.valor === certoE && g.l.A[0] <= 2 && g.paginas <= 4 && Object.keys(g.l).length === 5, [achou, g]);
    await seta(); v = await ver(); certo(`${linhas}: fechada, ${certoE}`, v.valor === certoE && v.l.A[0] <= 2 && !v.l.t, v);
    const fechada = await salvar();
    await seta(); v = await ver(); certo(`${linhas}: aberta, cada uma no lugar`, v.valor === certoE && semSecao(v.l) === semSecao(g.l), v);
    await abrir(fechada); await seta(); v = await ver(); certo(`${linhas}: salva fechada, reaberta e aberta`, v.valor === certoE && semSecao(v.l) === semSecao(g.l), v);
  }
  // a folha que a 1.0.0 salvou com a coluna na página 10.000: abre com poucas páginas, e a conta dá o que dava nela
  await abrir(topo + f('a1', 20, 20, 'A := 1') + f('A', 20, 15, `A := [${Array.from({ length: 60 }, (_, i) => i + 1).join(' | ')}]\ndados: abertos`, ' pagina=10000') + f('md', 90, 15, 'max(A) * 2 =', ' pagina=10000'));
  const v = await ver(); certo('salva com a página 10.000: sem páginas vazias', v.valor === '120' && v.paginas <= 4 && v.l.A[0] === 2, v);
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`seção alta: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
