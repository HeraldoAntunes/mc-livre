// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Folha com o motor real no Edge sem janela. D29. Uso: node testes/apoio/tab-unidade-no-navegador.mjs [dist] [pt-BR,en,es,ru,zh]
import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';
import assert from 'node:assert/strict';

const [dist = path.join(import.meta.dirname, '../../dist'), idiomas = 'pt-BR,en,es,ru,zh'] = process.argv.slice(2);
const n = await comMotor(dist);
const casos = [
  ['ano', '2 [ano⇥=', 63072000, 's'], ['minuto', '2 [min⇥]=', 120, 's'], ['pressionar', '2 [kPa⇥=', 2000, 'Pa'],
  ['composta', '90 [km/h⇥=', 25, 'm/s'], ['soma', '3 [kPa⇥+2 [kPa]=', 5000, 'Pa'],
  ['sem lista', '2 [ano⎋⇥=', 63072000, 's'], ['sem lista composta', '2 [m/s⎋⇥=', 2, 'm/s'],
  ['clique', '3 [kP☞=', 3000, 'Pa'], ['seta e Enter', '2 [min▾⏎=', 120, 's'],
  ['fora', '3 kPa⇥=', 3000, 'Pa'], ['destino', '1 [m]= [cm⇥', 100, 'cm'],
  ['meio', '3 [kPa◂◂⇥=', 3000, 'Pa'], ['massa', '2 [kg⇥=', 2, 'kg'], ['hora', '2 [h⇥=', 7200, 's'],
];
const teclas = { '⇥': ['Tab', 9], '⎋': ['Escape', 27], '▾': ['ArrowDown', 40], '⏎': ['Enter', 13], '◂': ['ArrowLeft', 37] };
let total = 0, falhas = 0;
try {
  await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: "(()=>{const t=window.__TAURI_INTERNALS__,original=t.invoke;t.invoke=async(c,a)=>{if(c==='idioma_da_tela')return window.name||'pt-BR';if(c==='calcular_latex')window.pedido=a;return original(c,a)}})()" });
  for (const idioma of idiomas.split(',')) {
    await n.js('window.name=' + JSON.stringify(idioma));
    const layout = ['en','zh'].includes(idioma) ? 'americano' : 'abnt2';
    for (let i = 0; i < casos.length; i += 5) {
      await n.cdp('Page.reload'); await dorme(850); n.limparMorta();
      const [x, y] = await n.ate("(()=>{const r=document.querySelector('.pagina')?.getBoundingClientRect();return r?.width?[r.x+90,r.y+95]:null})()");
      await dorme(350);
      for (const [k, [nome, entrada, numero, unidade]] of casos.slice(i, i + 5).entries()) {
        await n.clicar(x, y + 92*k);
        for (const [pos, c] of [...entrada].entries()) {
          if (c === '☞') {
            const xy = await n.ate("(()=>{const b=[...document.querySelectorAll('.auto li')].find(x=>x.querySelector('.nome')?.textContent==='kPa');if(!b)return null;const r=b.getBoundingClientRect();return [r.left+8,r.top+5]})()");
            await n.clicar(...xy);
          } else if (c === '⎋') {
            // Se o catálogo ainda não chegou, Esc encerraria a própria edição.
            if (await n.js("!!document.querySelector('.auto')")) await n.especial(...teclas[c]);
            await n.ate("document.activeElement?.tagName==='MATH-FIELD' && !document.querySelector('.auto')");
          } else if (teclas[c]) await n.especial(...teclas[c]);
          else await n.digitar(layout, c);
          await dorme(pos ? 85 : 350);
        }
        await n.especial('Enter', 13);
        await dorme(450);
        await n.ate('window.pedido?.regioes.length>=' + (k+1));
        const pedido = await n.js('window.pedido');
        const b = (await n.pedir(pedido)).resultado.blocos[k];
        total++;
        try {
          assert.equal(b.numero, numero);
          assert.equal(b.unidade, unidade);
          assert.ok(!b.erro && !b.aviso);
        } catch { falhas++; console.error(idioma, nome, pedido.regioes[k], b.numero, b.unidade, b.erro, b.aviso); }
      }
    }
  }
} catch (e) { falhas++; console.error(e); }
finally { await Promise.race([n.fim(), dorme(4500)]); }
console.log({total, falhas});
process.exit(falhas ? 1 : 0);
