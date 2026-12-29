// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O Enter não troca a letra: fórmulas de física e f(L) := 2*L com todas as letras, digitadas tecla a tecla no programa montado, com a lista de sugestões aberta. O que o motor recebe tem de ser
// o que se digitou, e nenhuma fórmula pode precisar de um segundo Enter. Uso: node testes/apoio/enter-no-navegador.mjs [web/dist] [idioma, pt-BR] [ms entre teclas, 60] [grupo: letras, lista, Tab, clique ou seta; sem ele, todos]
import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), idioma = 'pt-BR', ms = '60', grupo = ''] = process.argv.slice(2), roda = (g) => !grupo || grupo === g, ponto = ['en', 'zh'].includes(idioma), teclado = ponto ? 'americano' : 'abnt2';
const n = await comMotor(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; if (!ok || process.env.MC_TUDO) console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const i=window.__TAURI_INTERNALS__.invoke;window.__f=0;window.__h=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{if(c==='idioma_da_tela')return '${idioma}';
  const m=c==='calcular_latex';if(m){window.__f++;window.__p=a}try{const r=await i(c,a);if(c==='listar_catalogo')window.__cat=1;return r}finally{if(m){window.__f--;window.__h=Date.now()}}}})()` });
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); await dorme(Number(ms)); };
const digitar = async (t) => { for (const c of t) { await n.digitar(teclado, c); await dorme(Number(ms)); } };
const nova = async () => { await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); await n.ate(`!!document.querySelector('.pagina')`); await n.ate('window.__cat', 60000); await dorme(300); }; // o catálogo de unidades já chegou
const lugar = async (k) => { const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),m=r.width/210;return[r.x+m*${18 + 48 * (k % 4)},r.y+m*${22 + 14 * Math.floor(k / 4)}]})()`);
  if (p[1] > 640) { await n.js(`document.scrollingElement.scrollBy(0,${Math.round(p[1] - 300)});0`); return lugar(k); } if (p[1] < 120) { await n.js(`document.scrollingElement.scrollBy(0,${Math.round(p[1] - 300)});0`); if (await n.js('scrollY') > 0) return lugar(k); } await n.clicar(...p); await dorme(90); };
const limpo = (x) => String(x ?? '').replace(/\\left|\\right|\\[:;,! ]|\s/g, '').replace(/\\(?:operatorname|mathrm|mathit)\{([^{}]*)\}/g, '$1').replace(/\\cdot/g, '*').replace(/\\frac(\w|\{[^{}]*\})(\w|\{[^{}]*\})/g, '$1/$2').replace(/_\{(\w+)\}/g, '_$1').replace(/[{}]/g, '');
const lidas = async () => { await dorme(700); await n.ate(`!window.__f&&Date.now()-window.__h>600`, 60000); return n.js(`(window.__p?.regioes??[]).filter(r=>r.latex).map(r=>[r.latex,r.y,r.x])`); };
const emOrdem = (r) => r.sort((a, b) => Math.round(a[1] / 7) - Math.round(b[1] / 7) || a[2] - b[2]).map((x) => limpo(x[0]));
async function linhas(nome, lista, fim = () => tecla('Enter', 'Enter', 13)) {
  await nova();
  for (const [k, x] of lista.entries()) { await lugar(k); await digitar(ponto ? x.replaceAll(';', ',') : x); await fim(); const aberta = await n.js(`!!document.querySelector('.auto')||document.activeElement?.tagName==='MATH-FIELD'&&document.activeElement.value.length>1`); if (aberta) certo(`${nome}: ${x} terminou com um Enter`, false, null); }
  const r = emOrdem(await lidas()); certo(`${nome}: ${lista.length} linhas`, r.length === lista.length, r.length); for (const x of lista) certo(`${nome}: ${x}`, r.includes(limpo(x.replace(/:(?!=)/, ':='))), r);
}
const FISICA = ['E:m*g*h', 'P:m*g', 'F:m*a', 'p:m*v', 'M:F*b', 'P:V*I', 'W:F*d', 'Q:m*c*T', 'U:R*I', 'q:I*t', 'v:a*t', 'n:c*V', 'x:v*t', 'L:p*r', 'k:2*k', 'a:F*m', 'T:m*s', 'h:2*w'];
const LETRAS = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'].filter((c) => !'eij'.includes(c)); // e, i e j são o número de Euler e a unidade imaginária, e o programa os trata à parte
try {
  if (roda('letras')) { await linhas('física', FISICA);
  await linhas('maiúsculas', LETRAS.slice(0, 26).map((c) => `f(${c}):2*${c}`)); await linhas('minúsculas', LETRAS.slice(26).map((c) => `f(${c}):2*${c}`)); }
  if (idioma === 'pt-BR') {
    if (roda('lista')) await linhas('dois argumentos', ['q(x;y):5*x*y', 'g(m;h):m*h', 'w(a;b):a+b', 'u(k;T):k*T']);
    // o que fecha a edição com a lista aberta não troca a letra
    if (roda('lista')) for (const [nome, fim] of [['Ctrl+S', () => tecla('s', 'KeyS', 83, 2)], ['clicar fora', async () => { const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+r.width*0.8,r.y+r.height*0.4]})()`); await n.clicar(...p); }], ['seta para a direita e Enter', async () => { await tecla('ArrowRight', 'ArrowRight', 39); await tecla('Enter', 'Enter', 13); }], ['Home e Enter', async () => { await tecla('Home', 'Home', 36); await tecla('Enter', 'Enter', 13); }], ['Esc', () => tecla('Escape', 'Escape', 27)]]) {
      await nova(); await lugar(0); await digitar('P:3*m'); await fim(); const r = emOrdem(await lidas()); certo(`${nome}: P := 3*m`, r[0] === 'P:=3*m', r);
    }
    // Tab, clique e Enter depois de andar na lista só trocam a palavra: o que está em outra parte (numerador, base, radicando, célula, limite) fica como estava
    // a página se carrega uma vez por grupo, e cada caso vai a um lugar vazio
    let casa = -1; const comLista = async () => { if (casa < 0) await nova(); else for (let k = 0; k < 2; k++) await tecla('Escape', 'Escape', 27); await lugar(++casa); await dorme(200); };
    const aberta = () => n.ate(`!!document.querySelector('.auto li')`, 5000).then(() => true, () => false), escrito = () => n.js(`document.activeElement?.closest?.('math-field')?.value??''`);
    const jeitos = { Tab: () => tecla('Tab', 'Tab', 9), clique: async () => { const p = await n.js(`(()=>{const r=document.querySelector('.auto li').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`); await n.clicar(...p); },
      'seta e Enter': async () => { await tecla('ArrowDown', 'ArrowDown', 40); await tecla('Enter', 'Enter', 13); } };
    for (const [jeito, faz] of Object.entries(jeitos).filter(([j]) => roda(j.split(' ')[0]))) for (const [nome, linha, fica] of [['fração', 'r:m/V', /\\frac\{?m\}?\{.*(?:lbrack|\[|V).*\}/], ['fração em outra conta', 'r:2+a*b/k', /2\+.*a.*\\frac\{?b\}?\{.+\}|2\+\\frac\{a.*b\}\{.+\}/],
      ['expoente', 'y:p^b', /p\^\{?.+/], ['raiz', 'y:a+sqrt(b', /a\+\\sqrt\{?.+/], ['matriz', 'v:[a|b', /a.*(?:&|\\\\|\\mid|\|).+/]]) {
      await comLista(); await digitar(linha); if (!await aberta()) { certo(`${jeito}, ${nome}: ${linha}: a lista abre`, false, await escrito()); continue; } const antes = await escrito(); await faz(); await dorme(200); const depois = await escrito(); certo(`${jeito}, ${nome}: ${linha}`, depois !== antes && fica.test(depois), [antes, depois]);
    }
    if (roda('lista')) {
    await comLista(); await digitar('r:v_m'); await dorme(400); certo('no índice a lista não abre', !await n.js(`!!document.querySelector('.auto')`), await escrito());
    await comLista(); await digitar('r:m/V'); await aberta(); { const antes = await escrito(); await tecla('a', 'KeyA', 65, 2); await tecla('Tab', 'Tab', 9); certo('Ctrl+A e Tab não apaga a fórmula', await escrito() === antes, [antes, await escrito()]); }
    // Tab insere; e o Enter insere o que se escolheu com a seta para baixo
    casa = -1; await comLista(); await digitar('P:3*h'); await tecla('Tab', 'Tab', 9); await tecla('Enter', 'Enter', 13); let r = emOrdem(await lidas()); certo('Tab insere a primeira', /lbrack/.test(r[0]), r);
    casa = -1; await comLista(); await digitar('P:3*h'); await tecla('ArrowDown', 'ArrowDown', 40); await tecla('ArrowUp', 'ArrowUp', 38); const vista = await n.js(`document.querySelector('.auto li.atual')?.textContent??'fechada'`); await tecla('Enter', 'Enter', 13); const depois = await n.js(`document.activeElement?.value`); await tecla('Enter', 'Enter', 13); r = emOrdem(await lidas()); certo('seta e Enter inserem', /lbrack/.test(r[0]), [vista, depois, r]);
    // o argumento da função vem primeiro, e o nome da folha antes da unidade
    casa = -1; await comLista(); await digitar('f(m):2*m'); r = await n.js(`document.querySelector('.auto li .marca')?.classList.contains('variavel')+' '+document.querySelector('.auto li .nome')?.textContent`); certo('o argumento em primeiro na lista', r === 'true m', r); }
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`enter, ${idioma}: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
