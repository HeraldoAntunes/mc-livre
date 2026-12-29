// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Um módulo da tela rodando em outra língua, para os testes: emLingua('folha/planilhaXlsx.ts', 'en'). O endereço ganha ?lingua=en, que passa
// para tudo que o módulo importa de src/, e só textos.ts muda: no lugar do t() em português, um com o catálogo da língua e sem o português
// por trás, para a chave que falta aparecer como chave.
import { registerHooks } from 'node:module';
import { readFileSync } from 'node:fs';

const SRC = new URL('../../src/', import.meta.url);
const linguaDe = (url) => /[?&]lingua=([\w-]+)$/.exec(url ?? '')?.[1];

registerHooks({
  resolve(pedido, contexto, proximo) {
    const r = proximo(pedido, contexto), lingua = linguaDe(contexto.parentURL);
    return lingua && r.url.startsWith(SRC.href) && r.url.endsWith('.ts') ? { ...r, url: `${r.url}?lingua=${lingua}` } : r;
  },
  load(url, contexto, proximo) {
    const lingua = linguaDe(url);
    if (!lingua || !url.startsWith(`${SRC.href}textos.ts?`)) return proximo(url, contexto);
    const cat = (camada) => readFileSync(new URL(`../../idiomas/${lingua}/${camada}.json`, SRC), 'utf8');
    const criar = (camada) => `criarT({ ${JSON.stringify(lingua)}: ${cat(camada)} }, ${JSON.stringify(lingua)})`;
    return { format: 'module', shortCircuit: true, source: `import { criarT } from './idioma.ts';
      export const t = ${criar('tela')}, tMotor = ${criar('motor')}, tPaleta = ${criar('paleta')}, tAgente = criarT({ 'pt-BR': ${readFileSync(new URL('../../idiomas/pt-BR/tela.json', SRC), 'utf8')} }, 'pt-BR', undefined, true);` };
  },
});

export const emLingua = (modulo, lingua) => import(`${new URL(modulo, SRC).href}?lingua=${lingua}`);
