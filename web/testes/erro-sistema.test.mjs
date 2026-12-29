// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Prova da rc.1 na VM, achado 3: a pergunta do fechar mostrava "Acesso negado. (os error 5)". A frase é nossa, em
// pt-BR; o texto e o código do Windows ficam num detalhe recolhido (src/erroSistema.ts, janela/src/erro_sistema.rs).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from './apoio/fonte.mjs';
import { MARCA_DETALHE, separarErro, textoDoErro } from '../src/erroSistema.ts';
import { Recuperacao } from '../src/folha/documento.ts';

const raiz = new URL('../', import.meta.url);
const ler = (c) => readFileSync(new URL(c, raiz), 'utf8');

test('a marca do detalhe é a mesma da janela', () => {
  const rs = ler('../janela/src/erro_sistema.rs');
  assert.ok(rs.includes('pub const MARCA_DETALHE: &str = "\\n[detalhe] ";'), 'a marca mudou num lado só');
  assert.equal(MARCA_DETALHE, '\n[detalhe] ');
});

test('a frase vai para a tela e o código fica no detalhe', () => {
  const e = new Error(`a pasta não permite gravar${MARCA_DETALHE}código 5 do Windows: Acesso negado. (os error 5)`);
  assert.deepEqual(separarErro(e), { texto: 'a pasta não permite gravar',
    detalhe: 'código 5 do Windows: Acesso negado. (os error 5)' });
  assert.equal(textoDoErro(e), 'a pasta não permite gravar');
  assert.equal(textoDoErro('sem detalhe nenhum'), 'sem detalhe nenhum');
});

test('o texto cru do Windows que escapar ganha a frase pelo código', () => {
  const r = separarErro(new Error('não consegui gravar: Acesso negado. (os error 5)'));
  assert.equal(r.texto, 'não consegui gravar: o Windows negou o acesso');
  assert.match(r.detalhe, /^código 5 do Windows: Acesso negado\.$/);
  assert.equal(textoDoErro('无法保存：Access is denied. (os error 5)'), '无法保存：o Windows negou o acesso', 'dois-pontos largos');
  assert.equal(textoDoErro('Access is denied. (os error 5)'), 'o Windows negou o acesso');
  assert.equal(textoDoErro('x (os error 112)'), 'o disco está cheio');
  assert.equal(textoDoErro('x (os error 4242)'), 'o Windows recusou a operação');
  for (const t of ['Acesso negado. (os error 5)', 'O sistema não pode encontrar o arquivo especificado. (os error 2)']) {
    assert.ok(!/os error|\d/.test(textoDoErro(t)), t);
  }
});

test('a falha da cópia de recuperação sai em português, com o detalhe à parte', async () => {
  let aviso = null;
  const rec = new Recuperacao({
    async gravar() { throw `a pasta não permite gravar${MARCA_DETALHE}código 5 do Windows: Acesso negado. (os error 5)`; },
    async descartar() {},
  }, (m, d) => { aviso = { m, d }; });
  await assert.rejects(rec.gravar('d1', 'n', 1, async () => 'mc-livre 1\n'));
  await rec.esperar();
  assert.equal(aviso.m, 'Não consegui gravar a cópia de recuperação: a pasta não permite gravar');
  assert.ok(!aviso.m.includes('os error') && !aviso.m.includes('Acesso negado'), aviso.m);
  assert.match(aviso.d, /código 5 do Windows/);
});

test('a pergunta do fechar mostra a frase e recolhe o detalhe; nenhum aviso mostra o erro cru', () => {
  const folha = ler('src/folha/Folha.svelte');
  assert.match(folha, /\{#if perguntaSair\.detalhe\}<details class="detalhe-erro"><summary>Detalhe técnico<\/summary>/);
  assert.match(folha, /detalhe: falhaDaCopia \? detalheDaCopia : ""/);
  for (const c of ['src/folha/Folha.svelte', 'src/folha/documento.ts', 'src/folha/agenteAberto.ts', 'src/folha/PainelIA.svelte',
    'src/folha/QuadroVersaoNova.svelte']) {
    const t = ler(c);
    assert.ok(!/e instanceof Error \? e\.message : (e|String\(e)/.test(t), `${c}: erro cru na tela`);
  }
});
