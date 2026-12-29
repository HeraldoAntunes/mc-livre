// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A linha com a conta presa, recortada ou copiada e colada, ganha outro id, e o aviso vai junto; e não aparece onde não deve: linha certa, cópia consertada, id reaproveitado depois do Desfazer, arquivo salvo e reaberto.
// Programa montado, motor de verdade, sempre depois de a conta terminar. Uso: node testes/apoio/preso-na-copia-no-navegador.mjs [web/dist] [linhas|folhas|falso|arquivo|campo]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';
const [dist = path.join(import.meta.dirname, '../../dist'), parte = ''] = process.argv.slice(2), n = await comMotor(dist); let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, ok ? '' : JSON.stringify(r ?? '').slice(0, 900)); };
await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;window.__f=0;window.__h=Date.now();T.invoke=async(c,a)=>{if(c!=='calcular_latex')return i(c,a);window.__f++;try{return await i(c,a)}finally{window.__f--;window.__r=1;window.__h=Date.now()}}})()` });
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); await dorme(80); };
const ctrl = (k) => tecla(k, `Key${k.toUpperCase()}`, k.toUpperCase().charCodeAt(0), 2), esc = () => tecla('Escape', 'Escape', 27), enter = async () => { await n.especial('Enter', 13); await dorme(250); };
const calma = async () => { await dorme(900); await n.ate(`window.__r&&!window.__f&&Date.now()-window.__h>1200`, 90000); await dorme(300); };
const ver = () => n.js(`[...document.querySelectorAll('.pagina .regiao[data-id]')].map(e=>({id:e.dataset.id,f:e.querySelector('math-field')?.value??'',r:[...e.querySelectorAll('math-field')].at(-1)?.value??'',nota:[...e.querySelectorAll('.nota')].map(x=>x.textContent.trim()).join(' | ')}))`);
const quais = (r) => r.map((x) => (/→/.test(x.nota) ? 'A' : '-')).join(''), avisos = async (q, nome) => { await calma(); const r = await ver(); certo(nome, quais(r) === q, [q, quais(r), r]); return r; };
const digita = async (t) => { for (const c of t) { if (c === '▸') await n.especial('ArrowRight', 39); else if (c === '◂') await n.especial('ArrowLeft', 37); else await n.digitar('abnt2', c === '^' ? '^ ' : c); await dorme(8); } };
let p;
const lugar = (y, x = 90) => n.clicar(p[0] + x, p[1] + y);
async function linha(t, y, x) { await lugar(y, x); await digita(t[0]); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(200); await digita(t.slice(1)); await enter(); }
async function folha(linhas, espera = true) {
  await n.js('localStorage.clear();sessionStorage.clear()'); await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); p = await n.ate(`(()=>{const f=document.querySelector('.pagina')?.getBoundingClientRect();return f?.width?[f.x,f.y]:null})()`); await dorme(250);
  for (const [j, t] of linhas.entries()) await linha(t, 60 + j * 70);
  if (espera) await calma();
}
const meio = (k) => n.js(`(()=>{const r=document.querySelectorAll('.pagina .regiao[data-id]')[${k}].querySelector('math-field').getBoundingClientRect();return[r.right-3,r.y+r.height/2]})()`);
const escolher = async (k) => { await n.clicar(...await meio(k)); await dorme(120); };
const entrar = async (k) => { await n.clicar(...await meio(k), 2); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(200); await n.especial('End', 35); };
const comando = async (id) => { const ok = await n.js(`(async()=>{const d=()=>new Promise(r=>setTimeout(r,80)),q=(i)=>document.querySelector('nav.menus [data-id="'+i+'"]'),sub=${JSON.stringify(id)}.startsWith('idioma_')?'idioma':${JSON.stringify(id)}.startsWith('notacao_')?'numeros':'';for(const t of document.querySelectorAll('nav.menus .titulo')){t.click();await d();if(sub&&q(sub)){q(sub).click();await d()}const b=q(${JSON.stringify(id)});if(b){b.click();return true}t.click();await d()}return false})()`); if (!ok) throw new Error('sem o comando ' + id); await dorme(150); };
const naoSalvar = async () => { await dorme(300); await n.js(`[...document.querySelectorAll('button')].find(b=>/^Não salvar/.test(b.textContent.trim()))?.click()`); await dorme(500); };
const refazer = async (k, t) => { await entrar(k); await ctrl('a'); await tecla('Backspace', 'Backspace', 8); await digita(t); await enter(); };
const UMA = ['k:=4', '(k^2+9)/5='], CINCO = ['k:=4', 'abs(k^2-20)=', 'root(8;1/2+2)=', '(k^2+9)/5=', '(k^2▸+9)/5='];
const PARTES = {
  async linhas() {
    await folha(UMA); await avisos('-A', 'digitada: avisa'); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); let r = await avisos('-AA', 'copiar e colar'); certo('a colada tem outro id, e o mesmo número', r[1].id !== r[2].id && /838\{\.\}860/.test(r[2].r), r);
    await lugar(500); await ctrl('v'); await avisos('-AAA', 'colar de novo'); await ctrl('z'); await avisos('-AA', 'desfazer a segunda colagem'); await ctrl('y'); await avisos('-AAA', 'refazer a segunda colagem');
    await ctrl('z'); await ctrl('z'); await avisos('-A', 'desfazer as duas'); await ctrl('y'); await ctrl('y'); await avisos('-AAA', 'refazer as duas');
    await escolher(3); await ctrl('c'); await lugar(600); await ctrl('v'); await avisos('-AAAA', 'a cópia da cópia');
    await folha(UMA); await escolher(1); await ctrl('x'); await avisos('-', 'recortar'); await lugar(400); await ctrl('v'); r = await avisos('-A', 'recortar e colar'); certo('a recortada tem outro id', r[1].id !== 'r2', r);
    await ctrl('z'); await ctrl('z'); await avisos('-A', 'desfazer a colagem e o recorte: a original, com o aviso'); await ctrl('y'); await ctrl('y'); await avisos('-A', 'refazer o recorte e a colagem');
    await escolher(1); await comando('copiar'); await lugar(500); await comando('colar'); await avisos('-AA', 'copiar e colar pelo menu');
    await entrar(2); await tecla('Escape', 'Escape', 27); await esc(); await avisos('-AA', 'entrar na cópia e sair com Esc'); await entrar(2); await digita('=');  await enter(); await calma(); certo('escrever mais na cópia: a conta continua presa, e o aviso também', /→/.test((await ver())[2].nota), await ver());
    await folha(CINCO); await avisos('-AAA-', 'abs, root, fração e a certa'); await esc(); await ctrl('a'); await ctrl('c'); await lugar(560); await ctrl('v'); await avisos('-AAA--AAA-', 'várias linhas juntas'); await ctrl('z'); await ctrl('y'); await avisos('-AAA--AAA-', 'várias: desfazer e refazer');
    await esc(); await ctrl('a'); await ctrl('x'); await lugar(300); await ctrl('v'); await avisos('-AAA--AAA-', 'recortar e colar tudo');
    await folha(['k:=4', 'abs(k^2-20)='], false); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await avisos('-AA', 'copiar e colar antes de a conta terminar, com abs ainda por desenhar');
    await folha(['k:=4', 'v:=[2^3+1|5]', '(1/2+3)/7=']); await avisos('-AA', 'matriz e fração'); await esc(); await ctrl('a'); await ctrl('c'); await lugar(400); await ctrl('v'); await avisos('-AA-AA', 'matriz e fração coladas');
    await folha(UMA); const [x, y] = await meio(1); await n.cdp('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 }); for (const d of [30, 90, 200]) await n.cdp('Input.dispatchMouseEvent', { type: 'mouseMoved', x: x + d, y: y + d, button: 'left', buttons: 1 }); await n.cdp('Input.dispatchMouseEvent', { type: 'mouseReleased', x: x + 200, y: y + 200, button: 'left', clickCount: 1 });
    r = await avisos('-A', 'arrastar'); const [x2, y2] = await meio(1); certo('a linha saiu do lugar, com o mesmo id', r[1].id === 'r2' && Math.abs(x2 - x) > 50 && y2 > y + 50, [x, y, x2, y2]);
  },
  async folhas() {
    await folha(CINCO); await esc(); await ctrl('a'); await comando('inserir_secao'); await calma(); let r = await ver(); const secao = await n.js(`document.querySelector('[title="Fechar a seção"],[aria-label="Fechar a seção"]')?.closest('.regiao')?.dataset.id??null`); certo('a seção foi criada', !!secao, r);
    const abre = (t) => n.js(`[...document.querySelectorAll('[title="${t} a seção"],[aria-label="${t} a seção"]')].at(-1).click()`), quantos = async () => (await ver()).filter((q) => /→/.test(q.nota)).length;
    const naSecao = async () => { const c = await n.js(`(()=>{const r=document.querySelector('[data-id="${secao}"]').getBoundingClientRect();return[r.right-60,r.y+r.height/2]})()`); await n.clicar(...c); await dorme(150); };
    await naSecao(); await ctrl('c'); await lugar(780); await ctrl('v'); await calma(); r = await ver(); certo('a seção inteira, aberta: três avisos em cada', await quantos() === 6 && r.length >= 10, r);
    await abre('Fechar'); await calma(); certo('a seção colada, fechada', await quantos() === 3, await ver()); await abre('Abrir'); await calma(); certo('a seção colada, aberta de novo', await quantos() === 6, await ver());
    await ctrl('z'); await ctrl('z'); await ctrl('z'); await calma(); certo('desfeita a colagem da seção', await quantos() === 3, await ver());
    await abre('Fechar'); await dorme(300); await naSecao(); await ctrl('c'); await lugar(500); await ctrl('v'); await calma(); certo('copiada fechada: nada à vista', await quantos() === 0, await ver()); await abre('Abrir'); await calma(); certo('copiada fechada, colada e aberta: três avisos', await quantos() === 3, await ver());
    // outra folha: o que se copiou numa se cola na outra
    await folha(UMA); await esc(); await ctrl('a'); await ctrl('c'); await comando('novo'); await naoSalvar(); r = await ver(); certo('folha nova, vazia', r.length === 0, r); await lugar(200); await ctrl('v'); await avisos('-A', 'copiada numa folha e colada em outra'); await ctrl('z'); await ctrl('y'); await avisos('-A', 'na outra folha: desfazer e refazer');
    Object.defineProperty(n.caixa, 'recuperar', { get: () => n.caixa.copias.slice(-1) }); await comando('notacao_ponto'); await n.ate(`performance.now()<9000&&document.querySelectorAll('.pagina .regiao[data-id]').length===2`, 30000); await avisos('-A', 'a linha colada, com outra notação');
  },
  async falso() {
    await folha(['k:=4', '(k^2▸+9)/5=']); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await avisos('---', 'a linha certa, colada: sem aviso');
    await folha(UMA); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await avisos('-AA', 'a presa, colada'); await refazer(2, '(k^2▸+9)/5='); await avisos('-A-', 'consertar a cópia não mexe na original'); await escolher(2); await ctrl('c'); await lugar(500); await ctrl('v'); await avisos('-A--', 'a cópia consertada, copiada: sem aviso');
    await folha(UMA); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await calma(); await refazer(1, '(k^2▸+9)/5='); await avisos('--A', 'consertar a original não mexe na cópia'); await lugar(500); await ctrl('v'); await avisos('--AA', 'o que se copiou antes do conserto continua preso');
    // o Desfazer devolve o contador de ids: a linha nova fica com o id da que se desfez
    await folha(UMA); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await calma(); await ctrl('z'); await linha('k^29◂+▸▸=', 400); await avisos('-A-', 'linha nova, com o id da colagem desfeita: sem aviso');
    await folha(['k:=4', 'k^2+9=']); await avisos('-A', 'digitada sem parênteses'); await ctrl('z'); await linha('k^29◂+▸▸=', 400); await avisos('--', 'linha nova, com o id da digitada e desfeita: sem aviso');
    await folha(['k:=4', '2*3=']); await entrar(1); await ctrl('a'); await n.colar('(k^2+9)/5='); await dorme(150); await enter(); await avisos('--', 'texto de fora: sem aviso'); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await avisos('---', 'texto de fora, e a linha copiada: sem aviso');
  },
  // por dentro do editor: Ctrl+A e Ctrl+C na fórmula aberta, e Ctrl+V em outra. A área de transferência é de mentira, para não mexer na do Windows
  async campo() {
    const SINK = `document.activeElement.shadowRoot.activeElement`, evento = (tipo) => n.js(`(()=>{if('${tipo}'!=='paste')window.__dt=new DataTransfer();${SINK}.dispatchEvent(new ClipboardEvent('${tipo}',{clipboardData:window.__dt,bubbles:true,cancelable:true,composed:true}));return Object.fromEntries([...window.__dt.types].map(t=>[t,window.__dt.getData(t)]))})()`);
    const nova = async (y, antes = '', depois = '') => { await lugar(y); await digita(antes || '0'); await n.ate(`document.activeElement?.tagName==='MATH-FIELD'`); await dorme(250); if (!antes) await tecla('Backspace', 'Backspace', 8); await evento('paste'); await dorme(150); await digita(depois); await enter(); };
    await folha([...UMA, '(k^2▸+9)/5=']); await avisos('-A-', 'digitadas'); await entrar(1); await ctrl('a'); const dt = await evento('copy'); certo('nada do aviso na área de transferência', Object.keys(dt).length > 1 && !/pres[oa]|anotad|escrita|trecho/i.test(JSON.stringify(dt)), dt); await enter();
    await nova(400); await avisos('-A-A', 'copiada por dentro e colada em linha nova'); await nova(470, 'y:='); await avisos('-A-AA', 'colada no meio de outra conta');
    await entrar(2); await ctrl('a'); await evento('copy'); await enter(); await nova(540); await avisos('-A-AA-', 'a certa, copiada por dentro: sem aviso');
    await entrar(1); await ctrl('a'); await evento('copy'); await enter(); await n.js(`(()=>{const t=window.__dt.getData('text/plain');window.__dt=new DataTransfer();window.__dt.setData('text/plain',t)})()`); await nova(610); await avisos('-A-AA--', 'só o texto, como de outro programa: sem aviso');
    await folha(['k:=4', 'abs(k^2-20)=', '(k^2+9)/5=']); await entrar(2); await ctrl('a'); await evento('cut'); await enter(); await nova(400); await avisos('-AA', 'recortada por dentro e colada');
    await entrar(1); await ctrl('a'); await evento('copy'); await enter(); await nova(470); await avisos('-AAA', 'abs, copiada por dentro');
    // k^29, seta para a esquerda e +: quem voltou ao expoente quis pôr o + ali. O grupo é igual ao preso, e só não avisa porque nada foi anotado
    await folha([...UMA, 'k^29◂+▸▸*2=']); await avisos('-A-', 'posto no expoente de propósito: sem aviso'); await entrar(1); await n.cdp('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'ArrowLeft', code: 'ArrowLeft', windowsVirtualKeyCode: 37, modifiers: 8 }); const so = await evento('copy'); await enter();
    await nova(400, 'k^29◂+▸▸*2'); const r = await avisos('-A--', 'colar só o = da linha presa numa linha dessas não traz o aviso'); certo('o trecho era só o =', !/9/.test(so['text/plain']) && /2\+9.*=/.test(r[3].f), [so, r]);
  },
  async arquivo() {
    await folha(UMA); await escolher(1); await ctrl('c'); await lugar(400); await ctrl('v'); await avisos('-AA', 'antes de salvar'); n.caixa.gravado = {}; n.caixa.proximo = path.join(os.tmpdir(), 'mc-preso-copia.mcl'); await ctrl('s'); await dorme(1200);
    const texto = Object.values(n.caixa.gravado)[0] ?? '', dados = (await n.pedir({ abrir: texto })).resultado, chaves = new Set(); JSON.stringify(dados, (k, v) => { chaves.add(k); return v; });
    certo('o arquivo foi gravado, sem nada do aviso', texto.length > 50 && !/pres[oa]|anotad|escrita|trecho|expoente/i.test(texto + [...chaves]), [texto, [...chaves]]);
    const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-preso-')), arq = path.join(pasta, 'f.mcl'); fs.writeFileSync(arq, texto); n.caixa.proximo = arq;
    await escolher(1); await ctrl('c'); await ctrl('o'); await n.ate(`!document.querySelector('.selecionada')`); await avisos('---', 'o arquivo aberto por cima: sem aviso'); await lugar(500); await ctrl('v'); await avisos('---A', 'copiada antes de abrir o arquivo, e colada nele: só a colada avisa');
    await n.cdp('Page.reload'); await dorme(1000); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await dorme(300); await ctrl('o'); await n.ate(`document.querySelectorAll('.pagina .regiao[data-id]').length===3`); const r = await avisos('---', 'salvo, fechado e reaberto: sem aviso, como está nos limites conhecidos'); certo('e com o mesmo número', /838\{\.\}860/.test(r[1].r) && /838\{\.\}860/.test(r[2].r), r); fs.rmSync(pasta, { recursive: true, force: true });
  },
};
try { if (parte && !PARTES[parte]) throw new Error('não há a parte ' + parte); for (const [nome, faz] of Object.entries(PARTES)) if (!parte || parte === nome) await faz(); } catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); }
console.log(`conta presa, na cópia${parte && `, ${parte}`}: ${total} provas, ${ruins} erradas`); process.exit(ruins ? 1 : 0);
