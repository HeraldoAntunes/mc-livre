// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Cursores próprios: o desenho de web/icones/ vira cursor CSS, embutido na montagem.
import arrastar from '../../icones/cursor-arrastar.svg?raw';

function cursor(svg: string, reserva: string): string {
  const limpo = svg.replace(/<!--[\s\S]*?-->\s*/g, '').replace(/<title>[^<]*<\/title>/, '')
    .replace(/stroke="currentColor"/, 'stroke="#1d1d1b"');
  // um contorno branco por baixo, para o cursor aparecer também sobre o que é escuro
  const comContorno = limpo.replace(/(<svg[^>]*>)([\s\S]*)(<\/svg>)/,
    '$1<g stroke="#ffffff" stroke-width="4">$2</g><g>$2</g>$3');
  return `url("data:image/svg+xml;utf8,${encodeURIComponent(comContorno)}") 12 12, ${reserva}`;
}

export const CURSOR_ARRASTAR = cursor(arrastar, 'move');
