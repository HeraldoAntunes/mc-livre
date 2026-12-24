<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
SPDX-FileCopyrightText: 2026 Heraldo Antunes
SPDX-License-Identifier: MIT -->

# Folha nova na versão anterior

Quem ainda tem a versão de antes pode receber uma folha feita na nova. Ela não pode calcular calada com o valor errado, nem perder nada ao salvar. Repetir a cada
candidata, com a cópia da versão anterior ao lado (`<anterior>`, por exemplo a pasta da rc.21).

1. O motor, a partir de `<anterior>/motor`, com o Python do projeto e `PYTHONPATH` nessa pasta:
   `python -B <esta pasta>/compat.py <esta pasta>/campos-e-dados.mcl`
2. A tela, no Edge sem janela, com a interface montada da versão anterior:
   `MC_MOTOR=<anterior>/motor node scripts/compat/compat_tela.mjs <anterior>/web/dist scripts/compat/campos-e-dados.mcl foto.png`
3. As contas com o campo em branco, como no passo 1: `python -B <esta pasta>/branco.py`. Nenhuma pode sair com valor.

O que se espera:

- `r2` (o campo em branco) e `r4` (a conta que depende dele) saem **sem valor**, com erro ou aviso nos dois. Em `r1` há um `V` definido de propósito: se `r4` mostrar 39250, a versão
  anterior calculou calada, e o formato não serve.
- `r3`, `r5` e `r6` dão os mesmos valores da versão nova: 7850 kg/m³, a coluna inteira e 45 s.
- "salvar igual ao original: True" no motor. Na tela, a posição de `r6` pode mudar, porque a coluna inteira empurra o que está embaixo; nenhuma outra linha pode faltar.

Opção ou chave nova no arquivo: acrescente uma região com ela em `campos-e-dados.mcl`.
