// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// A ordem da folha não muda sozinha. Folhas sorteadas, com vizinhos na mesma linha, frações, matrizes, gráficos, campo do aluno e mensagem que aparece e
// some, trancadas e livres: abrir, digitar, esperar a tela parar, salvar e abrir de novo. As regiões têm de ficar na mesma ordem, e as contas têm de dar o
// que dá uma conta feita aqui, na ordem das posições em que a folha nasceu. Toda folha dá outro valor a um nome já definido: é aí que a ordem aparece.
// As folhas de controle têm uma região por linha; se uma delas falha, desconfie primeiro da prova. Edge sem janela, com o motor de verdade.
// Uso: node testes/apoio/ordem-sorteada-no-navegador.mjs [web/dist] [folhas sorteadas, 16] [semente, 2026] [só esta folha: 7, ou caso1-livre; ou controle: só as de controle]
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { comMotor } from './comMotor.mjs'; import { dorme } from './navegador.mjs';

const FOLHAS = Number(process.argv[3] || 16), SEMENTE = Number(process.argv[4] || 2026), SO = process.argv[5];
const ESPERA = Number(process.env.MC_ESPERA ?? 1); // o mesmo de comMotor.mjs, para o computador ocupado

// ---------- a folha: cada região tem o texto, e a conta que ela faz com os valores dos nomes (em JavaScript, sem o motor) ----------

/** Sorteio com semente (mulberry32): a mesma semente e o mesmo número dão a mesma folha, sozinha ou com as outras. */
function sorteio(semente) {
  let s = semente >>> 0;
  const de01 = () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const inteiro = (a, b) => a + Math.floor(de01() * (b - a + 1));
  return { inteiro, um: (lista) => lista[inteiro(0, lista.length - 1)], chance: (p) => de01() < p };
}
const define = (nome, valor) => ({ texto: `${nome} := ${valor}`, nome, valor });
const CAMPO = 'm := "falta preencher" * 1 [kg]\ncampo: livre';
const campo = (valor) => ({ texto: valor === null ? CAMPO : `m := ${valor} [kg]\ncampo: livre`, nome: 'm', valor: valor ?? 0, campo: true });
const grafico = (nome) => ({ texto: `variavel: x\nde: 0\nate: 2\npontos: 11\ncurva: x * ${nome}`, tipo: 'grafico', w: 129.5, h: 87 });
/** As contas: x, y e z são nomes já definidos; a massa m vem do campo, em kg. */
const CONTAS = [
  (x, y) => ({ texto: `${x} + 2 * ${y} =`, conta: (v) => v[x] + 2 * v[y] }),
  (x, y) => ({ texto: `${x} * ${y} =`, conta: (v) => v[x] * v[y] }),
  (x) => ({ texto: `m * ${x} =`, conta: (v) => v.m * v[x], kg: true }),
  (x, y) => ({ texto: `${x} / (${y} + 7) =`, conta: (v) => v[x] / (v[y] + 7) }),
  (x) => ({ texto: `m / (7 * ${x}) =`, conta: (v) => v.m / (7 * v[x]), kg: true }),
  (x, y, z) => ({ texto: `(${x} + 1) / (${y} / 3 + ${z}) =`, conta: (v) => (v[x] + 1) / (v[y] / 3 + v[z]) }),
  (x, y, z) => ({ texto: `[${x}; ${y} | 2; ${x} + ${y}] * ${z} =`, conta: (v) => [v[x], v[y], 2, v[x] + v[y]].map((q) => q * v[z]) }),
];

const em = (x, y, r) => ({ w: 40, h: 9, ...r, x, y });
/** `digitar`: [{ em: id, texto, vale }] na ordem; `vale` é o valor que a definição passa a ter (o recusado não tem). */
function folha(nome, trancada, regioes, digitar = [], controle = false) {
  return { nome, trancada, controle, digitar, regioes: regioes.map((r, k) => ({ id: `r${k + 1}`, ...r })) };
}
const caso1 = (trancada) => folha(`caso1-${trancada ? 'trancada' : 'livre'}`, trancada, [em(20, 20, define('d', 1)), em(20, 30, campo(2)), em(90, 30, define('d', 4)),
  em(20, 40, CONTAS[2]('d'))], [{ em: 'r2', texto: '2[g]' }, { em: 'r2', texto: '5', vale: 5 }]);
const caso2 = (trancada, valor) => folha(`${valor === null ? 'caso2' : 'so-abrir'}-${trancada ? 'trancada' : 'livre'}`, trancada, [em(20, 20, define('d', 1)), em(20, 32, campo(valor)),
  em(20, 44, { texto: 'm / 7850 [kg/m^3] =' }), em(95, 44, define('d', 4)), em(20, 65, CONTAS[2]('d'))], valor === null ? [{ em: 'r2', texto: '5', vale: 5 }] : []);
const FIXAS = [caso1(true), caso1(false), caso2(true, null), caso2(false, null), caso2(true, 5), caso2(false, 5)];

function sortear(numero) {
  const s = sorteio(SEMENTE * 1000 + numero), nomes = ['a', 'b', 'd'], controle = numero % 4 === 0, regioes = [], linhas = s.inteiro(5, 8);
  let y = 20, temGrafico = false, mudou = null; // mudou: o nome que o vizinho acabou de redefinir, e que a linha de baixo usa quase sempre
  const por = (x, r) => regioes.push(em(x, y, r)), nome = () => (mudou && s.chance(0.8) ? mudou : s.um(nomes));
  const nova = () => { mudou = s.um(nomes); return define(mudou, s.inteiro(11, 99)); }, conta = () => s.um(CONTAS)(nome(), nome(), nome());
  for (const q of nomes) { por(20, define(q, s.inteiro(1, 9))); y += 10; }
  const modo = s.um(['campo', 'recusado', 'abrir', 'definicao']), trancada = modo === 'definicao' ? false : s.chance(0.5), cheio = modo === 'abrir' || modo === 'definicao';
  por(20, campo(cheio ? s.inteiro(2, 30) : null)); const m = `r${regioes.length}`;
  if (!controle && s.chance(0.7)) por(s.um([75, 85, 95]), nova());
  y += s.um([10, 15]);
  for (let k = 0; k < linhas && y <= 210; k++) {
    if (!temGrafico && y <= 100 && s.chance(0.15)) { // o gráfico é largo: o vizinho dele fica depois da borda
      temGrafico = true; por(20, grafico(nome())); if (!controle) por(160, nova()); y += 95; continue;
    }
    por(20, conta());
    if (controle) { y += s.um([15, 25]); por(20, nova()); } else if (s.chance(0.85)) por(s.um([75, 85, 95, 110, 130]), s.chance(0.75) ? nova() : conta());
    y += s.um([10, 15, 20]);
  }
  por(20, CONTAS[2](nome())); y += 15; por(20, CONTAS[0]('a', 'b')); y += 15; por(20, CONTAS[1]('d', 'd'));
  const valor = s.inteiro(2, 30), digitar = modo === 'abrir' ? [] : modo === 'definicao' ? [{ em: 'r1', texto: '12345', junta: true, vale: Number(`${regioes[0].valor}12345`) }]
    : [...(modo === 'recusado' ? [{ em: m, texto: '2[g]' }] : []), { em: m, texto: `${valor},5`, vale: valor + 0.5 }];
  return { ...folha(String(numero), trancada, regioes, digitar, controle), modo };
}

/** A ordem do formato (docs/FORMATO.md, 2): página, altura do topo e, com menos de 2,5 mm de diferença, da esquerda para a direita. */
function emOrdem(regioes) {
  const falta = regioes.map((r) => ({ pagina: 1, ...r })).sort((a, b) => a.pagina - b.pagina || a.y - b.y), ordem = [];
  while (falta.length) {
    const linha = falta.filter((r) => r.pagina === falta[0].pagina && r.y - falta[0].y < 2.5).sort((a, b) => a.x - b.x);
    ordem.push(...linha); for (const r of linha) falta.splice(falta.indexOf(r), 1);
  }
  return ordem;
}
/** A conta à parte: de cima para baixo, na ordem em que a folha nasceu, com o que se digitou. */
function contas(f) {
  const v = {}, saida = {}, digitado = Object.fromEntries(f.digitar.filter((d) => d.vale !== undefined).map((d) => [d.em, d.vale]));
  for (const r of emOrdem(f.regioes)) {
    if (r.nome) v[r.nome] = digitado[r.id] ?? r.valor;
    else if (r.conta) saida[r.id] = { valores: [r.conta(v)].flat(), kg: !!r.kg };
  }
  return saida;
}
const ARQUIVO = (f) => `mc-livre 1\ntitulo: prova\npapel: A4 retrato\n${f.trancada ? 'so_campos: sim\n' : ''}\n`
  + f.regioes.map((r) => `::: ${r.tipo ?? 'formula'} {id=${r.id} x=${r.x} y=${r.y} w=${String(r.w).replace('.', ',')} h=${r.h}}\n${r.texto}\n:::\n`).join('\n');
const posicoes = (texto) => [...texto.matchAll(/^::: (?:formula|grafico) \{([^\n]*)\}$/gm)].map(([, a]) => {
  const n = (c, padrao) => Number((new RegExp(`(?:^| )${c}=([\\d,.-]+)`).exec(a)?.[1] ?? padrao).replace(',', '.'));
  return { id: /(?:^| )id=(\S+)/.exec(a)[1], pagina: n('pagina', '1'), x: n('x'), y: n('y') };
});
/** `0{,}4285714286\,\mathrm{kg}`, `1{,}5\cdot 10^{-4}` ou uma matriz: os números, e se vêm em kg. */
function lido(latex) {
  const numeros = latex.replace(/\\begin\{\w*\}|\\end\{\w*\}/g, '').split(/&|\\\\/).map((p) => {
    const m = /^(-?[\d.]+)(?:(?:\\cdot|\\times)10\^\{?(-?\d+)\}?)?$/.exec(p.replace(/(\d)\{\.\}(?=\d{3})/g, '$1').replace(/\{,\}/g, '.').replace(/\\mathrm\{\w+\}|\\[,:;! ]|\s/g, ''));
    return m ? Number(m[1]) * 10 ** Number(m[2] ?? 0) : NaN;
  });
  return { numeros, kg: /\\mathrm\{kg\}/.test(latex) };
}
const confere = (certo, latex) => { const l = lido(latex ?? ''); return l.kg === certo.kg && l.numeros.length === certo.valores.length && l.numeros.every((x, k) => Math.abs(x - certo.valores[k]) <= 2e-9 * Math.abs(certo.valores[k])); };

/** As diferenças de uma folha, numa etapa: a ordem das posições gravadas e o valor de cada conta. */
function diferencas(f, etapa, gravado, tela) {
  const certos = contas(f), textos = Object.fromEntries(f.regioes.map((r) => [r.id, r.texto.split('\n')[0]])), erros = [];
  const era = emOrdem(f.regioes).map((r) => r.id), ficou = emOrdem(posicoes(gravado)).map((r) => r.id);
  if (era.join() !== ficou.join()) { const k = era.findIndex((id, i) => id !== ficou[i]); erros.push(`${etapa}, ordem, a partir de ${era[k]} (${textos[era[k]]}): esperado ${era.slice(k).join(' ')}; saiu ${ficou.slice(k).join(' ')}`); }
  for (const [id, certo] of Object.entries(certos)) {
    if (!confere(certo, tela[id]?.valor)) erros.push(`${etapa}, região ${id} (${textos[id]}): esperado ${certo.valores.map((x) => +x.toPrecision(10)).join(' ')}${certo.kg ? ' kg' : ''}; saiu ${tela[id]?.valor ?? 'nada'}${tela[id]?.nota ? ` (${tela[id].nota})` : ''}`);
  }
  return erros;
}

// ---------- o programa ----------

const pasta = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-ordem-')), inicio = Date.now();
/** Uma janela do programa, com o motor dela. Devolve quem prova uma folha e quem a fecha. */
async function janela() {
  const n = await comMotor(process.argv[2] || path.join(import.meta.dirname, '../../dist'));
  const tecla = async (key, code, vk, modifiers = 0) => { for (const type of ['rawKeyDown', 'keyUp']) await n.cdp('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: vk, modifiers }); };
  // O que ainda vai acontecer na página: os pedidos sem resposta e as esperas de menos de 1 s (a conta sai 400 ms depois da mudança; as de 1 s só mostram o botão Cancelar). O setInterval que ouve o agente não conta.
  await n.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{
  const T=window.__TAURI_INTERNALS__,pedir=T.invoke,por=window.setTimeout.bind(window),tirar=window.clearTimeout.bind(window),esperas=new Set();let fora=0;
  T.invoke=async(c,a)=>{if(/^agente_/.test(c))return pedir(c,a);fora++;try{return await pedir(c,a)}finally{fora--}};
  window.setTimeout=(f,ms=0,...a)=>{if(typeof f!=='function'||ms>=1000)return por(f,ms,...a);const id=por(()=>{esperas.delete(id);f(...a)},ms);esperas.add(id);return id};
  window.clearTimeout=(id)=>{esperas.delete(id);tirar(id)};
  window.__pendente=()=>fora+esperas.size;
  window.__retrato=()=>JSON.stringify([...document.querySelectorAll('.regiao')].map(e=>[e.dataset.id,e.getAttribute('style'),e.offsetWidth,e.offsetHeight,e.innerText,[...e.querySelectorAll('math-field')].map(m=>m.value)]));
})()` });
  /** A tela parou: nada pendente e o mesmo retrato em cinco quadros seguidos. Uma medida que ainda mude a folha marca outra conta, e a espera recomeça. */
  async function parar() {
    const limite = Date.now() + 15000 * ESPERA;
    while (Date.now() < limite) {
      if (await n.js(`(async()=>{let antes=null;for(let k=0;k<5;k++){await new Promise(requestAnimationFrame);const r=window.__retrato();if(window.__pendente()||(k&&r!==antes))return false;antes=r}return true})()`)) return;
      await dorme(30);
    }
    throw new Error('a tela não parou de mudar');
  }
  async function abrir(arquivo, ids) {
    n.caixa.proximo = arquivo; await tecla('o', 'KeyO', 79, 2);
    await n.ate(`document.body.innerText.includes(${JSON.stringify(path.basename(arquivo))})&&${JSON.stringify(ids)}.every(i=>document.querySelector('.regiao[data-id="'+i+'"]'))`, 8000);
    await parar();
  }
  async function salvar(arquivo) {
    delete n.caixa.gravado[arquivo]; await tecla('s', 'KeyS', 83, 2);
    for (const limite = Date.now() + 8000 * ESPERA; !n.caixa.gravado[arquivo];) { if (Date.now() > limite) throw new Error('não salvou'); await dorme(20); }
    await parar(); return n.caixa.gravado[arquivo];
  }
  async function digitar(f, d) {
    const onde = `.regiao[data-id="${d.em}"] ${d.junta ? 'math-field' : '.campo-livre'}`;
    const [x, y] = await n.js(`(()=>{const e=document.querySelector(${JSON.stringify(onde)});e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()`);
    await n.clicar(x, y, f.trancada ? 1 : 2);
    await n.ate(`document.activeElement?.tagName==='MATH-FIELD'&&!document.activeElement.readOnly&&document.activeElement.closest('.regiao')?.dataset.id==='${d.em}'`, 5000); await parar();
    if (d.junta) await tecla('End', 'End', 35); else await tecla('a', 'KeyA', 65, 2);
    await n.digitar('abnt2', d.texto); await parar();
    const ficou = await n.js(`document.activeElement?.value??''`);
    if (!ficou.replace(/\\left|\\right|\\lbrack|\\rbrack|[{}\s[\]]/g, '').endsWith(d.texto.replace(/[[\]]/g, ''))) throw new Error(`o campo não recebeu ${d.texto}: ${ficou}`); // a prova não digitou o que devia
  }
  const naTela = () => n.js(`Object.fromEntries([...document.querySelectorAll('.regiao')].map(e=>[e.dataset.id,{valor:[...e.querySelectorAll('.resultado math-field')].at(-1)?.value??null,nota:[...e.querySelectorAll('.nota')].map(q=>q.textContent).join(' ')}]))`);
  let limpa = false;
  /** Abre, digita, salva e abre de novo. Devolve as diferenças; `parou` se a prova não chegou ao fim. */
  async function provar(f) {
    const nascida = path.join(pasta, `n${f.nome}.mcl`), salva = path.join(pasta, `s${f.nome}.mcl`), ids = f.regioes.map((r) => r.id);
    try {
      if (!limpa) { await n.cdp('Page.reload'); n.limparMorta(); await n.ate(`window.__pendente&&document.querySelector('.pagina')`); await parar(); limpa = true; }
      fs.writeFileSync(nascida, ARQUIVO(f)); await abrir(nascida, ids);
      for (const d of f.digitar) await digitar(f, d);
      if (f.digitar.length) { await tecla('Escape', 'Escape', 27); await parar(); }
      const primeira = await naTela(), texto = await salvar(nascida), erros = diferencas(f, 'na tela', texto, primeira);
      fs.writeFileSync(salva, texto); await abrir(salva, ids);
      const segunda = await naTela();
      return { erros: [...erros, ...diferencas(f, 'aberta de novo', await salvar(salva), segunda)] };
    } catch (e) { limpa = false; return { erros: [], parou: e.message.slice(0, 300) }; }
  }
  return { provar, fim: () => Promise.race([n.fim(), dorme(5000)]) };
}

const todas = [...FIXAS, ...Array.from({ length: FOLHAS }, (_, k) => sortear(k + 1))];
const UMA = SO !== undefined && SO !== 'controle'; // uma folha só sai com o texto dela, para abrir no programa
const escolhidas = SO === 'controle' ? todas.filter((f) => f.controle) : !UMA ? todas : [FIXAS.find((f) => f.nome === SO) ?? sortear(Number(SO))];
const janelas = await Promise.all(Array.from({ length: Math.min(2, escolhidas.length) }, janela)), saidas = [];
let vez = 0, dita = 0;
const conta = { erradas: 0, paradas: 0, controle: 0, controleRuim: 0 };
/** Diz o resultado das folhas na ordem delas, e não na de quem acabou primeiro: duas rodadas dão o mesmo texto. */
function dizer() {
  for (; saidas[dita]; dita++) {
    const f = escolhidas[dita], { erros, parou } = saidas[dita], nome = `semente ${SEMENTE}, folha ${f.nome} (${f.trancada ? 'trancada' : 'livre'}${f.modo ? `, ${f.modo}` : ''}${f.controle ? ', controle' : ''})`;
    if (f.controle) conta.controle++;
    if (parou) conta.paradas++; else if (erros.length) { conta.erradas++; if (f.controle) conta.controleRuim++; }
    console.log(parou ? 'PAROU ' : erros.length ? 'ERRADO' : 'certo ', parou ? `${nome}: ${parou}` : nome); for (const e of erros) console.log('      ', e);
    if (UMA) console.log(ARQUIVO(f));
  }
}
await Promise.all(janelas.map(async (j) => { while (vez < escolhidas.length) { const k = vez++; saidas[k] = await j.provar(escolhidas[k]); dizer(); } }));
await Promise.all(janelas.map((j) => j.fim())); fs.rmSync(pasta, { recursive: true, force: true });
console.log(`ordem sorteada: ${escolhidas.length} folhas, ${conta.erradas} erradas, ${conta.paradas} que não chegaram ao fim; de controle, ${conta.controle}, ${conta.controleRuim} erradas; semente ${SEMENTE}; ${Math.round((Date.now() - inicio) / 1000)} s`);
if (conta.controleRuim) console.log('Uma folha de controle falhou: ela não tem vizinho, e a culpa pode ser da prova.');
process.exit(conta.erradas || conta.paradas ? 1 : 0);
