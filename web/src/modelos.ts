// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Arquivo → Modelos prontos: folhas de exemplo, com dados inventados, que a pessoa abre e muda. Cada uma é um .mcl comum de web/modelos/, embutido
// na montagem. Abrir um modelo começa um memorial novo, sem nome: salvar nunca mexe no modelo. Os resultados são conferidos em
// motor/tests/test_modelos.py com contas feitas à parte; a lista, em testes/modelos.test.mjs.
export interface Modelo { id: string; titulo: string; descricao: string; icone: string }

export const MODELOS_PRONTOS: readonly Modelo[] = [
  { id: 'circuito-rc', titulo: 'Circuito RC', descricao: 'Carga do capacitor: constante de tempo, corrente no começo, tempo até 90 % e a curva da tensão.', icone: 'grafico' },
  { id: 'viga-biapoiada', titulo: 'Viga biapoiada', descricao: 'Carga distribuída: cortante, momento, tensão e flecha, com o gráfico do momento.', icone: 'formula' },
  { id: 'medidas-e-reta', titulo: 'Medidas de laboratório', descricao: 'Média, desvio e incerteza de medidas repetidas, e a reta que melhor passa pelos pontos.', icone: 'matriz' },
];
