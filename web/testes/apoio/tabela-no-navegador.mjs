// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// o quadro Tabela de dados com o que vem depois do número: a notação científica entra inteira, e o texto que não é unidade não some. Cola, insere e soma com o motor de verdade,
// no Edge sem janela. Não é da suíte rápida. Uso: node testes/apoio/tabela-no-navegador.mjs [web/dist] [pasta das fotos]
// MC_CATALOGO_MS=6000 atrasa o catálogo de unidades do motor em toda a prova, como num computador lento.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-tabela-')), fotos = process.argv[3];
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
const ATRASO = Number(process.env.MC_CATALOGO_MS ?? 0);
n.caixa.catalogo = () => dorme(ATRASO);
let ruins = 0, total = 0;
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
const foto = async (nome) => { if (fotos) await n.foto(path.join(fotos, nome)); };
/** Folha nova com o catálogo do motor já na tela; `window.__r`: os últimos resultados do motor. */
async function nova() {
  await n.cdp('Page.reload'); await dorme(1200); n.limparMorta();
  await n.js(`(()=>{const T=window.__TAURI_INTERNALS__,i=T.invoke;T.invoke=async(c,a)=>{const r=await i(c,a);if(c==='calcular_latex')window.__r=(r.resultado??r).blocos;return r}})()`);
  const p = await n.ate(`(()=>{const r=document.querySelector('.pagina')?.getBoundingClientRect();return r?.width?[r.x,r.y]:null})()`);
  await dorme(1500);
  await n.clicar(p[0] + 80, p[1] + 80);
  return p;
}
const quadro = () => n.js(`(()=>{const q=document.querySelector('[aria-label="Tabela de dados"]');if(!q)return null;const t=(s)=>[...q.querySelectorAll(s)].map(e=>e.innerText.trim());
  return{erros:t('.erro'),avisos:t('.aviso'),perguntas:t('.pergunta'),celulas:t('tbody td'),unidade:q.querySelector('[aria-label="Unidade da coluna 1"]')?.value??null,inserir:!q.querySelector('.principal').disabled}})()`);
const lido = async () => { await dorme(250); await n.ate(`!document.querySelector('.esperando')`); return quadro(); }; // com as unidades já na tela
async function escrever(texto, ler = lido) { // na caixa do quadro, como quem cola nela
  await n.js(`(()=>{const c=document.querySelector('[aria-label="Células coladas da planilha"]');c.value=${JSON.stringify(texto)};c.dispatchEvent(new Event('input',{bubbles:true}))})()`);
  return ler();
}
async function inserirESomar(p, conta) {
  await n.botao('Inserir na folha'); await n.ate(`document.querySelectorAll('.regiao').length===1`); await dorme(300);
  await n.clicar(p[0] + 80, p[1] + 420); await n.digitar('abnt2', conta); await dorme(300);
  await n.especial('Enter', 13); await n.ate(`document.querySelectorAll('.regiao math-field').length>2`, 60000); await dorme(300); // num PC lento o motor demora: espera o resultado, e não um tempo fixo
  return n.js(`[...document.querySelectorAll('.regiao math-field')].map(m=>m.value).join('  //  ')`);
}

try {
  let p = await nova(), q, r;
  await n.colar('Carga\r\n1,50E+03\r\n2,50E+03\r\n3,10E+03\r\n');
  await n.ate(`document.querySelector('[aria-label="Tabela de dados"]')`); await dorme(300);
  q = await lido(); certo('as três células do relatório', q, q.inserir && !q.avisos.length && !q.erros.length && !q.perguntas.length && q.unidade === '' && q.celulas.join() === '1,50e03,2,50e03,3,10e03');
  await foto('tabela-cientifica-quadro.png');
  r = await inserirESomar(p, 'soma(Carga)='); certo('a soma é 7100', r, r.split('  //  ').at(-1) === '7{.}100');
  await foto('tabela-cientifica-folha.png');

  p = await nova(); await n.colar('1\t2\n3\t4'); await n.ate(`document.querySelector('[aria-label="Tabela de dados"]')`);
  q = await escrever('1,50E+03\n2,50E+03\n3,10E+03'); certo('sem título, pergunta', q, !q.inserir && q.perguntas.length === 1 && /1,50e03/.test(q.perguntas[0]));
  await n.botao('Uma coluna', '.pergunta'); q = await quadro(); certo('respondida, entra inteira', q, q.inserir && q.celulas.join() === '1,50e03,2,50e03,3,10e03');
  q = await escrever('Custo\n3,5 mil\n2,5 mil'); certo('mil é recusado', q, !q.inserir && /"mil" muda o valor/.test(q.erros.join()));
  q = await escrever('Giro\n1,5 rpm\n2,5 rpm'); certo('unidade que o programa não conhece', q, !q.inserir && /não conhece "rpm"/.test(q.erros.join()));
  q = await escrever('Preço\nR$ 1,50\nR$ 2,50'); certo('dinheiro', q, !q.inserir);
  q = await escrever('Queda (V)\n1,5E+03 V\n2,5E+03 V'); certo('potência e unidade conhecida', q, q.inserir && q.unidade === 'V' && q.celulas.join() === '1,5e03,2,5e03' && /foi para a coluna/.test(q.avisos.join()));
  await n.botao('Uma matriz só'); r = await n.js(`[...document.querySelectorAll('.caixa input.curta')].at(-1).value`); certo('na matriz, a unidade vai junto', r, r === 'V');

  // CSV de vírgula com unidade nos títulos, com inteiros e com potência de dez
  const colunas = () => n.js(`[1,2].map(k=>[document.querySelector('[aria-label="Nome da coluna '+k+'"]')?.value,document.querySelector('[aria-label="Unidade da coluna '+k+'"]')?.value].join(' ')).join()`);
  await n.botao('Um vetor por coluna');
  q = await escrever('Tempo (s),Distância (m)\n1,5\n2,9\n3,12'); r = await colunas(); certo('títulos com unidade, inteiros', [q, r], q.inserir && q.celulas.join(' ') === '1 5 2 9 3 12' && r === 'Tempo s,Distância m');
  q = await escrever('Tempo (s),Tensão (V)\n0.5,3.39E-04\n1.0,4.10E-04'); r = await colunas(); certo('títulos com unidade, potência', [q, r], q.inserir && q.celulas.join(' ') === '0,5 3,39e-04 1,0 4,10e-04' && r === 'Tempo s,Tensão V');
  // a letra da turma, e a unidade que não se confunde com ela
  q = await escrever('1,5 V\n2,5 V'); certo('1,5 V entra direto', q, q.inserir && q.unidade === 'V' && !q.perguntas.length && /unidade V/.test(q.avisos.join()));
  q = await escrever('7 A\n8 A'); certo('7 A na mesma célula pergunta', q, !q.inserir && /A é unidade\?/.test(q.perguntas.join()));
  q = await escrever('7\tA\n8\tA'); certo('letra sozinha pergunta', q, !q.inserir && q.perguntas.length === 1 && /A é unidade\?/.test(q.perguntas[0]));
  await n.botao('É unidade', '.pergunta'); q = await quadro(); certo('é unidade', q, q.inserir && q.unidade === 'A' && !q.perguntas.length);
  await escrever(''); await escrever('7\tA\n8\tA'); await n.botao('Não, é outra coluna', '.pergunta'); q = await quadro(); certo('é a turma', q, q.inserir && q.unidade === '' && !q.perguntas.length);
  q = await escrever('x y\n1 100\n2 200'); await n.botao('2 colunas', '.pergunta'); q = await quadro(); certo('colunas por espaço', q, q.inserir && q.celulas.join(' ') === '1 100 2 200');

  // o arquivo do disco, pelo mesmo leitor
  const csv = path.join(pasta, 'dados.csv'); fs.writeFileSync(csv, 'Carga\r\n1,50E+03\r\n2,50E+03\r\n3,10E+03\r\n'); n.caixa.proximo = csv;
  await n.botao('Abrir arquivo CSV'); await n.ate(`document.querySelector('.caixa')?.innerText.includes('dados.csv')`); await dorme(300);
  q = await quadro(); certo('CSV aberto do disco', q, q.inserir && q.celulas.join() === '1,50e03,2,50e03,3,10e03');

  // o catálogo de unidades que demora: nada entra antes de ele chegar, e a tabela é lida quando ele chega, com o quadro aberto
  const cru = async (texto) => { await n.colar('1\t2\n3\t4'); await n.ate(`document.querySelector('[aria-label="Tabela de dados"]')`); return escrever(texto, async () => { await dorme(400); return quadro(); }); };
  let soltar; const segurar = () => { const porta = new Promise((ok) => { soltar = ok; }); n.caixa.catalogo = () => porta; };
  const diz = () => n.js(`document.querySelector('.caixa').innerText`);
  segurar(); await nova(); q = await cru('Giro\n1,5 rpm\n2,5 rpm');
  certo('sem o catálogo, rpm não entra', q, !q.inserir && q.unidade === null && /Carregando as unidades/.test(await diz())); await foto('tabela-carregando.png');
  soltar(); q = await lido(); certo('o catálogo chega, e rpm é recusado', q, !q.inserir && /não conhece "rpm"/.test(q.erros.join()));
  segurar(); await nova(); q = await cru('Queda (V)\n1,5\n2,5'); certo('sem o catálogo, nem a unidade certa entra', q, !q.inserir && !q.celulas.length);
  soltar(); q = await lido(); certo('o catálogo chega, e V entra', q, q.inserir && q.unidade === 'V');
  // o catálogo que falha: o quadro diz, e tentar de novo resolve
  n.caixa.catalogo = () => 'falha'; await nova(); q = await cru('Queda (V)\n1,5\n2,5');
  await n.ate(`document.querySelector('.caixa').innerText.includes('Não consegui carregar as unidades')`, 30000); q = await quadro();
  certo('a falha é dita, e nada entra', q, !q.inserir && !q.celulas.length); await foto('tabela-falhou.png');
  n.caixa.catalogo = null; await n.botao('Tentar de novo'); q = await lido(); certo('tentar de novo resolve', q, q.inserir && q.unidade === 'V');
  // a lista do autocompletar pedida antes da hora abre quando o catálogo chega
  segurar(); p = await nova(); await n.digitar('abnt2', 'k'); await dorme(500);
  for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key: ' ', code: 'Space', windowsVirtualKeyCode: 32, modifiers: 2 });
  await dorme(500); const itens = () => n.js(`document.querySelectorAll('[role=option]').length`); r = [await itens()];
  soltar(); await dorme(1500); r.push(await itens()); certo('autocompletar: a lista cresce quando o catálogo chega', r, r[1] > r[0]);
} catch (e) { ruins++; console.log('FALHA', e.message); await foto('tabela-falha.png'); } finally { await n.fim(); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`${total - ruins} de ${total} certos`);
process.exit(ruins ? 1 : 0);
