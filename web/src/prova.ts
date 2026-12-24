// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// construções da prova curta do editor 2D (tabela 16.1). Cada uma vira um campo de fórmula; o LaTeX
// que o MathLive produz é guardado (casos para a). `teclas` é o que o teste automático da VM digita.

export interface Construcao {
  id: string;
  titulo: string;
  instrucao: string;
  teclas: string; // texto literal; "→" é a seta para a direita
}

export const CONSTRUCOES: Construcao[] = [
  { id: 'fracao', titulo: 'Fração', instrucao: 'Digite 1, depois /, depois 2; seta para a direita sai da fração; termine com +x',
    teclas: '1/2→+x' },
  { id: 'fracao-antes', titulo: 'Fração com o que veio antes', instrucao: 'Digite (a+b) e depois /c',
    teclas: '(a+b→/c' },
  { id: 'potencia', titulo: 'Potência', instrucao: 'Digite x, ^, 2; seta para a direita; +1', teclas: 'x^2→+1' },
  { id: 'subscrito', titulo: 'Subscrito', instrucao: 'Digite R_2; seta para a direita; :=10', teclas: 'R_2→:10' },
  { id: 'subscrito-palavra', titulo: 'Subscrito com palavra', instrucao: 'Digite V_out e seta para a direita',
    teclas: 'V_out→' },
  { id: 'raiz', titulo: 'Raiz', instrucao: 'Digite sqrt e depois x', teclas: 'sqrtx' },
  { id: 'somatorio', titulo: 'Somatório', instrucao: 'Digite sum e preencha os lugares', teclas: 'sum' },
  { id: 'produtorio', titulo: 'Produtório', instrucao: 'Digite prod e preencha os lugares', teclas: 'prod' },
  { id: 'parenteses', titulo: 'Parênteses que crescem', instrucao: 'Digite ( e depois 1/x', teclas: '(1/x' },
  { id: 'produto', titulo: 'Produto', instrucao: 'Digite 2*3: o * aparece como ponto', teclas: '2*3' },
  { id: 'definir', titulo: 'Definir', instrucao: 'Digite x : 2 (os dois-pontos viram :=)', teclas: 'x:2' },
  { id: 'resultado', titulo: 'Pedir o resultado', instrucao: 'Digite x =', teclas: 'x=' },
  { id: 'grega', titulo: 'Letra grega', instrucao: 'Digite alpha e depois omega', teclas: 'alpha+omega' },
  { id: 'virgula', titulo: 'Vírgula decimal', instrucao: 'Digite 2,5', teclas: '2,5' },
  { id: 'argumentos', titulo: 'Separar argumentos', instrucao: 'Digite log(8;2)', teclas: 'log(8;2' },
];
