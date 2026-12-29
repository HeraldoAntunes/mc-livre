// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Os textos da janela (janela/src/*.rs) saem do catálogo (idiomas/pt-BR/janela.json): toda chave chamada existe e leva os
// campos que o texto pede, nenhuma sobra, e nenhuma frase fica escrita no código. Só lê o código; compilar é do cargo test.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

const raiz = new URL('../../', import.meta.url), ler = (p) => readFileSync(new URL(p, raiz), 'utf8').replace(/\r\n/g, '\n');
const PT = JSON.parse(ler('idiomas/pt-BR/janela.json'));
const camposDe = (t) => [...new Set([...t.matchAll(/\{(\w+)\}/g)].map((m) => m[1]))].sort();

/** O código do programa, sem os testes: os `#[cfg(test)]` com `mod` no fim do arquivo e os itens soltos de teste. */
function semTestes(codigo) {
  const fim = codigo.search(/^#\[cfg\(test\)\]\n(#\[[^\n]*\]\n)*mod /m);
  return fim < 0 ? codigo : codigo.slice(0, fim);
}
/** Os literais de texto do Rust, com a posição; os comentários ficam de fora. */
function literais(codigo) {
  const saida = [], re = /\/\/[^\n]*|\/\*[\s\S]*?\*\/|b?r(#*)"[\s\S]*?"\1|b?"((?:\\[\s\S]|[^"\\])*)"|b?'(?:\\[^\n]{1,8}?|[^'\\\n])'/g;
  for (const m of codigo.matchAll(re)) if (m[2] !== undefined && !m[0].startsWith('b')) saida.push({ texto: m[2], em: m.index, fim: m.index + m[0].length });
  return saida;
}
/** De `(` ao `)` que o fecha, sem se perder nos literais. */
function argumentos(codigo, abre, lits) {
  let fundo = 0;
  for (let i = abre; i < codigo.length; i++) {
    const l = lits.find((x) => x.em === i);
    if (l) { i = l.fim - 1; continue; }
    if ('([{'.includes(codigo[i])) fundo++;
    else if (')]}'.includes(codigo[i]) && --fundo === 0) return codigo.slice(abre + 1, i);
  }
  throw new Error('parêntese sem fim');
}

const ARQUIVOS = readdirSync(new URL('janela/src/', raiz)).filter((f) => f.endsWith('.rs') && f !== 'instalador_reauditoria.rs');
const usos = [], soltos = [];
// o que não é frase para a pessoa ler no idioma dela
const FICA = [/^Desinstalar o MC Livre\.lnk$/, /^Heraldo Antunes \(projeto livre\)$/, /^MC Livre$/, /^\{limpo\} · MC Livre$/, /^Segoe UI$/, /^Local State$/,
  /^Software\\\\/, /^mc-livre $/, /^window\.dispatchEvent/, /^falha simulada$|^interrompido de propósito$/];
for (const arquivo of ARQUIVOS) {
  const codigo = semTestes(ler(`janela/src/${arquivo}`)), lits = literais(codigo);
  for (const l of lits) {
    const antes = codigo.slice(Math.max(0, l.em - 40), l.em), chama = /(diz!|idioma::t|idioma::em_portugues|crate::idioma::t)\($/.exec(antes);
    const linha = codigo.slice(0, l.em).split('\n').length;
    if (chama) {
      const args = argumentos(codigo, l.em - 1, lits).slice(l.fim - l.em);
      const campos = []; // os `, nome =` do primeiro nível
      let fundo = 0;
      for (let i = 0; i < args.length; i++) {
        if ('([{'.includes(args[i])) fundo++; else if (')]}'.includes(args[i])) fundo--;
        const m = fundo === 0 && args[i] === ',' && /^,\s*(\w+)\s*=[^=]/.exec(args.slice(i));
        if (m) campos.push(m[1]);
      }
      usos.push({ onde: `${arquivo}:${linha}`, chave: l.texto, campos: campos.sort(), macro: chama[1] === 'diz!' });
    } else if (Object.hasOwn(PT, l.texto)) usos.push({ onde: `${arquivo}:${linha}`, chave: l.texto, campos: null });
    else {
      const t = l.texto.replace(/\{[^}]*\}|\\n/g, ' ').trim();
      if ((/[\u00c0-\u024f]/.test(t) || /\p{L}{3,}\s+\p{L}{2,}/u.test(t)) && !FICA.some((r) => r.test(l.texto)) && !/expect\($/.test(antes)) soltos.push(`${arquivo}:${linha} ${l.texto}`);
    }
  }
}

test('nenhuma frase da janela fora do catálogo', () => assert.deepEqual(soltos, []));

test('toda chave da janela existe, com os campos que o texto pede', () => {
  assert.ok(usos.length > 170, String(usos.length));
  for (const u of usos) {
    assert.ok(Object.hasOwn(PT, u.chave), `${u.onde}: falta ${u.chave}`);
    if (u.campos === null) assert.ok(u.chave.startsWith('resumo.'), `${u.onde}: ${u.chave} sem o t()`); // o instalador é que traduz
    else { assert.deepEqual(u.campos, camposDe(PT[u.chave]), `${u.onde}: ${u.chave}`); assert.equal(u.macro, u.campos.length > 0, `${u.onde}: ${u.chave}`); }
  }
});

test('nenhuma chave da janela sobra sem uso', () => {
  const usadas = new Set(usos.map((u) => u.chave));
  assert.deepEqual(Object.keys(PT).filter((k) => !usadas.has(k)), []);
});

for (const [id, versaoAnterior, permissao, orientacao] of [
  ['pt-BR', /versão de antes|versão anterior/i, /permiss|não permite gravar/i, /feche o MC Livre.*arquivos abertos.*tente de novo/i],
  ['en', /previous version/i, /permission|does not allow writing/i, /close MC Livre.*open files.*try again/i],
  ['es', /versión anterior/i, /permiso|no permite guardar/i, /cierre MC Livre.*archivos abiertos.*inténtelo de nuevo/i],
  ['ru', /прежней версии|предыдущей версии/i, /разрешени|прав доступа|нельзя записывать/i, /закройте MC Livre.*открытые файлы.*повторите попытку/i],
  ['zh', /先前的版本|以前的版本|旧版本/, /权限|不允许写入/, /关闭 MC Livre.*打开的文件.*重试/],
]) {
  const textos = JSON.parse(ler(`idiomas/${id}/janela.json`));
  test(`${id} instalação nova não promete restaurar uma versão anterior`, () => {
    const nova = textos['instalador.nao_consegui_instalar_arquivo'];
    assert.ok(nova, 'falta o aviso de instalação nova');
    assert.deepEqual(camposDe(nova), ['valor', 'valor2']);
    assert.doesNotMatch(nova, versaoAnterior);
    assert.match(textos['instalador.nao_consegui_trocar_programa_instalado'], versaoAnterior);
  });

  test(`${id} recusa do Windows orienta fechar e repetir sem atribuir a causa à permissão`, () => {
    const recusa = textos['instalador.windows_recusou_troca'];
    assert.match(recusa, orientacao);
    assert.doesNotMatch(recusa, permissao);
  });
}

for (const [id, orientacao] of [
  ['pt-BR', /aguarde.*interrompida.*instalador novamente/i],
  ['en', /wait.*interrupted.*installer again/i],
  ['es', /espere.*interrumpió.*vuelva a ejecutar el instalador/i],
  ['ru', /дождитесь.*прервана.*снова запустите установщик/i],
  ['zh', /等待.*中断.*重新运行安装程序/],
]) {
  test(`${id} troca em curso orienta aguardar ou repetir a instalação interrompida`, () => {
    const aviso = JSON.parse(ler(`idiomas/${id}/janela.json`))['instalador.troca_em_curso'];
    assert.match(aviso, orientacao);
    assert.deepEqual(camposDe(aviso), []);
  });
}

test('o exe leva o catálogo de cada idioma da lista, na mesma ordem', () => {
  const noExe = [...ler('janela/src/idioma.rs').matchAll(/\("([\w-]+)", include_str!\("\.\.\/\.\.\/idiomas\/([\w-]+)\/janela\.json"\)\)/g)];
  assert.deepEqual(noExe.map((m) => m[1]), Object.keys(JSON.parse(ler('idiomas/idiomas.json')).idiomas));
  for (const m of noExe) assert.equal(m[1], m[2]);
});

test('o instalador fica com o idioma do Windows; o programa e o modo de exportar leem a escolha antes de abrir', () => {
  const main = ler('janela/src/main.rs').split('fn main() {')[1].split('fn rodar()')[0], onde = (s) => { const i = main.indexOf(s); assert.ok(i >= 0, s); return i; };
  assert.ok(onde('usar_o_do_windows()') < onde('exportar::pedido_nos_argumentos('));
  assert.ok(onde('usar_o_guardado(') < onde('exportar::ligar()'));
  assert.ok(onde('instalador::pedido()') < main.lastIndexOf('usar_o_guardado(') && main.lastIndexOf('usar_o_guardado(') < onde('abertura::mostrar('));
  assert.match(ler('janela/src/main.rs'), /generate_handler!\[[^\]]*idioma_da_tela, escolher_idioma/);
  assert.match(ler('janela/src/agente.rs'), /"recusado": crate::idioma::em_portugues\("agente\.codigo_acesso_errado"\)/);
});
