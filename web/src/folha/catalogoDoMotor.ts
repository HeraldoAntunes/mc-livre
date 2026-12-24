// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// O catálogo do motor (unidades, funções e constantes) chega depois da tela, e num computador lento demora. Quem confere unidade por ele precisa saber se já chegou:
// lista vazia não quer dizer "toda unidade vale". Aqui moram o estado, as novas tentativas e o pedir de novo; testes em testes/catalogo-do-motor.test.mjs.

export type EstadoDoCatalogo = 'carregando' | 'pronto' | 'falhou';

/** As esperas antes de cada nova tentativa, em ms. Depois da última, é a pessoa que pede de novo. */
export const ESPERAS = [1000, 4000];

/** Devolve a função que pede o catálogo. Com ele pronto ou a caminho, ela não faz nada; depois da falha, começa de novo.
 *  `mudou` recebe o estado e, quando ele está pronto, a lista. Catálogo sem unidade nenhuma é falha: não dá para conferir nada com ele. */
export function pedidoDoCatalogo<T extends { tipo: string }>(listar: () => Promise<T[]>, mudou: (estado: EstadoDoCatalogo, lista?: T[]) => void,
  esperar: (ms: number) => Promise<void> = (ms) => new Promise((ok) => setTimeout(ok, ms))): () => Promise<void> {
  let ocupado = false;
  return async () => {
    if (ocupado) return;
    ocupado = true; // e continua assim depois de pronto
    mudou('carregando');
    for (let k = 0; ; k++) {
      try {
        const lista = await listar();
        if (lista.some((x) => x.tipo === 'unidade')) { mudou('pronto', lista); return; }
      } catch { /* tenta de novo */ }
      if (k >= ESPERAS.length) break;
      await esperar(ESPERAS[k]);
    }
    ocupado = false;
    mudou('falhou');
  };
}
