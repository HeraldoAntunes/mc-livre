// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Edge sem janela e motor local. Uso: node testes/apoio/tab-aluno-no-navegador.mjs [dist] [pt-BR,en,es,ru,zh]
// No campo livre o aluno escreve só o valor. A definição e o pedido de resultado ficam na folha.
// Cada linha começa de novo, sem unidade imposta pelo professor. CASOS=tb2,tb3 seleciona só esses dois.
import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const ano = 365 * 24 * 3600;
const casos = [
  ['tb0', '2 [ano⇥⏎', 2 * ano, 's'],
  ['tb1', '2 [ano⇥', 2 * ano, 's'],
  ['tb2', '2 [min⇥⏎', 120, 's'],
  ['tb3', '2 [min⇥]⏎', 120, 's'],
  ['tb4', '2 [kPa⇥⏎', 2000, 'Pa'],
  ['tb5', '2 [m/s⇥⏎', 2, 'm/s'],
  ['tb6', '2 [min▾⏎⏎', 120, 's'],
  // Fora de colchetes a primeira sugestão é a função min, com argumento por preencher.
  ['tb7', '2 min⇥⏎', null, 's'],
  ['tb8', '2 ano⇥⏎', 2 * ano, 's'],
  ['tl0', '2 [min⇥⏎', 120, 's'],
  ['tl1', '5 [min⇥⏎', 300, 's'],
  ['tl2', '2 [ano⇥⏎', 2 * ano, 's'],
  ['tl3', '90 [km/h⇥⏎', 90 * 1000 / 3600, 'm/s'],
  ['tl4', '3 [kPa⇥⏎', 3000, 'Pa'],
  ['tl5', '3 [kPa⇥+2 [kPa]⏎', 5000, 'Pa'],
  ['tl6', '2ⓟ⏎', 2 * ano, 's'],
  ['tl7', '2 [kg⇥⏎', 2, 'kg'],
  ['tl8', '2 [h⇥⏎', 7200, 's'],
  ['parcial', '2 [kP⇥⏎', 2000, 'Pa'],
];
const teclas = { '⇥': ['Tab', 9], '▾': ['ArrowDown', 40], '⏎': ['Enter', 13] };
const [dist = path.join(import.meta.dirname, '../../dist'), idiomas = 'pt-BR'] = process.argv.slice(2);
const selecionados = process.env.CASOS?.split(',') ?? casos.map(([id]) => id);
const provas = casos.filter(([id]) => selecionados.includes(id));
if (provas.length !== selecionados.length) throw new Error('Confira os identificadores em CASOS.');
const n = await comMotor(dist);
const campo = 'document.querySelector("[data-id=r1] .campo-livre math-field")';
async function abrir(idioma, unidade) {
  const folha = 'mc-livre 1\ntitulo: Tab\npapel: A4 retrato\nso_campos: sim\n' +
    '::: formula {id=r1 x=20 y=20 w=40 h=10}\nx := "falta preencher" * 1\ncampo: livre\n:::\n\n' +
    '::: formula {id=r2 x=20 y=65 w=40 h=10}\nx = [' + unidade + ']\n:::\n';
  n.caixa.comando = { caminho: 'tab.mcl', nome: 'tab.mcl' };
  await n.js('sessionStorage.setItem("idioma", ' + JSON.stringify(idioma) + ');sessionStorage.setItem("folha", ' + JSON.stringify(folha) + ');window.__aberta=false');
  await n.cdp('Page.reload');
  await n.ate('window.__aberta && window.__catalogo && ' + campo + ' && !!window.__conta');
  const p = await n.js('(()=>{const r=' + campo + '.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()');
  await n.clicar(...p, 2);
  await n.ate('document.activeElement === ' + campo);
}
async function paleta(idioma) {
  if (await n.js('!!document.querySelector(".abas [role=tab]")')) {
    await n.botao(({ "pt-BR": "Unidades", en: "Units", es: "Unidades", ru: "Единицы", zh: "单位" })[idioma], ".abas");
  }
  const grupo = '[data-grupo=unidades]';
  const clicar = async (seletor) => {
    const p = await n.ate('(()=>{const b=document.querySelector(' + JSON.stringify(seletor) + ');if(!b)return null;b.scrollIntoView({block:"nearest"});const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()');
    await n.clicar(...p);
  };
  if (await n.js('!!document.querySelector("[data-grupo=unidades] [aria-expanded=false]")')) await clicar(grupo + ' .titulo');
  await clicar(grupo + ' button[title*="365"]');
}
async function conferir(idioma, [id, entrada, esperado, unidade]) {
  await abrir(idioma, unidade);
  const layout = ['en', 'zh'].includes(idioma) ? 'americano' : 'abnt2';
  const ms = id.startsWith('tl') ? 450 : 60;
  let lista, aposTab;
  for (const ch of entrada) {
    if (ch === '⇥' || ch === '⏎' && entrada.includes('▾') && !lista)
      lista = await n.js('[...document.querySelectorAll(".auto li")].map(e=>[e.classList.contains("atual"), e.textContent.trim()])');
    if (ch === 'ⓟ') await paleta(idioma);
    else if (teclas[ch]) await n.especial(...teclas[ch]);
    else await n.digitar(layout, ch);
    if (ch === '⇥') aposTab = await n.js('(()=>{const m=' + campo + ';return {foco:m===document.activeElement,posicao:m.position,fim:m.lastOffset,latex:m.value}})()');
    await dorme(ms);
  }
  await dorme(500);
  await n.ate('!window.__pendentes && Date.now()-window.__hora>150');
  const r = await n.js('({...window.__conta, lingua:document.documentElement.lang, trava:document.querySelector(".trancada button")?.textContent.trim(), campo:' + campo + '?.value, tela:document.querySelector("[data-id=r2] .resultado math-field")?.value, aviso:document.querySelector("[data-id=r1] .nota-do-campo")?.textContent})');
  const tipo = lista?.find(([ativa]) => ativa)?.[1]?.[0];
  const saiu = !entrada.includes('[') || !aposTab || (aposTab.foco && aposTab.posicao === aposTab.fim);
  // As consultas têm resposta inteira. Só o separador de milhar muda conforme o idioma.
  const tela = r.tela?.replace(/\{[.,]\}|\\,|\s/g, '');
  const sufixo = unidade === 'm/s' ? '\\frac{\\mathrm{m}}{\\mathrm{s}}' : '\\mathrm{' + unidade + '}';
  const ok = saiu && !!r.trava && r.lingua === idioma && r.pedido === 'x:=' + r.campo && (esperado === null
    ? tipo === 'f' && r.valor === null && r.pedido.includes('placeholder') && !r.tela
    : (tipo === 'u' || id === 'tl6') && r.valor === String(esperado) && r.unidade === unidade && tela === esperado + sufixo && !r.aviso);
  console.log(JSON.stringify({ idioma, id, entrada, ms, esperado, unidadeEsperada: unidade, lista, aposTab, ...r, ok }));
  return ok;
}

let falhas = 0;
try {
  await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: '(' + function () {
    const t = window.__TAURI_INTERNALS__, base = t.invoke;
    window.__aberta = true;
    window.__pendentes = 0;
    t.invoke = async (c, a) => {
      if (c === 'idioma_da_tela') return sessionStorage.getItem('idioma');
      if (c === 'ler_arquivo') return new TextEncoder().encode(sessionStorage.getItem('folha')).buffer;
      if (c === 'calcular_latex') window.__pendentes++;
      const r = await base(c, a);
      if (c === 'listar_catalogo') window.__catalogo = true;
      if (c === 'calcular_latex') {
        const b = (r.resultado ?? r).blocos?.at(-1);
        window.__conta = { pedido: a.regioes[0]?.latex, valor: b?.valor, unidade: b?.unidade, erro: b?.erro };
        window.__hora = Date.now();
        window.__pendentes--;
      }
      return r;
    };
  }.toString() + ')()' });
  for (const idioma of idiomas.split(',')) for (const caso of provas) if (!await conferir(idioma, caso)) falhas++;
} finally {
  await n.fim();
}
process.exitCode = falhas ? 1 : 0;
