// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O empurrão da folha não troca a ordem de cálculo, no programa montado, com o motor de verdade: o campo do aluno que alarga e o resultado que cresce, com d := 4 ao lado e m*d embaixo. O certo
// é 5 kg × 4 = 20 kg; com o d := 4 descendo sozinho, saía 5 kg. Também depois de salvar e reabrir. Uso: node testes/apoio/ordem-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-ordem-')), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 300)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const f = (id, x, y, t) => `::: formula {id=${id} x=${x} y=${y} w=40 h=8}\n${t}\n:::\n\n`;
async function abrir(texto) {
  const arquivo = path.join(pasta, 'f.mcl'); fs.writeFileSync(arquivo, texto); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); n.caixa.proximo = arquivo;
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__fora=0;window.__hora=Date.now();T.invoke=async(c,a)=>{const m=c==='calcular_latex';if(m)window.__fora++;try{const r=await i(c,a);if(m)window.__r=(r.resultado??r).blocos;return r}finally{if(m){window.__fora--;window.__hora=Date.now()}}}})()`);
  await n.ate(`document.querySelector('.pagina')`); await tecla('o', 'KeyO', 79, 2); await n.ate(`document.querySelector('[data-id=md]')&&window.__r`); await parada();
}
const parada = async () => { await dorme(900); await n.ate(`!window.__fora&&Date.now()-window.__hora>900`, 60000); await dorme(300); };
const conta = () => n.js(`(()=>{const b=(window.__r??[]).find(b=>b.id==='md');return[b?.valor??null,b?.unidade??null,b?.aviso??b?.erro??null]})()`);
const lugares = () => n.js(`Object.fromEntries([...document.querySelectorAll('.regiao[data-id]')].map(e=>[e.dataset.id,[parseFloat(e.style.left),parseFloat(e.style.top)]]))`);
const escrever = async (t) => { await n.clicar(...await n.js(`(()=>{const r=document.querySelector('[data-id=m] .campo-livre').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`), 2); await dorme(500); await tecla('a', 'KeyA', 65, 2); await tecla('Backspace', 'Backspace', 8); await n.digitar('abnt2', t); await parada(); };
const salvar = async () => { n.caixa.gravado = {}; await tecla('s', 'KeyS', 83, 2); for (let k = 0; k < 60 && !Object.keys(n.caixa.gravado).length; k++) await dorme(200); return Object.values(n.caixa.gravado).at(-1) ?? ''; };
const y = (texto, id) => Number(new RegExp(`id=${id} [^}]*?y=([\\d,]+)`).exec(texto)?.[1].replace(',', '.'));

try {
  for (const trancada of [true, false]) {
    const T = trancada ? 'trancada' : 'destrancada', topo = `mc-livre 1\ntitulo: prova\npapel: A4 retrato\n${trancada ? 'so_campos: sim\n' : ''}\n`;
    // a recusa do campo aparece e some: nada sai do lugar
    await abrir(topo + f('d1', 20, 20, 'd := 1') + f('m', 20, 30, 'm := 2 [kg]\ncampo: livre') + f('d4', 90, 30, 'd := 4') + f('md', 20, 40, 'm * d ='));
    let r = await conta(); certo(`${T}: começa em 2·4 = 8 kg`, r[0] === '8' && r[1] === 'kg', r); const antes = await lugares();
    await escrever('2[g]'); certo(`${T}: a recusa não move região`, JSON.stringify(await lugares()) === JSON.stringify(antes), await lugares());
    await escrever('5'); await tecla('Enter', 'Enter', 13); await parada(); r = await conta(); certo(`${T}: corrigido, 5·4 = 20 kg`, r[0] === '20' && r[1] === 'kg', r);
    certo(`${T}: todas no mesmo lugar`, JSON.stringify(await lugares()) === JSON.stringify(antes), await lugares());
    let texto = await salvar(); certo(`${T}: no arquivo também`, [['d1', 20], ['m', 30], ['d4', 30], ['md', 40]].every(([id, v]) => y(texto, id) === v), ['d1', 'm', 'd4', 'md'].map((id) => y(texto, id)));
    await abrir(texto); r = await conta(); certo(`${T}: reaberto, 20 kg`, r[0] === '20', r);
    // o resultado cresce com o valor certo e empurra o vizinho: a conta de baixo desce também
    await abrir(topo + f('d1', 20, 20, 'd := 1') + f('m', 20, 32, 'm := "falta preencher" * 1 [kg]\ncampo: livre') + f('q', 20, 44, 'm / 7850 [kg/m^3] =') + f('d4', 95, 44, 'd := 4') + f('md', 20, 56, 'm * d ='));
    await escrever('5'); await tecla('Enter', 'Enter', 13); await parada(); await dorme(1500); r = await conta(); certo(`${T}: a fração cresce, 5·4 = 20 kg`, r[0] === '20' && r[1] === 'kg', [r, await lugares()]);
    texto = await salvar(); await abrir(texto); await dorme(1500); r = await conta(); certo(`${T}: a fração, reaberto, 20 kg`, r[0] === '20', [r, await lugares()]);
  }
  // fechar e abrir a seção, com a conta de fora ao lado da última linha do conteúdo: 5·4 = 20 kg, abaixo do título e de volta ao lugar
  const topo = 'mc-livre 1\ntitulo: prova\npapel: A4 retrato\n\n', dentro = (t) => t.replace(/ w=40 h=8\}/, ' w=40 h=8 secao=s1}');
  await abrir(topo + f('d1', 20, 20, 'd := 1') + '::: secao {id=s1 x=15 y=30 w=180 h=7}\nDados\n:::\n\n' + dentro(f('m', 20, 42, 'm := "falta preencher" * 1 [kg]\ncampo: livre')) + dentro(f('q', 20, 54, 'm / 7850 [kg/m^3] =')) + dentro(f('d4', 95, 54, 'd := 4')) + f('md', 20, 75, 'm * d ='));
  await escrever('5'); await tecla('Enter', 'Enter', 13); await parada(); await dorme(1200); const cheia = await lugares(), seta = async () => { await n.clicar(...await n.js(`(()=>{const r=document.querySelector('[data-id=s1] .seta').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`)); await parada(); await dorme(600); };
  let r = await conta(); certo('seção aberta, 20 kg', r[0] === '20', [r, cheia]);
  await seta(); let l = await lugares(); r = await conta(); certo('seção fechada: a conta abaixo do título, 20 kg', r[0] === '20' && l.md[1] >= 37 && l.md[1] <= 45 && !l.m, [r, l]);
  await seta(); l = await lugares(); r = await conta(); certo('seção aberta de novo: cada uma no lugar de antes, 20 kg', r[0] === '20' && JSON.stringify(l.md) === JSON.stringify(cheia.md) && l.d4[1] === cheia.d4[1], [r, l]);
  await seta(); const fechada = await salvar(); await abrir(fechada); await seta(); await dorme(800); l = await lugares(); r = await conta();
  certo('salva fechada, reaberta e aberta: no mesmo lugar, 20 kg', r[0] === '20' && /secoes_recuo: s1 /.test(fechada) && JSON.stringify(l.md) === JSON.stringify(cheia.md), [r, l, /secoes_recuo.*/.exec(fechada)?.[0]]);
  // quebra de página no meio de uma linha torta: k * 2 vem antes do k := 10, e são 3·2 = 6
  await abrir(topo + f('k3', 15, 30, 'k := 3') + f('md', 15, 45, 'k * 2 =') + f('k10', 90, '43,6', 'k := 10')); r = await conta(); certo('linha torta, 3·2 = 6', r[0] === '6', r);
  await n.clicar(...await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect(),k=r.width/210;return[r.x+70*k,r.y+46*k]})()`)); await dorme(400); await tecla('Enter', 'Enter', 13, 2); await parada();
  const pagina = await n.js(`Object.fromEntries([...document.querySelectorAll('.pagina')].flatMap((p,i)=>[...p.querySelectorAll('.regiao[data-id]')].map(e=>[e.dataset.id,i+1])))`); r = await conta();
  certo('a quebra leva a linha inteira, e continua 6', r[0] === '6' && pagina.md === 2 && pagina.k10 === 2 && pagina.k3 === 1, [r, pagina]);
  // a da esquerda um pouco mais baixa, com um resultado que alarga até a da direita: ninguém fica por cima, e 2·3 = 6 vem antes do a := 10
  await abrir(topo + f('a', 20, 30, 'a := 2') + f('m', 20, 61, 'c := 1/3 + 1/7 + 1/9 + 1/11 + sqrt(2) + sqrt(3) + sqrt(5) + sqrt(7) + sqrt(11)') + f('md', 90, 60, 'a * 3 =') + f('a2', 90, 75, 'a := 10'));
  const cobrem = () => n.js(`(()=>{const r=[...document.querySelectorAll('.regiao[data-id]')].map(e=>[e.dataset.id,e.getBoundingClientRect()]),o=[];for(const [i,a] of r)for(const [j,b] of r)if(i<j&&Math.min(a.right,b.right)-Math.max(a.left,b.left)>4&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>4)o.push(i+' '+j);return o})()`);
  await dorme(600); r = await conta(); l = await lugares(); const juntas = await cobrem(); certo('alargou até a vizinha: nenhuma por cima da outra, 6', r[0] === '6' && !juntas.length && l.md[1] > 61, [r, juntas, l]);
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`ordem: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
