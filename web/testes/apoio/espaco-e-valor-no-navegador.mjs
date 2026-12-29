// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A mesma conta, digitada sem espaço e com espaço em volta de cada sinal, dá o mesmo valor, ou é recusada ou avisa que a conta ficou presa (o espaço não sai do expoente nem da fração); e algarismo, espaço, algarismo é recusado, com a mensagem, antes e depois de salvar e reabrir. Programa
// montado, teclas de verdade e motor de verdade. `▸` é a seta para a direita, usada só na escrita sem espaço. Uso: node testes/apoio/espaco-e-valor-no-navegador.mjs [web/dist] [contas|recusas|arquivo|língua...]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), parte = '', soEste = ''] = process.argv.slice(2), roda = (p) => !parte || parte === p;
const n = await comMotor(dist); let ruins = 0, total = 0, recusadas = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 330)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const b=window.__TAURI_INTERNALS__.invoke;window.__TAURI_INTERNALS__.invoke=async(c,a)=>{if(c==='idioma_da_tela')return sessionStorage.lingua||'pt-BR';if(c!=='calcular_latex')return b(c,a);window.__f=(window.__f??0)+1;try{const r=await b(c,a);window.__r={ids:a.regioes.map(g=>[g.id,g.latex??g.conteudo]),blocos:r.resultado?.blocos};return r}finally{window.__f--;window.__h=Date.now()}}})()` });
const LAY = { en: 'americano', zh: 'americano' };
/** Digita as linhas, uma embaixo da outra, e devolve o valor, o motivo e o que se lê na tela de cada uma. */
async function folha(linhas, lingua = 'pt-BR', colunas = 2) {
  const lay = LAY[lingua] ?? 'abnt2';
  await n.js(`sessionStorage.lingua=${JSON.stringify(lingua)}`); await n.cdp('Page.reload'); await dorme(700); n.limparMorta();
  const p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await dorme(250);
  const seta = async () => { await n.especial('ArrowRight', 39); await dorme(20); };
  for (const [k, linha] of linhas.entries()) {
    await n.clicar(p[0] + (k % colunas ? 480 : 90), p[1] + 90 + Math.floor(k / colunas) * 72);
    let primeira = true;
    for (const c of linha) { if (c === '▸') await seta(); else await n.digitar(lay, c === '^' && lay === 'abnt2' ? '^ ' : c); if (primeira) { await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(140); primeira = false; } else await dorme(4); }
    await dorme(40); await n.especial('Enter', 13); await dorme(60);
  }
  // a resposta tem de ser a da folha que está na tela: todas as linhas nela, nenhuma conta por voltar e nada novo há 900 ms. Se a espera se esgota, a prova para e diz o que havia na tela: antes, seguia com a resposta de uma folha pela metade
  await n.js('document.activeElement?.blur?.()'); await dorme(500);
  await n.ate(`window.__r?.blocos?.length>=${linhas.length}&&document.querySelectorAll('.pagina .regiao[data-id]').length===${linhas.length}&&!window.__f&&Date.now()-window.__h>900`, 60000);
  return n.js(`(()=>{const r=window.__r;return [...document.querySelectorAll('.pagina .regiao')].map(e=>{const id=e.dataset.id??e.id,b=r.blocos.find(b=>b.id===id)??{};return{id,latex:r.ids.find(i=>i[0]===id)?.[1],valor:b.valor??null,unidade:b.unidade??null,erro:b.erro??null,nota:[...e.querySelectorAll('.nota')].map(x=>x.textContent.trim()).join(' | ')}})})()`);
}
// [sem espaço, com espaço em volta de cada sinal, o valor]
const CONTAS = [
  ['1/2=', '1 / 2 =', '0,5'], ['1/2▸+1/3=', '1 / 2 + 1 / 3 =', '0,8333333333'], ['x/2=', 'x / 2 =', '4'], ['(x+1)/2=', '( x + 1 ) / 2 =', '4,5'], ['3/4▸*2=', '3 / 4 * 2 =', '1,5'],
  ['2^3=', '2 ^ 3 =', '8'], ['2^3▸+1=', '2 ^ 3 + 1 =', '9'], ['x^2▸/4=', 'x ^ 2 / 4 =', '16'], ['x^2▸+2*x+1=', 'x ^ 2 + 2 * x + 1 =', '81'], ['2^(1+2)=', '2 ^ ( 1 + 2 ) =', '8'], ['10^-3=', '10 ^ - 3 =', '0,001'],
  ['3*10^-3▸*2=', '3 * 10 ^ - 3 * 2 =', '0,006'], ['2^-1▸+1=', '2 ^ - 1 + 1 =', '1,5'],
  ['sqrt(9+16)=', 'sqrt( 9 + 16 ) =', '5'], ['sqrt(4*9)=', 'sqrt( 4 * 9 ) =', '6'], ['sqrt(3^2▸+4^2)=', 'sqrt( 3 ^ 2 + 4 ^ 2 ) =', '5'], ['sqrt(9/4)+1=', 'sqrt( 9 / 4 ) + 1 =', '2,5'], ['2*sqrt(9)+1=', '2 * sqrt( 9 ) + 1 =', '7'],
  ['sqrt((5-2)^2▸+(6-2)^2)=', 'sqrt( ( 5 - 2 ) ^ 2 + ( 6 - 2 ) ^ 2 ) =', '5'], ['sqrt((1+3)*4)=', 'sqrt( ( 1 + 3 ) * 4 ) =', '4'], ['sqrt((3+1)/4)+1=', 'sqrt( ( 3 + 1 ) / 4 ) + 1 =', '2'], ['sqrt(((2)))+sqrt(sqrt(16))=', 'sqrt( ( ( 2 ) ) ) + sqrt( sqrt( 16 ) ) =', '3,414213562'],
  ['1/sqrt(4)=', '1 / sqrt( 4 ) =', '0,5'], ['1/(2+3)=', '1 / ( 2 + 3 ) =', '0,2'], ['abs(2-5)=', 'abs( 2 - 5 ) =', '3'], ['1/abs(2-4)▸+1=', '1 / abs( 2 - 4 ) + 1 =', '1,5'], ['|2-5|+1=', '| 2 - 5 | + 1 =', '4'], ['1/|2-4|▸+1=', '1 / | 2 - 4 | + 1 =', '1,5'],
  ['root(27;3)=', 'root( 27 ; 3 ) =', '3'], ['max(1;5;2)=', 'max( 1 ; 5 ; 2 ) =', '5'], ['5!=', '5 ! =', '120'], ['x>3=', 'x > 3 =', '1'], ['x<=8=', 'x <= 8 =', '1'], ['se(x>3;1;0)=', 'se( x > 3 ; 1 ; 0 ) =', '1'],
  ['100[km]/2[h]=', '100 [km] / 2 [h] =', null], ['6[m]/2=', '6 [m] / 2 =', null], ['3[N*m]=', '3 [N * m] =', null], ['v_1*2=', 'v _ 1 * 2 =', '6'], ['v_1▸/3=', 'v _ 1 / 3 =', '1'], ['(1+2)*3-4/2=', '( 1 + 2 ) * 3 - 4 / 2 =', '7'],
  ['-x^2=', '- x ^ 2 =', '-64'], ['2*x/4=', '2 * x / 4 =', '4'], ['e^(2-2)=', 'e ^ ( 2 - 2 ) =', '1'], ['(3+1)/(1+1)=', '( 3 + 1 ) / ( 1 + 1 ) =', '2'], ['50%*2=', '50 % * 2 =', '1'], ['1,5*2=', '1,5 * 2 =', '3'],
];
// digitado, o número que a mensagem ensina (null: qualquer recusa que não dê número)
const RECUSAS = [['5/1 000=', '1000'], ['250/1 000=', '1000'], ['1/2 500=', '2500'], ['(1+0,01)^1 200=', '1200'], ['x/1 000 +1=', '1000'], ['1 000=', '1000'], ['1 000+2=', '1000'], ['1 234 567,89=', '1234567,89'], ['12 500*2=', '12500'],
  ['sqrt(10 000)=', '10000'], ['1 000/5=', '1000'], ['2 3=', '2*3'], ['2 3^2=', '2*3'], ['6 3/2=', '6*3'], ['x^2 3=', '*3'], ['1/x 3=', ' *3'], ['v_1 5=', '*5'], ['max(1 000;2)=', '1000'], ['(1 000)=', '1000'], ['y:=1 000', '1000'], ['2 000 [m]=', '2000'], ['x>1 000=', '1000'], ['0,5 3=', '3'], ['1  000=', '1000']];
const DEFINE = ['x:=8', 'v_1:=3'], lotes = (l, k) => Array.from({ length: Math.ceil(l.length / k) }, (_, i) => l.slice(i * k, i * k + k));
try {
  if (roda('contas')) for (const lote of lotes(CONTAS.filter((c) => !soEste || c[0].includes(soEste)), 4)) {
    const r = await folha([...DEFINE, ...lote.flatMap(([a, b]) => [a, b])], 'pt-BR', 1);
    lote.forEach(([a, b, v], k) => { const [s, c] = [r[2 + 2 * k], r[3 + 2 * k]]; certo(`${a}  e  ${b}`, s?.valor && (v === null || s.valor === v) && (c?.valor === null && (c.erro || c.nota) || /→$/.test(c?.nota ?? '') || s.valor === c?.valor && s.unidade === c.unidade), [s?.latex, s?.valor, s?.erro, c?.latex, c?.valor, c?.erro]); if (c?.valor === null) recusadas++; });
  }
  const recusas = async (lingua, lista) => { for (const lote of lotes(lista, 8)) {
    const troca = (t) => (['en', 'zh'].includes(lingua) ? t.replace(/(\d),(\d)/g, '$1.$2').replaceAll(';', ',') : t), r = await folha([...DEFINE, ...lote.map(([t]) => troca(t))], lingua, 1);
    lote.forEach(([t, ensina], k) => { const q = r[2 + k]; certo(`${lingua} ${troca(t)}: recusa`, !!q && q.valor === null && (ensina === null || q.nota.includes(troca(ensina))), [q?.latex, q?.valor, q?.nota, q?.erro]); });
  } };
  if (roda('recusas')) await recusas('pt-BR', RECUSAS.filter((c) => !soEste || c[0].includes(soEste)));
  for (const l of ['en', 'es', 'ru', 'zh']) if (roda(l)) await recusas(l, RECUSAS.slice(0, 14));
  if (roda('arquivo')) {
    const r = await folha([...DEFINE, ...RECUSAS.slice(0, 8).map(([t]) => t)], 'pt-BR', 1), regioes = r.map((q, k) => ({ id: `r${k + 1}`, tipo: 'formula', conteudo: q.latex, x: 20, y: 20 + 14 * k, w: 60, h: 10, pagina: 1 }));
    const { texto } = await n.pedir({ salvar: { regioes } }), { folha: volta } = await n.pedir({ abrir: texto }), calc = await n.pedir({ regioes: volta.regioes.map((g) => ({ id: g.id, tipo: 'formula', latex: g.conteudo, x: g.x, y: g.y, w: g.w, h: g.h, pagina: 1 })) });
    RECUSAS.slice(0, 8).forEach(([t], k) => { const b = calc.resultado?.blocos?.[2 + k]; certo(`salvar e reabrir ${t}: continua recusado`, !!b && b.valor == null && !!b.erro, [volta.regioes[2 + k]?.conteudo, b?.valor, b?.erro]); });
    const antiga = await n.pedir({ abrir: texto.replace(/^x := 8$/m, 'x := 1 000').replace(/^v_1 := 3$/m, 'v_1 := 5 / 1 000') }), v = await n.pedir({ regioes: antiga.folha.regioes.slice(0, 2).map((g) => ({ id: g.id, tipo: 'formula', latex: g.conteudo, x: g.x, y: g.y, w: g.w, h: g.h, pagina: 1 })) });
    certo('folha antiga com 1 000 no texto: o valor não muda', v.resultado?.blocos?.[0]?.valor === '1000' && v.resultado.blocos[1].valor === '0,005', v.resultado?.blocos?.map((b) => b.valor));
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`espaço e valor${parte && `, ${parte}`}: ${total} provas, ${ruins} erradas, ${recusadas} recusadas com espaço`); process.exit(ruins ? 1 : 0);
