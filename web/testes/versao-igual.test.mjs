// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Versão num lugar só, ou teste que compara: a do tauri.conf.json é a que vale (exe e zips da porta);
// o package.json, o Cargo.toml da janela e o motor (pyproject e mc_motor.VERSAO) têm de bater com ela. VERSIONINFO do
// exe: CompanyName, ProductName e OriginalFilename. Candidata (achado 18): `X.Y.Z-rc.N` em todo lugar; no motor, o
// pyproject e o uv.lock guardam a forma do Python (PEP 440: `X.Y.ZrcN`).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { versaoDeTeste } from '../src/sobre.ts';

const ler = (c) => readFileSync(new URL(`../../${c}`, import.meta.url), 'utf8');

/** `1.0.0-rc.2` -> `1.0.0rc2` (a forma normal do PEP 440, que o uv grava); a final fica igual. */
function pep440(v) { return v.replace(/-rc\.(\d+)$/, 'rc$1'); }
const esc = (t) => t.replace(/[.+]/g, (c) => `\\${c}`);

test('a mesma versão no tauri.conf.json, package.json, Cargo.toml e no motor', () => {
  const conf = JSON.parse(ler('janela/tauri.conf.json'));
  const v = conf.version;
  assert.match(v, /^\d+\.\d+\.\d+(-rc\.\d+)?$/);
  assert.equal(JSON.parse(ler('web/package.json')).version, v);
  assert.match(ler('janela/Cargo.toml'), new RegExp(`\\nversion = "${esc(v)}"\\r?\\n`));
  assert.match(ler('motor/pyproject.toml'), new RegExp(`\\nversion = "(${esc(v)}|${esc(pep440(v))})"\\r?\\n`));
  assert.match(ler('motor/mc_motor/__init__.py'), new RegExp(`VERSAO = "${esc(v)}"`));
  // os travamentos e a tela Sobre também
  assert.match(ler('janela/Cargo.lock'), new RegExp(`name = "mc-livre"\\r?\\nversion = "${esc(v)}"`));
  assert.match(ler('motor/uv.lock'), new RegExp(`name = "mc-motor"\\r?\\nversion = "${esc(pep440(v))}"`));
  const lock = JSON.parse(ler('web/package-lock.json'));
  assert.equal(lock.version, v);
  assert.equal(lock.packages[''].version, v);
  assert.match(ler('web/src/sobre.ts'), new RegExp(`export const VERSAO = '${v}';`));
});

test('VERSIONINFO: CompanyName, ProductName, copyright e OriginalFilename', () => {
  const conf = JSON.parse(ler('janela/tauri.conf.json'));
  assert.equal(conf.productName, 'MC Livre');
  assert.equal(conf.bundle.publisher, 'Heraldo Antunes');
  assert.match(conf.bundle.copyright, /^Copyright \(c\) 2026 Heraldo Antunes/);
  assert.match(ler('janela/Cargo.toml'), /\[package\.metadata\.tauri-winres\]\nOriginalFilename = "MCLivre\.exe"/);
});

test('18: "versão de teste" sai do sufixo -rc, nada gravado à mão', () => {
  assert.equal(versaoDeTeste('1.0.0-rc.1'), true);
  assert.equal(versaoDeTeste('1.2.10-rc.12'), true);
  assert.equal(versaoDeTeste('1.0.0'), false);
  assert.equal(versaoDeTeste('1.0.0-beta.1'), false);
  assert.equal(pep440('1.0.0-rc.2'), '1.0.0rc2');
  assert.equal(pep440('1.0.0'), '1.0.0');
  const sobre = ler('web/src/sobre.ts'), info = ler('web/src/folha/Informacao.svelte');
  assert.doesNotMatch(sobre, /EM_TESTE/);
  assert.doesNotMatch(info, /EM_TESTE|em teste/);
  assert.match(info, /\{versaoDeTeste\(\) \? `Versão \$\{VERSAO\} · versão de teste` : `Versão \$\{VERSAO\}`\}/);
  // o VERSIONINFO da candidata: o build.rs passa X.Y.Z-rc.N+N ao tauri-build (janela/src/versao_rc.rs)
  assert.match(ler('janela/build.rs'), /versao_rc::versao_do_recurso/);
});
