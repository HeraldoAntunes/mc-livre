// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Sobre → Ver se há versão nova: o programa só abre a página de downloads no navegador. Nada de consultar, baixar ou
// instalar. O teste da janela lê o código dela e recusa a volta disso.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { readFileSync } from './apoio/fonte.mjs';
import { PUBLICACAO } from '../src/versaoNova.ts';
import { abrirPagina } from '../src/folha.ts';
import { DOWNLOADS } from '../src/sobre.ts';

const raiz = new URL('../../', import.meta.url);
const lerDaRaiz = (c) => readFileSync(new URL(c, raiz), 'utf8');

test('a janela não tem cliente de rede, não abre zip e não executa pacote baixado', () => {
  const arquivos = readdirSync(new URL('janela/src/', raiz)).filter((n) => n.endsWith('.rs')).map((n) => `janela/src/${n}`);
  assert.ok(arquivos.length > 10);
  const achados = [];
  // rede do Windows ou do Rust, extração de zip e os nomes do que existia
  const proibido = /winhttp|wininet|urlmon|urldownloadtofile|ws2_32|std::net\b|tcpstream|tar\.exe|expand-archive|api\.github\.com|githubusercontent|mclivre-atualizacao|\/reabrir|baixar_pacote|abrir_instalador/i;
  // todo programa que a janela abre está nesta lista fechada
  const PODE_ABRIR = {
    'janela/src/motor.rs': ['&cmd.programa'], // o motor de cálculo, que vem no pacote
    'janela/src/instalador.rs': ['&copia', '&f.exe'], // a cópia que desinstala e o programa recém-instalado
    'janela/src/pagina.rs': ['"explorer.exe"'], // o navegador, com o endereço conferido
  };
  for (const c of [...arquivos, 'janela/build.rs', 'janela/Cargo.toml']) {
    // os testes em Rust ficam no fim de cada arquivo e não vão no programa: os do instalador abrem uma cópia do ping
    lerDaRaiz(c).split(/^mod testes \{/m)[0].split('\n').forEach((l, i) => {
      if (proibido.test(l)) achados.push(`${c}:${i + 1}: ${l.trim()}`);
      if (/ShellExecute|CreateProcess|WinExec/.test(l)) achados.push(`${c}:${i + 1}: ${l.trim()}`);
      for (const [, alvo] of l.matchAll(/Command::new\(([^)]*)\)/g)) {
        if (!(PODE_ABRIR[c] ?? []).includes(alvo)) achados.push(`${c}:${i + 1}: abre ${alvo}`);
      }
    });
  }
  // cliente HTTP por biblioteca também não
  for (const [, nome] of lerDaRaiz('janela/Cargo.toml').matchAll(/^([\w-]+)\s*=\s*(?:\{|")/gm)) {
    if (/^(reqwest|ureq|hyper|curl|attohttpc|minreq|isahc|zip|tauri-plugin-(updater|http|shell|opener))$/.test(nome)) achados.push(`Cargo.toml: ${nome}`);
  }
  assert.deepEqual(achados, []);
});

test('a interface não consulta nem baixa versão: o quadro só abre a página de downloads', () => {
  const quadro = lerDaRaiz('web/src/folha/QuadroVersaoNova.svelte');
  for (const c of ['web/src/folha.ts', 'web/src/versaoNova.ts', 'web/src/folha/QuadroVersaoNova.svelte', 'web/src/sobre.ts']) {
    assert.doesNotMatch(lerDaRaiz(c), /api\.github|ultima_versao|baixar_|abrir_instalador|Procurar versão nova|Baixar e instalar|\bfetch\(/, c);
  }
  assert.match(quadro, /await abrirPagina\(DOWNLOADS\)/);
  assert.match(quadro, /Esta é a versão \{VERSAO\}\./);
  assert.match(quadro, /Quem instalou baixa o zip de instalar e instala por cima\. Quem usa a cópia portátil baixa o zip portátil e abre a pasta nova\. Os seus memoriais ficam\./);
  assert.match(quadro, /onMount\(\(\) => botao\?\.focus\(\)\)/, 'o foco entra no quadro');
  assert.doesNotMatch(quadro.split('</script>')[1], /—|–|nunca se conecta/, 'texto simples, sem travessão');
});

test('o botão pede à janela a página de downloads, e a janela só aceita o repositório de PUBLICACAO', async () => {
  assert.equal(DOWNLOADS, 'https://github.com/HeraldoAntunes/mc-livre/releases');
  const chamadas = [];
  globalThis.__TAURI_INTERNALS__ = { invoke: async (cmd, args) => { chamadas.push([cmd, args]); } };
  try { await abrirPagina(DOWNLOADS); } finally { delete globalThis.__TAURI_INTERNALS__; }
  assert.deepEqual(chamadas, [['abrir_pagina', { url: DOWNLOADS }]]);
  assert.ok(lerDaRaiz('janela/src/pagina.rs').includes(`const BASE: &str = "https://github.com/${PUBLICACAO.repositorio}";`));
});

// A porta: só zips. O zip de instalação tem o nome de PUBLICACAO e o exe solto deixou de ir.
test('a porta monta o zip de instalação com o nome de PUBLICACAO e sem o exe solto', async () => {
  const { readFileSync } = await import('node:fs');
  const ler = (c) => readFileSync(new URL(`../../${c}`, import.meta.url), 'utf8');
  const porta = ler('scripts/montar_porta.py');
  assert.match(porta, /prefixoDoInstalador: '\(\[\^'\]\+\)'/);
  assert.match(porta, /web" \/ "src" \/ "versaoNova\.ts"/);
  assert.doesNotMatch(porta, /shutil\.copy2\(EXE,/, 'o exe solto não vai para a porta');
  assert.match(porta, /pi\(EXE\.read_bytes\(\), f"\{PREFIXO_INSTALADOR\}\{VERSAO\}\.exe"\)/);
  const leia = ler('scripts/LEIA-ME-instalar.txt');
  assert.match(leia, /Instalar-MCLivre-__VERSAO__\.exe/);
  assert.match(leia, /mc-motor/);
  const { PUBLICACAO } = await import('../src/versaoNova.ts');
  assert.equal(PUBLICACAO.prefixoDoInstalador, 'Instalar-MCLivre-');
  // e o exe se reconhece pelo mesmo começo de nome (janela/src/instalador.rs)
  assert.match(ler('janela/src/instalador.rs'), /starts_with\("instalar-mclivre"\)/);
});
