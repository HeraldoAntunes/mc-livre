// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Troca o idioma com a folha por salvar, pelo menu, passando pelas cinco línguas, no programa montado e com o motor de verdade: nada se perde, o
// que vai ao motor não muda, os valores são os mesmos e o arquivo salvo no fim é igual ao que se salvaria antes. Em cada língua, abre Configurar
// página e confere que o rodapé de fábrica cabe no campo. Edge sem janela. Não é da suíte rápida.
// Uso: node testes/apoio/troca-no-navegador.mjs [web/dist] [pasta para fotos]
import fs from 'node:fs'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), fotos = ''] = process.argv.slice(2);
const n = await comMotor(dist), REGIAO = '.pagina .regiao[data-id]';
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, ok || r === undefined ? '' : JSON.stringify(r)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const base=window.__TAURI_INTERNALS__.invoke;window.__fora=0;window.__hora=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{
  const g=localStorage;if(c==='idioma_da_tela')return g.getItem('prova-idioma')||'pt-BR';if(c==='escolher_idioma'){g.setItem('prova-idioma',a.id);return null}
  const lidas=()=>JSON.parse(g.getItem('prova-copia')||'[]'),outras=(d)=>lidas().filter(x=>x.doc!==d);if(c==='ler_recuperacao')return lidas();
  if(c==='gravar_recuperacao'){g.setItem('prova-copia',JSON.stringify([a,...outras(a.doc)]));return null}if(c==='descartar_recuperacao'){g.setItem('prova-copia',JSON.stringify(outras(a.doc)));return null}
  if(c!=='calcular_latex')return base(c,a);window.__fora++;try{const r=await base(c,a);window.__p=a.regioes;window.__r=(r.resultado??r).blocos;return r}finally{window.__fora--;window.__hora=Date.now()}}})()` });
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const calma = async () => { await dorme(700); await n.ate(`window.__r&&!window.__fora&&Date.now()-window.__hora>450`, 60000); await dorme(200); };
/** Um comando do menu, em qualquer língua, também os do submenu. */
const comando = async (id) => { const ok = await n.js(`(async()=>{const d=()=>new Promise(r=>setTimeout(r,80)),q=(i)=>document.querySelector('nav.menus [data-id="'+i+'"]');for(const t of document.querySelectorAll('nav.menus .titulo')){t.click();await d();${id.startsWith('idioma_') ? `if(q('idioma')){q('idioma').click();await d()}` : ''}const b=q(${JSON.stringify(id)});if(b){b.click();return true}t.click();await d()}return false})()`); if (!ok) throw new Error('sem o comando ' + id); };
/** O que a folha tem: o que foi ao motor (na forma do arquivo), o que o motor respondeu e o que a tela mostra. */
const estado = () => n.js(`(()=>{const s=(window.__p||[]).map(p=>[p.id,p.latex??p.grafico??p.texto??null]);return{vai:s,volta:(window.__r||[]).map(b=>[b.id,b.valor??null,b.erro??null,b.grafico?JSON.stringify(b.grafico.series.map(s=>s.y)):null]),
  tela:[...document.querySelectorAll('${REGIAO}')].map(c=>[c.dataset.id,[...c.querySelectorAll('math-field')].map(m=>m.value).join(' '),[...c.querySelectorAll('.nota')].map(x=>x.textContent).join(' ')]),svg:[...document.querySelectorAll('${REGIAO} svg text')].map(t=>t.textContent)}})()`);
const salvar = async () => { n.caixa.gravado = {}; n.caixa.proximo = 'C:\\prova.mcl'; await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 80 && !Object.keys(n.caixa.gravado).length; k++) await dorme(150); return Object.values(n.caixa.gravado)[0] ?? null; };
const LINHAS = ['m:1234,5 [kg]', 'F:m*9,81 [m/s^2]', 'F=', 'max(1,5;2,25)=', 'x:0,125', 'media([1|2|4,5])='];
// o resultado sai com o milhar da língua; o que se confere aqui é o número
const semMilhar = (x, l) => x.replace({ 'pt-BR': /(\d)\{\.\}(?=\d{3})/g, en: /(\d)\{,\}(?=\d{3})/g, zh: /(\d)\{,\}(?=\d{3})/g }[l] ?? /(\d)\\,(?=\d{3})/g, '$1');
const VALORES = { ponto: ['12110.445', '2.25', '2.5'], virgula: ['12110{,}445', '2{,}25', '2{,}5'] }; // 1234,5 · 9,81; o maior de 1,5 e 2,25; (1 + 2 + 4,5)/3
const igual = (a, b) => JSON.stringify(a) === JSON.stringify(b);

try {
  await n.cdp('Page.reload'); await dorme(900); await n.ate(`document.querySelector('.pagina')`); await dorme(900);
  const clicar = async (x, y) => n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+${x},r.y+${y}]})()`));
  for (const [k, l] of LINHAS.entries()) { await clicar(90, 70 + 48 * k); await n.digitar('abnt2', l); await tecla('Enter', 'Enter', 13); await dorme(250); }
  await clicar(90, 420); await comando('inserir_grafico'); await n.ate(`document.querySelector('.painel-grafico textarea')`);
  const vao = await n.js(`(()=>{const l=document.querySelector('.painel-grafico label.largo:has([type=checkbox])'),r=document.createRange();r.selectNodeContents(l.lastChild);return r.getBoundingClientRect().left-l.querySelector('input').getBoundingClientRect().right})()`);
  certo('no painel do gráfico, a caixa de marcar encosta no texto dela', vao >= 0 && vao < 20, vao);
  await n.js(`(()=>{const a=document.querySelector('.painel-grafico textarea');a.value='variavel: x\\nde: 0\\nate: 4\\ncurva: 1,5*x\\ncurva: max(x; 2,5)\\ny_max: 5,5';a.dispatchEvent(new Event('input',{bubbles:true}))})()`);
  await calma(); await tecla('Escape', 'Escape', 27); await calma();
  const antes = await estado();
  certo('as contas em português', VALORES.virgula.every((v) => antes.tela.some(([, t]) => semMilhar(t, 'pt-BR').includes(v))) && antes.svg.includes('1,5*x'), antes);
  // O texto do arquivo antes de tudo. A comparação é nele: na troca a folha passa pela forma do arquivo, e o LaTeX volta escrito de outro jeito
  // (kg vira \\mathrm{kg}), como em salvar e reabrir. Só as medidas (w e h) ficam de fora: `mean` é mais estreito que `media`.
  const conta = (texto) => (texto ?? '').replace(/ [wh]=[\d,]+/g, '');
  const copia = () => n.js(`JSON.parse(localStorage.getItem('prova-copia')||'[]')[0]?.texto??null`);
  const X = 'x := 0,125', partida = conta(await n.ate(`(()=>{const t=JSON.parse(localStorage.getItem('prova-copia')||'[]')[0]?.texto;return t?.includes('5,5')?t:null})()`));
  certo('a cópia de partida', ['m := 1234,5 [kg]', 'max(1,5; 2,25) =', X, 'curva: max(x; 2,5)'].every((t) => partida.includes(t)), partida);
  let casas = '';
  for (const l of ['en', 'zh', 'es', 'ru', 'pt-BR', 'zh', 'pt-BR']) {
    // uma casa a mais em x, sem Enter, e a troca logo em seguida: a edição de agora também tem de ir
    const [px, py] = await n.js(`(()=>{const r=document.querySelector('[data-id=r5] math-field').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`);
    await n.clicar(px, py, 2); await dorme(450); await tecla('End', 'End', 35); await n.digitar('abnt2', '7'); casas += '7';
    await comando('idioma_' + l); await n.ate(`document.documentElement.lang.startsWith(${JSON.stringify(l.slice(0, 2))})&&document.querySelectorAll('${REGIAO}').length===${LINHAS.length + 1}`, 30000); await calma();
    const e = await estado(), ponto = l === 'en' || l === 'zh';
    const texto = conta(await copia());
    certo(`${l}: o texto do arquivo, com a edição de agora`, texto === partida.replace(X, X + casas), [texto, partida, casas]);
    certo(`${l}: x no motor`, e.vai.find(([id]) => id === 'r5')?.[1].replace(/\s/g, '') === `x:=0{,}125${casas}`, e.vai);
    certo(`${l}: o que o motor responde`, igual(e.volta.filter(([id]) => id !== 'r5'), antes.volta.filter(([id]) => id !== 'r5')), [e.volta, antes.volta]);
    certo(`${l}: os valores na tela`, VALORES[ponto ? 'ponto' : 'virgula'].every((v) => e.tela.some(([, t]) => semMilhar(t, l).includes(v))) && e.tela.every(([, , nota]) => !nota), e.tela);
    certo(`${l}: a legenda do gráfico`, e.svg.includes(ponto ? '1.5*x' : '1,5*x') && e.svg.includes(ponto ? 'max(x, 2.5)' : 'max(x; 2,5)'), e.svg);
    certo(`${l}: continua por salvar`, await n.js(`!!document.querySelector('.barra')&&/\\*|nsaved|cambios|更改|изменени|não salv|por salvar|alterações/i.test(document.querySelector('.barra').textContent)`), await n.js(`document.querySelector('.barra')?.textContent.slice(0,200)`));
    if (fotos) { fs.mkdirSync(fotos, { recursive: true }); await n.foto(path.join(fotos, `troca-${l}.png`)); }
    await comando('configurar_pagina'); await n.ate(`document.querySelector('.cabecalho-rodape input.centro')`);
    const campos = await n.js(`[...document.querySelectorAll('.cabecalho-rodape .faixa input')].map(i=>[i.value,i.clientWidth,i.scrollWidth])`);
    certo(`${l}: o rodapé de fábrica cabe no campo`, campos.some(([v]) => /\{pagina\}.*\{paginas\}/.test(v)) && campos.every(([, tem, pede]) => pede <= tem), campos);
    if (fotos) await n.foto(path.join(fotos, `pagina-${l}.png`));
    await n.js(`document.querySelector('.quadro .acoes button').click()`); await dorme(200);
  }
  const fim = await salvar();
  certo('o arquivo salvo tem a forma de sempre', ['m := 1234,5 [kg]', 'max(1,5; 2,25) =', 'media([1 | 2 | 4,5]) =', X + casas, 'curva: 1,5*x', 'curva: max(x; 2,5)', 'y_max: 5,5'].every((x) => fim?.replace(/ /g, '').includes(x.replace(/ /g, ''))), fim);
  await comando('idioma_zh'); await n.ate(`document.documentElement.lang.startsWith('zh')&&document.querySelectorAll('${REGIAO}').length===${LINHAS.length + 1}`, 30000); await calma();
  const zh = await salvar(); certo('salvo em chinês, o mesmo arquivo', zh !== null && conta(zh) === conta(fim), [zh, fim]);
} catch (e) { ruins++; console.log('PAROU', e.stack); if (fotos) await n.foto(path.join(fotos, 'parou.png')); } finally { await n.fim(); }
console.log(ruins ? `erradas ${ruins} de ${total}` : `todas as ${total} certas`);
process.exit(ruins ? 1 : 0);
