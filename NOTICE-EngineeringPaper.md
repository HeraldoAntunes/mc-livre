# Aviso de origem: EngineeringPaper.xyz

O MC Livre teve o **EngineeringPaper.xyz**, de Engineering Paper LLC, distribuído sob a licença MIT, como
**referência de estudo e inspiração**. O crédito fica mantido aqui, no README e no Sobre. O texto da licença
original vai junto, sem alteração, em `licencas/EngineeringPaper-LICENSE.txt`:

> Copyright (c) 2020-2026 Engineering Paper LLC

## De onde veio

| Item | Valor |
|---|---|
| Repositório | https://github.com/mgreminger/EngineeringPaper.xyz |
| Commit | `54b4ee36e50f92d9c128566a6b0f8ca8c9132894` |
| Árvore (tree) do commit | `65123ba4a8cbcf7846fddfc07d90f07b107b1d6f` |
| Data do commit | 2026-10-30 21:32:36 (UTC−5) |
| Estudado a partir de | 2026-12-13 |

## Cópia de estudo

- O autor guarda uma **cópia exata** do commit de origem (um clone do repositório original, numa pasta de estudo
  fora deste repositório), conferida arquivo por arquivo pelo hash de blob do Git contra a lista de origem. Ela serve
  só de referência: não está no Git do MC Livre (saiu dele antes da versão 1.0.0), nem no repositório público, nem no pacote
  do programa.
- **A cópia de estudo nunca é editada.** Dois testes locais da tela leem a gramática do EP como oráculo
  (`web/testes/gramatica-ep.test.mjs` e `web/testes/apoio/gramatica-ep.ts`); sem a cópia, eles são pulados com o
  motivo, e não vão ao público nem ao pacote.

## O que nunca foi usado

A pasta `public/pyodide/` do commit de origem (33 arquivos, cerca de 75 MB) contém o Pyodide e pacotes Python
compilados de terceiros (SymPy, NumPy, SciPy, pandas e outros), que não são código do EngineeringPaper. O MC Livre
não usa o Pyodide: o motor roda em Python nativo.

## Como o EP foi usado

- **Estudo e inspiração:** a ideia de uma folha de cálculo de engenharia com unidades, a gramática das fórmulas
  (usada como referência e como oráculo de teste local) e os testes do EP, lidos para entender o comportamento
  esperado.
- **Nenhum arquivo do programa é cópia ou modificação de arquivo do EP.** Até dezembro de 2026, cinco arquivos tinham
  trechos vindos do EP (`web/vite.config.ts`, `web/index.html`, `web/src/main.ts`, `web/src/MathField.svelte` e
  `motor/mc_motor/unidades.py`). Antes da versão 1.0.0, os cinco foram **reescritos do zero, em sala limpa**: quem escreveu
  não abriu a versão anterior nem a cópia do EP, e partiu só da especificação funcional
  (`docs/ESPEC-REESCRITA-5-ARQUIVOS.md`), da documentação pública das bibliotecas (Vite, Svelte, MathLive, SymPy) e
  dos arquivos do MC Livre que usam esses cinco. A sobreposição medida depois da reescrita está em
  `docs/QUADRO-ENGINEERINGPAPER.md`.
- **Casos de teste:** os 11 casos de `ceil`, `floor` e `round` de `tests/referencia/funcoes.csv` que vinham dos
  testes do EP foram trocados, na mesma data, por casos próprios conferidos no mpmath.
