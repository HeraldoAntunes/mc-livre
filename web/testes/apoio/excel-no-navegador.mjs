// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Abrir um .xlsx no quadro Tabela de dados: escolher a planilha e a faixa, conferir, inserir e desfazer de uma vez, com o motor de verdade. Edge sem janela.
// Não é da suíte rápida. Uso: node testes/apoio/excel-no-navegador.mjs [web/dist] [pasta das fotos]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs';
import { dorme } from './navegador.mjs';
import { planilha, folha } from './xlsx-de-teste.mjs';

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-excel-')), fotos = process.argv[3];
const n = await comMotor(process.argv[2] ?? path.join(import.meta.dirname, '../../dist'));
let ruins = 0, total = 0;
const certo = (nome, r, ok) => { total++; if (!ok) ruins++; console.log(ok ? 'certo ' : 'ERRADO', nome, JSON.stringify(r)); };
const foto = async (nome) => { if (fotos) await n.foto(path.join(fotos, nome)); };
const cel = (r, v) => typeof v === 'number' ? `<c r="${r}"><v>${v}</v></c>` : `<c r="${r}" t="inlineStr"><is><t xml:space="preserve">${v}</t></is></c>`;
const linhas = (ls) => ls.map(([k, cs, mais = '']) => `<row r="${k}"${mais}>${Object.entries(cs).map(([l, v]) => cel(l + k, v)).join('')}</row>`).join('');
const RELATORIO = folha(linhas([[1, { A: 'Ensaio de tração' }], [3, { B: 'd (mm)', C: 'F (kN)', E: 'obs' }], [4, { B: 0.5, C: 1.25, E: 'ok' }], [5, { B: 1, C: 2.5 }, ' hidden="1"'], [6, { B: 1.5, C: 3.75 }], [9, { B: 'Total', C: 7.5 }]]));
const arquivo = (nome, bytes) => { const p = path.join(pasta, nome); fs.writeFileSync(p, bytes); n.caixa.proximo = p; };
const varias = () => planilha([{ nome: 'Capa', xml: folha(linhas([[1, { A: 'Relatório' }]])) }, { nome: 'Dados', xml: RELATORIO }, { nome: 'Velha', xml: folha(linhas([[1, { A: 1, B: 2 }], [2, { A: 3, B: 4 }]])), estado: 'hidden' }]);

async function nova() {
  await n.cdp('Page.reload'); await dorme(1200); n.limparMorta();
  const p = await n.ate(`(()=>{const r=document.querySelector('.pagina')?.getBoundingClientRect();return r?.width?[r.x,r.y]:null})()`);
  await n.pedir({ catalogo: true }); await dorme(600); await n.clicar(p[0] + 80, p[1] + 80);
  await n.colar('1\t2\n3\t4'); await n.ate(`document.querySelector('[aria-label="Tabela de dados"]')`); await n.ate(`!document.querySelector('.esperando')`);
}
const quadro = () => n.js(`(()=>{const q=document.querySelector('[aria-label="Tabela de dados"]');if(!q)return null;const t=(s)=>[...q.querySelectorAll(s)].map(e=>e.innerText.trim()),s=q.querySelector('select');
  return{abas:q.querySelector('.faixa')?[...s.options].map(o=>o.text):null,aba:q.querySelector('.faixa')?s.selectedOptions[0].text:null,inteira:q.querySelector('.faixa')?.placeholder??null,erros:t('.erro'),avisos:t('.aviso'),perguntas:t('.pergunta'),
    colunas:[...q.querySelectorAll('thead tr:first-child th')].slice(1).map(e=>e.innerText.trim().replace(/\\s+/g,' ')),linhas:t('tbody tr').map(x=>x.replace(/\\s+/g,' ')),nomes:[...q.querySelectorAll('[aria-label^="Nome da coluna"]')].map(e=>e.value),
    unidades:[...q.querySelectorAll('[aria-label^="Unidade da coluna"]')].map(e=>e.value),inserir:!q.querySelector('.principal').disabled,larga:q.scrollWidth>q.clientWidth+1}})()`);
const abrir = async (nome, bytes) => { arquivo(nome, bytes); await n.botao('Abrir arquivo CSV ou Excel', '.caixa'); await dorme(900); return quadro(); };
const escolherAba = async (k) => { await n.js(`(()=>{const s=document.querySelector('.caixa select');s.value='${k}';s.dispatchEvent(new Event('change',{bubbles:true}))})()`); await dorme(500); return quadro(); };
const porFaixa = async (f) => { await n.js(`(()=>{const c=document.querySelector('.faixa');c.value=${JSON.stringify(f)};c.dispatchEvent(new Event('input',{bubbles:true}))})()`); await dorme(350); return quadro(); };
const regioes = () => n.js(`document.querySelectorAll('.regiao').length`);

try {
  await nova(); let q = await abrir('ensaio.xlsx', varias());
  certo('abre na primeira planilha, e mostra as três', q, q.abas?.join() === 'Capa,Dados,Velha (escondida)' && q.aba === 'Capa' && !q.inserir);
  q = await escolherAba(1); certo('troca de planilha', q, q.aba === 'Dados' && q.inteira === 'A1:E9' && q.avisos.some((a) => /escondida/.test(a)));
  await foto('excel-1-planilha.png');
  q = await porFaixa('B3:C6'); certo('a faixa B3:C6', q, q.inserir && q.colunas.join() === 'B d (mm),C F (kN)' && q.linhas.join() === '4 0,5 1,25,5 1 2,5,6 1,5 3,75' && q.nomes.join() === 'd,F' && q.unidades.join() === 'mm,kN' && !q.larga);
  await foto('excel-2-faixa.png');
  await n.botao('Deixar de fora as linhas', '.caixa'); await dorme(500); q = await quadro();
  certo('sem as escondidas, a faixa continua', q, q.linhas.join() === '4 0,5 1,25,6 1,5 3,75' && q.colunas.length === 2);
  for (const f of ['B3-C6', 'Z1:Z9']) { q = await porFaixa(f); certo(`faixa ${f} é recusada`, q, !q.inserir && q.erros.length === 1 && /faixa/.test(q.erros[0])); }
  await foto('excel-3-recusa.png');
  await n.botao('Deixar de fora as linhas', '.caixa'); await dorme(500); q = await porFaixa('C3:C6'); certo('uma coluna só', q, q.inserir && q.colunas.join() === 'C F (kN)');
  q = await porFaixa('B3:C6'); const antes = await regioes();
  await n.botao('Inserir na folha'); await n.ate(`!document.querySelector('[aria-label="Tabela de dados"]')`); await dorme(900); const depois = await regioes();
  const valores = await n.js(`[...document.querySelectorAll('.regiao math-field')].map(m=>m.value).join(' ')`);
  certo('entram os dois vetores com a unidade', valores, depois === antes + 2 && /0\{,\}5/.test(valores) && /3\{,\}75/.test(valores) && /mm/.test(valores) && /kN/.test(valores));
  await foto('excel-4-folha.png');
  await n.js('document.activeElement?.blur()'); for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key: 'z', code: 'KeyZ', windowsVirtualKeyCode: 90, modifiers: 2 });
  await dorme(700); certo('um Desfazer tira tudo', await regioes(), await regioes() === antes);

  await nova(); q = await abrir('velho.xls', Buffer.concat([Buffer.from([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]), Buffer.alloc(600)]));
  certo('.xls é recusado, e o que estava colado fica', q, q.abas === null && q.erros.some((e) => /formato antigo/.test(e)) && q.linhas.length === 2);
  q = await abrir('cortado.xlsx', varias().slice(0, 700)); certo('arquivo cortado é recusado', q, q.erros.some((e) => /cortado ou estragado/.test(e)));
  q = await abrir('so-uma.xlsx', planilha([{ nome: 'Uma', xml: folha(linhas([[1, { A: 'x', B: 'y' }], [2, { A: 1.5, B: '1.234' }], [3, { A: 2, B: 3 }]])) }]));
  certo('número em texto com duas leituras: pergunta', q, !q.inserir && q.perguntas.length === 1 && /duas leituras/.test(q.perguntas[0]));
  await n.botao('O ponto', '.pergunta').catch(() => n.js(`document.querySelectorAll('.pergunta input')[1].click()`)); await dorme(500); q = await quadro();
  certo('respondida, a tabela aparece', q, q.inserir && !q.perguntas.length && q.linhas.join() === '2 1,5 1,234,3 2 3');
  await n.botao('Fechar a planilha', '.caixa'); await dorme(300); q = await quadro(); certo('volta a colar', q, q.abas === null && await n.js(`!!document.querySelector('.caixa textarea')`));
} catch (e) { ruins++; console.log('PAROU', e.message); } finally { await Promise.race([n.fim(), dorme(5000)]); fs.rmSync(pasta, { recursive: true, force: true }); }
console.log(`Excel na tela: ${total} provas, ${ruins} erradas`);
process.exit(ruins ? 1 : 0);
