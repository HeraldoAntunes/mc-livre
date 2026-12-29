// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O editor da linha demora a aceitar o foco, de propósito: 0, 0,3, 1 e 3 s. O que se digita nesse tempo aparece na tela inteiro e na ordem, e nenhuma linha toma o foco de quem a pessoa escolheu. Vale o que está ESCRITO NA TELA.
// Programa montado, teclas e motor de verdade, Edge sem janela. Uso: node testes/apoio/foco-atrasado-no-navegador.mjs [web/dist] [linhas|teclas|outras|lugar|transicao|matriz|secao|destino] [atraso em ms]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), parte = '', so = ''] = process.argv.slice(2), ATRASOS = so ? [Number(so)] : [0, 300, 1000, 3000];
const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-foco-')), n = await comMotor(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, ok ? '' : JSON.stringify(r ?? '').slice(0, 700)); };
// cada editor recusa o foco até passar o atraso, contado da primeira tentativa; uma pausa longa nas tentativas recomeça a conta
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__f=0;window.__h=Date.now();T.invoke=async(c,a)=>{if(c!=='calcular_latex')return i(c,a);window.__f++;try{return await i(c,a)}finally{window.__f--;window.__h=Date.now()}};
  window.__atraso=0;window.__recusas=0;customElements.whenDefined('math-field').then(()=>{const p=customElements.get('math-field').prototype,foco=p.focus;p.focus=function(...a){const t=performance.now();if(!(t-this.__ult<600))this.__ini=t;this.__ult=t;
  if(document.activeElement!==this&&t-this.__ini<window.__atraso){window.__recusas++;return}return foco.apply(this,a)}})})()` });
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const ctrl = (k) => tecla(k, `Key${k.toUpperCase()}`, k.toUpperCase().charCodeAt(0), 2), NOMES = { '⏎': ['Enter', 13], '⎋': ['Escape', 27], '⇥': ['Tab', 9], '⌫': ['Backspace', 8], '⇤': ['Home', 36], '⇲': ['End', 35], '▸': ['ArrowRight', 39], '◂': ['ArrowLeft', 37] };
/** Digita sem esperar pelo editor. ↶ Ctrl+Z, ⊞ Ctrl+M, … meio segundo sem tecla. */
const digita = async (t, ritmo = 25) => { for (const c of t) { if (NOMES[c]) await tecla(NOMES[c][0], NOMES[c][0], NOMES[c][1]); else if (c === '↶') await ctrl('z'); else if (c === '⊞') await ctrl('m'); else if (c === '…') await dorme(500); else await n.digitar('abnt2', c === '^' ? '^ ' : c); await dorme(ritmo); } };
/** O que está na tela, de cima para baixo. */
const ver = () => n.js(`[...document.querySelectorAll('.pagina .regiao[data-id]')].map(e=>({id:e.dataset.id,y:e.getBoundingClientRect().y,t:e.querySelector('input.texto-cru')?.value??(e.querySelector('math-field:not([readonly])')??e.querySelector('math-field'))?.value??e.textContent.trim(),campo:e.querySelector('.campo-livre math-field')?.value??null,r:[...e.querySelectorAll('math-field')].at(-1)?.value??'',nota:[...e.querySelectorAll('.nota')].map(x=>x.textContent.trim()).join(' | ')})).sort((a,b)=>a.y-b.y)`);
const curto = (x) => x.replace(/\\left|\\right|\\,|\\:|[\s{}]/g, '').replaceAll('\\coloneq', ':=').replaceAll('\\cdot', '*'), textos = async () => (await ver()).map((q) => curto(q.t)), tem = (r, esperado) => JSON.stringify(r) === JSON.stringify(esperado);
const calma = async (ms) => { await dorme(ms + 900); await n.ate(`!window.__f&&Date.now()-window.__h>900`, 60000); await dorme(200); }, foco = () => n.js(`(()=>{const a=document.activeElement;return a.tagName==='MATH-FIELD'?a.closest('.regiao')?.dataset.id:a.className||a.id||a.tagName})()`);
let p, A = 0; const lugar = (y = 130, x = 90) => n.clicar(p[0] + x, p[1] + y);
async function nova(arquivo = null) {
  await n.js('localStorage.clear();sessionStorage.clear()'); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await n.ate(`!!customElements.get('math-field')`); await dorme(250);
  if (arquivo) { n.caixa.proximo = path.join(pasta, 'f.mcl'); fs.writeFileSync(n.caixa.proximo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + arquivo); await ctrl('o'); await n.ate(`document.querySelector('[data-id=r1]')`); await calma(300); }
  await n.js(`window.__atraso=${A};window.__recusas=0`);
}
const F = (id, y, t) => `::: formula {id=${id} x=20 y=${y} w=60 h=10}\n${t}\n:::\n\n`;
const abre = async (id, onde = 'math-field') => { await n.clicar(...await n.js(`(()=>{const r=document.querySelector('[data-id=${id}]').querySelector('${onde}').getBoundingClientRect();return[r.right-3,r.y+r.height/2]})()`), 2); };
const PARTES = {
  async linhas(q) {
    for (const [nome, ritmo] of [['depressa', 5], ['no ritmo de uma pessoa', 110]]) {
      await nova(); await lugar(); await digita('a:=12⏎b:=a+3⏎c:=a*b⏎', ritmo); await calma(4 * A); const r = await ver();
      certo(q(`três linhas seguidas, ${nome}: inteiras, na ordem, e o resultado`), tem(r.map((x) => curto(x.t)), ['a:=12', 'b:=a+3', 'c:=a*b']) && /180/.test(r[2]?.r), r); certo(q('o atraso valeu'), A === 0 || await n.js('window.__recusas') > 5, await n.js('window.__recusas'));
    }
    await nova(); await lugar(); await digita('(1+2)/3▸+sqrt(16)=⏎', 40); await calma(2 * A); const r = await ver(); certo(q('fração e raiz'), curto(r[0]?.t ?? '') === '\\frac(1+2)3+\\sqrt16=' && r[0].r === '5', r);
  },
  async teclas(q) {
    const uma = async (nome, t, ok, ritmo = 25) => { await nova(); await lugar(); await digita(t, ritmo); await calma(3 * A); const r = await ver(); certo(q(nome), ok(r, r.map((x) => curto(x.t))), r); };
    await uma('só o Enter não deixa linha vazia', 'a⌫⏎', (r) => r.length === 0);
    await uma('Esc no meio, e as teclas de depois não entram na linha', 'a:=12…⎋⎋78', (r, t) => tem(t, ['a:=12']));
    await uma('Tab sai do expoente, e o que ficou preso avisa', 'y:=2^3+1⇥*2⏎', (r, t) => tem(t, ['y:=2^3+1*2']) && /→/.test(r[0].nota));
    await uma('a conta presa avisa, terminada antes do foco', 'x:=1/2+1/3⏎', (r) => r.length === 1 && /→/.test(r[0].nota));
    await uma('apagar, setas, início e fim', 'x:=129⌫…3◂◂◂⌫⇲4⇤y⏎', (r, t) => t.length === 1 && /^yx?:?=?/.test(t[0]) && /4$/.test(t[0]) && !/9/.test(t[0]));
    // depois da pausa, o Ctrl+Z é do editor desta linha: a de cima não se mexe
    await uma('Ctrl+Z desfaz nesta linha, e não na folha', 'a:=12⏎b:=34……↶⏎', (r, t) => t[0] === 'a:=12' && (t.length === 1 || t.length === 2 && t[1] !== 'b:=34'));
    await uma('Ctrl+M abre o quadro da matriz, e o quadro fica com as teclas', 'M:=⊞', () => true); certo(q('o quadro da matriz está aberto, com o foco'), await n.js(`!!document.querySelector('.quadro-matriz')?.contains(document.activeElement)`), await foco());
    await tecla('Enter', 'Enter', 13); await dorme(300); await digita('5⏎'); await calma(2 * A); let r = await ver(); certo(q('a matriz entrou, e o 5 na primeira casa'), /matrix/.test(r[0]?.t) && /5/.test(r[0].t) && /^M/.test(r[0].t), r);
    await uma('a frase vira texto, sem perder letra: o h fica no texto, ou na linha de baixo se o Enter veio antes de o texto abrir', 'altura da viga⏎h:=3⏎', (r) => /altura da viga/.test(r[0].t) && /h:=3/.test(r.map((x) => curto(x.t)).join('')));
    // colar: a página recebe o evento onde o foco está
    await nova(); await lugar(); await digita('x:='); await n.colar('200*3+5'); await dorme(100); await digita('+1⏎y:=x+1⏎'); await calma(3 * A); r = await ver(); certo(q('colar no meio, e a linha seguinte'), tem(r.map((x) => curto(x.t)), ['x:=200*3+5+1', 'y:=x+1']) && /607/.test(r[1].r), r);
  },
  async outras(q) {
    await nova(F('r1', 30, 'a := 12') + F('r2', 50, 'a =')); await abre('r1'); await digita('5…6⏎'); await calma(2 * A); let r = await ver(); certo(q('linha existente: continua no fim dela'), curto(r[0].t) === 'a:=1256' && /1256|1\{\.\}256/.test(r[1].r), r);
    await nova(F('r1', 30, 'a := 12') + F('r2', 50, 'a =')); await abre('r1'); await dorme(A + 500); await digita('⏎'); await calma(A); r = await ver(); certo(q('linha existente, aberta e fechada sem mudar'), curto(r[0].t) === 'a:=12' && r.length === 2, r);
    await nova(F('r1', 30, '2*x + 3y =')); if (await n.js(`!!document.querySelector('[data-id=r1] input.texto-cru')`)) { await abre('r1', 'input.texto-cru'); await digita('4…5◂6⏎'); await calma(A); r = await ver(); certo(q('campo de letras'), curto(r[0].t).endsWith('=465') || curto(r[0].t).endsWith('4 65'.replace(' ', '')), r); } else certo(q('campo de letras'), false, await ver());
    for (const tranca of ['', 'so_campos: sim\n']) {
      await nova(); n.caixa.proximo = path.join(pasta, 'c.mcl'); fs.writeFileSync(n.caixa.proximo, `mc-livre 1\ntitulo: prova\npapel: A4 retrato\n${tranca}\n${F('r1', 20, 'm := 12 [kg]\ncampo: livre')}${F('r2', 40, 'm*2 =')}`); await ctrl('o'); await n.ate(`document.querySelector('[data-id=r1]')`); await calma(300);
      if (!await n.js(`!!document.querySelector('[data-id=r1] .campo-livre')`)) { certo(q('a folha tem o campo do aluno'), false, await ver()); continue; }
      await abre('r1', '.campo-livre'); await digita('3…4⏎'); await calma(A); r = await ver(); certo(q(`campo do aluno${tranca && ', folha trancada'}`), r[0].campo === '1234' && /2468|2\{\.\}468/.test(r[1].r), r);
    }
  },
  async secao(q) {
    const arquivo = '::: secao {id=s1 x=15 y=35 w=180 h=7}\nDados\n:::\n\n' +
      '::: formula {id=r1 secao=s1 x=20 y=55 w=60 h=10}\nt := 5\n:::\n\n' + F('r2', 100, 't + 2 =');
    for (const entrada of ['7', '6⌫7']) {
      await nova(arquivo);
      const seta = async () => {
        const xy = await n.js("(()=>{const b=document.querySelector('.secao .seta').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()");
        await n.clicar(...xy);
      };
      await abre('r1'); await dorme(70); await digita(entrada, 65);
      await seta(); await calma(1000);
      const fechada = await ver();
      certo(q('seção fechada calcula com a última edição ' + entrada),
        !fechada.some(x => x.id === 'r1') && fechada.find(x => x.id === 'r2')?.r === '59', fechada);
      await seta(); await calma(300);
      const aberta = await ver();
      certo(q('a edição reaparece uma vez só ' + entrada),
        curto(aberta.find(x => x.id === 'r1')?.t ?? '') === 't:=57' && aberta.find(x => x.id === 'r2')?.r === '59', aberta);
      n.caixa.gravado = {}; n.caixa.proximo = path.join(pasta, 'secao.mcl'); await ctrl('s');
      for (let k = 0; k < 50 && !Object.keys(n.caixa.gravado).length; k++) await dorme(100);
      const gravado = Object.values(n.caixa.gravado)[0] ?? '';
      certo(q('salvar depois de recolher ' + entrada), /^t := 57\r?$/m.test(gravado), gravado);
    }
  },
  async destino(q) {
    const arquivo = F('r1', 25, 'a := 3') + F('r2', 48, 'b := 5') + F('r3', 72, 'a+b =');
    await nova(arquivo); await abre('r1'); await dorme(70); await digita('8', 90);
    await tecla('Tab', 'Tab', 9); await dorme(105); await digita('6⏎', 85); await calma(A + 500);
    const r = await ver();
    certo(q('Tab entre duas fórmulas preserva as duas linhas e a soma'),
      tem(r.slice(0, 2).map(x => curto(x.t)), ['a:=38', 'b:=56']) && r[2]?.r === '94', r);
    for (const [teclaApagar, vk, dados, soma] of [
      ['Backspace', 8, '[2; 3 | 1; 4]', '19'], ['Delete', 46, '[9; 6 | 5; 2]', '76'],
    ]) {
      await nova(F('r1', 25, 'p := ' + dados) + F('r2', 90, 'sum(p) ='));
      await abre('r1'); await dorme(70); await digita('◂', 100);
      await tecla(teclaApagar, teclaApagar, vk, 8); await dorme(120); await digita('7⏎', 90);
      await calma(A + 500);
      const linhas = await ver();
      certo(q('Shift+' + teclaApagar + ' na matriz preserva o comando e o 7'), linhas[1]?.r === soma, linhas);
    }
  },
  async matriz(q) {
    // D27: a lista recebia o primeiro Esc e a conta seguinte entrava na matriz.
    if (!A) {
      await n.pedir({ catalogo: true }); // iniciar o motor antes de testar a sugestão automática
      await nova(); await lugar(); await digita('Q:=2*m', 110);
      const lista = "document.querySelector('.auto[role=listbox]')";
      await n.ate(`!!${lista}`);
      await ctrl('m'); await dorme(900);
      const quadro = "document.querySelector('.quadro-matriz')";
      certo(q('Ctrl+M fecha as sugestões e põe o foco nas linhas'), await n.js(`!${lista} && ${quadro}?.querySelector('input') === document.activeElement`));
      await digita('⎋', 110);
      certo(q('um Esc fecha a matriz'), await n.js(`!${quadro}`));
      // A fórmula pode ainda estar na fila de foco. Não esperar para continuar a conta.
      await digita('+3⏎7+5=⏎', 110); await calma(0);
      const r = await ver();
      certo(q('após Esc, +3 continua a primeira conta e 7+5=12 fica na segunda'), tem(r.map(x => curto(x.t)), ['Q:=2*m+3', '7+5=']) && r[1].r === '12', r);
      await nova(); await lugar(); await digita('m', 110);
      await n.ate("document.activeElement.tagName === 'MATH-FIELD'");
      await ctrl('e'); await n.ate(`!!${lista}`);
      await digita('⎋');
      certo(q('sem matriz, Esc fecha só a lista'), await n.js(`!${lista} && document.activeElement.tagName === 'MATH-FIELD'`));
      await ctrl('e'); await n.ate(`!!${lista}`);
      await ctrl('m'); await n.ate(`${quadro}?.contains(document.activeElement)`);
      await digita('⇥');
      certo(q('após Ctrl+E e Ctrl+M, Tab passa às colunas'), await n.js(`${quadro}?.querySelectorAll('input')[1] === document.activeElement`));
    }
    for (const fim of ['Esc', 'Cancelar']) {
      await nova(); await n.js('window.__atraso=0'); await lugar();
      await digita('a:1', 108); await ctrl('m');
      await n.ate("document.querySelector('.quadro-matriz')?.contains(document.activeElement)");
      await dorme(330); await n.js(`window.__atraso=${A};window.__recusas=0;document.querySelector('.regiao math-field').__ult=0`);
      if (fim === 'Esc') await tecla('Escape', 'Escape', 27);
      else await n.clicar(...await n.js("(()=>{const b=document.querySelector('.quadro-matriz .botoes button:last-child').getBoundingClientRect();return [b.x+12,b.y+10]})()"));
      await dorme(230); await digita('2', 90); await lugar(260); await digita('a+1=', 110); await lugar(370); await calma(A + 400);
      const r = await ver();
      certo(q(fim + ' preserva o 2, a:=12 e a+1=13'), r.length === 2 && curto(r[0].t) === 'a:=12' && r[1].r === '13', r);
      n.caixa.gravado = {}; n.caixa.proximo = path.join(pasta, 'cancelar.mcl'); await ctrl('s');
      for (let k = 0; k < 50 && !Object.keys(n.caixa.gravado).length; k++) await dorme(100);
      const gravado = Object.values(n.caixa.gravado)[0] ?? '';
      certo(q('arquivo depois de ' + fim + ' na matriz'), /^a := 12\r?$/m.test(gravado), gravado);
    }
    // A fórmula já tinha foco quando o diálogo abriu. Na volta, o editor
    // pode precisar de outra tentativa mesmo quando a primeira foi imediata.
    for (const fim of ['Esc', 'Cancelar', 'Inserir']) {
      await nova(); await n.js('window.__atraso=0'); await lugar();
      await digita('v:', 100);
      await n.ate("document.activeElement.tagName==='MATH-FIELD'");
      await ctrl('m');
      await n.ate("document.querySelector('.quadro-matriz')?.contains(document.activeElement)");
      await n.js(`window.__atraso=${A};window.__recusas=0;document.querySelector('.regiao math-field').__ult=0`);
      if (fim === 'Cancelar') await n.js("document.querySelector('.quadro-matriz .botoes button:last-child').click()");
      else if (fim === 'Esc') await tecla('Escape', 'Escape', 27);
      else await tecla('Enter', 'Enter', 13);
      await dorme(85); await digita('9+2', 80); await calma(A);
      const r = await ver(), t = curto(r[0]?.t ?? '');
      const inteiro = fim === 'Inserir' ? /matrix.*9\+2/.test(t) : t === 'v:=9+2';
      certo(q(fim + ' devolve a digitação à mesma fórmula'), r.length === 1 && inteiro && await foco() === r[0].id, [r, await foco()]);
      if (A) certo(q('retenção na volta de ' + fim), await n.js('window.__recusas') > 0);
    }
  },
  async transicao(q) {
    // Controle com o mesmo ritmo e sem retenção: Esc deixa a linha selecionada.
    // O 9 volta ao fim dela. O clique posterior ao Enter não leva a outra linha.
    await nova(); await lugar(); await digita('q:=17⎋9', 6); await calma(A + 400);
    certo(q('Esc simples, o próximo caractere reabre a linha'), tem(await textos(), ['q:=179']), await ver());
    const separa = await n.js("typeof document.querySelector('.pagina math-field')?._mathfield?.stopCoalescingUndo === 'function'");
    certo(q('o editor permite separar a digitação mesmo sem blur'), separa);
    await nova(); await lugar(); await digita('d:=1⎋á', 40); await calma(A + 400);
    certo(q('acento depois do Esc'), tem(await textos(), ['d:=1á']), await ver());
    await nova(); await lugar(); await digita('m:=x⎋^2', 40); await calma(A + 400);
    certo(q('circunflexo depois do Esc'), tem(await textos(), ['m:=x^2']), await ver());
    await nova(); await lugar(); await digita('d:=3⎋', 40);
    const altGr = async (key, code, vk) => {
      for (const type of ['rawKeyDown', 'char', 'keyUp']) await n.cdp('Input.dispatchKeyEvent',
        { type, key, code, windowsVirtualKeyCode: vk, modifiers: 3, ...(type === 'char' ? { text: key } : {}) });
    };
    await altGr('[', 'Digit8', 56); await digita('m', 40); await altGr(']', 'Digit9', 57); await calma(A + 400);
    certo(q('colchetes com AltGr depois de Esc'), /3.*(?:lbrack|\[).*m.*(?:rbrack|\])/.test((await textos())[0]), await ver());
    await nova(); await lugar(); await digita('p:=23⎋7↶', 9); await calma(A + 400);
    certo(q('Ctrl+Z depois do Esc só desfaz o 7'), tem(await textos(), ['p:=23']), await ver());
    await nova(F('r1', 25, 'a := 1')); await lugar(270);
    await digita('b:=2⏎c:=37', 5); await abre('r1'); await digita('6⏎', 7); await calma(A + 850);
    certo(q('após Enter, uma nova linha antes do clique em outra'), tem(await textos(), ['a:=16', 'b:=2', 'c:=37']), await ver());
    n.caixa.gravado = {}; n.caixa.proximo = path.join(pasta, 'transicao.mcl'); await ctrl('s');
    for (let k = 0; k < 50 && !Object.keys(n.caixa.gravado).length; k++) await dorme(100);
    const texto = Object.values(n.caixa.gravado)[0] ?? '';
    certo(q('as três linhas chegaram ao arquivo'), ['a := 16', 'b := 2', 'c := 37'].every(t => texto.includes(t)), texto);

    // Em 450 ms de retenção e 60 ms por tecla o 3 mudou de linha sem aviso:
    // b:=23 e c:=7. Conferir os dois conteúdos e a ordem, inclusive na gravação.
    await nova(F('r1', 25, 'a := 1')); await lugar(270);
    await digita('b:=2⏎c:=37', 60); await abre('r1'); await digita('6⏎', 60); await calma(A + 850);
    certo(q('60 ms: o dígito 3 pertence a c, nunca a b'), tem(await textos(), ['a:=16', 'b:=2', 'c:=37']), await ver());
    n.caixa.gravado = {}; n.caixa.proximo = path.join(pasta, 'digito.mcl'); await ctrl('s');
    for (let k = 0; k < 50 && !Object.keys(n.caixa.gravado).length; k++) await dorme(100);
    const gravado = Object.values(n.caixa.gravado)[0] ?? '';
    certo(q('60 ms: arquivo preserva b:=2 e c:=37'), /^b := 2\r?$/m.test(gravado) && /^c := 37\r?$/m.test(gravado), gravado);
  },
  async lugar(q) {
    const barra = `document.querySelector('[role="search"] input')`;
    await nova(); await lugar(); await digita('a:=12'); await dorme(Math.min(A / 2, 700)); await ctrl('f'); await n.ate(barra); await dorme(150); await digita('b7'); await calma(A); let r = await ver();
    certo(q('a busca fica com o foco e com as teclas dela'), await n.js(`document.activeElement===${barra}&&${barra}.value`) === 'b7' && tem(r.map((x) => curto(x.t)), ['a:=12']), [await foco(), r]);
    await nova(F('r1', 30, 'a := 12')); await lugar(300); await digita('b:=34'); await dorme(Math.min(A / 2, 700)); await lugar(500, 400); await dorme(100); await digita('c:=5⏎'); await calma(2 * A); certo(q('clique em outro lugar: a linha fica, e as teclas vão para a nova'), tem((await textos()).sort(), ['a:=12', 'b:=34', 'c:=5']), await ver());
    await nova(F('r1', 30, 'a := 12')); await lugar(300); await digita('b:=34'); await abre('r1'); await digita('9⏎'); await calma(2 * A); certo(q('outra linha aberta: cada uma com as suas teclas'), tem(await textos(), ['a:=129', 'b:=34']), await ver());
    await nova(); await lugar(); await digita('b:=34'); await dorme(500); await n.js(`(()=>{const b=document.createElement('div');b.setAttribute('role','alertdialog');b.innerHTML='<button id=prova>x</button>';document.body.append(b);b.firstChild.focus()})()`); await calma(A); certo(q('uma pergunta aberta fica com o foco, e a linha com o que se digitou'), (A < 500 || await foco() === 'prova') && tem(await textos(), ['b:=34']), [await foco(), await ver()]);
    // o laço acaba: linha desfeita, folha trocada
    const parou = async (nome) => { await dorme(1000); const k = await n.js('window.__recusas'); await dorme(700); certo(q(nome), await n.js('window.__recusas') === k, [k, await n.js('window.__recusas')]); };
    await nova(); await lugar(); await digita('b'); await dorme(60); await digita('⎋⎋'); await parou('Esc: ninguém mais tenta o foco'); await nova(F('r1', 30, 'a := 12')); await lugar(300); await dorme(60); await n.js(`(()=>{window.__atraso=1e9})()`); await digita('b:=3'); await dorme(1200); certo(q('o foco que nunca chega: a linha já está na tela'), (await textos())[1] === 'b:=3', await ver()); await digita('4⏎c:=7⏎'); await calma(1500); certo(q('e as outras também, sem foco nenhum'), tem(await textos(), ['a:=12', 'b:=34', 'c:=7']), await ver());
    n.caixa.gravado = {}; n.caixa.proximo = path.join(pasta, 'g.mcl'); await lugar(500); await digita('d:=8'); await ctrl('s'); await dorme(2500); const g = Object.values(n.caixa.gravado)[0] ?? ''; certo(q('salvar sem o foco ter chegado grava a linha'), /d := 8/.test(g) && /c := 7/.test(g), g);
    await ctrl('n'); await dorme(700); await n.js(`[...document.querySelectorAll('button')].find(b=>/^Não salvar/.test(b.textContent.trim()))?.click()`); await dorme(700); certo(q('folha nova'), (await ver()).length === 0, await ver()); await parou('folha nova: ninguém mais tenta o foco');
  },
};
try { if (parte && !PARTES[parte]) throw new Error('não há a parte ' + parte); for (const a of ATRASOS) for (const [nome, faz] of Object.entries(PARTES)) if (!parte || parte === nome) { A = a; await faz((x) => `${a / 1000} s, ${x}`); } } catch (e) { ruins++; console.log('PAROU', e.message, JSON.stringify(await ver().catch(() => null))); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`foco atrasado${parte && `, ${parte}`}: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
