// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A tabela comprida no PDF e na impressão, no Edge sem janela e com o motor de verdade: em qualquer altura da página ela parte, com todas as linhas e os
// pedaços no tamanho normal. Com uma segunda pasta, as folhas de exemplo saem com o mesmo PDF nas duas. Uso: node testes/apoio/papel-no-navegador.mjs [web/dist] [web/dist de antes]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import crypto from 'node:crypto';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const RAIZ = path.join(import.meta.dirname, '../../..'), pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-papel-')), nova = process.argv[2] ?? path.join(RAIZ, 'web/dist'), antes = process.argv[3];
let ruins = 0, total = 0;
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
/** Abre a folha e pede o papel como a tela pede; na hora de imprimir, guarda o que está na página e, no PDF, o próprio arquivo. */
async function papel(n, arquivo, imprimir = false) {
  await n.cdp('Page.reload'); await dorme(800); n.limparMorta(); n.caixa.proximo = arquivo; await n.ate(`document.querySelector('.pagina')`);
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__f=0;window.__n=0;window.__h=Date.now();window.__p=null;window.__solta=null;
    const ve=()=>{window.__p={regioes:[...document.querySelectorAll('.pagina')].flatMap((p,k)=>[...p.querySelectorAll('.regiao[data-id]')].map(e=>{const a=e.getBoundingClientRect(),b=p.getBoundingClientRect();
      return{id:e.dataset.id,pagina:k+1,escala:e.style.getPropertyValue('--escala-papel')||'1',alto:a.height/b.height,fim:(a.bottom-b.top)/b.height,linhas:Math.max(0,...[...e.querySelectorAll('.resultado.tabela math-field')].map(m=>m.value.split('\\\\\\\\').length-1))}}))}};
    window.print=ve;
    T.invoke=async(c,x)=>{if(c==='gerar_pdf'){ve();await new Promise(ok=>{window.__solta=ok});return new ArrayBuffer(4)}
      const m=c==='calcular_latex';if(m){window.__f++;window.__n++}try{return await i(c,x)}finally{if(m){window.__f--;window.__h=Date.now()}}}})()`);
  const atalho = async (key, code, vk, modifiers) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
  await atalho('o', 'KeyO', 79, 2); await dorme(1200); await n.ate(`window.__n&&!window.__f&&Date.now()-window.__h>1200`, 60000); await dorme(400);
  await (imprimir ? atalho('p', 'KeyP', 80, 2) : atalho('E', 'KeyE', 69, 10));
  try { await n.ate('window.__p', 6000); } catch { return { erro: await n.js(`(document.body.innerText.match(/[^\\n]*(?:não cabe|não consegui)[^\\n]*/i)||['nada saiu'])[0]`) }; }
  const r = await n.js('window.__p');
  if (!imprimir) { await n.ate('window.__solta', 6000); r.pdf = Buffer.from((await n.cdp('Page.printToPDF', { preferCSSPageSize: true, printBackground: true })).data, 'base64'); await n.js('window.__solta()'); }
  await dorme(300);
  return r;
}
const folha = (y, fim, toda) => { const a = path.join(pasta, `y${y}-${fim}.mcl`); fs.writeFileSync(a, `mc-livre 1\ntitulo: tabela\npapel: A4 retrato\n\n::: formula {id=b1 x=20 y=20}\nt := 0; 0,25..${fim}\n:::\n\n::: formula {id=b2 x=20 y=${y}}\nt^2 =\n${toda ? 'tabela: toda\n' : ''}:::\n`); return a; };
// 50 linhas à vista e a dos três pontinhos: 51
const partida = (r, linhas) => { const p = r.regioes?.filter((q) => q.linhas > 0) ?? []; return !r.erro && p.length > 1 && p.reduce((s, q) => s + q.linhas, 0) === linhas && p.every((q) => Number(q.escala) > 0.97 && q.fim < 0.956) && new Set(p.map((q) => q.pagina)).size === p.length; };
const curto = (r) => r.erro ?? r.regioes.filter((q) => q.linhas > 0).map((q) => [q.pagina, q.linhas, q.escala, Number(q.fim.toFixed(3))]);

const n = await comMotor(nova);
try {
  for (const y of [35, 60, 100, 140, 158, 165, 200, 235]) { const r = await papel(n, folha(y, '14,75')); certo(`PDF com a tabela em y = ${y}`, curto(r), partida(r, 51)); }
  let r = await papel(n, folha(165, '14,75'), true); certo('impressão, y = 165', curto(r), partida(r, 51));
  r = await papel(n, folha(165, '7,5')); certo('a que passa pouco da página vai inteira para a seguinte', curto(r), !r.erro && r.regioes.filter((q) => q.linhas > 0).every((q) => q.linhas === 31 && q.pagina === 2 && q.fim < 0.96 && Number(q.escala) === 1));
  for (const y of [35, 165]) { r = await papel(n, folha(y, '49,75', true)); certo(`200 linhas, y = ${y}`, curto(r), partida(r, 200)); }
} catch (e) { ruins++; console.log('FALHA', e.message); } finally { if (!antes) await n.fim(); }
if (antes) { // as folhas de exemplo: o mesmo papel de antes
  const v = await comMotor(antes), limpo = (b) => crypto.createHash('md5').update(b.toString('latin1').replace(/\/(CreationDate|ModDate) ?\([^)]*\)|\/ID ?\[[^\]]*\]/g, '')).digest('hex');
  try {
    for (const p of ['docs/exemplos', 'motor/exemplos', 'web/modelos']) for (const a of fs.readdirSync(path.join(RAIZ, p)).filter((x) => x.endsWith('.mcl'))) {
      const [x, y] = [await papel(v, path.join(RAIZ, p, a)), await papel(n, path.join(RAIZ, p, a))], d = [x, y].map((q) => q.erro ?? limpo(q.pdf));
      certo(`mesmo PDF: ${a}`, d[0] === d[1] ? y.regioes.length : [x, y].map((q) => q.erro ?? [q.pdf.length, q.regioes.filter((z) => z.escala !== '1').map((z) => [z.id, z.escala])]), !x.erro && d[0] === d[1]);
    }
  } catch (e) { ruins++; console.log('FALHA', e.message); } finally { await v.fim(); await n.fim(); }
}
fs.rmSync(pasta, { recursive: true, force: true });
console.log(`${total - ruins} de ${total} certos`); process.exit(ruins ? 1 : 0);
