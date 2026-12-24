// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// abre o .mcl na interface e no motor de outra versão, mexe num texto novo, salva e compara. Uso: MC_MOTOR=... node compat_tela.mjs <dist> <arquivo> <foto>
import { comMotor } from '../../web/testes/apoio/comMotor.mjs'; import path from 'node:path'; import fs from 'node:fs';
const [dist, arq, foto] = process.argv.slice(2), n = await comMotor(path.resolve(dist)), espera = (ms) => new Promise((r) => setTimeout(r, ms));
const tecla = async (key, code, vk, modifiers=0) => { for (const type of ['rawKeyDown','keyUp']) await n.cdp('Input.dispatchKeyEvent',{type,key,code,windowsVirtualKeyCode:vk,modifiers}); };
const salvar = async () => { n.caixa.gravado = {}; await tecla('s','KeyS',83,2); for (let i=0;i<150&&!Object.keys(n.caixa.gravado).length;i++) await espera(100); return Object.values(n.caixa.gravado)[0] ?? ''; };
const seco = (t) => t.replace(/ [wh]=[\d,]+/g, '');
try {
  const p = await n.ate(`(()=>{const r=document.querySelector('.pagina')?.getBoundingClientRect();return r?.width?[r.x,r.y]:null})()`);
  n.caixa.proximo = path.resolve(arq); await tecla('o','KeyO',79,2); await n.ate(`document.querySelectorAll('.regiao').length>=6`); await espera(1000); await n.ate(`!/Calculando/.test(document.body.innerText)&&document.querySelector('[data-id=r6]').querySelectorAll('math-field').length>1`, 30000); await espera(500);
  console.log(await n.js(`[...document.querySelectorAll('.regiao')].slice(0,4).map(r=>[...r.querySelectorAll('math-field')].map(m=>m.value).join(' # ')+' | '+(r.querySelector('.nota')?.innerText??'')).join('\\n')`));
  await n.foto(foto, { x: 150, y: 80, width: 820, height: 760 });
  await n.clicar(p[0]+500, p[1]+120); for (const c of 'z:7') { await n.digitar('abnt2', c); await espera(70); } await tecla('Escape','Escape',27); await espera(1500);
  const t = seco(await salvar()), o = seco(fs.readFileSync(arq, 'utf8'));
  const falta = o.split('\n').filter((l) => l && !t.includes(l)); console.log('linhas perdidas ou mudadas ao salvar:', JSON.stringify(falta)); if (falta.length) console.log(t.slice(0, 700));
} catch (e) { console.log('FALHA', e.message); } finally { await n.fim(); } process.exit(0);
