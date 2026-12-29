// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o texto de situação aparece, quebra a linha e some sem mover a folha debaixo do cursor. Nas cinco línguas, com a janela de 1.300 e de 1.000 pixels. Mede o topo da
// primeira página a cada quadro, com o cálculo, a mensagem do Trancar seção sem escolha e a recusa de criar dentro de uma seção trancada. Uso: node testes/apoio/situacao-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-situacao-')), dist = process.argv[2] ?? path.join(import.meta.dirname, '../../dist');
const f = (id, y, t, mais = '') => `::: formula {id=${id} x=20 y=${y} w=40 h=8${mais}}\n${t}\n:::\n\n`, arquivo = path.join(pasta, 'f.mcl');
fs.writeFileSync(arquivo, `mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n${f('a', 20, 'q := 1')}::: secao {id=s1 x=15 y=30 w=180 h=7 trancada=sim}\nS\n:::\n\n${f('b', 45, 't := 3', ' secao=s1')}${f('md', 90, '2 * q =', ' secao=s1')}`);
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r).slice(0, 300)); };
const n = await comMotor(dist);
for (const lingua of (process.argv[3] ?? 'pt-BR,en,es,ru,zh').split(',')) {
  await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;T.invoke=async(c,a)=>c==='idioma_da_tela'?'${lingua}':i(c,a)})()` });
  const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
  try {
    for (const largura of [1300, 1000]) {
      await n.cdp('Emulation.setDeviceMetricsOverride', { width: largura, height: 850, deviceScaleFactor: 1, mobile: false });
      await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); n.caixa.proximo = arquivo; await n.ate(`document.querySelector('.pagina')`);
      await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id=md]')`); await dorme(900);
      await n.js(`(()=>{const p=()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),t=document.querySelector('.nota[role=status]');const y=Math.round((r.top+scrollY)*10)/10;window.__y.add(y);if(t?.textContent.trim())window.__t.add(t.textContent.trim());requestAnimationFrame(p)};window.__y=new Set;window.__t=new Set;p()})()`);
      const onde = (y) => n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),k=r.width/210;return[r.x+120*k,r.y+${y}*k]})()`);
      await n.clicar(...await onde(60)); await dorme(250); await n.digitar('abnt2', '5'); await dorme(400);
      const recusou = await n.js(`document.querySelectorAll('.regiao[data-id]').length`);
      await n.clicar(...await onde(130)); await dorme(200); for (const c of '5+5') await n.digitar('abnt2', c); await tecla('Enter', 'Enter', 13); await dorme(900);
      const y = await n.js('[...window.__y]'), textos = await n.js('[...window.__t]'), criou = await n.js(`document.querySelectorAll('.regiao[data-id]').length`), resta = await n.js(`document.querySelector('.nota[role=status]')?.textContent.trim()??''`);
      certo(`${lingua}, ${largura}: recusada na seção trancada, com o texto na língua`, recusou === 4 && textos.length >= 1, [recusou, textos]);
      certo(`${lingua}, ${largura}: abaixo dela a conta nasce, e o texto some`, criou === 5 && resta !== textos[0], [criou, resta]);
      certo(`${lingua}, ${largura}: a folha não anda`, y.length === 1, y);
    }
  } catch (e) { ruins++; console.log('PAROU', lingua, e.message); }
}
await Promise.race([n.fim(), dorme(5000)]);
fs.rmSync(pasta, { recursive: true, force: true });
console.log(`situação: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
