// MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
// SPDX-FileCopyrightText: 2026 Heraldo Antunes
// SPDX-License-Identifier: MIT
//
// vias-motor.py envia uma folha lida do .mcl por linha. A raiz pode
// apontar para outra montagem, que não precisa receber estes arquivos.
import assert from 'node:assert/strict';
import { createInterface } from 'node:readline';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const fonte = nome => import(pathToFileURL(resolve(process.argv[2], 'web/src', nome + '.ts')));
const { arquivoParaFolha, folhaParaArquivo } = await fonte('folha/arquivo');
const { converterNaAbertura } = await fonte('textoLivre');
const { itensDoMotor, ordemDoMotor } = await fonte('folha/modelo');
const { opcoesDoPedido, folhaDoPedido } = await fonte('folha/numeros');
const { pedidoDaAula } = await fonte('folha/aula');
const { campoDaRegiao, escolher } = await fonte('folha/campos');

for await (const linha of createInterface({ input: process.stdin })) {
  const { arquivo, trocar } = JSON.parse(linha);
  let f = converterNaAbertura(arquivoParaFolha(arquivo));
  if (trocar) f = escolher(f, 'b', 'Outra');
  const regioes = itensDoMotor(f, r => opcoesDoPedido(f, r.id));
  const opcoes = folhaDoPedido(f);
  const aula = pedidoDaAula(regioes, opcoes);
  assert.ok(aula.regioes.every(r => r.latex === undefined || r.substituir === true));
  if (trocar) {
    assert.equal(campoDaRegiao(f, 'b')?.escolha, 'Outra');
    assert.equal(regioes.find(r => r.id === 'b').escolha, 'Outra');
  }
  console.log(JSON.stringify({
    ordem: ordemDoMotor(f), pedido: { regioes, opcoes }, aula, gravar: folhaParaArquivo(f),
  }));
}
