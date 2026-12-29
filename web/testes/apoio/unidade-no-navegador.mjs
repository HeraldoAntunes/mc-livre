// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// W/m·K e J/kg/s*K em cada lugar em que a tela aceita unidade: o valor tem de ser o de digitar na fórmula. Edge sem janela, programa montado e motor de verdade.
// Não é da suíte rápida. Uso: node testes/apoio/unidade-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';
import { planilha, folha } from './xlsx-de-teste.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-unidade-')), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const f = (id, y, t) => `::: formula {id=${id} x=20 y=${y} w=60 h=10}\n${t}\n:::\n\n`;
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
async function abrir(corpo) {
  const arquivo = path.join(pasta, 'f.mcl'); fs.writeFileSync(arquivo, 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n' + corpo); await abrirDe(arquivo);
}
async function abrirDe(arquivo, botao = null) {
  await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); n.caixa.proximo = arquivo;
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{if(c==='calcular_latex')window.__fora++;const r=await i(c,a);if(c==='calcular_latex'){window.__fora--;window.__hora=Date.now();window.__r=(r.resultado??r).blocos}return r}})()`);
  await n.ate(`document.querySelector('.pagina')`); if (botao) await n.botao(botao); else await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id=r1]')&&window.__r`); await n.pedir({ catalogo: true }); await dorme(500);
}
const clicarEm = async (id, onde) => { await n.clicar(...await n.js(`(()=>{const c=document.querySelector('[data-id=${id}]'),e=c.querySelector(${JSON.stringify(onde)})??c,r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`), 2); await dorme(500); await tecla('End', 'End', 35); };
const limpar = async () => { await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); };
const conta = async () => { await dorme(700); await n.ate(`window.__r&&!window.__fora&&Date.now()-window.__hora>400`); return n.js(`window.__r`); };
const certo = (nome, b, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify([b?.valor, b?.unidade, b?.erro ?? b?.aviso ?? null])); };
const de = (bs, id) => bs.find((b) => b.id === id);

try {
  for (const [u, si] of [['W/m*K', 'kg*m/(s^3*K)'], ['J/kg/s*K', 'm^2/(s^3*K)']]) {
    const unidade = u.replaceAll('*', '·'), vale = (b, v = '0,8') => b?.valor === v && b.unidade === si && !b.erro;
    await abrir(f('r1', 20, '2 =')); await clicarEm('r1', 'math-field'); await limpar(); await n.digitar('abnt2', `0,8[${u}]=`); await tecla('Enter', 'Enter', 13); { const b = de(await conta(), 'r1'); certo(`${u} na fórmula`, b, vale(b)); }
    await abrir(f('r1', 20, `x := 0,8 [${si}]`) + f('r2', 40, 'x =')); await clicarEm('r2', 'math-field'); await limpar(); await n.digitar('abnt2', `x=[${u}]`); await tecla('Enter', 'Enter', 13); { const b = de(await conta(), 'r2'); certo(`${u} no resultado`, b, b?.valor === '0,8' && !b.erro); }
    await abrir(f('r1', 20, '2 =')); await clicarEm('r1', 'math-field'); await limpar(); await n.colar(`0,8 [${unidade}] =`); await tecla('Enter', 'Enter', 13); { const b = de(await conta(), 'r1'); certo(`${u} colada`, b, vale(b)); }
    await abrir(f('r1', 20, '3*x^2 + 2x =')); await clicarEm('r1', 'input.texto-cru'); await limpar(); await n.cdp('Input.insertText', { text: `0,8 [${unidade}] =` }); await tecla('Enter', 'Enter', 13); { const b = de(await conta(), 'r1'); certo(`${u} no campo de letras`, b, vale(b)); }
    await abrir(f('r1', 20, 'm := 5\ncampo: livre') + f('r2', 40, 'm =')); await clicarEm('r1', '.campo-livre'); await limpar(); await n.digitar('abnt2', `0,8[${u}]`); await tecla('Enter', 'Enter', 13); { const b = de(await conta(), 'r2'); certo(`${u} no campo do aluno`, b, vale(b)); }
    await abrir(f('r1', 20, '2 =') + '::: grafico {id=r4 x=20 y=60 w=120 h=80}\nvariavel: x\nde: 0\nate: 1\npontos: 2\ncurva: 0,8 [W/m*K]*x\n:::\n'); await clicarEm('r4', 'svg');
    if (await n.js(`(()=>{const t=document.querySelector('[data-id=r4] textarea');if(!t)return false;t.focus();t.setSelectionRange(t.value.length,t.value.length);return true})()`)) {
      await n.cdp('Input.insertText', { text: `\ncurva: 0,8 [${u}]*x*1` }); const g = de(await conta(), 'r4')?.grafico; certo(`${u} na linha do gráfico`, { erro: 'velha e nova não combinam: a velha é (W/m)*K' }, !g);
      await n.js(`(()=>{const t=document.querySelector('[data-id=r4] textarea');t.focus();t.value='variavel: x\\nde: 0\\nate: 1\\npontos: 2\\ncurva: 0,8 [${unidade}]*x';t.dispatchEvent(new Event('input',{bubbles:true}))})()`);
      const h = de(await conta(), 'r4')?.grafico; certo(`${u} na linha nova do gráfico`, { valor: h?.series[0].y, unidade: h?.unidade_y }, h?.series[0].y[1] === 0.8 && h.unidade_y === si);
    } else certo('gráfico sem linhas à vista', null, false);
    // a tabela: o título do .xlsx e a unidade escrita no quadro
    for (const [onde, titulo, escrita] of [['título do .xlsx', `k (${unidade})`, null], ['quadro', 'k', unidade]]) {
      await abrir(f('r1', 200, '2 =')); const c = (r, v) => typeof v === 'number' ? `<c r="${r}"><v>${v}</v></c>` : `<c r="${r}" t="inlineStr"><is><t>${v}</t></is></c>`;
      n.caixa.proximo = path.join(pasta, 't.xlsx'); fs.writeFileSync(n.caixa.proximo, planilha([{ nome: 'D', xml: folha(`<row r="1">${c('A1', titulo)}</row><row r="2">${c('A2', 0.8)}</row><row r="3">${c('A3', 0.6)}</row>`) }]));
      const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x+80,r.y+80]})()`); await n.clicar(...p); await n.colar('1\t2\n3\t4'); await n.ate(`document.querySelector('.caixa table')`); await n.botao('Abrir arquivo CSV', '.caixa'); await n.ate(`document.querySelector('.caixa .faixa')`); await dorme(700);
      if (escrita) await n.js(`(()=>{const c=document.querySelector('[aria-label="Unidade da coluna 1"]');c.value=${JSON.stringify(escrita)};c.dispatchEvent(new Event('input',{bubbles:true}))})()`);
      await dorme(300); await n.botao('Inserir na folha'); await n.ate(`!document.querySelector('.caixa')`); await clicarEm('r1', 'math-field'); await limpar(); await n.digitar('abnt2', 'soma(k)='); await tecla('Enter', 'Enter', 13);
      const b = de(await conta(), 'r1'); certo(`${u} no ${onde}`, b, vale(b, '1,4'));
    }
  }
  // mexer na linha muda a leitura da unidade, e a tela diz; a linha que ficou como estava, não
  await abrir(f('r1', 20, '2 =') + '::: grafico {id=r4 x=20 y=60 w=120 h=80}\nvariavel: x\nde: 0\nate: 1\npontos: 2\ncurva: 5 [W/m*K]*x\n:::\n'); await clicarEm('r4', 'svg');
  { const nota = () => n.js(`[...document.querySelectorAll('[data-id=r4] .nota')].map(e=>e.textContent).join(' ')`), antes = await nota();
    await n.js(`(()=>{const t=document.querySelector('[data-id=r4] textarea');t.focus();t.setSelectionRange(t.value.length,t.value.length)})()`); await n.cdp('Input.insertText', { text: '*2' });
    const g = de(await conta(), 'r4')?.grafico, depois = await nota();
    certo('a linha mexida diz a leitura nova', { valor: g?.series[0].y, unidade: g?.unidade_y, aviso: depois }, !/passou a ser lida/.test(antes) && /\[W\/m\*K\].*\[W\/\(m\*K\)\].*\[\(W\/m\)\*K\]/.test(depois) && g?.unidade_y === 'kg*m/(s^3*K)' && g.series[0].y[1] === 10); }
  // com o cursor ainda no campo de letras, o valor já é o de depois de sair: 0,75 × 0,0254 m
  await abrir(f('r1', 40, '3*x^2 + 2x =')); await clicarEm('r1', 'input.texto-cru'); await limpar(); await n.cdp('Input.insertText', { text: '3/4 [in] =' });
  { const b = de(await conta(), 'r1'), dentro = await n.js(`document.activeElement?.classList.contains('texto-cru')`); certo('no campo de letras, com o cursor nele', b, dentro && b?.valor === '0,01905' && b.unidade === 'm'); }
  // o texto recusado que se corrige à mão vale o mesmo que colado
  for (const [t, valor, unidade] of [['3/4 [in] =', '0,01905', 'm'], ['4186 [J/kg·K]*2 [kg]*10 [K] =', '83720', 'J'], ['1/2*x^2 =', '2', null]]) {
    await abrir(f('r0', 10, 'x := 2') + f('r1', 40, '3*x^2 + 2x =')); await clicarEm('r1', 'input.texto-cru'); await limpar(); await n.cdp('Input.insertText', { text: t }); await tecla('Enter', 'Enter', 13); await n.clicar(700, 700); await conta(); await dorme(900);
    const b = de(await conta(), 'r1'); certo(`corrigido à mão: ${t}`, b, b?.valor === valor && (b.unidade ?? null) === unidade && !b.erro);
  }
  // salvar com o cursor ainda no campo de letras: o arquivo já leva a conta certa (0,75 × 0,0254 m), e o campo continua aberto
  for (const [t, valor] of [['3/4 [in] =', '0,01905'], ['25/12/2031 =', null]]) {
    await abrir(f('r1', 40, '3*x^2 + 2x =')); await clicarEm('r1', 'input.texto-cru'); await limpar(); n.caixa.gravado = {}; await n.cdp('Input.insertText', { text: t }); await tecla('s', 'KeyS', 83, 2);
    for (let i = 0; i < 80 && !Object.keys(n.caixa.gravado).length; i++) await dorme(250);
    const aberto = await n.js(`document.activeElement?.classList.contains('texto-cru')`), gravado = Object.values(n.caixa.gravado).at(-1) ?? '', arquivo = path.join(pasta, 'g.mcl'); fs.writeFileSync(arquivo, gravado);
    await abrirDe(arquivo); const b = de(await conta(), 'r1');
    certo(`salvo com o cursor no campo: ${t}`, b, aberto && !!gravado && !gravado.includes('2x =') && (valor ? b?.valor === valor && b.unidade === 'm' && !b.erro : !!b?.erro));
  }
  // o programa caiu com o cursor no campo de letras: a cópia de recuperação, que ninguém pediu para salvar, volta com a mesma conta
  for (const [t, valor] of [['3/4 [in] =', '0,01905'], ['25/12/2031 =', null]]) {
    await abrir(f('r1', 40, '3*x^2 + 2x =')); await clicarEm('r1', 'input.texto-cru'); await limpar(); n.caixa.gravado = {}; await dorme(1500); n.caixa.copias.length = 0; await n.cdp('Input.insertText', { text: t });
    for (let i = 0; i < 80 && !n.caixa.copias.length; i++) await dorme(250);
    await dorme(1200); const aberto = await n.js(`document.activeElement?.classList.contains('texto-cru')`), copia = n.caixa.copias.at(-1); n.caixa.recuperar = copia ? [copia] : [];
    await abrirDe(null, 'Recuperar'); n.caixa.recuperar = []; const b = de(await conta(), 'r1');
    certo(`cópia de recuperação com o cursor no campo: ${t}`, b, aberto && !!copia && !Object.keys(n.caixa.gravado).length && (valor ? b?.valor === valor && b.unidade === 'm' && !b.erro : !!b?.erro));
  }
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`unidade: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
