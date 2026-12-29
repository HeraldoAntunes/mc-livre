// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Arquivo → Modelos prontos: folhas de exemplo, com dados inventados, que a pessoa abre e muda. Cada uma é um .mcl comum de web/modelos/, embutido
// na montagem. Abrir um modelo começa um memorial novo, sem nome: salvar nunca mexe no modelo. Os resultados são conferidos em
// motor/tests/test_modelos.py com contas feitas à parte; a lista, em testes/modelos.test.mjs.
import { t } from './textos.ts';
export interface Modelo { id: string; titulo: string; descricao: string; icone: string }

export const MODELOS_PRONTOS: readonly Modelo[] = [
  { id: 'circuito-rc', titulo: t('modelos.circuito_rc'), descricao: t('modelos.carga_capacitor_constante_tempo_corrente'), icone: 'grafico' },
  { id: 'viga-biapoiada', titulo: t('modelos.viga_biapoiada'), descricao: t('modelos.carga_distribuida_cortante_momento_tensao'), icone: 'formula' },
  { id: 'medidas-e-reta', titulo: t('modelos.medidas_laboratorio'), descricao: t('modelos.media_desvio_incerteza_medidas_repetidas'), icone: 'matriz' },
];
