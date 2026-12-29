// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Todo texto visível da tela sai do catálogo (idiomas/pt-BR/tela.json), por t('chave', { campos }). Lê o código pela árvore
// de sintaxe e falha com frase solta, chave que não existe, campo com nome errado ou chave que ninguém usa. O que não é
// texto para a pessoa, ou ainda depende do motor, está em FICA, com o motivo.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
import { parse } from 'svelte/compiler';
import { emPortugues } from './apoio/fonte.mjs';

const SRC = fileURLToPath(new URL('../src/', import.meta.url));
const TELA = JSON.parse(readFileSync(new URL('../../idiomas/pt-BR/tela.json', import.meta.url), 'utf8'));
const ARQUIVOS = readdirSync(SRC, { recursive: true }).map((f) => String(f).replace(/\\/g, '/')).filter((f) => /\.(ts|svelte)$/.test(f)
  && !/^(App\.svelte|prova\.ts|idioma\.ts|sintaxe\.ts|textos\.ts)$|\.d\.ts$/.test(f)).sort(); // App e prova: página interna, que o usuário não vê

const NOMES = /^(MC Livre|Heraldo Antunes|EngineeringPaper\.xyz|MathLive|MathJax|Apache 2\.0|Svelte|Tauri|Python|THIRD-PARTY-NOTICES\.md)$/;
const FONTES = /^(Segoe UI|Times New Roman|Arial|Georgia|Courier New|Verdana|Cambria|Calibri|Consolas)\b|"Segoe UI"/;
const TECLA = /^((Ctrl|Alt|Shift|AltGraph)(\+|$)|(Arrow|Page|Caps)?(Up|Down|Left|Right|Lock)$|(Escape|Enter|Tab|Home|End|Delete|Backspace|Insert|Space|Control|Meta|Process|Unidentified|Dead|Backquote|Minus|Equal|BracketLeft|BracketRight|Backslash|Semicolon|Quote|Comma|Period|Slash)$|(Digit|Key|Numpad)(\{\}|$))/;
const FICA = [
  [/^(mensagens|folha)\.ts$/, /^(divisão por zero|unidades que não combinam:|a unidade pedida \(|não combina com o resultado|lido como potência de 10: |regiões demais)$/, 'mensagem do motor sem as partes, de uma resposta antiga'],
  [/^folha\.ts$/, /^sem nome$/, 'a marca do memorial sem arquivo, gravada na cópia de recuperação'],
  [/^folha\/QuadroConstantes\.svelte$/, /^(convenção|Matemáticas|Física universal|Eletromagnetismo|Atômicas e nucleares|Físico-químicas|Radiação térmica|Terra e engenharia|Astronomia|Água e ar \(convenções\))$/, 'o que o motor manda em `fonte` e `area`'],
  [/^(colagem|folha\/(numeros|tabelaDados))\.ts$/, /^não$/, 'palavra que a fórmula e o arquivo aceitam'],
  [/^folha\/arquivo\.ts$/, /^Carta$/, 'o papel, como está no arquivo'],
  [/^(teclasFormula|colagem|folha\/tabelaDados)\.ts$/, /^(Gamma|Delta|Theta|Lambda|Sigma|Xi|Pi|Upsilon|Phi|Psi|Omega)$/, 'letra grega em LaTeX'],
  [/^folha\.ts$/, /^\{\} · MC Livre$/, 'o título da janela: o nome do arquivo e o do programa'],
  [/^folha\/TextoRico\.svelte$/, /^(selo-calculo conferido|nota informativa)$/, 'classes de CSS'],
  [/^folha\/planilhaXlsx\.ts$/, /^(EncryptedPackage|Relationship|External)$/, 'nomes de dentro do arquivo do Excel'],
  [/^teclasFormula\.ts$/, /^(pôr|Arrow)$/, 'valor interno e nome de tecla'],
  [/^versaoNova\.ts$/, /^Instalar-MCLivre-$/, 'o começo do nome do arquivo de instalar'],
  [/./, /^(CalculoCancelado|ErroDoMotor|RegioesDemais|TabelaRecusada|AbortError|Windows-1252|UTF-\d+)$/, 'nome de classe ou de codificação'],
];

/** Uma frase: palavra de 3 letras com espaço, acento ou inicial maiúscula. Não: LaTeX, SVG, CSS, seletor, endereço. */
function pareceFrase(cru) {
  // de um pedaço de SVG ou de HTML, só o que fica entre as marcas
  const s = cru.replace(/\{\}/g, ' ').replace(/^\s*<\w[\s\S]*$/, (x) => x.replace(/<[^<>]*(>|$)/g, ' ')).trim();
  if (!/\p{L}{3}/u.test(s)) return false;
  if (NOMES.test(s) || FONTES.test(s) || TECLA.test(s)) return false;
  if (/\\[a-zA-Z{]|^<|^[.#@[(^]|^(https?|data):|<\/?\w+[ >]|px\b|^[\w-]+\/[\w-]+$|^-?\w+(-\w+)+$|=>|^\w+\(/.test(s)) return false;
  return /[\u00c0-\u024f]/.test(s) || /(^|\s)\p{Lu}\p{Ll}{2}/u.test(s) || /\p{Ll}{2,}\s+\p{Ll}{2,}/u.test(s);
}

const achados = [], usos = [];
function doTs(trecho, arquivo, linhaBase) {
  const f = ts.createSourceFile('x.ts', trecho, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
  const linha = (n) => f.getLineAndCharacterOfPosition(n.getStart()).line + linhaBase;
  (function anda(n) {
    if (ts.isImportDeclaration(n) || ts.isTypeNode(n) || ts.isTypeAliasDeclaration(n) || ts.isInterfaceDeclaration(n)) return;
    if (ts.isCallExpression(n) && /^t(Agente)?$/.test(n.expression.getText())) {
      usos.push({ arquivo, linha: linha(n), chave: n.arguments[0], campos: n.arguments[1], conta: n.arguments[2] });
      n.arguments.forEach((a, k) => { if (k || !ts.isStringLiteral(a)) anda(a); });
      return;
    }
    if (ts.isCallExpression(n) && /(querySelector(All)?|closest|matches|setAttribute|getAttribute)$/.test(n.expression.getText())) return;
    const texto = ts.isStringLiteralLike(n) ? n.text : ts.isTemplateExpression(n) ? n.head.text + n.templateSpans.map((s) => `{}${s.literal.text}`).join('') : null;
    if (texto !== null && pareceFrase(texto)) achados.push({ arquivo, linha: linha(n), texto });
    n.forEachChild(anda);
  })(f);
}
function doSvelte(codigo, arquivo) {
  const arv = parse(codigo, { modern: true }), linhaDe = (p) => codigo.slice(0, p).split('\n').length;
  for (const s of [arv.instance, arv.module]) if (s) doTs(codigo.slice(s.content.start, s.content.end), arquivo, linhaDe(s.content.start));
  const expressao = (e) => doTs(`(${codigo.slice(e.start, e.end)})`, arquivo, linhaDe(e.start));
  (function anda(no, atributo) {
    if (!no || typeof no !== 'object') return;
    if (no.type === 'Text') {
      if (/^(class|style|name|id|value|type|role|href|src|d|viewBox|accept|points|transform)$/.test(atributo ?? '')) return;
      if (pareceFrase(no.data) || (!atributo || /^(title|aria-label|placeholder|alt)$/.test(atributo)) && /\p{L}{3}/u.test(no.data) && !NOMES.test(no.data.trim()) && !TECLA.test(no.data.trim())) achados.push({ arquivo, linha: linhaDe(no.start), texto: no.data.trim() });
      return;
    }
    if (no.type === 'ConstTag') { expressao(no.declaration.declarations[0].init); return; }
    for (const [k, v] of Object.entries(no)) {
      if (['parent', 'metadata', 'instance', 'module', 'css', 'options', 'context', 'key'].includes(k)) continue;
      if (['expression', 'test'].includes(k) && v?.start !== undefined) expressao(v);
      else if (Array.isArray(v)) v.forEach((x) => anda(x, no.type === 'Attribute' ? no.name : atributo)); else if (v && typeof v === 'object' && v.type) anda(v, no.type === 'Attribute' ? no.name : atributo);
    }
  })(arv.fragment);
}
for (const arquivo of ARQUIVOS) {
  const codigo = readFileSync(SRC + arquivo, 'utf8').replace(/\r\n/g, '\n');
  if (arquivo.endsWith('.svelte')) doSvelte(codigo, arquivo); else doTs(codigo, arquivo, 1);
}

test('nenhum texto visível fora do catálogo', () => {
  const soltos = achados.filter((a) => !FICA.some(([onde, qual]) => onde.test(a.arquivo) && qual.test(a.texto)));
  assert.deepEqual(soltos.map((a) => `${a.arquivo}:${a.linha} ${a.texto}`), []);
});

test('toda exceção da lista ainda existe no código', () => {
  for (const [onde, qual, motivo] of FICA) assert.ok(achados.some((a) => onde.test(a.arquivo) && qual.test(a.texto)), motivo);
});

/** As chaves que a chamada pode usar: a escrita, os dois lados do `? :` e o molde montado com ${...}. null: vem de variável. */
function chavesDe(n) {
  if (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) return [n.text];
  if (ts.isConditionalExpression(n)) { const a = chavesDe(n.whenTrue), b = chavesDe(n.whenFalse); return a && b && [...a, ...b]; }
  if (ts.isTemplateExpression(n) && n.head.text) {
    const molde = new RegExp('^' + [n.head.text, ...n.templateSpans.map((s) => s.literal.text)].map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('[\\w]+') + '$');
    return Object.keys(TELA).filter((k) => molde.test(k.replace(/\.(one|few|many|other)$/, '')));
  }
  return null;
}
const doCatalogo = (k) => (Object.hasOwn(TELA, k) ? [k] : ['one', 'other'].map((p) => `${k}.${p}`).filter((c) => Object.hasOwn(TELA, c)));

test('toda chave chamada existe, com os campos que o texto pede', () => {
  let conferidas = 0;
  for (const u of usos) {
    const onde = `${u.arquivo}:${u.linha} ${u.chave.getText()}`, chaves = chavesDe(u.chave);
    if (!chaves) continue;
    assert.ok(chaves.length, `${onde}: chave nenhuma`);
    const dados = u.campos && ts.isObjectLiteralExpression(u.campos) && !u.campos.properties.some(ts.isSpreadAssignment) ? u.campos.properties.map((p) => p.name.getText()) : u.campos ? null : [];
    for (const k of chaves) {
      const textos = doCatalogo(k.replace(/\.(one|other)$/, ''));
      assert.ok(textos.length, `${onde}: falta ${k} no catálogo`);
      if (Object.hasOwn(TELA, `${k}.other`)) assert.ok(u.conta || dados === null || dados.includes('n'), `${onde}: o plural precisa de n`);
      if (dados === null) continue;
      // {pagina} e companhia são os campos do cabeçalho, escritos no próprio texto
      const pede = new Set(textos.flatMap((c) => [...TELA[c].matchAll(/\{(\w+)\}/g)].map((m) => m[1])).filter((c) => !['titulo', 'pagina', 'paginas', 'autor'].includes(c) || dados.includes(c)));
      for (const c of pede) assert.ok(dados.includes(c) || k === 'faixa.pagina_2', `${onde}: ${k} pede {${c}}`);
      if (chaves.length === 1) for (const d of dados) assert.ok(pede.has(d) || d === 'n' && Object.hasOwn(TELA, `${k}.other`), `${onde}: ${k} não tem {${d}}`);
      conferidas++;
    }
  }
  assert.ok(conferidas > 900, String(conferidas));
});

test('nenhuma chave da tela sobra sem uso', () => {
  const codigo = ARQUIVOS.map((f) => readFileSync(SRC + f, 'utf8')).join('\n');
  const usadas = new Set(usos.flatMap((u) => chavesDe(u.chave) ?? []).map((k) => k.replace(/\.(one|other)$/, '')));
  // a recusa do milhar é da F4; o selo e a fonte da constante vêm do motor, da F2; os outros chegam por variável
  const AINDA = /^formula\.milhar_duvidoso|^campos\.selo\.conferido$|^constante\.fonte\.(exata|convencao)$|^ia\.fez\.|^papel\.(nao_conferidos|erros|avisos)$/;
  const sobram = [...new Set(Object.keys(TELA).map((k) => k.replace(/\.(one|other)$/, '')))].filter((k) => !usadas.has(k) && !AINDA.test(k) && !codigo.includes(`'${k}'`));
  assert.deepEqual(sobram, []);
});

test('o leitor dos testes devolve a frase no lugar da chave', () => {
  assert.equal(emPortugues("import { t } from './textos.ts';\nconst a = t('folha.salvar_png');", false), "const a = 'Salvar PNG';");
  assert.equal(emPortugues('<p title={t(\'folha.fundo\')}>{t(\'folha.salvo\', { nomeArquivo: x + 1 })}</p>', true), `<p title="${TELA['folha.fundo']}">${TELA['folha.salvo'].replace('nomeArquivo', 'x + 1')}</p>`);
});
