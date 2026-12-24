// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// conferência de XML bem formado sem biblioteca (o Node não tem DOMParser). Confere marcas abertas e fechadas
// na ordem, atributos entre aspas e sem repetição, entidades conhecidas e uma raiz só. Devolve a lista de erros e
// as marcas achadas, para o teste conferir o que tem dentro.
const ENTIDADES = new Set(['amp', 'lt', 'gt', 'quot', 'apos']);

export function conferirXml(xml: string): { erros: string[]; marcas: string[]; raiz: string; atributosRaiz: Record<string, string> } {
  const erros: string[] = [];
  const marcas: string[] = [];
  const pilha: string[] = [];
  let raiz = '', atributosRaiz: Record<string, string> = {}, raizes = 0;
  let i = 0;
  const texto = (t: string) => {
    for (const m of t.matchAll(/&([^;\s]*);?/g)) {
      const e = m[1];
      if (!m[0].endsWith(';') || !(ENTIDADES.has(e) || /^#\d+$/.test(e) || /^#x[0-9a-fA-F]+$/.test(e))) erros.push(`entidade ruim: ${m[0]}`);
    }
    if (t.includes('<')) erros.push('< solto no texto');
  };
  xml = xml.replace(/^﻿/, '');
  if (xml.startsWith('<?xml')) { const f = xml.indexOf('?>'); if (f < 0) erros.push('declaração aberta'); i = f + 2; }
  while (i < xml.length) {
    const lt = xml.indexOf('<', i);
    if (lt < 0) { if (xml.slice(i).trim()) { if (!pilha.length) erros.push('texto fora da raiz'); texto(xml.slice(i)); } break; }
    const antes = xml.slice(i, lt);
    if (antes.trim() && !pilha.length) erros.push('texto fora da raiz');
    texto(antes);
    if (xml.startsWith('<!--', lt)) { const f = xml.indexOf('-->', lt); if (f < 0) { erros.push('comentário aberto'); break; } i = f + 3; continue; }
    if (xml.startsWith('<![CDATA[', lt)) { const f = xml.indexOf(']]>', lt); if (f < 0) { erros.push('CDATA aberto'); break; } i = f + 3; continue; }
    if (xml.startsWith('<!', lt) || xml.startsWith('<?', lt)) { erros.push('declaração inesperada'); i = xml.indexOf('>', lt) + 1 || xml.length; continue; }
    const gt = xml.indexOf('>', lt);
    if (gt < 0) { erros.push('marca aberta no fim'); break; }
    const dentro = xml.slice(lt + 1, gt);
    i = gt + 1;
    if (dentro.startsWith('/')) {
      const nome = dentro.slice(1).trim();
      const topo = pilha.pop();
      if (topo !== nome) erros.push(`fecha </${nome}> mas a aberta é <${topo}>`);
      continue;
    }
    const auto = dentro.endsWith('/');
    const corpo = auto ? dentro.slice(0, -1) : dentro;
    const m = /^([A-Za-z_][\w:.-]*)([\s\S]*)$/.exec(corpo);
    if (!m) { erros.push(`marca ruim: <${dentro.slice(0, 30)}`); continue; }
    const nome = m[1];
    const atributos: Record<string, string> = {};
    let resto = m[2];
    const re = /^\s+([A-Za-z_][\w:.-]*)\s*=\s*("([^"<]*)"|'([^'<]*)')/;
    while (resto.trim()) {
      const a = re.exec(resto);
      if (!a) { erros.push(`atributo ruim em <${nome}>: ${resto.slice(0, 30)}`); break; }
      if (a[1] in atributos) erros.push(`atributo repetido ${a[1]} em <${nome}>`);
      atributos[a[1]] = a[3] ?? a[4];
      texto(atributos[a[1]]);
      resto = resto.slice(a[0].length);
    }
    if (!pilha.length) { raizes++; raiz = nome; atributosRaiz = atributos; }
    marcas.push(nome);
    if (!auto) pilha.push(nome);
  }
  if (pilha.length) erros.push(`marcas sem fechar: ${pilha.join(', ')}`);
  if (raizes !== 1) erros.push(`raízes: ${raizes}`);
  return { erros, marcas, raiz, atributosRaiz };
}
