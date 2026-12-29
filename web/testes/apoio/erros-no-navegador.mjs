// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Erros da 1.0.0 corrigidos na 1.1, provados no programa montado, com o motor de verdade: o sinal que fica ou sai do expoente e do denominador, o texto
// apagado inteiro, a lista pedida antes de o catálogo chegar e a integral que muda de altura ao reabrir. Edge sem janela. Não é da suíte rápida.
// Uso: node testes/apoio/erros-no-navegador.mjs [web/dist] [sinal,vazia,lista,integral,quadro] (sinal:0/4 faz um quarto)
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-erros-')), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
const so = (process.argv[3] ?? 'sinal,vazia,lista,integral,quadro').split(',');
let ruins = 0, total = 0;
const certo = (nome, ok, r = '') => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, typeof r === 'string' ? r : JSON.stringify(r)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const enter = () => tecla('Enter', 'Enter', 13), esc = () => tecla('Escape', 'Escape', 27);
const f = (id, y, t) => `::: formula {id=${id} x=20 y=${y} w=60 h=10}\n${t}\n:::\n\n`, REGIAO = '.pagina .regiao[data-id]';
const calma = async () => { await dorme(550); await n.ate(`!window.__fora&&Date.now()-window.__hora>350`); await dorme(150); };
async function pagina(corpo, carregou = true) {
  await n.cdp('Page.reload'); await dorme(600); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`);
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{const m=c==='calcular_latex';if(m)window.__fora++;try{return await i(c,a)}finally{if(m){window.__fora--;window.__hora=Date.now()}}}})()`);
  if (corpo) { n.caixa.proximo = path.join(pasta, 'f.mcl'); n.caixa.gravado = {}; fs.writeFileSync(n.caixa.proximo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + corpo); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('${REGIAO}')`); await calma(); return; }
  if (carregou) await dorme(500);
  await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+130]})()`));
}
const ultima = () => n.js(`(()=>{const c=[...document.querySelectorAll('${REGIAO}')].at(-1);if(!c)return null;const m=[...c.querySelectorAll('math-field')];return{latex:m[0]?.value,valor:m[1]?.value??null,nota:c.querySelector('.nota')?.textContent??null}})()`);
const centro = (id) => n.js(`(()=>{const r=document.querySelector('[data-id=${id}]').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`);

const PROVAS = {
  /** Digitado sem a seta: com um termo, o = sai; com número colado a outro fator, fica, e a mensagem ensina a seta. */
  async sinal(parte = 0, partes = 1) {
    const FICA = ['x^2y=', '1/2x=', '1/2[m]=', '2^2(3)=', '1/2sqrt(4)=', 'x^2,5y=', '2^3[m]='];
    const SAI = [['5!/3!=', '20'], ['2^3!=', '64'], ['4/5!=', '0{,}03333333333'], ['2^3=', '8'], ['1/10^3=', '0{,}001'], ['1/2,5=', '0{,}4'], ['1/2.5=', '0{,}4'], ['2^-3=', '0{,}125'], ['1/x=', '0{,}5'], ['1/y=', '0{,}3333333333'], ['x^2.5=', '5{,}656854249'], ['1/1.234,5=', null], ['3/2°=', null], ['2^10=', '1024'],
      ['1/(2x)=', '0{,}25'], ['x^(2y)=', '64'], ['1/50%=', '2'], ['1/sen(30°)=', '2'], ['100[km]/2[h]=', null], ['3/12=', '0{,}25']];
    for (const t of [...FICA, ...SAI.map(([x]) => x)].filter((_, k) => k % partes === parte)) {
      await pagina(f('r1', 15, 'x := 2') + f('r2', 25, 'y := 3'));
      await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+100,r.y+330]})()`));
      await n.digitar('abnt2', t); await enter(); await calma();
      const r = await ultima(), espera = SAI.find(([x]) => x === t);
      certo(`${espera ? 'sai  ' : 'fica '} ${t}`, espera ? !r.nota && /=\s*$/.test(r.latex) && (espera[1] === null || r.valor === espera[1]) : /ficou dentro/.test(r.nota ?? '') && !r.valor, r);
    }
  },
  /** O texto que o motor não lê, apagado inteiro: a região sai, mesmo com as teclas mais depressa que a tela. */
  async vazia() {
    for (const pausa of [300, 0, 0, 0]) for (const fim of ['esc', 'enter', 'clique']) {
      await pagina(f('r1', 15, 'x := 2') + f('t1', 40, '2x^10 ='));
      await n.clicar(...await centro('t1'), 2); await dorme(pausa);
      await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8);
      if (fim === 'esc') await esc(); else if (fim === 'enter') await enter(); else await n.clicar(700, 800);
      await dorme(700); certo(`apagar o texto (pausa ${pausa}, ${fim})`, !(await n.js(`!!document.querySelector('[data-id=t1]')`)));
    }
    await pagina(f('t1', 40, '2x^10 =')); await n.clicar(...await centro('t1'), 2); await n.digitar('abnt2', '1'); await dorme(400);
    certo('a letra digitada antes do foco entra', (await n.js(`document.querySelector('[data-id=t1] .texto-cru')?.value`)) === '2x^10 =1', await n.js(`document.querySelector('[data-id=t1] .texto-cru')?.value`));
  },
  /** Ctrl+Espaço antes de o catálogo chegar: a lista só abre se a pessoa ainda está na mesma palavra. */
  async lista() {
    for (const [nome, depois, abre] of [['parado', '', true], ['mesma palavra', 'c', true], ['outra parte', 'c*2+7', false], ['Esc', null, false]]) {
      let soltar; n.caixa.catalogo = () => new Promise((ok) => { soltar = ok; });
      await pagina(null, false); await n.digitar('abnt2', 'a:=2'); await enter(); await calma(); await n.digitar('abnt2', '3*ar'); await dorme(250);
      await tecla(' ', 'Space', 32, 2); await dorme(150);
      if (depois === null) await esc(); else await n.digitar('abnt2', depois);
      await dorme(150); soltar(); n.caixa.catalogo = null; await dorme(600); if (abre) await n.ate(`document.querySelector('.auto')`, 8000); else await dorme(1500); // na primeira vez, o motor ainda monta o catálogo
      const aberta = await n.js(`!!document.querySelector('.auto')`); certo(`catálogo chega depois: ${nome}`, aberta === abre, String(aberta));
    }
  },
  /** O que se vê depois de digitar é o que se vê ao reabrir: mesma fórmula, mesma altura, mesmos lugares. */
  async integral() {
    const lugares = () => n.js(`[...document.querySelectorAll('${REGIAO}')].map(c=>{const r=c.getBoundingClientRect(),p=c.closest('.pagina').getBoundingClientRect();return[c.dataset.id,Math.round(r.top-p.top),Math.round(r.height)]})`);
    await pagina(null); for (const t of ['integral(x^2;x;0;1)=', 'derivada(x^3;x;2)=', 'sum(k;1;4;k)=', 'abs(-2)=', '2+2=']) { await n.digitar('abnt2', t); await enter(); await calma(); }
    const antes = await lugares(); n.caixa.proximo = path.join(pasta, 'g.mcl'); n.caixa.gravado = {}; await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 80 && !Object.keys(n.caixa.gravado).length; k++) await dorme(250);
    const texto = Object.values(n.caixa.gravado).at(-1); fs.writeFileSync(n.caixa.proximo, texto ?? '');
    await n.cdp('Page.reload'); await dorme(900); await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('${REGIAO}')`); await dorme(1800);
    const depois = await lugares(); certo('digitar, salvar e reabrir dá a mesma tela', JSON.stringify(antes) === JSON.stringify(depois), { antes, depois });
  },
  /** O foco entra no quadro de versão nova, e o texto serve à cópia portátil. */
  async quadro() {
    await pagina(null); await n.botao('Ajuda'); await n.botao('Sobre'); await dorme(300); await n.botao('Ver se há'); await dorme(300);
    certo('o foco está dentro do quadro', await n.js(`!!document.activeElement?.closest('[role=dialog]')`), await n.js(`document.activeElement?.outerHTML.slice(0,90)`));
    certo('fala da cópia portátil', /port[áa]til/.test(await n.js(`document.querySelector('[role=dialog]')?.textContent??''`)));
  },
};
try { for (const p of so) { const [nome, parte] = p.split(':'); await PROVAS[nome](...(parte ? parte.split('/').map(Number) : [])); } }
catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`erros da 1.0.0: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
