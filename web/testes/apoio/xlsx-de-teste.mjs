// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// Planilhas .xlsx feitas por código para os testes: as partes em XML e o zip, inclusive com defeito de propósito.
import { crc32, deflateRawSync } from 'node:zlib';

/** O zip com as partes { nome: texto ou bytes }. Defeitos: `declarar` (tamanho aberto que o zip diz), `comSenha`, `trocarSoma` (nome da parte). */
export function zipar(partes, { semCompressao = false, declarar, comSenha = false, trocarSoma } = {}) {
  const corpo = [], lista = [];
  let posicao = 0;
  for (const [nome, conteudo] of Object.entries(partes)) {
    const aberto = Buffer.from(conteudo), fechado = semCompressao ? aberto : deflateRawSync(aberto), n = Buffer.from(nome);
    const comum = Buffer.alloc(26);
    comum.writeUInt16LE(20, 0);
    comum.writeUInt16LE(comSenha ? 1 : 0, 2);
    comum.writeUInt16LE(semCompressao ? 0 : 8, 4);
    comum.writeUInt32LE((crc32(aberto) ^ (nome === trocarSoma ? 1 : 0)) >>> 0, 10);
    comum.writeUInt32LE(fechado.length, 14);
    comum.writeUInt32LE(declarar ?? aberto.length, 18);
    comum.writeUInt16LE(n.length, 22);
    corpo.push(Buffer.from('PK\x03\x04', 'latin1'), comum, n, fechado);
    const fim = Buffer.alloc(14);
    fim.writeUInt32LE(posicao, 10);
    lista.push(Buffer.from('PK\x01\x02\x14\x00', 'latin1'), comum, fim, n);
    posicao += 30 + n.length + fechado.length;
  }
  const central = Buffer.concat(lista), fim = Buffer.alloc(22);
  fim.write('PK\x05\x06', 'latin1');
  fim.writeUInt16LE(Object.keys(partes).length, 8);
  fim.writeUInt16LE(Object.keys(partes).length, 10);
  fim.writeUInt32LE(central.length, 12);
  fim.writeUInt32LE(posicao, 16);
  return new Uint8Array(Buffer.concat([...corpo, central, fim]));
}

const CABECA = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
const TIPO = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/';
const NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');

/** O XML de uma aba: as linhas, com o que vai antes (cols) e depois (mergeCells) delas. */
export const folha = (linhas, depois = '', antes = '') => `${CABECA}<worksheet ${NS}>${antes}<sheetData>${linhas}</sheetData>${depois}</worksheet>`;

/** As partes de um .xlsx. abas: [{ nome (já em XML), xml, estado, tipo }]; `textos` ou `textosXml` são os partilhados; `estilos`: { formatos, usados }. */
export function partesDe(abas, { textos = [], textosXml, estilos = { formatos: {}, usados: [0] } } = {}) {
  const partes = {
    '[Content_Types].xml': `${CABECA}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>`,
    '_rels/.rels': `${CABECA}<Relationships><Relationship Id="rId1" Type="${TIPO}officeDocument" Target="xl/workbook.xml"/></Relationships>`,
    'xl/workbook.xml': `${CABECA}<workbook ${NS}><sheets>${abas.map((a, k) => `<sheet name="${a.nome}" sheetId="${k + 1}"${a.estado ? ` state="${a.estado}"` : ''} r:id="rId${k + 1}"/>`).join('')}</sheets></workbook>`,
    'xl/_rels/workbook.xml.rels': `${CABECA}<Relationships>${abas.map((a, k) => `<Relationship Id="rId${k + 1}" Type="${TIPO}${a.tipo ?? 'worksheet'}" Target="worksheets/sheet${k + 1}.xml"/>`).join('')}`
      + `<Relationship Id="rIdT" Type="${TIPO}sharedStrings" Target="sharedStrings.xml"/><Relationship Id="rIdE" Type="${TIPO}styles" Target="styles.xml"/></Relationships>`,
    'xl/sharedStrings.xml': `${CABECA}<sst ${NS}>${textosXml ?? textos.map((t) => `<si><t>${esc(t)}</t></si>`).join('')}</sst>`,
    'xl/styles.xml': `${CABECA}<styleSheet ${NS}><numFmts>${Object.entries(estilos.formatos).map(([id, f]) => `<numFmt numFmtId="${id}" formatCode="${esc(f).replace(/"/g, '&quot;')}"/>`).join('')}</numFmts>`
      + `<cellStyleXfs><xf numFmtId="14"/></cellStyleXfs><cellXfs>${estilos.usados.map((id) => `<xf numFmtId="${id}"/>`).join('')}</cellXfs></styleSheet>`,
  };
  abas.forEach((a, k) => { partes[`xl/worksheets/sheet${k + 1}.xml`] = a.xml; });
  return partes;
}
export const planilha = (abas, mais) => zipar(partesDe(abas, mais));

/** O começo de um arquivo antigo do Office (.xls ou .xlsx com senha), com o nome de uma parte de dentro. */
export function antigo(nome) {
  return new Uint8Array(Buffer.concat([Buffer.from([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]), Buffer.alloc(1000), Buffer.from(nome, 'utf16le'), Buffer.alloc(500)]));
}
