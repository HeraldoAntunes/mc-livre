// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
// Tab não pode mudar uma unidade válida de escala. Edge sem janela e motor real.
// Uso: node testes/apoio/tab-escala-no-navegador.mjs [dist] [pt-BR]
import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), idioma = 'pt-BR'] = process.argv.slice(2);
const n = await comMotor(dist), layout = ['en','zh'].includes(idioma) ? 'americano' : 'abnt2';
const validas = 'mPa mW mN mJ mHz mΩ MV MA Mg Mm ML Ms mS MS nS pA Mbar cV kH ps MH GH l'.split(' ');
const invalidas = 'PF PA KPa KW KN Kg Km KHz KWh KΩ gHz Nm mw mpa mhz'.split(' ');
const casos = [...validas.map(u => [u,u]), ...invalidas.map(s => [s,s]), ['Pa◂◂k','kPa']];
const consultar = async latex => (await n.pedir({regioes:[{id:'x', x:20, y:20, latex}],folha:{}})).resultado.blocos[0];
let total = 0, falhas = 0;
try {
  await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: "(()=>{const t=window.__TAURI_INTERNALS__,orig=t.invoke;t.invoke=(c,a)=>c==='idioma_da_tela'?" + JSON.stringify(idioma) + ":orig(c,a)})()" });
  for (const pausa of [0,450]) for (const dentro of [true,false]) {
    const lote = dentro ? casos : validas.map(u => [u,u]);
    for (let i=0; i<lote.length; i+=6) {
      await n.cdp('Page.reload'); await dorme(800); n.limparMorta();
      const [x,y] = await n.ate("(()=>{const r=document.querySelector('.pagina')?.getBoundingClientRect();return r?.width?[r.x+90,r.y+80]:null})()");
      await dorme(400);
      for (const [k,[digitada, esperada]] of lote.slice(i,i+6).entries()) {
        const valor = digitada.includes('◂') ? '3' : '1';
        await n.clicar(x,y+k*82);
        await n.digitar(layout, valor);
        await n.ate("document.activeElement?.tagName==='MATH-FIELD'");
        await dorme(140);
        for (const c of (dentro ? ' [' : ' ') + digitada) {
          if (c === '◂') await n.especial('ArrowLeft',37);
          else if (c === 'Ω') await n.cdp('Input.insertText',{ text:c });
          else await n.digitar(layout,c);
        }
        await dorme(pausa);
        await n.especial('Tab',9); await dorme(60);
        await n.digitar(layout,'='); await n.especial('Enter',13); await dorme(225);
        const latex = await n.js("document.querySelectorAll('.pagina .regiao[data-id]')[" + k + "]?.querySelector('math-field')?.value");
        const ref = await consultar(valor+'\\left\\lbrack '+esperada+'\\right\\rbrack=');
        const r = latex && await consultar(latex);
        // A escolha automática não corrige a caixa nem transforma Nm em nm.
        // Fora dos colchetes a tecla conserva a prioridade antiga da função ln.
        const ok = !dentro && digitada === 'l' ? !r?.valor && (latex?.includes('\\ln') || !pausa && !latex?.includes('lbrack'))
          : invalidas.includes(digitada)
          ? !ref.valor && r && !r.valor && !!(r.erro || r.aviso)
          : ref.valor && r && r.numero === ref.numero && r.unidade === ref.unidade && !r.erro;
        total++;
        if (!ok) { falhas++; console.error({pausa,dentro,digitada,esperada,latex,valor:r?.numero,unidade:r?.unidade,quer:ref.numero,em:ref.unidade}); }
      }
    }
  }
} catch(e) { falhas++; console.error(e); }
finally { await Promise.race([n.fim(),dorme(4000)]); }
console.log({total,falhas});
process.exit(falhas ? 1 : 0);
