// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Prova do teclado no Edge sem janela, com o programa montado e eventos confiáveis: a mesma fórmula, em cada teclado e em cada velocidade, tem de
// dar o mesmo que no americano devagar. Não é da suíte rápida. Uso: node testes/apoio/teclado-no-navegador.mjs [web/dist] [repetições] [teclados, com vírgula]
import path from 'node:path';
import { navegador, dorme, LAYOUTS } from './navegador.mjs';

// ---- a prova ----
const dist = process.argv[2] ?? path.join(import.meta.dirname, '../../dist'), vezes = Number(process.argv[3] ?? 2);
const CASOS = ['2^3+4=', '2^ 3+4=', 'a/b+1=', '[1;2;3]=', '12*(3+4)/5=', '3 [m]+4 [m]=', 'x:2,5', 'v?', 'a_1:3', '"a^o~"=', '5!=', '200*(1+8%)=', '1.000=', '1.234,56=', '1.234.567=', '2.5=', '1,234.56=', '2^a=', 'x^E=', '3^o', '(1+2)^i=', '[m]^u', 'a_1^e'].filter((t) => !process.env.TECLADO_SO || process.env.TECLADO_SO.split(',').includes(t));
// digitado corrido, sem a seta: com um termo só o = sai do grupo; com conta dentro ele fica lá, e o motor recusa e lembra a seta. O esperado é escrito à mão
const ESCRITOS = [['2^3=', '2^3='], ['1/2=', '\\frac12='], ['e^2=', 'e^2='], ['5^-1=', '5^{-1}='], ['2^3+1=', '2^{3+1=}'], ['1/2+1=', '\\frac{1}{2+1=}'], ['x^2/2=', 'x^{\\frac{2}{2=}}'], ['x^2<4', 'x^2<4'], ['1/2->', '\\frac12\\to']];
const teclados = process.argv[4]?.split(',') ?? Object.keys(LAYOUTS);
const n = await navegador(dist);
let ruins = 0, total = 0;
const roda = async (lay, texto, ms, modo, devagar) => {
  await n.cdp('Page.reload');
  await dorme(1000);
  n.limparMorta();
  const p = await n.js(`(async()=>{for(let i=0;i<400;i++){const f=document.querySelector('.pagina,.folha')?.getBoundingClientRect();if(f?.width)return[f.x,f.y];await new Promise(r=>setTimeout(r,60))}})()`);
  for (const type of ['mousePressed', 'mouseReleased']) await n.cdp('Input.dispatchMouseEvent', { type, x: p[0] + 200, y: p[1] + 150, button: 'left', clickCount: 1 });
  if (devagar) { await n.digitar(lay, texto[0], modo); await dorme(500); texto = texto.slice(1); }
  if (ms) for (const c of texto) { await n.digitar(lay, c, modo); await dorme(ms); } else await n.digitar(lay, texto, modo);
  await dorme(600);
  return n.js(`[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)?.value??null`);
};
try {
  await dorme(2000);
  for (const t of CASOS) {
    const semMorta = t.replace('^ ', '^'), certo = await roda('americano', semMorta, 60, 'crua', true);
    for (const lay of teclados) for (const modo of t.includes('^') ? ['crua', 'composta'] : ['crua']) for (const [ms, devagar] of [[60, true], [0], [5], [20], [80]]) {
      for (let k = 0; k < (devagar ? 1 : vezes); k++) {
        const v = await roda(lay, ['americano'].includes(lay) ? semMorta : t, ms, modo, devagar);
        total++;
        if (v !== certo) { ruins++; console.log('DIFERENTE', lay, modo, devagar ? 'aberto' : `${ms} ms`, t, 'esperado', certo, 'obtido', v); }
      }
    }
  }
  for (const [t, certo] of ESCRITOS.filter(([t]) => !process.env.TECLADO_SO || process.env.TECLADO_SO.split(',').includes(t))) for (const lay of teclados) for (const ms of [5, 60]) {
    const v = await roda(lay, t, ms, 'crua', true);
    total++;
    if (v?.replaceAll('\\:', '') !== certo) { ruins++; console.log('DIFERENTE do escrito à mão', lay, `${ms} ms`, t, 'esperado', certo, 'obtido', v); }
  }
} finally { await n.fim(); }
console.log(`teclado: ${total} provas, ${ruins} diferentes`);
process.exit(ruins ? 1 : 0);
