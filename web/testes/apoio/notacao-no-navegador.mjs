// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A notação dos números no programa montado, com o motor de verdade: em cada idioma e escolha, o resultado aparece com milhar; copiado com Ctrl+C e colado numa fórmula, ou
// digitado como se vê, dá o mesmo número ou é recusado, nunca outro; e o arquivo é o mesmo. Uso: node testes/apoio/notacao-no-navegador.mjs [web/dist] [k/N: só uma parte] [pasta de fotos]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [K, N] = (process.argv[3] ?? '1/1').split('/').map(Number), fotos = process.argv[4], pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-notacao-')), arquivo = path.join(pasta, 'f.mcl');
const CONTAS = ['999 + 0 =', '1000 + 0 =', '-1234,5 + 0 =', '1999999/2 + 0 =', '999999,5 + 0,5 =', '10^300 =', '1200 - 3400i =', '[1000; 2,5 | -25000; 12345,678] =', '5863/10 →', '24000 [W] =', '1234567,89 [m] ='];
fs.writeFileSync(arquivo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + CONTAS.map((c, k) => `::: formula {id=c${k} x=20 y=${15 + 14 * k} w=60 h=9}\n${c}\n:::\n\n`).join(''));
const CASOS = [['pt-BR', null], ['en', null], ['zh', null], ['es', null], ['ru', null], ['pt-BR', { decimal: '.', milhar: true }], ['en', { decimal: ',', milhar: true }], ['ru', { decimal: '.', milhar: true }], ['pt-BR', { decimal: 'auto', milhar: false }]].filter((_, k) => Math.floor(k / 2) % N === K - 1);
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist')); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)?.slice(0, 420)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const i=window.__TAURI_INTERNALS__.invoke;window.__f=0;window.__h=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{if(c==='idioma_da_tela')return localStorage.getItem('prova-idioma')||'pt-BR';
  const m=c==='calcular_latex';if(m){window.__f++;window.__pedido=a}try{const r=await i(c,a);if(m)window.__r=(r.resultado??r).blocos;return r}finally{if(m){window.__f--;window.__h=Date.now()}}}})()` });
const tecla = async (key, code, vk, modifiers = 2) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const calmo = async () => { await dorme(600); await n.ate(`!window.__f&&Date.now()-window.__h>700`, 60000); await dorme(200); };
const vistos = () => n.js(`Object.fromEntries([...document.querySelectorAll('.regiao[data-id]')].map(e=>[e.dataset.id,e.querySelector('.resultado math-field')?.value??'']))`);
/** A fórmula nova, no pé da folha: o que o motor leu dela e o que respondeu. */
async function nova(por) {
  const antes = await n.js(`[...document.querySelectorAll('.regiao[data-id]')].map(e=>e.dataset.id)`), p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),k=r.width/210;window.scrollTo(0,0);return[r.x+130*k,r.y+20*k]})()`);
  await n.clicar(...p); await dorme(150); await n.digitar('americano', '0+'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'&&/0\\+$/.test(document.activeElement.value)`); await dorme(150); await por(); await dorme(200); await n.digitar('americano', '='); await n.especial('Enter', 13); await calmo();
  const r = await n.js(`(()=>{const e=[...document.querySelectorAll('.regiao[data-id]')].find(e=>!${JSON.stringify(antes)}.includes(e.dataset.id));if(!e)return null;const b=(window.__r||[]).find(x=>x.id===e.dataset.id);return{id:e.dataset.id,nota:e.querySelector('.nota')?.textContent??'',valor:b?.valor??null,preciso:b?.preciso??null,erro:b?.erro??b?.aviso??null,leu:(window.__pedido?.regioes||[]).find(x=>x.id===e.dataset.id)?.latex}})()`);
  await tecla('z', 'KeyZ', 90); for (let k = 0; k < 40; k++) { if (await n.js(`document.querySelectorAll('.regiao[data-id]').length`) <= antes.length) break; await tecla('z', 'KeyZ', 90); await dorme(60); } await dorme(150);
  return r;
}
const salvos = [], copias = [];
try {
  for (const [l, escolha] of CASOS) {
    const nome = `${l}${escolha ? ` ${escolha.decimal}${escolha.milhar ? '' : ' sem milhar'}` : ''}`;
    await n.js(`localStorage.setItem('prova-idioma','${l}');${escolha ? `localStorage.setItem('mclivre-notacao',${JSON.stringify(JSON.stringify(escolha))})` : `localStorage.removeItem('mclivre-notacao')`}`);
    n.caixa.proximo = arquivo; await n.cdp('Page.reload'); await dorme(1200); n.limparMorta(); await n.ate(`!!document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79); await n.ate(`!!document.querySelector('[data-id=c10] .resultado math-field')`, 60000); await calmo();
    const ponto = escolha?.decimal === '.' || !escolha || escolha.decimal === 'auto' ? (escolha?.decimal === '.' || ['en', 'zh'].includes(l)) : false, mil = escolha?.milhar === false ? '' : ponto ? ',' : ['es', 'ru'].includes(l) && !(escolha?.decimal === ',') ? ' ' : '.', dec = ponto ? '.' : ',';
    const v = await vistos(), limpo = (x) => x.replace(/^=/, '').replace(/\\,(?=\d{3})/g, ' ').replace(/\\mathrm|\\,|[{}]/g, '').trim(), esperado = { c0: '999', c1: `1${mil}000`, c2: `-1${mil}234${dec}5`, c4: `1${mil}000${mil}000`, c9: `24${mil}000W`, c10: `1${mil}234${mil}567${dec}89m` };
    certo(`${nome}: como aparece`, Object.entries(esperado).every(([k, x]) => limpo(v[k]).replace(/\s?([Wm])$/, '$1') === x), v);
    if (fotos) { fs.mkdirSync(fotos, { recursive: true }); await n.foto(path.join(fotos, `${nome.replace(/\W+/g, '-')}.png`)); }
    const preciso = await n.js(`Object.fromEntries((window.__r||[]).map(b=>[b.id,b.preciso??b.valor]))`);
    // o que foi copiado com a tela em outra língua, colado dentro de uma função: max(0; ·)
    for (const [de, copia, valor] of copias) {
      const r = await nova(async () => { await n.digitar('americano', 'max(0' + (ponto ? ',' : ';')); await dorme(150); await n.js(`(()=>{const d=new DataTransfer();for(const[t,v]of Object.entries(${JSON.stringify(copia)}))d.setData(t,v);(document.activeElement.shadowRoot?.activeElement??document.activeElement).dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true,composed:true}))})()`); await dorme(100); await n.digitar('americano', ')'); });
      certo(`${nome}: colar ${valor} copiado em ${de}`, r && Math.abs(Number(r.preciso ?? NaN) - valor) <= 1e-9 * valor, r);
    }
    for (const id of ['c1', 'c2', 'c3', 'c4', 'c10']) {
      // copiar com o evento de verdade do navegador, e colar tudo o que ele pôs
      const d = await n.js(`(()=>{const m=document.querySelector('[data-id=${id}] .resultado math-field'),d=new DataTransfer();m.dispatchEvent(new ClipboardEvent('copy',{clipboardData:d,bubbles:true,cancelable:true,composed:true}));window.__copia=Object.fromEntries([...d.types].map(t=>[t,d.getData(t)]));return window.__copia})()`);
      const r = await nova(() => n.js(`(()=>{const d=new DataTransfer();for(const[t,v]of Object.entries(window.__copia))d.setData(t,v);(document.activeElement.shadowRoot?.activeElement??document.activeElement).dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true,composed:true}))})()`));
      if (id === 'c10') { certo(`${nome}: a unidade copiada vai entre colchetes`, /^0\+1234567(?:\{,\}|,)89\s*\\left\\lbrack\s*\\?(?:mathrm\{)?m/.test(r?.leu ?? '') && !/definido|defined/i.test(r?.nota ?? ''), { d, r }); continue; }
      const igual = r && (r.valor === null || Math.abs(Number(r.preciso ?? NaN) - Number(preciso[id])) <= 1e-9 * Math.abs(Number(preciso[id]))); certo(`${nome}: copiar e colar ${id}`, igual && (r.valor !== null || id === 'c10'), { d, r }); // a unidade copiada vem sem colchetes, e o programa pede que se escrevam
      if (id === 'c3') copias.push([nome, d, 999999.5]);
      if (id === 'c10') continue; // com a unidade, digitar pede colchetes
      const escrito = limpo(v[id]), q = await nova(async () => { for (const ch of escrito) await n.digitar('americano', ch); });
      certo(`${nome}: digitar ${escrito}`, q && (q.valor === null || /comma|vírgula|coma|逗号|запят/i.test(q.nota) || Math.abs(Number(q.preciso ?? q.valor?.replace(',', '.')) - Number(preciso[id])) <= 1e-9 * Math.abs(Number(preciso[id]))), q);
    }
    if (ponto && mil) { // 1,000 colado dentro de função, de matriz ou de number(): recusado, colando ou digitando; com espaço, dois valores
      for (const [conta, certoE] of [['max(1,000, 2)', null], ['[2 [m], 1,000 [m]]', null], ['[999,999, 2]', null], ['max(4,115/2,263, 2)', null], ['max(1, 200)', 200], ['max(1000, 2)', 1000], ['1,234.50', 1234.5], ['1,234', null], ['max(1,234.50, 2)', null], ['max(1,5;2)', null], ['[1,5; 2]', null], ['max(2;1,5)', null], ['max(1.5;2)', 2], ['max(1,2)', 2], ['max(1, 5;2)', 5]]) for (const como of ['colar', 'digitar']) {
        if (como === 'digitar' && /\//.test(conta)) continue; // a barra leva o cursor para dentro da fração
        const r = await nova(como === 'colar' ? () => n.js(`(()=>{const d=new DataTransfer();d.setData('text/plain',${JSON.stringify(conta)});(document.activeElement.shadowRoot?.activeElement??document.activeElement).dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true,composed:true}))})()`) : () => n.digitar('americano', conta));
        certo(`${nome}: ${como} ${conta}`, r && (certoE === null ? r.valor === null && /1[,.]?000|999|1,?234|4,115|4115|1000|1,5/.test(r.nota) : Number(r.preciso) === certoE), r);
      }
    }
    n.caixa.gravado = {}; await tecla('s', 'KeyS', 83); for (let k = 0; k < 60 && !Object.keys(n.caixa.gravado).length; k++) await dorme(150); salvos.push(Object.values(n.caixa.gravado)[0] ?? '');
  }
  const contas = (x) => x.split('\n').filter((q) => /=\s*$|->\s*$|→\s*$/.test(q)); certo('o arquivo salvo tem as mesmas contas, sem milhar', salvos.every((x) => contas(x).length === CONTAS.length && x.includes('-1234,5 + 0 =') && contas(x).join() === contas(salvos[0]).join()), contas(salvos[0]));
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`notação: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
