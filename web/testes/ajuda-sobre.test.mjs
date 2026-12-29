// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Menu Ajuda e telas Sobre e Licenças, sem janela: a ordem do menu, o "Relatar problema" apagado até o repositório
// existir, os endereços "em breve" sem link e o que o Sobre tem de mostrar.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { MENUS } from '../src/menus.ts';
import { PUBLICACAO } from '../src/versaoNova.ts';
import { VERSAO, PAGINA, ISSUES, AVISOS_TERCEIROS, DOI, INPI, enderecos, citacao, AVISO_IA, PRIVACIDADE, CREDITO_EP,
  CREDITOS } from '../src/sobre.ts';

const ler = (c) => readFileSync(new URL(`../../${c}`, import.meta.url), 'utf8');

test('menu Ajuda: guia, atalhos, funções e unidades, relatar problema, licenças e sobre, nessa ordem', () => {
  const ajuda = MENUS.find((m) => m.nome === 'Ajuda').itens;
  assert.deepEqual(ajuda.map((i) => i.id), ['guia', 'atalhos', 'funcoes', 'relatar', 'licencas', 'sobre']);
  assert.equal(ajuda[0].atalho, 'F1');
  assert.equal(ajuda.find((i) => i.id === 'funcoes').rotulo, 'Funções e unidades');
  assert.equal(Boolean(ajuda.find((i) => i.id === 'relatar').emBreve), !PUBLICACAO.repositorioExiste,
    'Relatar problema apagado enquanto o repositório não existe');
});

test('endereços: GitHub só com o repositório criado; DOI e INPI "em breve", sem link, até existirem', () => {
  const sem = enderecos(false);
  assert.ok(sem.every((e) => e.url === null && e.texto === 'em breve'));
  const com = enderecos(true);
  assert.equal(com[0].url, PAGINA);
  assert.equal(PAGINA, `https://github.com/${PUBLICACAO.repositorio}`);
  assert.equal(com[1].url, `https://doi.org/${DOI}`);
  assert.match(readFileSync(new URL('../../README.md', import.meta.url), 'utf8'), new RegExp(DOI.replaceAll('.', '\\.')), 'o mesmo DOI geral do README');
  // a janela só abre o DOI com este começo (janela/src/pagina.rs)
  assert.match(readFileSync(new URL('../../janela/src/pagina.rs', import.meta.url), 'utf8'), new RegExp(com[1].url.replace(/\d+$/, '').replaceAll('.', '\\.')));
  if (INPI === null) assert.equal(com[2].texto, 'em breve');
  assert.equal(ISSUES, `${PAGINA}/issues/new/choose`);
  assert.equal(AVISOS_TERCEIROS, `${PAGINA}/blob/main/THIRD-PARTY-NOTICES.md`);
});

test('Sobre: versão, citação, uso de IA, privacidade e créditos', () => {
  assert.match(citacao(), new RegExp(`\\(v${VERSAO.replace(/\./g, '\\.')}\\).*${PAGINA}`));
  assert.match(AVISO_IA, /Claude, da Anthropic/);
  assert.match(AVISO_IA, /ferramenta/);
  assert.match(PRIVACIDADE, /não envia nada/);
  assert.match(PRIVACIDADE, /não se conecta sozinho: Ver se há versão nova só abre a página de downloads no navegador/);
  assert.match(PRIVACIDADE, /WebView2, da Microsoft, que pode abrir conexão própria/);
  assert.doesNotMatch(PRIVACIDADE, /nunca se conecta/);
  assert.match(CREDITO_EP, /EngineeringPaper\.xyz.*MIT/);
  assert.ok(CREDITOS.some(([n, l]) => n === 'EngineeringPaper.xyz' && l === 'MIT'));
  const tela = ler('web/src/folha/Informacao.svelte');
  for (const t of ['Ver se há versão nova', 'Como citar', 'Privacidade', 'Como foi feito', 'Créditos', 'Licença', 'Autor',
    'tipo === "licencas"', 'icone-programa.svg', 'Ver as licenças']) assert.ok(tela.includes(t), t);
});

test('a folha atende os itens novos, e a janela abre só páginas do repositório', () => {
  const folha = ler('web/src/folha/Folha.svelte');
  for (const c of ['case "relatar"', 'case "licencas"', 'case "funcoes"', 'case "versao_nova"', 'case "sobre"']) {
    assert.ok(folha.includes(c), c);
  }
  assert.match(ler('web/src/folha.ts'), /invoke\('abrir_pagina', \{ url \}\)/);
  assert.match(ler('janela/src/main.rs'), /pagina::abrir_pagina\b/);
  assert.match(ler('janela/src/pagina.rs'), /pub fn abrir_pagina\(url: String\)/);
});
