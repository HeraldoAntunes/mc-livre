# Agente de IA por MCP

O MC Livre deixa um agente de IA (Claude, por exemplo) ler, calcular, criar e editar memoriais `.mcl` **direto nos
arquivos**, sem abrir o programa. O servidor é o próprio motor:
`mc-motor\python\python.exe -m mc_motor mcp` no pacote (ou `python -m mc_motor mcp` no código), por entrada e saída padrão, sem rede.

## Como ligar

1. **Interruptor, nível e pasta** ficam em `%LOCALAPPDATA%\br.gizlivre.mclivre\config.json`, que o menu IA da janela
   grava (a pasta é escolhida pela caixa do Windows, botão "Escolher pasta..."). **Sem ele o agente não faz nada**. O
   arquivo fica assim:

```json
{"agentes": {"permitido": true, "nivel": 2, "pasta": "%USERPROFILE%\\Documents\\Memoriais"}}
```

2. **No cliente MCP** (por exemplo, a configuração de servidores MCP do Claude), o comando é o Python embutido da
   pasta `mc-motor`, ao lado do `MCLivre.exe`:

```json
{"mcpServers": {"mc-livre": {"command": "C:\\Program Files\\MC Livre\\mc-motor\\python\\python.exe",
  "args": ["-m", "mc_motor", "mcp"]}}}
```

## Níveis

| Nível | Nome | O que o agente pode |
|---|---|---|
| 1 | Só ler | `estado_mc_livre`, `listar_memoriais`, `ler_memorial` (com `resultados` e `latex`), `calcular` (também texto não gravado), `listar_funcoes`, `listar_unidades`, `procurar` |
| 2 | Criar novos | `criar_memorial` (marca `criado_por: agente`) e, **só nos que ele criou**: `inserir_blocos`, `editar_blocos`, `definir_variavel`, `mudar_unidade_resultado`, `desfazer_ultima_mudanca` |
| 3 | Editar fechados | as mesmas em qualquer memorial fechado, mais `mover_para_lixeira` e `restaurar` |
| 4 | Editar, apagar e trabalhar no aberto | tudo do nível 3, também no memorial aberto na janela (abaixo) |

A recusa diz o nível que falta.

## Memorial aberto na janela

- **Nível 4:** `ler_memorial` e `calcular` leem o que está na tela, com o que ainda não foi salvo; as ferramentas de
  gravação mudam a folha da janela na hora. O lote inteiro entra como **uma** entrada do Desfazer (o professor desfaz
  com `Ctrl+Z`), e nada vai para o disco: o professor salva quando quiser. O registro do agente anota a mudança.
- **Recusas no nível 4**, com mensagem clara, para o agente tentar de novo depois: o professor está editando uma
  região (ou arrastando); o professor pausou o agente (selo "Agente de IA pode mexer neste memorial", no canto da
  folha, com o botão Pausar); a folha mudou entre a leitura e a gravação. `desfazer_ultima_mudanca` no aberto é o
  `Ctrl+Z` do professor, e o memorial aberto não vai inteiro para a lixeira.
- **Níveis 1 a 3:** o memorial aberto é lido do disco e não muda: "feche o memorial ou suba o nível".
- **Como conversa (sem porta e sem `localhost`):** a janela grava `abertos.json` na pasta de dados, com o processo,
  um código de acesso sorteado ao abrir e o memorial aberto. O servidor deixa o pedido em
  `agente/<processo>/pedidos/<id>.json`, com o código e um prazo, e espera a resposta em
  `agente/<processo>/respostas/<id>.json`. A janela confere o código e o prazo. Entrada de um processo que já fechou
  não vale. Código: `motor/mc_motor/mcp/janela.py`, `janela/src/agente.rs`, `web/src/folha/agenteAberto.ts`.

## PDF e imagem

`exportar_pdf` (com `destino` opcional; sem ele, o nome do memorial em `.pdf`) e `exportar_imagem` (nível 2) saem da
janela do MC Livre aberta, com qualquer memorial nela, ou nenhum. A imagem é montada sem mexer na tela. O PDF troca a
folha da tela só durante a impressão (cerca de um segundo), sob uma faixa "O agente de IA está gerando um PDF" que
segura o mouse, e volta tudo; durante uma edição, ele espera (recusa).

**Com o MC Livre fechado** (depois), o servidor abre o `MCLivre.exe --so-exportar`, que está ao lado da
pasta `mc-motor` (`MCLIVRE_EXE` troca o caminho nos testes). Essa janela nasce fora de todas as telas (à esquerda e
acima da tela mais distante, com folga), sem borda, sem botão na barra de tarefas, sem tomar o foco
(`focusable(false)`) e com um perfil do WebView2 só dela (`<pasta de dados>\exportar\webview2`, com a oclusão do
Chromium desligada, senão a página pararia fora da tela); escondida não dá, porque o WebView2 não nasce
(`.visible(false)` dá 0x80070578). Ela não mostra a tela de abertura nem caixa de aviso, não lê nem grava a cópia de
recuperação, não troca o lugar guardado da janela, anuncia-se no `abertos.json` com `so_exportar: true` (o servidor não
a usa para outro pedido), atende um pedido de exportar e fecha (`sair`, que tira a entrada). Prazos: 30 s para se
anunciar, 75 s para responder, 10 s para fechar depois (senão o servidor a fecha à força) e 120 s no próprio exe.
Custa alguns segundos a mais que com a janela aberta. Só sem o exe ao lado do motor (a montagem de desenvolvimento) a
resposta continua "abra o MC Livre para exportar". Código: `janela/src/exportar.rs`, `janela_so_para_exportar` em
`motor/mc_motor/mcp/janela.py`.

`exportar_imagem` confere o pedido inteiro antes: `caminho` (o memorial), `destino` (`.png` ou `.svg`, dentro da
pasta), `ppp` (300 ou 600), `fundo` (branco ou transparente) e `ids` (blocos; sem ids, a folha toda). Trocar uma
imagem ou um PDF que já existe pede o nível 3.

## Garantias

- **Tudo ou nada:** um lote com um bloco errado não grava nada, e a resposta diz qual bloco e por quê.
- **Histórico:** antes de cada gravação, a cópia anterior vai para `.mc-livre/historico/<arquivo>/` dentro da
  pasta escolhida (até 50 cópias ou 30 dias, nunca a última); `desfazer_ultima_mudanca` volta a mais recente.
- **Nada se apaga de vez:** bloco apagado vai para um bloco `::: lixeira` no próprio arquivo; memorial apagado vai
  para `lixeira/` na pasta. `restaurar` traz de volta.
- **Registro** em `.mc-livre/agente.log`: hora, ferramenta, arquivo e ids, sem o conteúdo.
- **Guardas**, cada uma com teste em `motor/tests/test_mcp.py`:
  - só a pasta escolhida;
  - recusa `..`, caminho absoluto, letra de unidade, rede (`\\servidor`), nome reservado (`CON`, `NUL`, `LPT1`...),
    fluxo alternativo (`:`), extensão fora da lista, link simbólico e junção;
  - arquivo até 20 MB; lote até 500 blocos;
  - prazo por conta (uma conta que não termina vira "cálculo demorou demais" e as outras calculam);
  - gramática fechada, sem `eval`;
  - memorial aberto na janela recusado abaixo do nível 4;
  - a lista e a procura não entram em junção nem em link (achado do A13).
- **Rede:** nenhuma. O A13 (`tests/e2e_agente.py`) põe um gancho de auditoria em todo processo Python do servidor e
  exige zero sockets. A medição de conexões por processo durante 10 minutos (A14) fica para a bateria na VM.

## A13: de ponta a ponta

`motor\.venv\Scripts\python.exe tests\e2e_agente.py` sobe o servidor como um cliente MCP faria e percorre os
níveis 1 a 4 (39 passos), sem janela. A conversa com a janela tem teste próprio (`motor/tests/test_mcp_aberto.py`,
com uma janela de mentira) e a prova com a janela de verdade está em `

## Para o agente

Fórmulas em texto linear (`docs/FORMATO.md`): `R_2 := 4,7 [kΩ]`, `V_s := V_e * R_2 / (R_1 + R_2)`, `V_s = [mV]`.
Bloco novo: `{"tipo": "formula", "conteudo": "...", "depois_de": "b4"}`, ou com `x` e `y` em mm, ou sem posição
(vai para o fim). `ler_memorial` com `latex: true` mostra como a fórmula aparece para o professor.
