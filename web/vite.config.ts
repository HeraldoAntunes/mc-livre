// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Montagem da interface (Vite 7). O resultado vai para web/dist/ e é servido pela janela de dentro do exe, sem
// servidor e sem rede: por isso os caminhos são relativos e as fontes e os sons do MathLive viajam no pacote.
// Testes: testes/montagem.test.mjs.
import { defineConfig, type Plugin } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { darRespiroAsMatrizes } from './espacoDaMatriz.ts';

const pastaWeb = dirname(fileURLToPath(import.meta.url));
const pastaMathlive = join(pastaWeb, 'node_modules', 'mathlive');

/** Cada recurso do MathLive que precisa ir junto: a pasta de origem, a extensão aceita e a pasta no pacote. */
const RECURSOS_DO_EDITOR = [
  { origem: 'fonts', extensao: '.woff2', destino: 'mathlive/fonts' },
  { origem: 'sounds', extensao: '.wav', destino: 'mathlive/sounds' },
];

/** Põe no pacote as fontes e os sons do editor de fórmulas, lidos do node_modules local (nada vem da rede). */
function levarRecursosDoEditor(): Plugin {
  return {
    name: 'mc-livre:recursos-do-editor',
    apply: 'build',
    generateBundle() {
      for (const { origem, extensao, destino } of RECURSOS_DO_EDITOR) {
        const pasta = join(pastaMathlive, origem);
        for (const nome of readdirSync(pasta)) {
          if (!nome.toLowerCase().endsWith(extensao)) continue;
          this.emitFile({ type: 'asset', fileName: `${destino}/${nome}`, source: readFileSync(join(pasta, nome)) });
        }
      }
    },
  };
}

// O MathLive cita dois endereços só dentro de mensagens de erro (o compute-engine e o SDK da AWS para a leitura em
// voz). O MC Livre não usa nenhum dos dois, mas o pacote não leva endereço de fora: o texto vira uma descrição.
// Se uma versão nova trouxer outro endereço, o teste de montagem acusa e a troca entra aqui.
const TROCAS_DE_ENDERECO: [string, string][] = [
  ['https://esm.run/@cortex-js/compute-engine', '@cortex-js/compute-engine (pacote do npm, não incluído)'],
  ['https://www.npmjs.com/package/aws-sdk', 'o pacote aws-sdk do npm (não incluído)'],
];

/** O módulo pertence ao MathLive? Compara com barras normais, porque no Windows o id vem com barra invertida. */
function ehDoMathlive(id: string): boolean {
  return id.replace(/\\/g, '/').includes('/node_modules/mathlive/');
}

function tirarEnderecosDoMathlive(): Plugin {
  return {
    name: 'mc-livre:sem-enderecos-de-fora',
    transform(codigo, id) {
      if (!ehDoMathlive(id)) return null;
      let novo = codigo;
      for (const [endereco, descricao] of TROCAS_DE_ENDERECO) novo = novo.split(endereco).join(descricao);
      return novo === codigo ? null : { code: novo, map: null };
    },
  };
}

function espacarAsMatrizes(): Plugin {
  return {
    name: 'mc-livre:espaco-das-matrizes',
    transform(codigo, id) {
      if (!ehDoMathlive(id) || !codigo.includes('getRegisterAsEm("jot")')) return null;
      return { code: darRespiroAsMatrizes(codigo), map: null };
    },
  };
}

export default defineConfig(({ mode }) => ({
  base: './',
  plugins: [svelte(), levarRecursosDoEditor(), tirarEnderecosDoMathlive(), espacarAsMatrizes()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    sourcemap: mode !== 'production',
    modulePreload: { polyfill: false },
  },
}));
