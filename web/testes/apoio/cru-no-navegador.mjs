// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A fórmula do arquivo que o motor não lê (src/folha/textoCru.ts): abrir e salvar sem mexer devolve o arquivo byte a byte, e corrigir no campo de letras calcula. E montar
// nenhum outro campo muda a folha: `amostra` abre e salva folhas de verdade. Edge sem janela, programa montado e motor de verdade. Não é da suíte rápida.
// Uso: node testes/apoio/cru-no-navegador.mjs [web/dist] [lista de arquivos .mcl]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-cru-'));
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
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; if (!ok || !nome.startsWith('amostra')) console.log(ok ? 'certo ' : 'ERRADO', nome, typeof r === 'string' ? r : JSON.stringify(r)); };
// a tela mede de novo a largura e a altura de cada região ao abrir, em toda folha: fora isso, o arquivo é o mesmo, byte a byte
const semMedidas = (x) => x?.replace(/^(::: \w+ \{[^}]*?) w=[\d.,]+ h=[\d.,]+/gm, '$1') ?? null;
const REGIOES = `document.querySelectorAll('[data-id]').length`;
/** O arquivo como o motor o grava, sem a tela no meio. */
const pelaMotor = async (texto) => { const a = await n.pedir({ abrir: texto }), folha = a.folha ?? a.resultado; if (!folha) return null; const s = await n.pedir({ salvar: folha }); return s.texto ?? s.resultado ?? null; };
async function abrirArquivo(texto, espera = 700) {
  await n.cdp('Page.reload'); await dorme(700); n.limparMorta();
  n.caixa.proximo = path.join(pasta, 'f.mcl'); n.caixa.gravado = {}; fs.writeFileSync(n.caixa.proximo, texto);
  await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(REGIOES); await dorme(espera);
  for (let k = 0; k < 60 && await n.js(`[...document.querySelectorAll('[data-id]')].some(c=>c.querySelector('input.texto-cru')&&!c.querySelector('.nota'))`); k++) await dorme(100); // a nota vem com o primeiro cálculo
}
async function salvar() {
  await tecla('s', 'KeyS', 83, 2);
  for (let k = 0; k < 60; k++) { await dorme(100); const [t] = Object.values(n.caixa.gravado); if (t !== undefined) { n.caixa.gravado = {}; return t; } }
  return null;
}
const como = (id) => n.js(`(()=>{const c=document.querySelector('[data-id=${id}]');return{letras:c?.querySelector('input.texto-cru')?.value??null,formulas:[...(c?.querySelectorAll('math-field')??[])].map(m=>m.value),nota:c?.querySelector('.nota')?.textContent??null}})()`);
/** Espera o texto virar fórmula com resultado, até 15 s: o motor pode estar ocupado. */
const virou = async (id) => { for (let k = 0; k < 75; k++) { await dorme(200); const r = await como(id); if (r.letras === null && r.formulas.length > 1) break; } await dorme(300); };
const centro = (id) => n.js(`(()=>{const c=document.querySelector('[data-id=${id}] .linha-formula').getBoundingClientRect();return[c.x+Math.min(30,c.width/2),c.y+c.height/2]})()`);
const F = (id, y, t) => `::: formula {id=${id} x=20 y=${y} w=90 h=10}\n${t}\n:::\n\n`;
const TEXTOS = ['3*x^2 + 2x =', '2*x + 3y =', '5*(x + 1)(x - 1) =', 'sen(30°) + 2x =', '3! + 2x =', '1… 5x =', '5 € + 2x =', 'a \\ {b} "c" $ # & % ~ _ 2 3 =', 'Área média := 2x ção', '2x^10 ='];
try {
  const inteiro = 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + F('r0', 15, 'x := 2') + TEXTOS.map((t, k) => F(`t${k}`, 30 + 14 * k, t)).join('');
  const oficial = await pelaMotor(inteiro); certo('o motor devolve os textos', TEXTOS.filter((t) => !oficial.includes('\n' + t + '\n')), TEXTOS.every((t) => oficial.includes('\n' + t + '\n')));
  await abrirArquivo(oficial, 1500); for (const [k, t] of TEXTOS.entries()) { const r = await como(`t${k}`); certo(`aparece ${t}`, r, r.letras === t && !r.formulas.length && !!r.nota); }
  let g = await salvar(); certo('abrir e salvar sem mexer: byte a byte', semMedidas(g) === semMedidas(oficial) ? 'igual' : g, semMedidas(g) === semMedidas(oficial));
  // entrar no campo e sair sem mudar
  await n.clicar(...await centro('t0'), 2); await dorme(300); await enter(); await dorme(500); g = await salvar(); certo('entrar e sair sem mudar', semMedidas(g) === semMedidas(oficial) ? 'igual' : g, g === null || semMedidas(g) === semMedidas(oficial));
  // corrigir, Desfazer e Refazer
  await n.clicar(...await centro('t0'), 2); await dorme(300); await tecla('Home', 'Home', 36); for (let k = 0; k < 9; k++) await tecla('ArrowRight', 'ArrowRight', 39); await n.cdp('Input.insertText', { text: '*' }); await enter(); await virou('t0');
  let r = await como('t0'); certo('corrigir calcula, e vira fórmula', r, r.letras === null && r.formulas.at(-1) === '16' && !r.nota);
  g = await salvar(); certo('e o arquivo guarda a fórmula', g?.includes('\n3 * x^2 + 2 * x =\n') ? 'guardou' : g, !!g?.includes('\n3 * x^2 + 2 * x =\n') && TEXTOS.slice(1).every((t) => g.includes('\n' + t + '\n')));
  await menu('Desfazer'); for (let k = 0; k < 75 && !(await como('t0')).nota; k++) await dorme(200); r = await como('t0'); certo('Desfazer volta ao texto', r, r.letras === TEXTOS[0] && !!r.nota); g = await salvar(); certo('e ao arquivo de antes', semMedidas(g) === semMedidas(oficial) ? 'igual' : g, semMedidas(g) === semMedidas(oficial));
  await menu('Refazer'); await virou('t0'); r = await como('t0'); certo('Refazer volta à fórmula', r, r.letras === null && r.formulas.at(-1) === '16');
  // apagar tudo tira a região
  await n.clicar(...await centro('t9'), 2); await dorme(300); await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await esc(); await dorme(500); await n.clicar(700, 700); await dorme(500);
  certo('apagado o texto, a região sai', await n.js(`!!document.querySelector('[data-id=t9]')`), !(await n.js(`!!document.querySelector('[data-id=t9]')`)));
  // copiar e colar a região
  await abrirArquivo(await pelaMotor('mc-livre 1\ntitulo: p\npapel: A4 retrato\n\n' + F('r0', 15, 'x := 2') + F('t0', 40, TEXTOS[7])), 1200);
  await n.clicar(...await centro('t0'), 1); await dorme(300); await tecla('c', 'KeyC', 67, 2); await dorme(300); await tecla('v', 'KeyV', 86, 2); await dorme(200); await n.colar(''); await dorme(900);
  g = await salvar(); certo('copiar e colar repete o texto', g, (g?.split('\n' + TEXTOS[7] + '\n').length ?? 0) === 3);
  // folha trancada
  const trancada = await pelaMotor('mc-livre 1\ntitulo: p\npapel: A4 retrato\nso_campos: sim\n\n' + F('r0', 15, 'x := 2') + F('t0', 40, TEXTOS[0]));
  await abrirArquivo(trancada, 1200); await n.clicar(...await centro('t0'), 2); await dorme(300); await n.cdp('Input.insertText', { text: 'zz' }); await dorme(300); r = await como('t0'); certo('trancada não deixa mexer', r, r.letras === TEXTOS[0]);
  g = await salvar(); certo('trancada, salvar é igual', semMedidas(g) === semMedidas(trancada) ? 'igual' : g, g === null || semMedidas(g) === semMedidas(trancada));
  // folhas de verdade: a tela no meio não muda nada
  let iguais = 0, sem = 0; const lista = process.argv[3] ? fs.readFileSync(process.argv[3], 'utf8').split(/\r?\n/).filter(Boolean) : [];
  for (const arq of lista) {
    const texto = fs.readFileSync(arq, 'utf8').replace(/^\ufeff/, ''); const motor = await pelaMotor(texto); if (motor === null) { sem++; continue; }
    try { await abrirArquivo(texto, 900); const s = await salvar(); if (s === null) sem++; else { const a_ = semMedidas(s), b_ = semMedidas(motor); iguais += a_ === b_; certo(`amostra ${arq}`, a_ === b_ ? '' : { primeira: b_.split('\n').map((l, k) => [l, a_.split('\n')[k]]).find(([a, b]) => a !== b) }, a_ === b_); } } catch (e) { certo(`amostra ${arq}: não abriu`, e.message, false); }
  }
  if (lista.length) console.log(`amostra: ${iguais} iguais de ${lista.length}, ${sem} sem gravação (só leitura)`);
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await n.fim(); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`texto que o motor não lê: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
