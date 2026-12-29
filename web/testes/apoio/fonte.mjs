// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O código da tela com os textos em português no lugar das chaves: `t('folha.salvar')` volta a ser "Salvar". Os testes que
// leem o código-fonte conferem a frase que a pessoa vê, e não o nome da chave. Importe o readFileSync daqui em vez do de
// node:fs: só muda a leitura dos .ts e .svelte de web/src. Chave de plural ou montada na hora fica como está.
import { readFileSync as lerArquivo } from 'node:fs';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
import { parse } from 'svelte/compiler';

const TELA = JSON.parse(lerArquivo(new URL('../../../idiomas/pt-BR/tela.json', import.meta.url), 'utf8'));

export function readFileSync(caminho, ...resto) {
  const lido = lerArquivo(caminho, ...resto), nome = (caminho instanceof URL ? fileURLToPath(caminho) : String(caminho)).replace(/\\/g, '/');
  return typeof lido === 'string' && /\/src\/.*\.(ts|svelte)$/.test(nome) ? emPortugues(lido, nome.endsWith('.svelte')) : lido;
}

/** Os t('chave', { campos }) do trecho: onde estão, o texto e os campos (posições no trecho). */
function chamadas(trecho) {
  const saida = [];
  (function anda(n) {
    if (ts.isCallExpression(n) && /^t(Agente)?$/.test(n.expression.getText()) && n.arguments[0] && ts.isStringLiteral(n.arguments[0]) && Object.hasOwn(TELA, n.arguments[0].text)
      && (!n.arguments[1] || ts.isObjectLiteralExpression(n.arguments[1]))) {
      const campos = new Map((n.arguments[1]?.properties ?? []).map((p) => {
        const v = ts.isShorthandPropertyAssignment(p) ? p.name : p.initializer;
        return [p.name.getText(), [v.getStart(), v.end]];
      }));
      saida.push({ ini: n.getStart(), fim: n.end, texto: TELA[n.arguments[0].text], campos });
    }
    n.forEachChild(anda);
  })(ts.createSourceFile('x.ts', trecho, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS));
  return saida;
}

function trocar(codigo, trechos) {
  let saida = '', p = 0;
  for (const x of trechos.sort((a, b) => a.ini - b.ini || b.fim - a.fim)) {
    if (x.ini < p) continue;
    saida += codigo.slice(p, x.ini) + x.novo; p = x.fim;
  }
  return saida + codigo.slice(p);
}

/** O trecho de código com as frases: 'texto' ou `texto com ${campo}`. */
function noCodigo(trecho, aspas) {
  return trocar(trecho, chamadas(trecho).map((c) => {
    const partes = c.texto.split(/\{(\w+)\}/), tem = partes.some((x, k) => k % 2 && c.campos.has(x));
    if (!tem) return { ...c, novo: aspas + JSON.stringify(c.texto).slice(1, -1).replace(/\\"/g, '"').replaceAll(aspas, `\\${aspas}`) + aspas };
    return { ...c, novo: '`' + partes.map((x, k) => (k % 2 ? (c.campos.has(x) ? `\${${noCodigo(trecho.slice(...c.campos.get(x)), aspas)}}` : `{${x}}`) : x.replace(/[`\\]/g, '\\$&'))).join('') + '`' };
  }));
}

export function emPortugues(codigo, svelte) {
  const semImport = (s) => s.replace(/^[ \t]*import \{ t \} from ['"][./]*textos\.ts['"];\n/m, '');
  if (!svelte) return semImport(noCodigo(codigo, "'"));
  const trechos = [], arv = parse(codigo, { modern: true });
  for (const s of [arv.instance, arv.module]) if (s) trechos.push({ ini: s.content.start, fim: s.content.end, novo: noCodigo(codigo.slice(s.content.start, s.content.end), '"') });
  /** {t('chave')} inteiro, no meio do texto ou de um atributo: vira texto, com os campos entre chaves. */
  const inteiro = (e) => {
    const trecho = codigo.slice(e.start, e.end), [c] = chamadas(`(${trecho})`).filter((x) => x.ini === 1 && x.fim === trecho.length + 1);
    return c && c.texto.split(/\{(\w+)\}/).map((x, k) => (k % 2 && c.campos.has(x) ? `{${noCodigo(`(${trecho})`.slice(...c.campos.get(x)), '"')}}` : k % 2 ? `{${x}}` : x)).join('');
  };
  (function anda(no) {
    if (!no || typeof no !== 'object') return;
    if (no.type === 'Attribute' && no.value?.type === 'ExpressionTag') {
      const texto = inteiro(no.value.expression);
      trechos.push(texto !== undefined && !texto.includes('"') ? { ini: no.value.start, fim: no.value.end, novo: `"${texto}"` }
        : { ini: no.value.expression.start, fim: no.value.expression.end, novo: noCodigo(codigo.slice(no.value.expression.start, no.value.expression.end), '"') });
      return;
    }
    if (no.type === 'ExpressionTag') {
      const texto = inteiro(no.expression);
      trechos.push(texto !== undefined ? { ini: no.start, fim: no.end, novo: texto } : { ini: no.expression.start, fim: no.expression.end, novo: noCodigo(codigo.slice(no.expression.start, no.expression.end), '"') });
      return;
    }
    if (no.type === 'ConstTag') { const { start, end } = no.declaration.declarations[0].init; trechos.push({ ini: start, fim: end, novo: noCodigo(codigo.slice(start, end), '"') }); return; }
    for (const [k, v] of Object.entries(no)) {
      if (['parent', 'metadata', 'instance', 'module', 'css', 'options'].includes(k)) continue;
      if (['expression', 'test'].includes(k) && v?.start !== undefined) trechos.push({ ini: v.start, fim: v.end, novo: noCodigo(codigo.slice(v.start, v.end), '"') });
      else if (Array.isArray(v)) v.forEach(anda); else if (v && typeof v === 'object' && v.type) anda(v);
    }
  })(arv.fragment);
  return semImport(trocar(codigo, trechos));
}
