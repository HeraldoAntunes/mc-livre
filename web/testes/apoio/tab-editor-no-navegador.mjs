// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Tab na fórmula dentro do texto. Edge sem janela, motor real.
// Uso: node testes/apoio/tab-editor-no-navegador.mjs [dist] [pt-BR,en,es,ru,zh]
import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), idiomas = 'pt-BR,en,es,ru,zh'] = process.argv.slice(2);
const ano = 365 * 24 * 3600;
// O quadro não abre a lista de sugestões da folha. Para tb6 a tb8 e tl6, usar o símbolo explícito como controle.
// Nas definições, reabrir o quadro com Ctrl+Shift+F para consultar o nome na fórmula seguinte.
const casos = [
  ['tb0', '2 [ano⇥=', 2 * ano, 's'],
  ['tb1', '2 [ano⇥', 2 * ano, 's'],
  ['tb2', '2 [min⇥=', 120, 's'],
  ['tb3', '2 [min⇥]=', 120, 's'],
  ['tb4', '2 [kPa⇥=', 2000, 'Pa'],
  ['tb5', '2 [m/s⇥=', 2, 'm/s'],
  ['tb6', '2 [min]=', 120, 's'],
  ['tb7', '2 [min]⇲=', 120, 's'],
  ['tb8', '2 [ano]⇲=', 2 * ano, 's'],
  ['tl0', '2 [min⇥=', 120, 's'],
  ['tl1', 'x:=5 [min⇥⏎x=', 300, 's'],
  ['tl2', '2 [ano⇥=', 2 * ano, 's'],
  ['tl3', 'v:=90 [km/h⇥⏎v=', 90 * 1000 / 3600, 'm/s'],
  ['tl4', '3 [kPa⇥', 3000, 'Pa'],
  ['tl5', 'p:=3 [kPa⇥+2 [kPa]⏎p=', 5000, 'Pa'],
  ['tl6', '2 [ano]=', 2 * ano, 's'],
  ['tl7', '2 [kg⇥=', 2, 'kg'],
  ['tl8', '2 [h⇥=', 7200, 's'],
];

const n = await comMotor(dist);
const quadro = 'document.querySelector(".editor-formula math-field")';
const cursor = () => n.js(`(()=>{const m=${quadro};return {latex:m?.value,fim:m?.lastOffset,selecao:m?.selection.ranges,foco:document.activeElement===m}})()`);
async function atalho(key, modifiers) {
  for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent',
    { type, key, code: 'Key' + key.toUpperCase(), windowsVirtualKeyCode: key.toUpperCase().charCodeAt(0), modifiers });
}
async function digitar(idioma, entrada, ms) {
  const layout = ['en', 'zh'].includes(idioma) ? 'americano' : 'abnt2';
  await n.ate('document.activeElement.matches(".texto[contenteditable]")');
  await atalho('F', 10);
  await n.ate(`document.activeElement===${quadro}`);
  let antes, depois;
  for (const tecla of entrada) {
    if (tecla === '⇥') {
      await dorme(ms);
      antes = await cursor();
      await n.especial('Tab', 9);
      depois = await cursor();
      await dorme(ms);
    } else if (tecla === '⇲') await n.especial('End', 35);
    else await n.digitar(layout, tecla);
  }
  await n.especial('Enter', 13);
  await n.ate('!document.querySelector(".editor-formula")');
  return { antes, depois };
}
async function conferir(idioma) {
  await n.js('window.name=' + JSON.stringify(idioma));
  await n.cdp('Page.reload');
  await dorme(650);
  await n.ate(`document.documentElement.lang===window.name && !!document.querySelector('.pagina')`);
  await atalho('t', 2);
  await n.ate('document.activeElement.matches(".texto[contenteditable]")');
  await n.digitar('abnt2', 'a ');
  const provas = [];
  for (const [id, teclas, valor, unidade] of casos) {
    const ms = id.startsWith('tl') ? 450 : 60; // espera logo antes e depois do Tab
    for (const entrada of teclas.split('⏎')) {
      const posicao = await digitar(idioma, entrada, ms);
      provas.push({ idioma, id, entrada, ms, valor, unidade, ...posicao });
    }
  }
  await n.ate('window.blocos?.length===' + provas.length);
  await dorme(250);
  const linhas = await n.js(`Array.from(document.querySelectorAll('.formula-em-linha'),(e,k)=>{
    const b=window.blocos[k];
    return {latex:e.dataset.latex,tela:e.querySelector('math-field')?.value,nota:e.querySelector('.nota')?.textContent,
      formula:b?.formula,numero:b?.numero,unidade:b?.unidade,erro:b?.erro,aviso:b?.aviso};
  })`);
  let falhas = 0;
  for (const [k, prova] of provas.entries()) {
    const { depois, entrada, valor, unidade } = prova, leitura = linhas[k];
    const saiu = !entrada.includes('⇥') || (depois?.foco && depois.selecao?.length === 1 && depois.selecao[0].every(x => x === depois.fim));
    // tb1 e tl4 não pedem o resultado. Conferir em separado a mesma escrita que o texto guardou.
    if (!entrada.includes('=') && leitura?.latex) {
      const r = await n.pedir({ regioes: [{ id: 't', x: 20, y: 20, pagina: 1, latex: leitura.latex + '=' }] });
      const b = r.resultado.blocos[0];
      leitura.consulta = { numero: b.numero, unidade: b.unidade, erro: b.erro };
    }
    const conta = leitura?.consulta ?? leitura;
    const tela = leitura?.tela?.split('=').at(-1)?.replace(/\{[.,]\}|\\,/g, '');
    const simbolo = unidade === 'm/s' ? '\\frac{\\mathrm{m}}{\\mathrm{s}}' : '\\mathrm{' + unidade + '}';
    const exibiu = !entrada.endsWith('=') || tela === valor + simbolo;
    const ok = saiu && exibiu && conta?.numero === valor && conta.unidade === unidade && !conta.erro && !leitura.erro && !leitura.nota;
    if (!ok) falhas++;
    console.log(JSON.stringify({ ...prova, leitura, ok }));
  }
  return falhas;
}

let falhas = 0;
try {
  await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{
    const t=window.__TAURI_INTERNALS__, original=t.invoke;
    t.invoke=async(c,a)=>{
      if(c==='idioma_da_tela')return window.name;
      const r=await original(c,a);
      if(c==='calcular_latex')window.blocos=(r.resultado??r).blocos;
      return r;
    }
  })()` });
  for (const idioma of idiomas.split(',')) falhas += await conferir(idioma);
} finally { await n.fim(); }
console.error('Fórmulas em linha com falha:', falhas);
if (falhas) process.exitCode = 1;
