// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O ^ do ABNT2 é acento e é expoente. Digita, pela tecla morta, todas as palavras com circunflexo do guia, dos exemplos e dos textos em português, mais nomes de engenharia, em minúsculas e em maiúsculas; depois, os expoentes e os
// outros acentos; e confere duas folhas com o motor. Uso: node testes/apoio/circunflexo-no-navegador.mjs [web/dist] [palavras|expoentes|motor]
import fs from 'node:fs'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), parte = ''] = process.argv.slice(2), roda = (p) => !parte || parte === p, raiz = path.join(import.meta.dirname, '../../..');
const NOMES = `distância resistência câmara pêndulo lâmpada três câmbio tênis potência frequência tangência circunferência eficiência condutância indutância capacitância impedância reatância admitância transferência secância tolerância excêntrico
  fenômeno fôrma polímêro ângulo ênfase êmbolo ônibus âncora cônico cênico hidrodinâmica termodinâmica dinâmica mecânica cinemática_câmara mês ampère área tensão ação média pressão vazão velocidade_média número índice líquido sólido família código ótica à é
  convergência aderência ressonância elétrico_pêndulo aparência ciência consistência câmara1 nêutron elétron próton âmbar vôo côncavo tônico sônico crônico pôr sê-lo`.split(/\s+/);
const lidas = [path.join(raiz, 'docs/GUIA-DE-USO.md'), ...fs.readdirSync(path.join(raiz, 'idiomas/pt-BR')).map((f) => path.join(raiz, 'idiomas/pt-BR', f)), ...fs.readdirSync(path.join(raiz, 'motor/exemplos'), { recursive: true }).filter((f) => /\.mcl$/.test(f)).map((f) => path.join(raiz, 'motor/exemplos', f))]
  .flatMap((f) => fs.readFileSync(f, 'utf8').match(/\p{L}+/gu) ?? []).filter((p) => /[âêîôû]/i.test(p));
const PALAVRAS = [...new Set([...NOMES.flatMap((p) => p.split(/[_-]/)), ...lidas].map((p) => p.toLowerCase()))].filter((p) => p.length > 2);
const n = await comMotor(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; if (!ok || !roda('palavras') || parte !== 'palavras') console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 200)); };
const EDITOR = `[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)`, valor = () => n.js(`${EDITOR}?.value??null`), limpo = (v) => (v ?? '').normalize('NFC').replace(/[{}\s]/g, '').replace(/\\right\\rbrack$/, '');
const abrir = async () => { await n.cdp('Page.reload'); await dorme(700); n.limparMorta(); const p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await dorme(200); await n.clicar(p[0] + 150, p[1] + 150); await n.digitar('abnt2', '0'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(300); };
const limpar = async () => { if (!await n.js(`(()=>{const m=${EDITOR};if(!m)return false;m.value='q';m.position=m.lastOffset;return true})()`)) { await abrir(); return limpar(); } n.limparMorta(); await n.especial('Backspace', 8); };
const digita = async (t) => { for (const c of t) { if (c === '▸') await n.especial('ArrowRight', 39); else if (c === '^') await n.tecla('abnt2', 'Quote', 1); else await n.digitar('abnt2', c); } await dorme(20); };
try {
  await abrir();
  if (roda('palavras')) for (const p of PALAVRAS) for (const w of [p, p.toUpperCase()]) { await limpar(); await digita(w); const v = await valor(); certo(w, limpo(v) === w, v); }
  if (roda('palavras')) console.log(`${PALAVRAS.length} palavras`);
  if (roda('expoentes')) for (const [t, fica] of [['2^a', '2^a'], ['x^e', 'x^e'], ['x^^a', 'x^a'], ['dist^^a', 'dist^a'], ['2^ a', '2^a'], ['dist^ a', 'dist^a'], ['b*a^a', 'b\\cdot a^a'], ['volume^2', 'volume^2'], ['x_1^a', 'x_1^a'], ['R2^a', 'R2^a'], ['(1+2)^e', '\\left(1+2\\right)^e'], ['x^e+1', 'x^e+1'], ['x^e▸+1', 'x^e+1'],
    ['x^e +1', 'x^e\\:+1'], ['x^e▸b', 'x^eb'], ['x^^eb', 'x^eb'], ['x^ eb', 'x^eb'], ['x^(ab)', 'x^\\left(ab\\right)'], ['2^ab', '2^ab'], ['a^a^a', 'a^a^a'], ['2*câmara+1', '2\\cdotcâmara+1'], ['sqrt(câmara', '\\sqrtcâmara'], ['max(pêndulo;2)', 'max\\left(pêndulo;2\\right)'], ['3[mês]', '3\\left\\lbrackmês\\right\\rbrack'],
    ['3[m^e]', '3\\left\\lbrackm^e\\right\\rbrack'], ['1/pêndulo', '\\frac1pêndulo'], ['x>2 e ângulo>3', 'x>2\\:\\operatornamee\\:ângulo>3'], ['x^a_', null], ['x´a', 'xá'], ['x~a', 'xã'], ['x`a', 'xà'], ['F_distância:=8', 'F_distância:=8'], ['F_câmara+1', 'F_câmara+1'], ['V_max^a+1', 'V_max^a+1'], ['x_i^e▸+1', 'x_i^e+1'], ['V_1^ab', 'V_1^ab'], ['F_tração*2', 'F_tração\\cdot2'], ['A_área/2', '\\fracA_área2'], ['c^aná', 'câná']]) {
    if (fica === null) continue;
    await limpar(); if (/[´~`]/.test(t)) { await n.digitar('abnt2', t.replace(/[´~`]a/, (m) => ({ '´': 'á', '~': 'ã', '`': 'à' })[m[0]])); await dorme(20); } else await digita(t);
    const v = await valor(); certo(t, limpo(v).replace('\\mathrm', '') === limpo(fica), v);
  }
  if (roda('expoentes')) {
    const ver = () => n.js(`(()=>{const m=${EDITOR};return[m.value,m.shadowRoot.querySelectorAll('.mc-lugar').length]})()`);
    for (const [t, q] of [['x', 1], ['2', 1], ['x_1', 1], ['dist', 0], ['volume', 0]]) { await limpar(); await digita(t + '^'); await dorme(80); const v = await ver(); certo(`${t} e o primeiro ^: ${q ? 'mostra' : 'não mostra'} o quadradinho`, v[1] === q, v); n.limparMorta(); }
    await limpar(); await digita('c^a'); const antes = await valor(); await digita('m'); await dorme(30); const depois = await valor(); certo('c^a aparece como expoente, e o m traz câm na hora', limpo(antes) === 'c^a' && limpo(depois) === 'câm', [antes, depois]);
  }
  if (roda('motor')) {
    await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;T.invoke=async(c,a)=>{const r=await i(c,a);if(c==='calcular_latex')window.__r=r.resultado?.blocos;return r}})()`);
    const p = await n.js(`(()=>{const f=document.querySelector('.pagina').getBoundingClientRect();return[f.x,f.y]})()`), linhas = ['distância:=8', 'câmara:=3', 'c:=2', 'a:=3', 'distância/2=', 'câmara*2=', 'c^a=', 'c^a▸+câmara='];
    for (const [k, l] of linhas.entries()) { await n.clicar(p[0] + 150, p[1] + 220 + k * 45); await digita(l[0]); await dorme(300); await digita(l.slice(1)); await n.especial('Enter', 13); await dorme(80); }
    await n.ate(`JSON.stringify(window.__r?.map(b=>b.valor)??[]).includes('"4","6","8","11"')`, 30000); const r = await n.js(`[window.__r?.map(b=>b.valor),[...document.querySelectorAll('.pagina math-field')].map(m=>m.value)]`); certo('distância, câmara, c^a, com o motor', JSON.stringify(r[0]).includes('"4","6","8","11"'), r);
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`circunflexo${parte && `, ${parte}`}: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
