<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
<p align="center"><img src="docs/img/icone.svg" alt="" width="120"></p>

<h1 align="center">MC Livre <img src="docs/img/bandeira-brasil.svg" alt="Brasil" title="Feito no Brasil" width="20" height="14"></h1>

<div align="center">

**Português** · [English](README.en.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)

</div>

<p align="center"><b>Memória de cálculo livre e offline: uma folha que calcula sozinha, de cima para baixo.</b><br>
Escreva as fórmulas em notação matemática, com unidades, e veja os resultados na hora. Números complexos, matrizes,
sistemas, gráficos 2D e 3D, PDF e cópia como imagem. Livre, gratuito e sem internet.</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/v/release/HeraldoAntunes/mc-livre?include_prereleases&label=vers%C3%A3o" alt="Versão"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-MIT-blue" alt="Licença MIT"></a>
  <a href="https://doi.org/10.5281/zenodo.25613766"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25613766.svg" alt="DOI"></a>
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/downloads/HeraldoAntunes/mc-livre/total?label=downloads" alt="Downloads"></a>
  <br>
  <a href="#sistemas"><img src="https://img.shields.io/badge/testado%20no-Windows%2011-0078D6" alt="Testado no Windows 11"></a>
  <a href="#sistemas"><img src="https://img.shields.io/badge/feito%20para-Windows%2010%20e%2011-0078D6" alt="Feito para o Windows 10 e 11"></a>
  <img src="https://img.shields.io/badge/internet-n%C3%A3o%20precisa-2b8a3e" alt="Não precisa de internet">
  <a href="docs/MCP.md"><img src="https://img.shields.io/badge/agentes-MCP-6f42c1" alt="Agentes: MCP"></a>
  <br>
  <img src="https://img.shields.io/badge/feito%20em-Python-3572A5?logo=python&logoColor=white" alt="Feito em Python">
  <img src="https://img.shields.io/badge/feito%20em-TypeScript-3178C6?logo=typescript&logoColor=white" alt="Feito em TypeScript">
  <img src="https://img.shields.io/badge/feito%20em-Rust-dea584?logo=rust&logoColor=black" alt="Feito em Rust">
  <a href="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml"><img src="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml/badge.svg" alt="Testes"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/HeraldoAntunes/mc-livre"><img src="https://api.scorecard.dev/projects/github.com/HeraldoAntunes/mc-livre/badge" alt="OpenSSF Scorecard"></a>
</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><b>⬇ Baixar o MC Livre</b></a>
  &nbsp;·&nbsp; <a href="docs/GUIA-DE-USO.md">Guia de uso</a>
  &nbsp;·&nbsp; <a href="#programas-livres-">Programas Livres</a>
</p>

<p align="center"><img src="docs/img/capa.png" alt="MC Livre: folha com a vibração de uma placa de aço, a fórmula da frequência, o resultado de 239,9 Hz e a superfície 3D colorida da placa" width="820"></p>

<p align="center">
  <a href="#qual-arquivo-baixar">Baixar</a> · <a href="#como-é">Como é</a> · <a href="#recursos">Recursos</a> ·
  <a href="#atalhos-de-teclado">Atalhos</a> · <a href="#perguntas-frequentes">Perguntas</a> ·
  <a href="#testes">Testes</a> · <a href="#privacidade">Privacidade</a> · <a href="#programas-livres-">Programas Livres</a>
</p>

### Qual arquivo baixar?

**MC Livre 1.1.0** para Windows. Para conferir a versão instalada, abra **Ajuda → Sobre**.

| Para quê | Baixar |
|---|---|
| **Instalar no computador (Windows)** | [**Instalar-MCLivre-1.1.0.zip**](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/Instalar-MCLivre-1.1.0.zip) |
| Usar sem instalar (versão portátil, para pendrive) | [MCLivre-1.1.0-portatil.zip](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/MCLivre-1.1.0-portatil.zip) |

- **Grátis e livre:** licença [MIT](LICENSE). Use, copie, instale em quantos computadores quiser e distribua,
  mantendo o aviso de licença.
- **Sem internet, sem conta, sem anúncios:** as contas são feitas no seu computador.

> **Aviso:** projeto independente, fornecido no estado em que se encontra, **sem garantia de qualquer tipo**. Confira
> os resultados antes de usá-los num projeto real. O MC Livre não tem relação com outros programas de memória de
> cálculo; as marcas citadas pertencem aos seus donos.

> **Idioma:** a partir da versão 1.1, o idioma do programa se escolhe em **Exibir → Idioma**: português ou inglês. Espanhol,
> chinês simplificado e russo são **experimentais**: a tradução foi feita com IA, sem revisão de falante nativo. As contas e
> o arquivo são os mesmos em qualquer idioma. A versão 1.0.0 é só em português.

## Instalar

1. Baixe o **Instalar-MCLivre-1.1.0.zip** e extraia o zip inteiro (botão direito, **Extrair tudo**). O programa
   precisa da pasta `mc-motor`, que vem ao lado dele; o `LEIA-ME.txt` do zip repete este passo a passo.
2. Abra o **Instalar-MCLivre-1.1.0.exe**. Ele pergunta se instala:
   - **Sim:** instala só para a sua conta (não pede administrador), cria o atalho **MC Livre** no menu Iniciar e na
     Área de Trabalho e aparece em Aplicativos instalados, de onde se desinstala;
   - **Não:** só abre o programa dali mesmo, sem instalar (bom para pendrive).
3. Se o Windows avisar que o editor é desconhecido, clique em **Mais informações** e em **Executar assim mesmo**: o
   programa não tem assinatura digital paga.

Desinstalar não apaga nenhum memorial.

### Conferir o arquivo baixado

Cada versão traz o `SHA256SUMS.txt`. No PowerShell, `Get-FileHash .\Instalar-MCLivre-1.1.0.zip` mostra o SHA-256,
que deve ser igual ao da linha do arquivo.

## Novidades da versão 1.1

A versão anterior é a 1.0.0. **Se você usa essa versão, atualize:** em alguns casos ela podia dar um número errado sem avisar. O que rever nas folhas antigas está nas [notas da versão](CHANGELOG.md).

Na 1.1, a unidade `[ano]` vale 365 dias exatos. Digite `1600 [mm/ano] = [mm/d]` para obter 4,383561644 mm por dia. A escrita `[ano]` é a mesma nos cinco idiomas. Sem colchetes, `ano` continua disponível como nome de variável. Consulte as [notas da versão](CHANGELOG.md) para ver as demais mudanças.

### Digitação de fórmulas

Na versão anterior, 1.0.0, uma unidade digitada junto do denominador podia passar despercebida. Para calcular 10 m/s, escreva `(36/3,6) [m/s]` ou use a seta para a direita depois de `36/3,6`. Se o numerador for adimensional e você digitar a unidade junto do número de baixo, o MC avisa e conserva a conta desenhada. A seta também permite dividir de novo. Digite `12/3`, pressione a seta e complete com `/2=` para obter 2. Veja o [guia](docs/GUIA-DE-USO.md) e os [limites da versão](docs/LIMITES-CONHECIDOS-1.1.md).

## Como é

| Circuito RLC: matriz e autovalores | Viga: integrais, reações e momento |
|---|---|
| ![Folha do MC Livre com um circuito RLC em série ligado a 12 V: dados com unidades, matriz do circuito, autovalores complexos e a tensão no capacitor para três resistências, com os picos marcados](docs/img/folha-rlc.png) | ![Folha do MC Livre com uma viga de carga triangular: duas integrais conferidas, sistema com matriz inversa, reações de 12 e 24 kN e o momento fletor para três cargas, com os máximos marcados](docs/img/folha-viga.png) |

| Memorial com unidades e conversões | Gráfico 3D |
|---|---|
| ![Memorial sintético de uma viga biapoiada: carga em kN/m, momento máximo em kN·m e tensão de flexão em MPa](docs/img/memorial-unidades.png) | ![Superfície de pressão p(x; y) numa placa, com escala de cores e eixos com unidades](docs/img/grafico-3d.png) |
| **Números complexos e matrizes** | **Seção recolhida, cabeçalho e gráfico** |
| ![Fasor em forma polar, impedância complexa e sistema de malhas resolvido por matriz inversa](docs/img/matriz-complexos.png) | ![Circuito RC com a seção de dados recolhida, cabeçalho da primeira página e gráfico da carga do capacitor](docs/img/secao-cabecalho.png) |

As imagens foram capturadas no próprio programa, com memoriais sintéticos feitos para a demonstração.
As folhas da capa, do circuito e da viga estão em [docs/exemplos](docs/exemplos): baixe o `.mcl` e abra no programa.

## Recursos

- **Folha livre:** fórmulas, textos, imagens e gráficos em qualquer lugar da página; o cálculo segue de cima para
  baixo, e uma variável pode ser redefinida mais abaixo.
- **Notação matemática 2D** ao digitar: frações, potências, raízes, índices, somatórios, matrizes e letras gregas,
  com paleta de funções e autocompletar.
- **Unidades** em todas as contas, com conversão no resultado (`σ = [MPa]`) e aviso quando as unidades não batem.
- **Funções prontas** (trigonométricas, logaritmos, arredondamento, estatística, texto, lógica), números complexos
  (retangular e polar), vetores e matrizes, sistemas e raízes, derivada, integral, limites e o resultado simbólico.
- **Mostrar a substituição:** a linha com os valores no lugar das variáveis, para conferir a conta.
- **Gráficos** 2D (funções, paramétricos, polares, pontos) e 3D (superfícies e curvas), com unidades nos eixos.
- **Tabela de dados:** cole as células do Excel, abra um .xlsx ou um CSV, e ajuste reta, parábola ou exponencial, com o gráfico dos pontos. Número de leitura
  duvidosa vira pergunta.
- **Campos para o aluno:** ele preenche um valor ou escolhe numa lista, e o resto da folha fica protegido de mudança sem querer. Não é segurança de prova.
- **Seções recolhíveis** e trancáveis, cabeçalho e rodapé editáveis na própria página, com campos (título, data,
  página X de Y, autor) e logo.
- **PDF** do memorial e **cópia como imagem** (300 ou 600 ppp) para colar no Word ou em outro programa.
- **Nunca perder trabalho:** cópia de recuperação contínua; se a janela cair, o memorial volta ao abrir.
- **Agente de IA (opcional, desligado de fábrica):** pelo protocolo MCP, um agente pode ler, calcular e criar
  memoriais numa pasta escolhida, por níveis de permissão. Detalhes em [docs/MCP.md](docs/MCP.md).
- **Arquivo `.mcl` em texto simples**, fácil de guardar e comparar. Formato em [docs/FORMATO.md](docs/FORMATO.md).

## Como usar

1. Clique na folha e digite: `R := 10 [kΩ]` define; `I = ` pergunta o valor; `/` faz a fração e `^` a potência.
2. Para ver o resultado noutra unidade, escreva-a depois do igual: `I = [mA]`.
3. `Ctrl+G` cria um gráfico, `Ctrl+T` um texto; `Ctrl+Shift+E` exporta o PDF.
4. Salve com `Ctrl+S`: o memorial vira um arquivo `.mcl`.

O passo a passo completo está no [Guia de uso](docs/GUIA-DE-USO.md), que também abre dentro do programa (`F1`).

## Como o MC calcula derivadas e integrais, e o que ele não promete

Para conferir uma derivada ou uma integral, o MC faz a conta de novo por outro caminho e compara com o valor que vai mostrar.
Nem toda expressão permite essa conferência.

- **Conferido** significa que o MC provou que o número mostrado está certo.
- **⚠ Não conferido** acompanha um número que o MC não garante. Divida o intervalo nos pontos de mudança
  ou confira à mão.
- **Inconclusivo** indica que o MC não encontrou um número confiável. O cálculo numérico tem prazo de
  25 segundos. Se o MC demonstrar que a derivada não existe, ele informa esse motivo.

**O que o selo conferido garante**

- **O número mostrado está certo em todos os algarismos que aparecem.** O MC cerca o valor verdadeiro entre dois números e só dá o selo
  quando os dois, escritos com as casas da tela, são o mesmo número que você vê. Se você mudar as casas decimais, ele confere de novo.
- **A conferência cobre todo o intervalo.** Um pulso estreito ou uma divisão por zero pode impedir a prova. Uma quina nem sempre impede o selo: a integral de |x| de −1 a 2, por exemplo, dá 2,5 e recebe o selo.
- **Na resposta em letras** (`derivada(x^3·sen(x); x) →`), a igualdade é demonstrada por álgebra e conferida com números. Ela vale onde
  os dois lados existem.

O selo sai quando se pede uma derivada num ponto, uma integral definida ou a resposta em letras delas, com `+`, `−`, `·`, `/`, potência de
expoente numérico, raiz, `sen`, `cos`, `tg`, `exp`, `ln`, `π` e `e`. Exemplos: `integral(sen(x); x; 0; π) =` dá 2,
`integral(e^(-x^2); x; 0; 2) =` dá 0,8820813908 e `derivada(x^3·sen(x); x; 2) =` dá 7,58239443.
A derivada num ponto e a integral definida valem também com unidade, com nomes e com funções da folha: `integral(q(x); x; 0; L) = [kN]`. Os valores que
você deu aos nomes entram como estão; o selo confere a conta feita com eles.

**O que o selo não garante**

- Que a fórmula é a do seu problema. O MC confere a conta, e não a escolha da equação, dos dados ou das unidades.
- Que a conta sem selo está errada. "Não conferido" quer dizer que o MC não tem como provar.

O aviso pode aparecer em contas com `se`, módulo, `max` ou `min`, limites infinitos, temperaturas em °C ou °F, nomes definidos sem selo e contas que incluem uma derivada ou integral. Oscilações rápidas, valores intermediários acima de 10⁹ ou o fim do prazo de conferência também podem impedir a prova. Confira o selo em cada resultado: de 0 a 1, a integral de `ln(x)` recebe o selo, e a de `x·ln(x)` dá −0,25 com o aviso.

**O que fazer quando aparecer “não conferido”**

1. Divida a integral nos pontos onde a função muda, como o início e o fim de um pulso ou os pontos do `se`.
2. Confira com uma conta à mão ou com um caso conhecido.
3. Registre no memorial como o valor foi verificado.

**Por que o MC é assim**

Um memorial de cálculo serve para alguém confiar no resultado. Um número errado que parece certo é pior
do que um aviso. O selo mostra quando você pode confiar no cálculo e quando precisa olhar de novo.
A responsabilidade técnica pelo memorial continua sendo de quem o assina.

## Como interpretar o gráfico

No gráfico de uma função, o MC verifica o domínio com as definições da folha. Por exemplo,
se `a := 1/2`, os ramos de `1/(x^2-a^2)` ficam separados em −0,5 e 0,5. A curva de
`x/(x^2+10^(-26))` passa pela origem porque o denominador é sempre positivo.
Nas curvas paramétricas e polares, o MC verifica as expressões no parâmetro. Nos vetores,
ele conserva a ordem dos pontos. Uma escala logarítmica só admite valores positivos no seu eixo.

Em um gráfico real, o argumento e a base de um logaritmo devem ser positivos. A base
também precisa ser diferente de 1. Por exemplo, em `log(1; x) + x + 1/2`, o primeiro
termo vale zero só onde a conta é permitida. A curva deixa de fora x ≤ 0 e x = 1.
A folha também calcula números complexos. Esse recurso não amplia o domínio do gráfico.

Uma malha finita pode deixar de mostrar um ramo estreito. Aumente o número de pontos ou
reduza o intervalo em torno da mudança. Quando o MC informa **Continuidade incerta. Só pontos.**
ele mostra as amostras daquela curva sem uni-las. Divida o intervalo e confira a expressão.
Um cruzamento desenhado é uma aproximação. Verifique a raiz na fórmula antes de usá-la.

## Sistemas

Feito para o Windows 10 e 11, numa janela própria com o WebView2 do Windows (já instalado nos dois). Os testes desta
versão foram feitos no Windows 11, também em máquina virtual; no Windows 10 deve funcionar, mas ainda não foi
conferido nesta versão.

## Testes

**Testes automáticos.** A cada mudança no código público, o GitHub roda os testes do motor, da tela e da janela. O
resultado aparece no selo **Testes**, no alto desta página, e o histórico está em
[Actions](https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml).

**Na preparação da 1.0.0:**

| O que foi testado | Como |
|---|---|
| Motor de cálculo | mais de 11.500 testes |
| Tela e janela | mais de 1.000 testes |
| Contas | mais de 36 mil contas sorteadas, comparadas com o valor certo, sem nenhuma errada |
| Digitação | 1.002 linhas digitadas por simulação em cada um dos três estilos da tela, e provas em sete disposições de teclado |
| Uso real | instalar, digitar, salvar, recuperar depois de uma queda, gerar PDF, instalar por cima e desinstalar, numa máquina virtual com Windows 11 |
| Revisão | 27 rodadas de revisão feitas por assistentes de IA separados dos que ajudaram a escrever o código |

**O que não foi testado:** Windows 10 e uso prolongado em aula. Passar nos testes não garante que não haja erro:
confira os resultados importantes. Os casos conhecidos estão nos [limites da versão 1.1](docs/LIMITES-CONHECIDOS-1.1.md).

Para rodar os testes no seu computador, veja [como contribuir](.github/CONTRIBUTING.md).

## Atalhos de teclado

| Tecla | Ação | Tecla | Ação |
|---|---|---|---|
| `Ctrl+N` / `Ctrl+O` | novo / abrir | `Ctrl+S` | salvar |
| `Ctrl+Z` / `Ctrl+Y` | desfazer / refazer | `Ctrl+F` | procurar |
| `/` / `^` / `_` | fração / potência / subscrito (na fórmula) | `Ctrl+U` | unidade (na fórmula) |
| `Ctrl+M` | matriz | `Ctrl+.` | resultado simbólico (→) |
| `Ctrl+T` / `Ctrl+G` | texto / gráfico | `Ctrl+Enter` | quebra de página |
| `Ctrl+Shift+E` | exportar PDF | `Ctrl+Shift+C` | copiar como imagem |
| `Ctrl+Shift+D` | ligar ou desligar o cálculo da região | `F9` | recalcular |
| `Ctrl+Shift+P` | paleta de funções | `F1` | guia de uso |

A lista completa fica no programa: **Ajuda → Atalhos do teclado**.

## Perguntas frequentes

**É de graça mesmo?** Sim. É software livre (licença MIT): pode usar, copiar, instalar em quantos computadores quiser
e distribuir.

**Precisa de internet?** Não. **Ver se há versão nova**, no Sobre, só abre a página de downloads no navegador. O
WebView2 pode abrir conexão própria com a Microsoft; veja a seção Privacidade.

**Onde ficam os meus memoriais?** Onde você os salvar: cada memorial é um arquivo `.mcl`. A cópia de recuperação do
memorial aberto fica em `%LOCALAPPDATA%\br.gizlivre.mclivre`. Com o agente de IA ligado, a pasta escolhida para os
memoriais ganha também a pasta `.mc-livre` (veja a seção Privacidade).

**Os resultados são confiáveis?** O motor usa o SymPy e o mpmath, com números exatos enquanto der e 30 algarismos
depois, e cada função tem casos de referência de fontes públicas nos testes. Antes de mostrar um valor, o MC refaz a
conta com mais algarismos e compara; se não consegue confirmar, avisa ou não mostra número. Mesmo assim, quem assina o projeto
confere: o programa é fornecido sem garantia.

**Por que o Salvar demorou?** Durante uma conta lenta (até 35 s), Salvar, Abrir, Simplificar e o menu IA esperam a
conta terminar. Se você editar várias vezes seguidas durante a conta, a folha pode refazer contas que já ficaram para
trás antes de mostrar a última. O Cancelar responde na hora.

**Dá para abrir arquivos de outros programas de cálculo?** Não. O MC Livre tem formato próprio (`.mcl`, texto
simples) e não lê nem grava o formato de outros programas.

**O antivírus reclamou. É seguro?** Cada versão é conferida no VirusTotal antes de publicar, e você pode conferir o
SHA-256 do arquivo baixado. O aviso de "editor desconhecido" aparece porque não há assinatura digital paga. Veja
[SECURITY.md](.github/SECURITY.md).

**Encontrei um erro ou tenho uma ideia.** Abra uma [issue](https://github.com/HeraldoAntunes/mc-livre/issues/new/choose)
ou use **Ajuda → Relatar problema**. Mande um memorial pequeno, feito só para mostrar o problema.

## Tecnologias

- **Interface:** Svelte 5 e TypeScript, com o MathLive (editor de fórmulas 2D) e o MathJax (fórmulas na cópia como
  imagem).
- **Motor de cálculo:** Python 3.13 embutido oficial, com SymPy e mpmath; gramáticas fechadas, escritas à mão, sem
  `eval`. Fala com a janela pela entrada e saída padrão, sem porta de rede.
- **Janela:** Tauri 2 (Rust) e o WebView2 do Windows; o próprio executável instala e desinstala, sem administrador.
- **Referência de estudo e inspiração:** o [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz) (MIT).
- **Bibliotecas:** ver [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

Para entender o código, veja [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## Privacidade

O MC Livre funciona sem internet e não tem conta, anúncio nem coleta de dados: o programa não envia nada.

O MC Livre não se conecta sozinho. **Ver se há versão nova**, no Sobre, abre a página de downloads no seu navegador: o
programa não consulta, não baixa e não instala nada. Para atualizar, baixe o zip de instalar e instale por cima; os
memoriais ficam.

A janela usa o WebView2, componente da Microsoft que pode abrir conexão própria com a Microsoft. O MC Livre desliga
os serviços de rede dele, mas isso não garante ausência de tráfego.

Os memoriais ficam onde você os salvar. Na pasta `%LOCALAPPDATA%\br.gizlivre.mclivre` ficam a cópia de recuperação
do memorial aberto, a posição da janela e, se você ligar o agente de IA, as escolhas dele e o registro do que ele
mudou; as preferências da tela (nível, paleta, recentes) ficam no armazenamento da própria janela. O agente de IA vem
desligado; ligado, ele só vê a pasta escolhida e conversa com o programa do próprio computador, sem rede.

Com o agente ligado, a pasta escolhida para os memoriais guarda também, na subpasta `.mc-livre`:
`historico/`, a cópia anterior de cada memorial que o agente mudou (até 50 cópias ou 30 dias por memorial, nunca a
última), e `agente.log`, o registro de cada ação (hora, ferramenta, arquivo e ids dos blocos, sem o texto das
fórmulas). Memorial que o agente apaga vai para `lixeira/`, na mesma pasta. As cópias têm o conteúdo dos memoriais:
se a pasta for sincronizada (OneDrive, Google Drive e afins), elas sincronizam junto. Para apagá-las, feche o MC Livre
e apague a pasta `.mc-livre` (e a `lixeira`, se quiser). O que o agente lê vai para o programa de IA que você usa,
que segue as regras dele.

## Contribuir

Sugestões e correções são bem-vindas. Veja [CONTRIBUTING.md](.github/CONTRIBUTING.md) e a política de segurança em
[SECURITY.md](.github/SECURITY.md). Use memoriais sintéticos para relatar problemas e não publique dados de clientes
ou de obras.

## Como citar

Se usar o MC Livre num trabalho, artigo ou material didático, cite a versão usada. Os dados estão em
[CITATION.cff](CITATION.cff); no GitHub, o botão **Cite this repository** gera a referência pronta (APA ou BibTeX).
O DOI [10.5281/zenodo.25613766](https://doi.org/10.5281/zenodo.25613766) leva sempre à versão mais nova; o da 1.1.0 é
[10.5281/zenodo.25735449](https://doi.org/10.5281/zenodo.25735449), e o da 1.0.0,
[10.5281/zenodo.25613767](https://doi.org/10.5281/zenodo.25613767).

> Antunes, H. (2026). *MC Livre: memória de cálculo livre* (v1.1.0) [Software]. https://github.com/HeraldoAntunes/mc-livre

## Registro no INPI

Programa de computador registrado no INPI (Instituto Nacional da Propriedade Industrial) sob o nº
**BR 51 2026 013511-7** (registro feito sobre a versão 1.0.0), com o certificado publicado na Revista da Propriedade
Industrial nº 2921, de 29/12/2026. O registro prova a autoria e a data; o programa continua livre, sob a licença MIT.

## Licença e créditos

[MIT](LICENSE) © 2026 Heraldo Antunes. Os componentes de terceiros mantêm suas próprias licenças, listadas em
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md), com os textos completos em [licencas/](licencas/).

**Créditos:** o MC Livre teve o [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz), de
Engineering Paper LLC, sob a licença MIT, como referência de estudo e inspiração (a ideia da folha com unidades e a
gramática das fórmulas). Como ele foi usado, e de qual versão, está em [NOTICE-EngineeringPaper.md](NOTICE-EngineeringPaper.md). O ícone e os desenhos da
interface foram feitos para o MC Livre.

**Como foi feito:** desenvolvido por Heraldo Antunes com apoio de assistentes de programação de inteligência
artificial (Claude, da Anthropic, e Codex, da OpenAI), usados como ferramenta. A concepção, as decisões, a revisão e os testes são do
autor, que responde pelo programa. A participação e a declaração de uso de IA estão em [AUTORES.md](AUTORES.md).

## Programas Livres <img src="docs/img/bandeira-brasil.svg" alt="Brasil" title="Feito no Brasil" width="20" height="14">

Programas gratuitos e de código aberto, feitos por um professor para resolver o próprio dia a dia: dar aula, trabalhar
com cálculos e documentos e cuidar de tarefas pessoais. Cada um funciona sozinho, sem internet e sem conta.

### Para dar aula

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-livre/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;Livre</b></td><td width="480">Lousa digital para dar aula com caneta, toque ou mouse</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-livre/releases/latest">Baixar</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-na-tela/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;na&nbsp;Tela</b></td><td width="480">Escrever por cima de qualquer programa aberto no computador</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-na-tela">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-na-tela/releases/latest">Baixar</a></td></tr>
</table>

### Para engenharia e cálculo

<table>
<tr><td width="44"><img src="docs/img/icone.png" alt="" width="36"></td><td width="150"><b>MC&nbsp;Livre</b></td><td width="480"><b>Folha de cálculo de engenharia: fórmulas com unidades, matrizes, gráficos e memorial em PDF · você está aqui</b></td><td width="150"><a href="https://github.com/HeraldoAntunes/mc-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/mc-livre/releases">Testar</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/bancada-livre/main/src/assets/icone.svg" alt="" width="36"></td><td width="150"><b>Bancada&nbsp;Livre</b></td><td width="480">Simulador de lógica digital: portas, CIs 74xx, flip-flops e tabela-verdade</td><td width="150"><a href="https://github.com/HeraldoAntunes/bancada-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/bancada-livre/releases/latest">Baixar</a></td></tr>
</table>

### Utilidades

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/tarja-livre/main/docs/img/icone.svg" alt="" width="36"></td><td width="150"><b>Tarja&nbsp;Livre</b></td><td width="480">Tarjar dados pessoais em PDF, de um jeito que a tarja não sai</td><td width="150"><a href="https://github.com/HeraldoAntunes/tarja-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/tarja-livre/releases/latest">Baixar</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/amplia/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Amplia</b></td><td width="480">Ampliar imagens em pôsteres para imprimir em folhas A4</td><td width="150"><a href="https://github.com/HeraldoAntunes/amplia">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/amplia/releases">Testar</a></td></tr>
</table>
