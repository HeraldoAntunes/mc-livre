// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O espaço, numa tabela gerada: cada estrutura (fração, expoente, raiz, índice, e uma dentro da outra), sem espaço, com um ou com dois, e cada tecla que pode vir depois, terminando com o =. O valor é o da precedência comum da matemática, calculado
// aqui, sem o motor, ou a linha é recusada com mensagem; outro número, nunca. Uso: node testes/apoio/tabela-do-espaco-no-navegador.mjs [web/dist] [k/N: só uma parte] [só as estruturas com este nome]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), fatia = '1/1', so = ''] = process.argv.slice(2), [k, N] = fatia.split('/').map(Number);
const VARS = { F: 12, d: 2, x_1: 4 }, fat = (n) => { if (!Number.isInteger(n) || n < 0) return NaN; let r = 1; for (let i = 2; i <= n; i++) r *= i; return r; };
const conta = (t) => { try { return +Function('fat', 'rz', ...Object.keys(VARS), `return ${t.replaceAll('^', '**')}`)(fat, Math.sqrt, ...Object.values(VARS)); } catch { return NaN; } };
// [nome, o que se digita, a conta, o pedaço antes do último termo, o último termo]
const ESTRUTURAS = [['fração, letra', 'F/d', 'F/d', 'F/', 'd'], ['fração, número', 'F/2', 'F/2', 'F/', '2'], ['expoente, letra', '3^d', '3^d', '3^', 'd'], ['expoente, número', 'd^3', 'd^3', 'd^', '3'], ['raiz', 'sqrt9', 'rz(9)', null, '9'], ['índice', 'x_1', 'x_1', '', 'x_1'],
  ['fração no expoente', 'd^6/2', 'd^6/2', 'd^6/', '2'], ['expoente na fração', 'F/d^2', 'F/d^2', 'F/d^', '2'], ['fração na fração', 'F/d/2', 'F/d/2', 'F/d/', '2']];
// O que não é do espaço, e é igual na rc.2 e sem espaço nenhum: a segunda barra digitada fica no expoente ou embaixo da fração, a tela mostra d^(6/2) e F/(d/2), e o ) sai de tudo sem a recusa que o = dá. A conta é a que se vê, e por isso
// ela é aceita, contada à parte. Com := e Enter, o aviso da conta presa conta o que ficou lá dentro.
const A_VISTA = { 'd^6/2': 'd^(6/2)', 'F/d/2': 'F/(d/2)' };
const depois = (r) => ([, , c]) => conta(c + r), nele = (f) => ([, , , a, u]) => (a === null ? conta(`rz(${f(u)})`) : conta(a + f(u))), todo = (f) => ([, , c]) => conta(f(c)), nada = () => NaN;
const TECLAS = [['+1', depois('+1')], ['-1', depois('-1')], ['+ 1', depois('+1')], ['*3', depois('*3')], ['* 3', depois('*3')], ['/3', depois('/3')], ['d', depois('*d')], ['(3)', depois('*3')], ['^2', nele((u) => `${u}^2`)], ['^ 2', nele((u) => `${u}^2`)], ['!', nele((u) => `fat(${u})`)], ['%', nele((u) => `(${u}/100)`)], ['°', nele((u) => `(${u}*${Math.PI}/180)`)],
  ['²', nele((u) => `${u}^2`)], ['_1', (e) => (e[4] === 'x_1' ? 4 : NaN)], ['3', (e, n) => (n || e[4] === 'x_1' || /[a-z]/i.test(e[4]) ? NaN : nele((u) => `${u}3`)(e))], [',5', (e, n) => (n || /[a-z]/i.test(e[4]) ? NaN : nele((u) => `${u}.5`)(e))], ["'", nada], ['[m]', todo((c) => c)], ['>1', todo((c) => `(${c})>1`)], ['<1', todo((c) => `(${c})<1`)], ['', todo((c) => c)], ['+ 1 / 2', depois('+1/2')], ['d ^ 2', depois('*d^2')], ['* 3 !', depois('*fat(3)')], ['▸500', nada], ['▸ 500', nada]];
const EM_VOLTA = [['(', ')', (c) => c], ['|', '|', (c) => `Math.abs(${c})`], ['max(', ';1)', (c) => `Math.max(${c},1)`], ['(', ')*3', (c) => `(${c})*3`]], casos = [];
for (const e of ESTRUTURAS.filter((e) => e[0].includes(so))) for (const n of [0, 1, 2]) {
  for (const [t, certo] of TECLAS) casos.push({ nome: `${e[0]}, ${n} espaço(s), ${t || 'fim'}`, t: `${e[1]}${' '.repeat(n)}${t}=`, certo: certo(e, n) });
  for (const [a, b, f] of EM_VOLTA) casos.push({ nome: `${e[0]}, ${n} espaço(s), dentro de ${a}`, t: `${a}${e[1]}${' '.repeat(n)}${b}=`, certo: conta(f(e[2])), vista: A_VISTA[e[2]] ? conta(f(A_VISTA[e[2]])) : NaN });
}
const n = await comMotor(dist); let ruins = 0, total = 0, recusas = 0, vistas = 0; const deles = casos.filter((_, i) => i % N === k - 1);
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;T.invoke=async(c,a)=>{if(c==='calcular_latex')window.__g=a.regioes;return i(c,a)}})()` });
try {
  for (let i = 0; i < deles.length; i += 6) {
    const lote = deles.slice(i, i + 6), linhas = [...Object.entries(VARS).map(([v, x]) => `${v}:=${x}`), ...lote.map((c) => c.t)];
    await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); const p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await dorme(250);
    for (const [j, l] of linhas.entries()) {
      await n.clicar(p[0] + 90, p[1] + 60 + j * 82); let q = 0;
      for (const c of l) { if (c === '▸') await n.especial('ArrowRight', 39); else if (c === '²') await n.tecla('abnt2', 'Digit2', 2); else if (c === '°') await n.tecla('abnt2', 'IntlRo', 2); else await n.digitar('abnt2', c === '^' ? '^ ' : c); if (q++ === 0) { await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(160); } else await dorme(5); }
      await n.especial('Enter', 13); await dorme(70);
    }
    // o que a tela mandou calcular, calculado aqui à parte: não depende de quando a resposta chega à página
    await n.ate(`window.__g?.length>=${linhas.length}`); await dorme(500); const regioes = await n.js('window.__g'), r = (await n.pedir({ regioes, folha: {} })).resultado.blocos.map((b, j) => ({ f: regioes[j].latex ?? regioes[j].conteudo, num: b.numero, nota: b.erro || b.aviso || b.leitura?.erro || '' }));
    lote.forEach((c, j) => { const q = r[3 + j]; total++; const recusou = q?.num === null && !!q.nota, vale = (v) => q?.num != null && Math.abs(q.num - v) <= 1e-8 * Math.max(1, Math.abs(v)), aVista = !vale(c.certo) && vale(c.vista), ok = recusou || vale(c.certo) || aVista; if (recusou) recusas++; if (aVista) vistas++; if (!ok) ruins++; if (!ok || process.env.TUDO) console.log(ok ? 'certo ' : 'ERRADO', c.nome, JSON.stringify([c.t, q?.f, q?.num, c.certo, (q?.nota ?? '').slice(0, 90)])); });
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`tabela do espaço ${fatia}: ${total} de ${casos.length} casos, ${ruins} errados, ${recusas} recusados, ${vistas} com a conta que se vê na tela (a segunda barra)`); process.exit(ruins ? 1 : 0);
