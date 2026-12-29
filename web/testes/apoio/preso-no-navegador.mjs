// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A conta presa no expoente, embaixo da fração ou na raiz: a linha dá o valor certo, é recusada ou avisa; nunca outro número calado, faça-se o que se fizer depois com a linha. E sem aviso à toa. Programa montado, teclas e motor de
// verdade. ▸◂ setas, ⌫ apaga, ⇥ Tab, ⇤⇲ início e fim, ↶↷ desfazer e refazer, ⏎ termina a linha e volta a ela, «texto» cola. Uso: node testes/apoio/preso-no-navegador.mjs [web/dist] [avisa|calado|arquivo]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), parte = ''] = process.argv.slice(2), n = await comMotor(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 260)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__f=0;window.__h=Date.now();T.invoke=async(c,a)=>{if(c!=='calcular_latex')return i(c,a);window.__g=a.regioes;window.__f++;try{return await i(c,a)}finally{window.__f--;window.__h=Date.now()}}})()` });
const ESP = { '▸': ['ArrowRight', 39], '◂': ['ArrowLeft', 37], '⌫': ['Backspace', 8], '⇥': ['Tab', 9], '⌦': ['Delete', 46], '⇤': ['Home', 36], '⇲': ['End', 35] }, DEF = ['k:=4', 'L:=2', 'A:=[1;2|3;4]'];
const ctrl = async (k) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key: k, code: `Key${k.toUpperCase()}`, windowsVirtualKeyCode: k.toUpperCase().charCodeAt(0), modifiers: 2 }); await dorme(60); };
const EDITOR = `[...document.querySelectorAll('math-field')].find(m=>!m.readOnly&&m.hasFocus())`;
async function linha(t, x, y) {
  await n.clicar(x, y); let primeira = true;
  const partes = t.match(/«[^»]*»|./gu);
  for (const c of partes) {
    if (ESP[c]) { await n.especial(...ESP[c]); await dorme(15); }
    else if (c === '↶') await ctrl('z'); else if (c === '↷') await ctrl('y');
    else if (c === '⏎') { await n.especial('Enter', 13); await dorme(350); const p = await n.js(`(()=>{const e=document.elementFromPoint(${x + 12},${y})?.closest('.regiao')??[...document.querySelectorAll('.pagina .regiao')].at(-1),r=e.getBoundingClientRect();return[r.x+6,r.y+r.height/2]})()`); await n.clicar(...p, 2); await n.ate(`!!${EDITOR}`); await dorme(150); await n.especial('End', 35); await dorme(40); }
    else if (c.startsWith('«')) { await n.colar(c.slice(1, -1)); await dorme(80); }
    else if (c === '^') await n.digitar('abnt2', '^ '); else await n.digitar('abnt2', c);
    if (primeira) { await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(180); primeira = false; } else await dorme(5);
  }
  await dorme(60); await n.especial('Enter', 13); await dorme(250);
}
async function folha(linhas) {
  const saida = [];
  for (let i = 0; i < linhas.length; i += 6) {
    const lote = linhas.slice(i, i + 6); await n.cdp('Page.reload'); await dorme(800); n.limparMorta(); const p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await dorme(250);
    for (const [j, t] of [...DEF, ...lote].entries()) await linha(t, p[0] + 90, p[1] + 50 + j * 84);
    await n.ate(`window.__g?.length>=${DEF.length + lote.length}`); await dorme(500);
    await n.ate(`!window.__f&&Date.now()-window.__h>1200`, 60000); await dorme(150); // a conta terminou, e o programa já reescreveu a linha: abs(...) virou |...|
    const regioes = await n.js('window.__g'), r = (await n.pedir({ regioes, folha: {} })).resultado.blocos, notas = await n.js(`Object.fromEntries([...document.querySelectorAll('.pagina .regiao')].map(e=>[e.dataset.id,[...e.querySelectorAll('.nota')].map(x=>x.textContent.trim()).join(' | ')]))`);
    lote.forEach((t, j) => { const g = regioes[DEF.length + j], b = r[DEF.length + j]; saida.push({ t, f: g?.latex ?? g?.conteudo, num: b?.numero ?? null, unidade: b?.unidade, erro: b?.erro || b?.aviso || '', nota: notas[g?.id] ?? '' }); });
  }
  return saida;
}
// [o que se digita, o valor da conta escrita à mão]
const AVISA = [['(k^2+9)/5=', 5], ['(k^2+9)*2=', 50], ['sqrt(k^2+9)/2=', 2.5], ['(1/2+3)/7=', 0.5], ['(-k+sqrt(k^2+4*L*3))/(2*L)=', 0.5811388301], ['x:=(1+sqrt(k^2+9))/2', 3], ['ln( k ^ 2 + 9 ) / 2 =', Math.log(25) / 2], ['(k^2+9)^2=', 625], ['((k^2+9)/5+1)/2=', 3], ['(((k^2+9)))/5=', 5], ['1/(k^2+9)/2', null],
  ['2*(k^2+9)/5+1=', 11], ['|k^2-20|/2=', 2], ['A[1/2+1/2;1]*2=', 2], ['A*[2^3+1;1]=', null], ['max(1;k^2+9)/5=', 5], ['se(k>1;k^2+9;0)/5=', 5], ['f(x):=(x^2+9)/2', null], ['(k^2+9)/5↶↷=', 5], ['(k^2+9)↶↷/5=', 5], ['(k^2+9)⌫)/5=', 5], ['(k^2+9)/5⌫5=', 5], ['(k^2+«9»)/5=', 5], ['(k^2+9)⏎/5=', 5], ['k^2+9⏎/5=', null],
  ['(k^2+9)⇤2*⇲/5=', 10], ['(k^2+9)/5⇤y:=', 5], ['(k^2+9)*2 [m]=', 50], ['y:=2^3+1⇥*2', 18], ['(2^3+1)!=', null], ['(1/2+3)%=', 0.035], ['y:=12/3/2', 2], ['(12/3/2)/5=', 0.4], ['1/2 k⇥/3=', null],
  ['abs(k^2-20)=', 4], ['abs( k ^ 2 - 20 ) / 2 =', 2], ['abs(1/2-3)=', 2.5], ['root(8;1/2+2)=', 8 ** (1 / 2.5)], ['root( 8 ; 1 / 2 + 2 ) =', 8 ** (1 / 2.5)], ['(2^abs(k)+1)*3=', 51], ['(2^abs(k)+abs(L))*3=', 54], ['sum(j;1;3;j^2+1)=', 17], ['integral(x;x;0;1/2+1)=', 1.125], ['prod(j;1;3;j^2+1)=', 100], ['(1.234,5/2+3)*2=', 1240.5], ['(2^1.5+1)*2=', 2 * (2 ** 1.5 + 1)], ['(1/1.234,5+1)*2=', 2 * (1 / 1234.5 + 1)], ['(2^sen(0)+1)*2=', 4], ['(2^raiz(4)+1)*2=', 10], ['abs(k^2-20)⏎/2=', 2],
  ['(k^2+9)=⏎', 25], ['(k^2+9)=⏎⏎', 25], ['k^2+9⇲*2=', 34], ['[2^3+1|5]=', null], ['[1;2|1/2+3;4]=', null], ['[1|2^3+1]*2=', null], ['[2^3+1|1/2+3|abs(2^3-9)]=', null]];
const CALADO = ['(k^2▸+9)/5=', '1/(2+3)=', 'k^(2+9)=', '(k^(2+9))/5=', '(1/2▸+3)/7=', 'sqrt(9+16)/5=', 'sqrt((5-2)^2▸+(6-2)^2)/5=', '(k^2)/5=', '(1/2)/3=', '2*«(k^2+9)/5»=', '2*«k^(2+9)/5»=', '(k^2+9⌫⌫▸+9)/5=', '4 [m/s*kg]=', '4 [m^2▸/(s*kg)]=', 'A[1;1]*2=', 'max(1/2;1/3)/2=', '2*(3+4)/7=', 'e^(-k*2)▸/3=', '|k-9|/5=', '(k+1)/(k-1)=', 'k^2▸/2=', '1/2▸+1/3=', 'abs(k^2▸-20)/2=', 'root(8;(1/2▸+2))=', 'abs(k-9)=', '[2^3▸+1|5]=', '(k^2+9)=⏎⇤⌦⌦⌦⌦⌦⌦⌦⌦⌦(k^2▸+9)='];
const perto = (a, b) => a != null && b != null && Math.abs(a - b) <= 1e-7 * Math.max(1, Math.abs(b));
try {
  if (!parte || parte === 'unidade') {
    // D27. O aviso é da digitação, não do valor. Nem a fração nem a unidade desenhada mudam.
    const casos = [
      ['v:=36/3,6 [m/s]', '[m/s]', 10], ['D:=3/4 [in]', '[in]', 0.75 / 0.0254], ['T:=300/2 [K]', '[K]', 150],
      ['p:=1/2 [s]', '[s]', 0.5], ['d:=k/2 [m]', '[m]', 2], ['a:=sqrt 9 [m]', '[m]', 3],
      ['F:=10 [N]', '', 10], ['p:=F/2 [m^2]', '', 5], ['v:=100 [km]/2 [h]', '', 100000 / 7200],
      ['g:=10 [N]/2 [m^2]', '', 5], ['x:=36/(3,6 [m/s])', '', 10], ['w:=36/3,6▸ [m/s]', '', 10],
      ['b:=sqrt(9) [m]', '', 3], ['z:=«3/4 [in]»', '', 0.01905], ['y:=(36/3,6) [m/s]', '', 10],
      ['q:=12/2e3 [s]', '[s]', 0.006], ['r:=12/2E3 [s]', '[s]', 0.006], ['c:=sqrt 4e2 [m]', '[m]', 20],
      ['v:=12/2E-3 [s]', '[s]', 6000], ['t:=12/2*10^3▸ [s]', '[s]', 0.006], ['u:=12/2e3▸ [s]', '', 0.006],
    ];
    const esperadas = ['s/m', '1/m', '1/K', '1/s', '1/m', 'm^(1/2)', 'N', 'Pa', 'm/s', 'Pa', 's/m', 'm/s', 'm', 'm', 'm/s', '1/s', '1/s', 'm^(1/2)', '1/s', '1/s', 's'];
    for (const [i, r] of (await folha(casos.map(([t]) => t))).entries()) {
      const [, unidade, numero] = casos[i];
      certo(r.t, r.unidade === esperadas[i] && perto(r.num, numero) && !r.erro && (unidade ? r.nota.includes(unidade) && r.nota.includes('→') : !r.nota.includes('→')), r);
    }
  }
  if (!parte || parte === 'avisa') for (const r of await folha(AVISA.map((c) => c[0]))) { const v = AVISA.find((c) => c[0] === r.t)[1], avisou = /→/.test(r.nota); certo(`${r.t}: certo, recusa ou aviso`, perto(r.num, v) && !avisou || avisou || r.num === null && !!r.erro, [r.f, r.num, r.nota, r.erro]); }
  if (!parte || parte === 'calado') for (const r of await folha(CALADO)) certo(`${r.t}: sem aviso à toa`, !/→/.test(r.nota) && !r.erro, [r.f, r.num, r.nota, r.erro]);
  if (!parte || parte === 'arquivo') { // folha antiga, com a conta que hoje avisaria: abre, edita-se outra coisa, e nada se diz do que já estava lá
    const { texto } = await n.pedir({ salvar: { regioes: [{ id: 'r1', tipo: 'formula', conteudo: 'k:=4', x: 20, y: 20, w: 40, h: 10, pagina: 1 }, { id: 'r2', tipo: 'formula', conteudo: '\\left(k^{2+9}\\right)', x: 20, y: 45, w: 60, h: 10, pagina: 1 }] } });
    const fs = await import('node:fs'), os = await import('node:os'), pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-preso-')), arq = path.join(pasta, 'f.mcl'); fs.writeFileSync(arq, texto); n.caixa.proximo = arq;
    await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await dorme(300); await ctrl('o'); await n.ate(`document.querySelector('[data-id=r2]')`); await dorme(500);
    const p = await n.js(`(()=>{const r=document.querySelector('[data-id=r2]').getBoundingClientRect();return[r.x+20,r.y+r.height/2]})()`); await n.clicar(...p, 2); await n.ate(`!!${EDITOR}`); await dorme(200); await n.especial('End', 35); await n.digitar('abnt2', '/5='); await n.especial('Enter', 13); await dorme(900);
    const nota = await n.js(`[...document.querySelectorAll('[data-id=r2] .nota')].map(x=>x.textContent.trim()).join(' | ')`); certo('folha antiga: sem aviso do que já estava escrito', !/→/.test(nota), nota); fs.rmSync(pasta, { recursive: true, force: true });
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`conta presa${parte && `, ${parte}`}: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
