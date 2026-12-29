// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Lê os textos visíveis da tela (web/src: .ts e .svelte) pela árvore de sintaxe e escreve um JSON com cada texto, o
// arquivo e a linha. Não muda nada no programa. Os pedaços somados com `+` e os `${...}` viram uma frase só, com campos
// entre chaves. As palavras soltas em minúscula, que podem ser código, vão para a lista se houver um terceiro caminho.
// Uso: node extrair-tela.mjs PASTA_WEB SAIDA.json [PALAVRAS.json]   (PASTA_WEB com node_modules instalado)
import { createRequire } from 'node:module';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

const web = resolve(process.argv[2]);
const pedir = createRequire(join(web, 'package.json'));
const ts = pedir('typescript');
const { parse } = await import(new URL(`file:///${join(web, 'node_modules/svelte/src/compiler/index.js').replace(/\\/g, '/')}`));

const palavras = [];
const PROPRIEDADES_DE_CODIGO = new Set(['id', 'icone', 'atalho', 'tipo', 'latex', 'exemplo', 'cor', 'classe', 'class', 'key', 'code',
  'family', 'familia', 'fonte', 'd', 'viewBox', 'type', 'role', 'style', 'href', 'src', 'comando', 'acao']);
const CHAMADAS_DE_CODIGO = /^(querySelector(All)?|closest|matches|addEventListener|removeEventListener|getElementById|createElement(NS)?|setAttribute|getAttribute|hasAttribute|removeAttribute|getContext|invoke|listen|emit|setProperty|getPropertyValue|getItem|setItem|removeItem|startsWith|endsWith|includes|indexOf|split|RegExp|matchMedia|execCommand|CustomEvent|Event|add|remove|toggle|contains|insert|executeCommand)$/;

/** Parece texto para a pessoa ler? Uma palavra de 3 letras e um espaço, um acento ou uma inicial maiúscula. */
export function pareceTexto(t) {
  const limpo = t.replace(/\{[^}]*\}/g, ' ').trim();
  if (!/\p{L}{3}/u.test(limpo)) return false;
  if (/^[#.\\]|^(https?|data|M\d|rgba?|var)\b|^[\w-]+\/[\w-]+$|\\(mathrm|left|frac|text)|^\w+\(|[{};]\s*$|^<\/?\w+/.test(limpo)) return false;
  return /[\u00c0-\u024f]/.test(limpo) || /\p{L}\s+\S/u.test(limpo) || /(^|\s)\p{Lu}\p{Ll}{2}/u.test(limpo);
}

function nomeDoCampo(txt, usados) {
  let n = (txt.match(/[\p{L}_$][\p{L}\p{N}_$]*/gu) ?? []).filter((x) => !/^(String|Number|Math|round|toFixed|length|esc|this|null|undefined|value|join|map|trim)$/.test(x)).pop() ?? 'valor';
  if (/length/.test(txt)) n = 'n';
  const base = n; let k = 2;
  while (usados.has(n) && usados.get(n) !== txt) n = `${base}${k++}`;
  usados.set(n, txt);
  return n;
}

function somaDeTexto(no) {
  return ts.isBinaryExpression(no) && no.operatorToken.kind === ts.SyntaxKind.PlusToken && (temTexto(no.left) || temTexto(no.right));
}
function temTexto(no) {
  if (ts.isParenthesizedExpression(no)) return temTexto(no.expression);
  return ts.isStringLiteralLike(no) || ts.isTemplateExpression(no) || somaDeTexto(no);
}

/** Junta a expressão numa frase com campos; diz também se há escolha (`a ? 'x' : 'y'`) dentro da frase. */
function frase(no, usados, info) {
  if (ts.isParenthesizedExpression(no)) return frase(no.expression, usados, info);
  if (ts.isStringLiteralLike(no)) return no.text;
  if (ts.isTemplateExpression(no)) {
    return no.head.text + no.templateSpans.map((s) => campo(s.expression, usados, info) + s.literal.text).join('');
  }
  if (somaDeTexto(no)) return frase(no.left, usados, info) + frase(no.right, usados, info);
  return campo(no, usados, info);
}
function campo(no, usados, info) {
  if (ts.isStringLiteralLike(no) || ts.isTemplateExpression(no) || somaDeTexto(no)) return frase(no, usados, info);
  const txt = no.getText();
  let escolha = false;
  (function anda(n) { if (ts.isConditionalExpression(n) && (temTexto(n.whenTrue) || temTexto(n.whenFalse))) escolha = true; n.forEachChild(anda); })(no);
  const nome = nomeDoCampo(txt, usados);
  info.campos[nome] = txt.replace(/\s+/g, ' ');
  if (escolha) info.escolhas.push(nome);
  return `{${nome}}`;
}

function daArvoreTs(codigo, arquivo, linhaBase, saida) {
  const fonte = ts.createSourceFile(arquivo, codigo, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
  const linha = (no) => fonte.getLineAndCharacterOfPosition(no.getStart()).line + linhaBase;
  (function anda(no) {
    if (ts.isImportDeclaration(no) || ts.isTypeNode(no) || ts.isTypeAliasDeclaration(no) || ts.isInterfaceDeclaration(no) || ts.isCaseClause(no) && anda(no.expression) === 0) {
      if (ts.isCaseClause(no)) no.statements.forEach(anda);
      return 0;
    }
    if (temTexto(no)) {
      const pai = no.parent;
      let onde = '';
      if (pai && ts.isPropertyAssignment(pai)) {
        if (pai.name === no) return 0;
        onde = pai.name.getText();
        if (PROPRIEDADES_DE_CODIGO.has(onde)) return 0;
      }
      if (pai && ts.isElementAccessExpression(pai)) return 0;
      if (pai && ts.isBinaryExpression(pai) && /^[=!]==?$/.test(pai.operatorToken.getText())) return 0;
      if (pai && ts.isCallExpression(pai)) {
        const f = pai.expression; onde = ts.isPropertyAccessExpression(f) ? f.name.text : f.getText();
        if (CHAMADAS_DE_CODIGO.test(onde)) return 0;
      }
      if (pai && ts.isNewExpression(pai)) onde = pai.expression.getText();
      const info = { campos: {}, escolhas: [] }, usados = new Map();
      const texto = frase(no, usados, info);
      const palavra = !pareceTexto(texto) && /^\p{Ll}{3,}$/u.test(texto); // palavra solta: pode ser código; a revisão decide
      if (palavra) palavras.push({ arquivo, linha: linha(no), onde, texto });
      if (pareceTexto(texto)) saida.push({ arquivo, linha: linha(no), onde, texto, ...(Object.keys(info.campos).length ? { campos: info.campos } : {}), ...(info.escolhas.length ? { escolhas: info.escolhas } : {}) });
      // os textos de dentro dos campos (as escolhas) entram também, para a revisão ver
      (function dentro(n) {
        if (n !== no && ts.isConditionalExpression(n)) { for (const r of [n.whenTrue, n.whenFalse]) anda(r); return; }
        n.forEachChild(dentro);
      })(no);
      return 0;
    }
    no.forEachChild(anda);
    return 0;
  })(fonte);
}

const ATRIBUTOS = new Set(['title', 'aria-label', 'placeholder', 'alt', 'label', 'aria-description', 'rotulo', 'dica', 'titulo', 'nome', 'texto']);
function doSvelte(codigo, arquivo, saida) {
  const arv = parse(codigo, { modern: true });
  const linhaDe = (pos) => codigo.slice(0, pos).split('\n').length;
  for (const s of [arv.instance, arv.module]) if (s) daArvoreTs(codigo.slice(s.content.start, s.content.end), arquivo, linhaDe(s.content.start), saida);
  const expressao = (e, onde) => {
    const ini = saida.length;
    daArvoreTs(`(${codigo.slice(e.start, e.end)})`, arquivo, linhaDe(e.start), saida);
    for (let k = ini; k < saida.length; k++) saida[k].onde ||= onde;
  };
  const juntar = (nos) => { // texto e {expressão} vizinhos formam uma frase só
    const usados = new Map(), info = { campos: {}, escolhas: [] }; let t = '';
    for (const n of nos) {
      if (n.type === 'Text') t += n.data;
      else {
        const f = ts.createSourceFile('x.ts', `(${codigo.slice(n.expression.start, n.expression.end)})`, ts.ScriptTarget.Latest, true);
        t += campo(f.statements[0].expression.expression, usados, info);
      }
    }
    return { texto: t.replace(/\s+/g, ' ').trim(), info };
  };
  const registra = (nos, onde) => {
    if (!nos.length) return;
    const { texto, info } = juntar(nos);
    const temLetra = nos.some((n) => n.type === 'Text' && /\p{L}{2}/u.test(n.data));
    if (temLetra && (pareceTexto(texto) || onde === 'nó')) saida.push({ arquivo, linha: linhaDe(nos[0].start + (nos[0].data?.match(/^\s*/)?.[0].length ?? 0)), onde, texto, ...(Object.keys(info.campos).length ? { campos: info.campos } : {}), ...(info.escolhas.length ? { escolhas: info.escolhas } : {}) });
    for (const n of nos) if (n.type === 'ExpressionTag') expressao(n.expression, onde);
  };
  (function anda(no) {
    if (!no || typeof no !== 'object') return;
    if (no.type === 'Fragment') {
      let grupo = [];
      for (const f of no.nodes) {
        if (f.type === 'Text' || f.type === 'ExpressionTag') grupo.push(f);
        else { registra(grupo, 'nó'); grupo = []; anda(f); }
      }
      registra(grupo, 'nó');
      return;
    }
    if (no.type === 'Attribute') {
      const v = Array.isArray(no.value) ? no.value : no.value && typeof no.value === 'object' ? [no.value] : [];
      if (ATRIBUTOS.has(no.name)) registra(v, `@${no.name}`);
      if (ATRIBUTOS.has(no.name) && !v.some((n) => n.type === 'Text')) return;
      if (!ATRIBUTOS.has(no.name) && !/^(class|style|id|d|viewBox|type|role|href|src)$/.test(no.name)) for (const n of v) if (n.type === 'ExpressionTag') expressao(n.expression, `@${no.name}`);
      return;
    }
    for (const [k, v] of Object.entries(no)) {
      if (k === 'expression' && v?.type && !['Fragment'].includes(v.type) && no.type !== 'ExpressionTag') { if (/^(OnDirective|HtmlTag|AttachTag)$/.test(no.type)) expressao(v, no.type); continue; }
      if (['parent', 'metadata', 'test', 'context', 'instance', 'module', 'css', 'options'].includes(k)) continue;
      if (Array.isArray(v)) v.forEach(anda); else if (v && typeof v === 'object' && v.type) anda(v);
    }
  })(arv.fragment);
}

const saida = [];
for (const nome of readdirSync(join(web, 'src'), { recursive: true }).map(String).sort()) {
  if (!/\.(ts|svelte)$/.test(nome) || /prova\.ts$|\.d\.ts$/.test(nome)) continue; // prova.ts é página interna
  const caminho = join(web, 'src', nome), arquivo = 'web/' + relative(web, caminho).replace(/\\/g, '/');
  const codigo = readFileSync(caminho, 'utf8').replace(/\r\n/g, '\n');
  if (nome.endsWith('.svelte')) doSvelte(codigo, arquivo, saida); else daArvoreTs(codigo, arquivo, 1, saida);
}
const vistos = new Set();
const unicos = saida.filter((s) => { const k = `${s.arquivo}|${s.linha}|${s.texto}`; if (vistos.has(k)) return false; vistos.add(k); return true; });
writeFileSync(process.argv[3], JSON.stringify(unicos, null, 1) + '\n');
if (process.argv[4]) writeFileSync(process.argv[4], JSON.stringify(palavras, null, 1) + '\n');
console.log(`${unicos.length} textos na tela, ${new Set(unicos.map((s) => s.texto)).size} distintos, ${unicos.filter((s) => s.escolhas).length} com escolha dentro da frase`);
