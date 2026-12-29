// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Digitar e salvar sem sair do campo, em cada campo que só entrega o texto ao perder o foco: o arquivo tem de levar o que se digitou, e o cursor fica onde
// estava. Também ao fechar a janela, ao abrir outra folha, ao imprimir e na imagem. No programa montado, com o motor de verdade. Edge sem janela.
// Uso: node testes/apoio/confirmar-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-confirmar-')), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 300)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const PIXEL = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
const base = { titulo: 'prova', regioes: [
  { id: 'g1', tipo: 'grafico', pagina: 1, x: 20, y: 40, w: 120, h: 80, conteudo: 'variavel: x\nde: 0\nate: 1\npontos: 5\ncurva: x' },
  { id: 's1', tipo: 'secao', pagina: 1, x: 20, y: 150, w: 170, h: 8, conteudo: 'Seção' },
  { id: 'i1', tipo: 'imagem', pagina: 1, x: 20, y: 170, w: 30, h: 30, conteudo: PIXEL },
  { id: 't1', tipo: 'texto', pagina: 1, x: 20, y: 215, w: 80, h: 10, conteudo: 'antes' }] };
const { texto: ARQUIVO, erro_arquivo } = await n.pedir({ salvar: base });
if (!ARQUIVO) { console.log('PAROU', erro_arquivo); await n.fim(); process.exit(1); }
const outro = path.join(pasta, 'outro.mcl'), meu = path.join(pasta, 'f.mcl'); fs.writeFileSync(meu, ARQUIVO); fs.writeFileSync(outro, ARQUIVO.replace('prova', 'outra'));

async function abrir() {
  await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); n.caixa.proximo = meu;
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__c=[];T.invoke=(c,a)=>{window.__c.push(c);return i(c,a)};window.print=()=>{window.__p=document.body.innerText+' '+[...document.querySelectorAll('.pagina input')].filter(e=>e.getClientRects().length).map(e=>e.value).join(' ')+' '+[...document.querySelectorAll('.pagina [data-latex]')].filter(e=>e.getClientRects().length).map(e=>e.dataset.latex+(e.childElementCount?'':' sem desenho')).join(' ')}})()`);
  await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id=g1] svg')`); await dorme(1500);
  n.caixa.gravado = {}; n.caixa.copias.length = 0;
}
const meio = (js) => n.js(`(()=>{const e=${js};if(!e)return null;e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return[r.x+Math.min(r.width/2,60),r.y+r.height/2]})()`);
const clicar = async (js, vezes = 1) => { await dorme(150); const p = await meio(js); if (!p) throw new Error('não achei ' + js); await n.clicar(...p, vezes); await dorme(500); };
const escrever = async (t) => { await tecla('a', 'KeyA', 65, 2); await n.cdp('Input.insertText', { text: t }); await dorme(300); };
const gravou = async () => { for (let k = 0; k < 40 && !Object.keys(n.caixa.gravado).length; k++) await dorme(200); return Object.values(n.caixa.gravado).at(-1) ?? ''; };
const noPainel = (k) => async () => { await clicar(`document.querySelector('[data-id=g1] svg')`, 2); await n.ate(`document.querySelector('.painel-grafico input')`); await clicar(k); };
const rotulo = (r, j = 0) => `[...document.querySelectorAll('.painel-grafico label')].filter(e=>e.textContent.trim().startsWith(${JSON.stringify(r)}))[${j}]?.querySelector('input')`;
const num = (k) => `document.querySelectorAll('.painel-grafico input.num')[${k}]`;
const faixa = (qual) => async () => { await clicar(`document.querySelector('.zona-faixa.${qual}')`, 2); await n.ate(`document.querySelector('.edicao-faixa')`); };

// nome, como chegar ao campo, o que digitar, o que o arquivo tem de levar
const TODOS = [
  ['gráfico, Título', noPainel(rotulo('Título')), 'Meu titulo 77', /titulo: Meu titulo 77/],
  ['gráfico, Rótulo de x', noPainel(rotulo('Rótulo')), 'eixo77', /rotulo_x: eixo77/],
  ['gráfico, Rótulo de y', noPainel(rotulo('Rótulo', 1)), 'altura77', /rotulo_y: altura77/],
  ['gráfico, x mín.', noPainel(num(0)), '0,25', /x_min: 0,25/], ['gráfico, x máx.', noPainel(num(1)), '0,75', /x_max: 0,75/],
  ['gráfico, y mín.', noPainel(num(2)), '-1,5', /y_min: -1,5/], ['gráfico, y máx.', noPainel(num(3)), '2,5', /y_max: 2,5/],
  ['gráfico, nome da curva', noPainel(`document.querySelector('.painel-grafico input.legenda')`), 'reta77', /nome: reta77/],
  ['gráfico, variável da curva', noPainel(`document.querySelector('.painel-grafico input.variavel')`), 'u', /curva: x\n\s*variavel: u/],
  ['cabeçalho', faixa('cabecalho'), 'cabeca77', /cabeca77/], ['rodapé', faixa('rodape'), 'pe77', /pe77/],
  ['título da seção', async () => { await clicar(`document.querySelector('[data-id=s1] .titulo')`, 2); await n.ate(`document.querySelector('[data-id=s1] input.titulo')`); }, 'Parte 77', /Parte 77/],
  ['legenda da imagem', async () => { await n.js(`(()=>{const c=document.querySelector('[data-id=i1] figcaption input');c.scrollIntoView({block:'center'});c.focus()})()`); await dorme(300); }, 'figura 77', /figura 77/],
  ['fórmula dentro do texto', async () => { await clicar(`document.querySelector('[data-id=t1] .texto')`, 2); await tecla('F', 'KeyF', 70, 10); await n.ate(`document.activeElement?.closest?.('.editor-formula')`); await dorme(400); }, 'a77', /a_?\{?77/],
  ['Configurar página, autor', async () => { await n.js(`(async()=>{const d=()=>new Promise(r=>setTimeout(r,80));for(const t of document.querySelectorAll('nav.menus .titulo')){t.click();await d();const b=document.querySelector('nav.menus [data-id="configurar_pagina"]');if(b){b.click();return true}t.click();await d()}return false})()`); await n.ate(`document.querySelector('[role=dialog] input[type=text]')`); await clicar(`[...document.querySelectorAll('[role=dialog] input[type=text]')].at(-1)`); }, 'Autor 77', /Autor 77/],
];
const escolhidos = process.argv[3]?.split(','), CAMPOS = TODOS.filter(([x]) => !escolhidos || escolhidos.some((y) => x.includes(y)));
const ativo = () => n.js(`(()=>{const a=document.activeElement;return a&&a!==document.body?(a.tagName+' '+a.className+' '+(a.value??a.textContent)):''})()`);

for (const [nome, chegar, t, tem] of CAMPOS) {
  try {
    await abrir(); await chegar(); await escrever(t); const antes = await ativo(); await tecla('s', 'KeyS', 83, 2); const a = await gravou(); await dorme(500);
    certo(`salvar: ${nome}`, tem.test(a), a ? a.slice(0, 260) : 'nada gravado'); const depois = await ativo(); certo(`o cursor fica: ${nome}`, !!antes && antes === depois, [antes, depois]);
    // sair do campo depois de salvar não pode deixar a folha "não salva": fechar não teria o que guardar
    n.caixa.copias.length = 0; await tecla('Escape', 'Escape', 27); await n.js(`document.activeElement?.blur()`); await dorme(1500); certo(`sair do campo já salvo não muda a folha: ${nome}`, !n.caixa.copias.length, n.caixa.copias.length);
  } catch (e) { certo(nome, false, e.message); }
}
// salvar no meio da frase: o espaço do fim continua no campo, com o cursor
for (const [nome, chegar] of CAMPOS.filter(([x]) => ['gráfico, Título', 'gráfico, Rótulo de x', 'gráfico, nome da curva', 'título da seção', 'legenda da imagem', 'cabeçalho', 'Configurar página, autor'].includes(x))) {
  try {
    await abrir(); await chegar(); await escrever('Viga '); await tecla('s', 'KeyS', 83, 2); await gravou(); await dorme(500); n.caixa.gravado = {}; await n.cdp('Input.insertText', { text: 'biapoiada' }); await dorme(200);
    await tecla('s', 'KeyS', 83, 2); const a = await gravou(); certo(`salvar no meio da frase: ${nome}`, /Viga[ \u00a0]biapoiada/.test(a), /.*biapoiada.*/.exec(a)?.[0]);
  } catch (e) { certo(`salvar no meio da frase: ${nome}`, false, e.message); }
}
// a última tecla e o Ctrl+S no mesmo instante
try {
  await abrir(); await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+125]})()`)); await n.digitar('abnt2', '2'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(600);
  n.caixa.gravado = {}; await Promise.all([n.cdp('Input.dispatchKeyEvent', { type: 'keyDown', key: '7', code: 'Digit7', windowsVirtualKeyCode: 55, text: '7' }), n.cdp('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 's', code: 'KeyS', windowsVirtualKeyCode: 83, modifiers: 2 })]); const a = await gravou(); certo('a tecla e o Ctrl+S juntos', /latex=27\}|\n27\n/.test(a), a.slice(-420));
} catch (e) { certo('a tecla e o Ctrl+S juntos', false, e.message); }
// a janela fechando, com o cursor no campo
for (const [nome, chegar, t, tem] of CAMPOS.filter(([x]) => ['gráfico, Título', 'cabeçalho', 'fórmula dentro do texto', 'legenda da imagem'].includes(x))) {
  try {
    await abrir(); await chegar(); await escrever(t); n.caixa.copias.length = 0; await n.js(`window.dispatchEvent(new Event('mclivre-fechar'))`); await n.ate(`window.__c.includes('sair')`);
    certo(`fechar guarda a cópia: ${nome}`, tem.test(n.caixa.copias.at(-1)?.texto ?? ''), n.caixa.copias.length);
  } catch (e) { certo(`fechar: ${nome}`, false, e.message); }
}
// faltou luz com o cursor no campo: três segundos sem digitar, e a cópia de recuperação já tem o texto
for (const [nome, chegar, t, tem] of CAMPOS.filter(([x]) => ['gráfico, Título', 'gráfico, x mín.', 'cabeçalho', 'fórmula dentro do texto'].includes(x))) {
  try {
    await abrir(); await chegar(); await escrever(t); const antes = await ativo(); for (let k = 0; k < 40 && !tem.test(n.caixa.copias.at(-1)?.texto ?? ''); k++) await dorme(250);
    certo(`a cópia sozinha, com o cursor no campo: ${nome}`, tem.test(n.caixa.copias.at(-1)?.texto ?? '') && !Object.keys(n.caixa.gravado).length && antes === await ativo(), [n.caixa.copias.length, await ativo()]);
  } catch (e) { certo(`cópia sozinha: ${nome}`, false, e.message); }
}
// outra folha: o programa pergunta antes. A impressão e a imagem levam o que está no campo
try {
  await abrir(); await TODOS[0][1](); await escrever('Meu titulo 77'); n.caixa.proximo = outro; await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[role=alertdialog]')`, 8000);
  certo('abrir outra folha pergunta antes', await n.js(`/não foram salvas/.test(document.querySelector('[role=alertdialog]')?.textContent??'')`));
  await abrir(); await TODOS[0][1](); await escrever('Meu titulo 77'); await tecla('p', 'KeyP', 80, 2); await n.ate(`window.__p`);
  certo('a impressão leva o título', await n.js(`/Meu titulo 77/.test(window.__p??'')`), await n.js(`(window.__p??'').slice(0,120)`));
  // com a folha como sai no papel (@media print), em cada campo ainda aberto
  for (const [nome, chegar, t, espera] of [...CAMPOS.filter(([x]) => ['gráfico, Título', 'cabeçalho', 'rodapé', 'título da seção', 'legenda da imagem', 'fórmula dentro do texto'].includes(x)).map(([a, b, c]) => [a, b, c, /77/]),
    ['rodapé de fábrica, com Z', async () => { await faixa('rodape')(); await tecla('End', 'End', 35); }, null, /página 1 de 1/]]) {
    await abrir(); if (nome.startsWith('rodapé de')) { await tecla('p', 'KeyP', 80, 2); await n.ate(`window.__p`); if (!/página 1 de 1/.test(await n.js(`window.__p`))) { console.log('sem o rodapé de fábrica nesta folha'); continue; } await n.js(`window.__p=''`); }
    await chegar(); if (t) await escrever(t); else await n.cdp('Input.insertText', { text: 'Z' });
    await n.cdp('Emulation.setEmulatedMedia', { media: 'print' }); await tecla('p', 'KeyP', 80, 2); await n.ate(`window.__p`); const saiu = await n.js(`window.__p??''`); await n.cdp('Emulation.setEmulatedMedia', { media: '' });
    certo(`no papel, com o cursor no campo: ${nome}`, espera.test(saiu) && !/sem desenho/.test(saiu), saiu.slice(-160));
  }
} catch (e) { certo('abrir e imprimir', false, e.message); }
await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true });
console.log(`confirmar: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
