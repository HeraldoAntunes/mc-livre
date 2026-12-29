// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A segunda barra da unidade, digitada no Edge sem janela com o motor de verdade: o que se vê é o que se calcula, e o digitado dá o mesmo que o colado.
// Uso: node testes/apoio/barra-no-navegador.mjs [web/dist] [idiomas, com vírgula]. BARRA_SO=texto roda só os casos que o contêm.
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), idiomas = 'pt-BR,en'] = process.argv.slice(2);
// → seta para a direita, ⌫ Backspace, ÷ a barra do teclado numérico, ⁄ a do AltGr+Q. [digitado, o que se vê, a fórmula do motor ('' = não importa), o que se cola para comparar, valor esperado]
const U = (de, em) => `5[\\frac{${de}}{${em}}]=`, JKGK = U('J', 'kg\\cdotK');
const CASOS = [
  ['5 [J/kg/K]=', JKGK, '5 [J/(kg*K)] =', '5 [J/kg/K]='], ['5 [W/m/K]=', U('W', 'm\\cdotK'), '5 [W/(m*K)] =', '5 [W/m/K]='], ['5 [kg/m/s]=', U('kg', 'm\\cdots'), '5 [kg/(m*s)] =', '5 [kg/m/s]='],
  ['5 [m/s^2/K]=', U('m', 's^2\\cdotK'), '5 [m/(s^2*K)] =', '5 [m/s^2/K]='], ['5 [W/m^2/K]=', U('W', 'm^2\\cdotK'), '5 [W/(m^2*K)] =', '5 [W/m^2/K]='], ['5 [J/kg/K/s]=', U('J', 'kg\\cdotK\\cdots'), '5 [J/(kg*K*s)] =', '5 [J/kg/K/s]='],
  ['5 [J/(kg*K)]=', U('J', '(kg\\cdotK)'), '5 [J/(kg*K)] =', '5 [J/(kg*K)]='], ['5 [J/(kg*K)/s]=', U('J', '(kg\\cdotK)\\cdots'), '', '5 [J/(kg*K)/s]='], ['5 [J/(kg/K)]=', U('J', '(\\frac{kg}{K})'), '5 [J/(kg/K)] =', '5 [J/(kg/K)]='],
  ['5 [J/kg]=', U('J', 'kg'), '5 [J/kg] =', '5 [J/kg]='], ['5 [J/kg*K]=', JKGK, '5 [J/(kg*K)] =', '5 [J/kg*K]='], ['5 [m^1/2]=', '5[m^{\\frac12}]=', ''],
  ['5 [J/kg→/K]=', JKGK, '5 [J/(kg*K)] ='], ['5 [m/s^2→/K]=', U('m', 's^2\\cdotK'), '5 [m/(s^2*K)] ='], ['5 [m/s^2→→/K]=', U('m', 's^2\\cdotK'), '5 [m/(s^2*K)] ='], ['5 [N*m/s→/K]=', '5[N\\cdot\\frac{m}{s\\cdotK}]=', ''],
  ['5 [J/kg/⌫/K]=', JKGK, '5 [J/(kg*K)] ='], ['5 [J/kg/⌫]=', U('J', 'kg'), '5 [J/kg] ='], ['5 [m/s^2/⌫]=', U('m', 's^2'), '5 [m/s^2] ='], ['5 [J/kg/K⌫⌫*s]=', U('J', 'kg\\cdots'), '5 [J/(kg*s)] ='],
  ["5'J/kg/K→→=", JKGK, '5 [J/(kg*K)] ='], ['5 [J÷kg÷K]=', JKGK, '5 [J/(kg*K)] ='], ['5 [J⁄kg⁄K]=', JKGK, '5 [J/(kg*K)] ='],
  // Fora da unidade, após a seta, a fração inteira é o numerador. Sem a seta, o cursor continua no denominador.
  ['8/4→/2', '\\frac{\\frac84}{2}', ''], ['12/3→/2=', '\\frac{\\frac{12}{3}}{2}=', '(12 / 3) / 2 =', null, '2'],
  ['a/b→/c', '\\frac{\\frac{a}{b}}{c}', ''], ['24/3→/2→/4=', '\\frac{\\frac{\\frac{24}{3}}{2}}{4}=', '((24 / 3) / 2) / 4 =', null, '1'],
  ['8/4/2=', '\\frac{8}{\\frac{4}{2=}}', ''], ['a/b/c', '\\frac{a}{\\frac{b}{c}}', ''], ['[1;8/4/2]=', '[1;\\frac{8}{\\frac42}]=', ''], ['[1;a/b/c]', '[1;\\frac{a}{\\frac{b}{c}}]', ''], ['[8/4/2]', '[\\frac{8}{\\frac42}]', ''], ['v[i/j/k]', 'v_{[\\frac{i}{\\frac{j}{k}}]}', ''],
].filter(([t]) => t.includes(process.env.BARRA_SO ?? ''));
const limpo = (x) => (x ?? '').replace(/\\left|\\right(?!a)|\\[:;,! ]|\s/g, '').replaceAll('\\lbrack', '[').replaceAll('\\rbrack', ']');
const n = await comMotor(dist);
let total = 0, ruins = 0;
const prova = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const base=window.__TAURI_INTERNALS__.invoke;window.__fora=0;window.__TAURI_INTERNALS__.invoke=async(c,a)=>{
  if(c==='idioma_da_tela')return window.name||'pt-BR';if(c!=='calcular_latex')return base(c,a);window.__fora++;const r=await base(c,a);window.__fora--;window.__hora=Date.now();window.__r=(r.resultado??r).blocos;return r}})()` });
async function escrever(passos) {
  await n.cdp('Page.reload'); await dorme(700); n.limparMorta();
  const p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width&&[f.x+200,f.y+150]})()`);
  await n.clicar(...p); await dorme(200); await passos();
  await dorme(200);
  const tela = await n.js(`[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)?.value??null`);
  await dorme(500); await n.ate(`window.__r&&!window.__fora&&Date.now()-window.__hora>400`, 60000);
  const b = await n.js(`(()=>{const b=window.__r.at(-1)??{};return{formula:b.formula,valor:b.valor,unidade:b.unidade,erro:b.erro}})()`);
  return { tela, ...b };
}
const digitar = (texto, ms) => escrever(async () => {
  for (const [k, c] of [...texto].entries()) {
    if (c === '→') await n.especial('ArrowRight', 39); else if (c === '⌫') await n.especial('Backspace', 8);
    else if (c === '÷') await n.tecla('americano', 'NumpadDivide'); else if (c === '⁄') await n.tecla('abnt2', 'KeyQ', 2); else await n.digitar('americano', c);
    await dorme(k ? ms : ms && 500);
  }
});
const colar = (texto) => escrever(async () => { await n.digitar('americano', '1'); await dorme(500); await n.especial('Backspace', 8); await dorme(100); await n.colar(texto); });
try {
  for (const idioma of idiomas.split(',')) {
    await n.js(`window.name=${JSON.stringify(idioma)}`);
    for (const [texto, tela, formula, colado, valor = '5'] of CASOS) {
      const r = await digitar(texto, 25);
      prova(`${idioma} ${texto}`, limpo(r.tela) === (idioma === 'en' ? tela.replace(';', ',') : tela) && (!formula || r.formula === formula && r.valor === valor && !r.erro), r);
      if (!colado) continue;
      const c = await colar(colado);
      prova(`${idioma} ${texto} colado`, c.valor === '5' && c.valor === r.valor && c.unidade === r.unidade, c);
    }
    const r = await digitar('5 [J/kg/K]=', 0); // corrido, com a fórmula ainda abrindo
    prova(`${idioma} corrido`, limpo(r.tela) === JKGK && r.formula === '5 [J/(kg*K)] =', r);
  }
} finally { await n.fim(); }
console.log(`barra na unidade: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
