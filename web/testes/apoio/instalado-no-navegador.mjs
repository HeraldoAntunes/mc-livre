// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O que o teste com o programa instalado achou (rc.2), no programa montado e com o motor de verdade: o Esc e o Ctrl+O nos quadros da Ajuda, a folha que vem na linha de comando, a grade guardada, o nome
// sugerido depois de Recuperar, e o circunflexo no campo de letras, no título e no texto. Uso: node testes/apoio/instalado-no-navegador.mjs [web/dist]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-instalado-')), n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const certo = (nome, ok, r) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r ?? '').slice(0, 260)); };
const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
const esc = () => tecla('Escape', 'Escape', 27), ctrl = (k) => tecla(k, `Key${k.toUpperCase()}`, k.toUpperCase().charCodeAt(0), 2);
const nota = () => n.js(`document.querySelector('.nota[role=status]')?.textContent.trim()??''`), ids = () => n.js(`[...document.querySelectorAll('.regiao[data-id]')].map(e=>e.dataset.id)`);
const folha = (nome, id, texto) => { const p = path.join(pasta, nome); fs.writeFileSync(p, `mc-livre 1\ntitulo: Titulo da folha\npapel: A4 retrato\n\n::: formula {id=${id} x=20 y=30 w=40 h=8}\n${texto}\n:::\n`); return p; };
const recarregar = async () => { await n.cdp('Page.reload'); await dorme(900); n.limparMorta(); await n.ate(`document.querySelector('.pagina')`); await dorme(700); };
try {
  const a = folha('aula 1.mcl', 'b1', 'a := 2'), b = folha('outra.mcl', 'b7', 'a := 3');
  // B2: a folha da linha de comando, e o motivo quando não dá
  n.caixa.comando = { caminho: a, nome: 'aula 1.mcl' }; await recarregar(); await n.ate(`document.querySelector('[data-id=b1]')`);
  certo('a folha do comando abre', (await ids()).join() === 'b1', await ids());
  await recarregar(); certo('recarregar a página não abre de novo', !(await ids()).length, await ids());
  n.caixa.comando = { erro: 'sumiu.mcl: o arquivo não está mais lá' }; await recarregar(); await dorme(2500); certo('a que não dá para abrir diz qual e por quê', /sumiu\.mcl: o arquivo não está mais lá/.test(await nota()), await nota());
  // B4: Sobre, Atalhos e Licenças
  for (const q of ['Sobre', 'Atalhos', 'Licenças']) {
    n.caixa.comando = { caminho: a, nome: 'aula 1.mcl' }; await recarregar(); await n.ate(`document.querySelector('[data-id=b1]')`);
    await n.botao('Ajuda'); await dorme(250);
    await n.js(`[...document.querySelectorAll('[role=menuitem],[role=menu] button')].find(e=>e.textContent.trim().startsWith(${JSON.stringify(q)}))?.click()`); await dorme(350);
    const aberto = await n.js(`!!document.querySelector('.fundo .caixa')`), foco = await n.js(`!!document.activeElement?.closest('.caixa')`);
    n.caixa.proximo = b; await ctrl('o'); await dorme(900);
    certo(`${q}: abre com o foco nele, e o Ctrl+O não troca a folha por trás`, aberto && foco && (await ids()).join() === 'b1', [aberto, foco, await ids()]);
    await n.js(`document.activeElement?.blur()`); await esc(); await dorme(250);
    certo(`${q}: o Esc fecha, mesmo sem o foco`, !(await n.js(`!!document.querySelector('.fundo .caixa')`)), '');
    await ctrl('o'); await n.ate(`document.querySelector('[data-id=b7]')`); certo(`${q}: fechado, o Ctrl+O volta a abrir`, (await ids()).join() === 'b7', '');
  }
  // B6: a grade fica guardada; depois de Recuperar, o Salvar sugere o nome do arquivo
  const semGrade = () => n.js(`!!document.querySelector('.paginas.sem-grade')`);
  await n.js(`localStorage.setItem('mclivre.grade','nao')`); await recarregar(); certo('a grade desligada continua desligada', await semGrade(), '');
  await n.botao('Exibir'); await dorme(250); await n.js(`[...document.querySelectorAll('[role=menu] *')].find(e=>/^Grade/.test(e.textContent.trim())&&e.closest('button,[role^=menuitem]'))?.closest('button,[role^=menuitem]').click()`); await dorme(300);
  certo('ligada de novo pelo menu, também se guarda', !(await semGrade()) && await n.js(`localStorage.getItem('mclivre.grade')`) === 'sim', '');
  n.caixa.recuperar = [{ doc: 'd1', rev: 3, nome: 'aula 1.mcl', quando: '2026-12-26T09:00:00', texto: fs.readFileSync(a, 'utf8') }]; await recarregar();
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;T.invoke=(c,a)=>{if(c==='escolher_arquivo')window.__sugerido=a.sugerido;return i(c,a)}})()`);
  await n.js(`[...document.querySelectorAll('.recuperar button')][0]?.click()`); await n.ate(`document.querySelector('[data-id=b1]')`); n.caixa.proximo = null; await ctrl('s'); await dorme(700);
  certo('depois de Recuperar, sugere o nome do arquivo', await n.js('window.__sugerido') === 'aula 1.mcl', await n.js('window.__sugerido'));
  n.caixa.recuperar = [];
  // B1: o campo de letras, o editor com Shift+vogal e o Desfazer, e o texto, que não muda
  await recarregar(); const p = await n.js(`(()=>{const r=document.querySelector('.pagina').getBoundingClientRect();return[r.x,r.y,r.width/210]})()`), em = (x, y) => n.clicar(p[0] + x * p[2], p[1] + y * p[2]);
  const valor = () => n.js(`[...document.querySelectorAll('math-field')].find(m=>!m.readOnly)?.value??null`);
  await em(40, 40); await dorme(200); for (const c of '2^a') await n.digitar('abnt2', c); await dorme(300); certo('2^a é potência', await valor() === '2^{a}' || await valor() === '2^a', await valor());
  const desfaz = async () => { const v = []; for (let k = 0; k < 3; k++) { await ctrl('z'); await dorme(200); v.push(await valor()); } return JSON.stringify(v); }, abnt = await desfaz();
  await esc(); await recarregar(); await em(40, 40); await dorme(200); for (const c of '2^a') await n.digitar('americano', c); await dorme(300); const am = await desfaz(); certo('o Desfazer anda como no teclado em que o ^ não é acento', abnt === am, [abnt, am]);
  await esc(); await recarregar(); await em(40, 40); await dorme(200); await n.digitar('abnt2', '2'); await dorme(300);
  await n.js(`(()=>{const m=[...document.querySelectorAll('math-field')].find(m=>!m.readOnly);m.value='x';m.position=m.lastOffset;m._mathfield.onInput('ê')})()`); await dorme(200); certo('o ê que chega pronto depois do x é potência', /^x\^\{?e\}?$/.test(await valor() ?? ''), await valor());
  await n.js(`(()=>{const m=[...document.querySelectorAll('math-field')].find(m=>!m.readOnly);m.value='';m._mathfield.onInput('ê')})()`); await dorme(200); certo('sem nada antes, é a letra', /ê/.test(await valor() ?? ''), await valor());
  await esc(); await dorme(200);
  await em(40, 80); await dorme(200); await ctrl('t'); await dorme(500); for (const c of 'voc') await n.digitar('abnt2', c); await n.digitar('abnt2', 'ê'); await dorme(300);
  const texto = await n.js(`document.activeElement?.innerText??document.activeElement?.value`); certo('no texto, você é você', /você/.test(texto ?? ''), texto);
  // campo de letras: um texto que o motor não lê
  const cru = folha('cru.mcl', 'c1', '3,0·108'); n.caixa.comando = { caminho: cru, nome: 'cru.mcl' }; await recarregar(); await n.ate(`document.querySelector('[data-id=c1]')`); await dorme(600);
  const ha = await n.js(`(()=>{const e=document.querySelector('[data-id=c1] .texto-cru');if(!e)return null;const r=e.getBoundingClientRect();return[r.right-3,r.y+r.height/2]})()`);
  if (ha) { await n.clicar(...ha, 2); await dorme(400); await tecla('End', 'End', 35); await n.digitar('abnt2', '^a'); await dorme(300); const v = await n.js(`document.querySelector('[data-id=c1] .texto-cru')?.value`); certo('no campo de letras, também é expoente', /108\^a$/.test(v ?? ''), v); }
  else certo('há campo de letras', false, await n.js(`document.querySelector('[data-id=c1]')?.innerText`));
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`instalado: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
