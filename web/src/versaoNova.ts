// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Onde o programa é publicado, num lugar só. O MC Livre não consulta, não baixa e não instala versão
// nova: Sobre → Ver se há versão nova só abre a página de downloads no navegador, pelo comando
// `abrir_pagina` (janela/src/pagina.rs), que tem o mesmo repositório fixo. Testes em testes/versao-nova.test.mjs.

/** `prefixoDoInstalador` dá o nome do zip de instalação (scripts/montar_porta.py lê daqui). Com `repositorioExiste`
 *  falso, os endereços do Sobre e o Relatar problema ficam "em breve". */
export const PUBLICACAO = {
  repositorio: 'HeraldoAntunes/mc-livre',
  prefixoDoInstalador: 'Instalar-MCLivre-', // + <versão>.zip
  repositorioExiste: true,
} as const;
