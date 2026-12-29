<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
# Os idiomas do MC Livre

O português é a fonte. O arquivo `.mcl`, o motor e o agente usam sempre a forma neutra: vírgula decimal, `;` entre
argumentos e o nome oficial da função. Só a tela muda.

| Arquivo | O que tem |
|---|---|
| `idiomas.json` | a lista de idiomas, os separadores, a data e quais aparecem no menu (`publicado`) |
| `<idioma>/tela.json`, `motor.json`, `janela.json`, `paleta.json` | os textos por chave, uma frase inteira em cada uma |
| `funcoes.json` | o nome de cada função em cada idioma |
| `grafico.json` | as palavras das linhas do gráfico em cada idioma |
| `mapa.json` | de que arquivo e linha saiu cada texto, no commit `partida` |

O código está em `web/src/idioma.ts` (como `t()` funciona), `web/src/textos.ts` (o `t()` da tela), `web/src/sintaxe.ts` (a fórmula no
idioma) e `janela/src/idioma.rs` (os textos da janela e a escolha do idioma).

**Situação:** a F1 está feita. Todo texto da tela e da paleta sai do catálogo em português, e a tela é a mesma de antes. A F2 também:
as mensagens do motor saem com código, e a tela traduz pelo código. A F3 também: Exibir → Idioma, a janela, a tela de abertura e o
instalador. E a F4: a fórmula, os números e a data saem no idioma da tela.

## As mensagens do motor

- No motor, `diz("linear.esperava", f"esperava {x!r}", texto=repr(x))`: o texto em português fica no código, igual ao do catálogo, e leva o código e os
  campos presos (`motor/mc_motor/mensagens.py`). É um `str` como outro qualquer. O que perde o código: `str(erro)`, f-string e `"; ".join`. No lugar deles,
  `frase(erro)`, a soma com `+` e `juntar`.
- A resposta traz `erro_partes` e `aviso_partes` ao lado de `erro` e `aviso`. A tela lê com `web/src/mensagens.ts`: `aviso(bloco)`, `dizer(partes)`, e `doMotor(texto)`
  para o que vem solto (selo, área e descrição de constante).
- O motor e a tela decidem pelo código, com `tem(erro, *FAMILIA)`. As famílias estão em `mensagens.py`, e `motor/tests/test_mensagens.py` confere que cada uma reconhece
  as mesmas mensagens que o texto reconhecia. Mensagem nova que cai numa família entra na lista dela.
- A linha de comando e o agente continuam em português.
- `diz()` é só do motor. O que a própria tela diz, também as recusas e os avisos do leitor de planilha (`web/src/folha/planilhaXlsx.ts`, ainda sem ligação com a
  tela), sai por `t('planilha....')`: ali a chave é o código. `web/testes/planilha-linguas.test.mjs` provoca cada uma delas nas cinco línguas.

## A escolha do idioma

- Quem decide é a janela, ao abrir: a escolha guardada em `preferencias.json` (pasta de dados, campo `idioma`); sem ela, o idioma do
  Windows. O instalador usa só o do Windows. A página pergunta por `idioma_da_tela` antes de montar qualquer texto (`web/src/idiomaDaTela.ts`).
- **Exibir → Idioma** guarda a folha na cópia de recuperação, guarda a escolha, carrega a página de novo e devolve a folha, com o arquivo e o
  estado de salva (`web/src/folha/trocaDeIdioma.ts`). O Desfazer recomeça.
- `experimental` em `idiomas.json` põe a palavra ao lado do nome no menu e liga o aviso, na folha e na Ajuda. Quando um falante nativo revisar a língua, tire o campo.
- O menu mostra os idiomas com `publicado: true` e o que está em uso. O revisor de uma língua ainda fora do menu abre nela escrevendo
  `{"idioma": "es"}` em `preferencias.json`.
- O agente de IA lê sempre em português: `tAgente` na tela e `em_portugues` na janela.
- Texto traduzido nunca é dado. O papel, por exemplo, é `Carta` no arquivo e no `value` da lista, e só o rótulo muda.

## A fórmula no idioma da tela

- A folha, o arquivo, o motor e o agente ficam na forma neutra. Quem mostra ou recebe fórmula ou número passa por `web/src/naTela.ts`:
  `formulaNaTela` e `formulaNeutra` (LaTeX), `linearNaTela` e `linearNeutro` (texto), `valorNaTela` e `valorNeutro` (linha do gráfico),
  `numeroEscrito` (número pronto). Em português, tudo volta como veio.
- As regras das teclas (`teclasFormula.ts`) são escritas para a forma neutra. `editorNoIdioma` põe o editor nessa forma para elas.
- Número numa frase: `t('chave', { x: { numero: '2,5' } })`. O que a pessoa digitou vai como texto, sem converter.
- O rodapé de fábrica vai para o arquivo em português e volta no idioma da tela (`cabecalho.ts`).
- `web/testes/apoio/idioma-no-navegador.mjs` digita em inglês no programa montado e confere o que chega ao motor e ao arquivo.

## Escrever um texto novo na janela

`crate::idioma::t("assunto.chave")` ou, com campos, `crate::idioma::diz!("assunto.chave", nome = valor)`. A chave entra nas cinco línguas e no
mapa. `web/testes/janela-no-catalogo.test.mjs` acusa frase solta, chave que falta ou sobra e campo trocado, sem precisar do `cargo`.

## Escrever um texto novo na tela

1. A frase inteira entra em `pt-BR/tela.json` e nas outras línguas, em ordem de chave, e em `mapa.json`.
2. No código: `t('assunto.chave', { campo: valor })`. Não some pedaços de frase. Número vai com `String(n)` se tiver casas decimais.
3. `testes/textos-no-catalogo.test.mjs` falha com texto solto, chave que não existe, campo com outro nome ou chave sem uso.

Teste que lê o código-fonte e procura uma frase importa o `readFileSync` de `testes/apoio/fonte.mjs`, que devolve a frase no
lugar da chave.

## Plural

Chave com `.one`, `.few`, `.many` ou `.other`, pelas categorias do `Intl.PluralRules`. Quem chama usa a chave sem o final:
`t('imagem.copiada', { n: 3, ppp: 300 })`. Com o número já escrito (`12.000`), a conta vai à parte: `t(chave, { n: '12.000' }, 12000)`.
Em português, o zero fica no plural ("0 regiões"), como o programa sempre fez; o `Intl` faria o contrário, e `categoria()` cuida disso.

## Acrescentar um idioma

1. Uma entrada em `idiomas.json`, com `publicado: false`.
2. Uma coluna em `funcoes.json` e em `grafico.json`.
3. A pasta com os quatro arquivos. `node --test testes/catalogos.test.mjs`, em `web`, diz o que falta.
4. Uma linha em `CATALOGOS`, nos dois lugares: `web/src/textos.ts` e `janela/src/idioma.rs`.

## O que a F2 e a F3 encontraram

- **Textos calculados uma vez só.** Constantes de módulo como `TITULOS`, `NIVEIS_DE_MENSAGENS`, `MODELOS`, `CREDITOS`, `ROTULO_CAMPO`,
  `RECUSAS`, `ORDEM` e as listas de `menus.ts` chamam `t()` quando o programa abre. Por isso trocar o idioma carrega a página de novo.
- **"sem nome"** é a marca `SEM_NOME` (`folha.ts`), gravada na cópia de recuperação. O que se mostra é `nomeNaTela()`.
- **Áreas das constantes:** `QuadroConstantes.svelte` agrupa pelo nome que o motor manda e mostra o do catálogo.
- **Botão do Windows no instalador:** só a frase em português cita "Repetir". Nas outras línguas ela diz para tentar de novo.

## Para ligar na base 1.1 (F1 a F5)

1. Rode `scripts/idiomas/extrair-tela.mjs` e `scripts/idiomas/extrair_motor_e_janela.py` nas duas bases e
   `scripts/idiomas/comparar_base.py`: ele diz os textos novos, os que sumiram e onde cada chave está agora.
2. As chaves marcadas com `refeita` no mapa eram montadas em pedaços. No código, a escolha passa a ser entre chaves
   inteiras, como `folha.recuperar.com_nome` e `folha.recuperar.sem_nome`.
3. O `\n` nos textos `grafico.vazio.*` e `grafico.tudo.*` separa as linhas que o desenho escreve uma embaixo da outra.

4. As funções de `sintaxe.ts` recebem em `usuario` só os nomes das **funções** que a folha define, `f(x) := ...`. Não passe
   os das variáveis: `soma := soma(v)` vale, e a função pronta continua valendo depois.
5. `milharDuvidoso` roda antes de converter, com o que a pessoa digitou. O texto da recusa é `formula.milhar_duvidoso`, ou
   `formula.milhar_duvidoso_inteiro` quando não há a segunda saída.
6. Contagem com milhar numa frase usa `contagem()`. Número de fórmula usa `numeroNaTela()`, que não aceita milhar.

**O que ainda se decide lendo texto,** de propósito: o selo e a natureza da constante ("conferido", "exata", "convenção"), que o motor manda sempre em português
e a tela usa como código; `erroSistema.ts`, que procura o código do Windows e o último ": " da frase da janela, só quando o texto cru do Windows escapa; e a marca `MARCA_DETALHE` da janela, que não se
traduz.

`falta preencher` aparece duas vezes em `motor/mc_motor/campos.py`: `EM_BRANCO` é a marca do arquivo e nunca muda; só
`FALTA`, o que se diz na tela, se traduz.

Não entraram nos catálogos: as descrições das ferramentas do agente (`motor/mc_motor/mcp/`) e a linha de comando, que
continuam em português na 1.1, a página interna de prova (`App.svelte`) e os nomes próprios.

## O que a auditoria achou no motor

`escrita.py` escreve o expoente decimal de uma unidade como `m^{0{,}5}`, e `latex.py` não relê isso ("expoente da unidade
com parêntese aberto"). Com `m^{0,5}` ou `m^{0.5}` ele lê. Aparece em `x := 3 [m^0,5]`, também em português.

## Revisão

O catálogo em inglês foi lido por inteiro por um revisor de IA. O espanhol, o chinês e o russo foram conferidos por testes e
por amostra. Nenhum idioma passou por leitor nativo.

## Para depois da 1.1

- As dicas por extenso (o texto longo de cada função) em outras línguas. Até lá, a lista de funções da Ajuda mostra, fora do português, só o nome e o
  exemplo.
- O guia em espanhol, chinês e russo. Essas línguas abrem o guia em inglês.
- Os atalhos do menu Iniciar têm nome em português em qualquer língua.
