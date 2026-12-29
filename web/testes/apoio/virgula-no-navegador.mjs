// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Onde a vírgula separa (inglês e chinês), 1,200.50 em todo lugar em que se digita número ou expressão: a tela avisa, recusa ou pergunta, e nunca
// mostra calada um número errado. Tecla por tecla, no programa montado, com o motor de verdade. Edge sem janela. Não é da suíte rápida.
// Uso: node testes/apoio/virgula-no-navegador.mjs [web/dist] [pasta para fotos] [en,zh]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const [dist = path.join(import.meta.dirname, '../../dist'), fotos = '', linguas = 'en,zh'] = process.argv.slice(2);
const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-virgula-')), n = await comMotor(dist), REGIAO = '.pagina .regiao[data-id]';
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 420)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const base=window.__TAURI_INTERNALS__.invoke;window.__fora=0;window.__hora=Date.now();window.__TAURI_INTERNALS__.invoke=async(c,a)=>{
  if(c==='idioma_da_tela')return window.name||'en';if(c!=='calcular_latex')return base(c,a);window.__fora++;try{const r=await base(c,a);window.__p=a.regioes;window.__r=(r.resultado??r).blocos;return r}finally{window.__fora--;window.__hora=Date.now()}}})()` });
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const enter = () => tecla('Enter', 'Enter', 13), esc = () => tecla('Escape', 'Escape', 27), tudo = () => tecla('a', 'KeyA', 65, 2), apagar = () => tecla('Backspace', 'Backspace', 8);
const calma = async () => { await dorme(650); await n.ate(`!window.__fora&&Date.now()-window.__hora>450`, 60000); await dorme(150); };
const digitar = (texto) => n.digitar('americano', texto);
const foto = async (nome) => { if (fotos) { fs.mkdirSync(fotos, { recursive: true }); await n.foto(path.join(fotos, `${nome}.png`)); } };
const centro = (sel, k = 0) => n.js(`(()=>{const e=document.querySelectorAll(${JSON.stringify(sel)})[${k}];e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`);
const naFolha = async (x, y) => n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+${x},r.y+${y}]})()`));
const comando = async (id) => { if (!await n.js(`(async()=>{const d=()=>new Promise(r=>setTimeout(r,80));for(const t of document.querySelectorAll('nav.menus .titulo')){t.click();await d();const b=document.querySelector('nav.menus [data-id="${id}"]');if(b){b.click();return true}t.click();await d()}return false})()`)) throw new Error('sem o comando ' + id); await dorme(300); };
const notas = (sel = REGIAO) => n.js(`[...document.querySelectorAll(${JSON.stringify(sel)}+' :is(.nota,.vazio)')].filter(e=>e.getClientRects().length).map(e=>e.textContent.trim())`);
const motor = () => n.js(`(window.__r||[]).map(b=>[b.valor??null,b.erro??null,b.grafico?.series?.[0]?.y?.[0]??null])`);
async function nova(l, corpo) {
  await n.js(`window.name=${JSON.stringify(l)}`); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await dorme(800);
  if (!corpo) return naFolha(100, 100);
  n.caixa.proximo = path.join(pasta, 'f.mcl'); fs.writeFileSync(n.caixa.proximo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n' + corpo); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('${REGIAO}')`); await calma();
}
const FRASES = {
  en: { separou: (a, b) => `the comma in ${a},${b} is ambiguous. Write ${a}${b} for a single number, or ${a}, ${b}, with a space, for separate values`, duvida: '1,200 is ambiguous. Write 1200 (with thousands) or 1.200 (decimal)', texto: 'inside text, the comma is always the decimal mark: “1,200” is read as 1.2' },
  zh: { separou: (a, b) => `${a},${b} 中的逗号有歧义。如果是一个数，请写 ${a}${b}；如果是多个值，请加空格写成 ${a}, ${b}`, duvida: '1,200 有歧义。请写成 1200（千位）或 1.200（小数）', texto: '在文本中，逗号始终表示小数点：“1,200” 读作 1.2' },
};
const campo = async (k, texto) => { await n.clicar(...await centro('.painel-grafico input.num', k), 3); await tudo(); await apagar(); await digitar(texto); await tecla('Tab', 'Tab', 9); await calma(); };

try {
  for (const l of linguas.split(',')) {
    const F = FRASES[l], UMA = F.separou('1', '200.50'), vi = async (nome, frase, sel) => { const x = await notas(sel); certo(`${l}: ${nome}`, x.includes(frase), x); };
    // fórmula, também a que veio do texto que o motor não lia e a pessoa corrigiu
    await nova(l); await digitar('max(1,200.50, 2)='); await enter(); await calma(); await vi('fórmula digitada', UMA);
    await nova(l); await digitar('number("1,200")='); await enter(); await calma(); await vi('number("1,200")', F.duvida); await foto(`numero-${l}`);
    await nova(l); await digitar('number(concat("1,200", ""))='); await enter(); await calma(); await vi('number(concat())', F.texto); certo(`${l}: o motor lê 1.2, daí a nota`, (await motor())[0][0] === '1,2', await motor()); await foto(`numero-calculado-${l}`);
    await nova(l); await digitar('t:="1,200"'); await enter(); await calma(); await digitar('number(t)='); await enter(); await calma(); await vi('number(t)', F.texto);
    // o texto recusado: a sugestão inteira na tela, e no arquivo os bytes que o português grava
    for (const [t, certo_, arq] of [['1.6×10-19*2 =', '1.6*10^-19', '1,6×10-19*2 ='], ['3.0·108 =', '3.0*10^8', '3,0·108 ='], ['9.8·10−2*2 =', '9.8*10^-2', '9,8·10-2*2 ='], ['2.5 x 10^3 =', '2.5*10^3', '2,5 x 10^3 =']]) {
      await nova(l); await digitar('0'); await dorme(300); await apagar(); await n.colar(t); await enter(); await calma(); const x = await notas(); certo(`${l}: colar ${t} ensina ${certo_}`, x.some((y) => y.includes(` ${certo_}`)), x);
      n.caixa.gravado = {}; n.caixa.proximo = 'C:\\prova.mcl'; await esc(); await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 60 && !Object.keys(n.caixa.gravado).length; k++) await dorme(150);
      const a = Object.values(n.caixa.gravado)[0] ?? ''; certo(`${l}: ${t} no arquivo, como em português`, a.replaceAll('\\textasciicircum{}', '^').includes(arq) && !/\{,/.test(a), a.slice(-160));
    }
    // a matriz fora de função: recusada, e o motor não dá valor nenhum
    await nova(l); await digitar('[1,200.50]*[2|3]='); await enter(); await calma(); await vi('matriz', UMA); certo(`${l}: a matriz duvidosa não dá número`, (await motor())[0][0] === null, await motor()); await foto(`matriz-${l}`);
    await nova(l); await digitar('v:=[1,200.50, 2,300.50]'); await enter(); await calma(); await digitar('mean(v)='); await enter(); await calma(); await vi('matriz com nome', UMA);
    await nova(l, `\n::: formula {id=r1 x=20 y=20 w=60 h=10}\nmax(1; 200,50; 2) = ]\n:::\n`); await n.clicar(...await centro('[data-id=r1]'), 2); await dorme(400);
    if (await n.js(`!!document.querySelector('.texto-cru')`)) { await tecla('End', 'End', 35); await apagar(); await calma(); certo(`${l}: texto corrigido, ainda no campo de letras: três valores, com espaço à vista`, (await motor())[0][0] === '200,5' && !(await notas()).length && /1, 200\.50, 2/.test(await n.js(`document.querySelector('.texto-cru')?.value??''`)), [await motor(), await notas()]); await foto(`cru-${l}`); await enter(); await calma(); certo(`${l}: texto corrigido, depois do Enter`, (await motor())[0][0] === '200,5' && !(await notas()).length && /1,\\:200\.50,/.test(await n.js(`document.querySelector('${REGIAO} math-field')?.value??''`)), [await motor(), await notas()]); } else certo(`${l}: o texto recusado abre no campo de letras`, false, await motor());

    // o painel do gráfico: a caixa das linhas (Enter de verdade entre elas)
    await nova(l); await comando('inserir_grafico'); await n.ate(`document.querySelector('.painel-grafico textarea')`); await calma();
    const digitarLinhas = async (t) => { await n.clicar(...await centro('.painel-grafico textarea')); await tudo(); await apagar(); for (const [k, x] of t.split('\n').entries()) { if (k) await n.cdp('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: '\r' }); await digitar(x); } await calma(); };
    const base = 'variable: x\nfrom: 0\nto: 1\n', neutras = l === 'en' ? base : 'variavel: x\nde: 0\nate: 1\n', p = (en, arq) => (l === 'en' ? en : arq);
    await digitarLinhas(`${neutras}${p('curve', 'curva')}: max(1,200.50, x)`); await vi('curva', UMA); certo(`${l}: a curva duvidosa não se desenha`, (await motor())[0][2] === null, await motor()); await foto(`grafico-${l}`);
    for (const [nome, t, frase] of [['ponto', `${p('point', 'ponto')}: 1,200.50`, UMA], ['pontos por vetores', `${p('points', 'pontos')}: [1,200.50, 2,300.50], [1,100, 2,200]`, UMA], ['de', `${p('variable', 'variavel')}: x\n${p('from', 'de')}: 1,200\n${p('to', 'ate')}: 2000\n${p('curve', 'curva')}: x`, F.duvida],
      ['de, com função', `${p('variable', 'variavel')}: x\n${p('from', 'de')}: max(1,200, 2)\n${p('to', 'ate')}: 2000\n${p('curve', 'curva')}: x`, F.separou('1', '200')]]) { await digitarLinhas(t); await vi(`linhas do gráfico, ${nome}`, frase); }
    // os campos do painel: x e y, mín. e máx.
    await digitarLinhas(`${neutras}${p('curve', 'curva')}: x`);
    for (const [k, nome] of ['x mín.', 'x máx.', 'y mín.', 'y máx.'].entries()) { await campo(k, '1,200'); await vi(`campo ${nome}`, F.duvida); if (!k) await foto(`campo-${l}`); await campo(k, ''); certo(`${l}: campo ${nome} vazio de novo, sem nota`, !(await notas()).length, await notas()); }
    certo(`${l}: campos limpos, sem nota`, !(await notas()).length, await notas());
    // e no 3D: malha, azimute, elevação, x, y e z, mín. e máx.
    await digitarLinhas(`${neutras}${p('surface', 'superficie')}: max(1,200.50, x*y)\n${p('variable_y', 'variavel_y')}: y\n${p('from_y', 'de_y')}: 0\n${p('to_y', 'ate_y')}: 1`); await vi('superfície', UMA); await foto(`superficie-${l}`); await digitarLinhas(`${neutras}${p('surface', 'superficie')}: max(1.5, x*y)\n${p('variable_y', 'variavel_y')}: y\n${p('from_y', 'de_y')}: 0\n${p('to_y', 'ate_y')}: 1`);
    for (const [k, nome] of [[3, 'x mín.'], [4, 'x máx.'], [5, 'y mín.'], [6, 'y máx.'], [7, 'z mín.'], [8, 'z máx.']]) { await campo(k, '1,200'); await vi(`3D, campo ${nome}`, F.duvida); await campo(k, ''); { const x = await notas(); certo(`${l}: 3D, campo ${nome} vazio de novo, sem nota`, !x.length, x); } }
    // o azimute e a elevação: com vírgula não vale, e o campo volta ao que estava (35 e 25, de fábrica); com ponto ou inteiro, vale
    const ler = (k) => n.js(`document.querySelectorAll('.painel-grafico input.num')[${k}].value`);
    for (const [k, nome, antes] of [[1, 'azimute', '35'], [2, 'elevação', '25']]) { for (const x of ['1,200', '1,200.50', '3,5']) { await campo(k, x); certo(`${l}: 3D, ${nome} ${x} não vale`, await ler(k) === antes, await ler(k)); } await campo(k, '40'); certo(`${l}: 3D, ${nome} 40`, await ler(k) === '40', await ler(k)); }
    await campo(0, '1,200'); { const [b] = await motor(); certo(`${l}: 3D, malha recusada pelo motor`, b[1] !== null, b); } await campo(0, '');

    // a fórmula dentro de um texto
    await nova(l); await comando('inserir_texto'); await digitar('a '); await n.clicar(...await centro('.ferramentas button', await n.js(`document.querySelectorAll('.ferramentas button').length-1`))); await n.ate(`document.activeElement?.closest?.('.editor-formula')`);
    await digitar('mean(1,200.50, 1,300.50)='); await enter(); await calma(); await vi('fórmula em texto', UMA); await foto(`texto-${l}`);
    // salvar e reabrir: as notas voltam
    n.caixa.gravado = {}; n.caixa.proximo = 'C:\\prova.mcl'; await esc(); await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 60 && !Object.keys(n.caixa.gravado).length; k++) await dorme(150);
    const salvo = Object.values(n.caixa.gravado)[0] ?? ''; certo(`${l}: o texto salvo não leva a nota`, /1\\?\{;\\?\}200\\?\{,\\?\}50/.test(salvo) && !salvo.includes(UMA.slice(0, 6)), salvo);
    await nova(l, `\n::: formula {id=r1 x=20 y=20 w=60 h=10}\nmax(1; 200,50; 2) =\n:::\n\n::: grafico {id=g1 x=20 y=40 w=129,5 h=86,2}\nvariavel: x\nde: 0\nate: 1\ncurva: max(1; 200,50; x)\n:::\n` + `\n::: formula {id=d1 x=120 y=20 w=80 h=10 latex="max\\\\left(1{;}200{,}50;2\\\\right)="}\n\n:::\n` + salvo.slice(salvo.indexOf('\n:::')).replace(/id=r1/, 'id=t1').replace(/ y=[\d,]+/, ' y=140'));
    for (const [id, nome] of [['d1', 'fórmula duvidosa'], ['t1', 'texto']]) await vi(`reaberta, ${nome}`, UMA, `[data-id=${id}]`);
    { const b = await n.js(`Object.fromEntries((window.__r||[]).map(b=>[b.id,[b.valor??null,b.grafico?.series?.[0]?.y?.[0]??null]]))`); certo(`${l}: reaberta, fórmula sem dúvida no arquivo: 200.5, com espaço à vista`, b.r1?.[0] === '200,5' && !(await notas('[data-id=r1]')).length && /1,\\:200\.50/.test(await n.js(`document.querySelector('[data-id=r1] math-field').value`)), b); certo(`${l}: reaberta, gráfico sem dúvida no arquivo`, b.g1?.[1] === 200.5 && !(await notas('[data-id=g1]')).length, b); certo(`${l}: reaberta, a duvidosa não dá número`, b.d1?.[0] === null, b); } await foto(`reaberta-${l}`);

    // campo do aluno, numa folha trancada
    await nova(l, `so_campos: sim\n\n::: formula {id=r1 x=20 y=20 w=60 h=10}\nm := 2\ncampo: livre\n:::\n\n::: formula {id=r2 x=20 y=40 w=60 h=10}\nm * 2 =\n:::\n`);
    for (const [t, frase] of [['1,200', F.duvida], ['max(1,200.50, 2)', UMA]]) { await n.clicar(...await centro('[data-id=r1] .campo-livre')); await dorme(400); await tudo(); await apagar(); await digitar(t); await enter(); await calma(); await vi(`campo do aluno, ${t}`, frase, '[data-id=r1]'); }
    // a tabela: 1,200.50 só tem uma leitura; 1,200 tem duas, e a tela pergunta; o limite de linhas com vírgula não é ignorado
    await nova(l); await dorme(600); await n.colar('A\tB\n1,200.50\t1\n1,300.50\t2'); await n.ate(`document.querySelector('[role=dialog] tbody tr')`); await dorme(600);
    const tabela = () => n.js(`(()=>{const q=document.querySelector('[role=dialog]');return{linhas:[...q.querySelectorAll('tbody tr')].map(e=>[...e.querySelectorAll('td')].map(c=>c.textContent)),perguntas:q.querySelectorAll('input[type=radio][name^=pergunta]').length,erros:[...q.querySelectorAll('.erro')].map(e=>e.textContent),pode:!q.querySelector('.principal').disabled}})()`);
    { const r = await tabela(); certo(`${l}: tabela, 1,200.50 é 1200.50`, r.linhas[0]?.[0] === '1200.50' && r.linhas[1]?.[0] === '1300.50', r); }
    await n.clicar(...await centro('[role=dialog] input[inputmode=numeric]'), 3); await digitar('1,200'); await dorme(400); { const r = await tabela(); certo(`${l}: tabela, linhas a partir de 1,200`, !r.pode && r.erros.some((x) => x.includes('1,200')), r); await foto(`tabela-${l}`); }
    await nova(l); await dorme(600); await n.colar('A\tB\n1,200\t1\n1,300\t2'); await n.ate(`document.querySelector('[role=dialog] tbody tr')`); await dorme(600); { const r = await tabela(); certo(`${l}: tabela, 1,200 pergunta`, r.perguntas >= 2 && !r.pode, r); }
  }
} catch (e) { ruins++; console.log('PAROU', e.stack); await foto('parou'); } finally { await n.fim(); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(ruins ? `erradas ${ruins} de ${total}` : `todas as ${total} certas`);
process.exit(ruins ? 1 : 0);
