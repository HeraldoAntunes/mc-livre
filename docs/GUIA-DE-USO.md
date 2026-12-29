<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
# Guia de uso do MC Livre

O MC Livre é uma folha que calcula sozinha, de cima para baixo. Este guia mostra como escrever, calcular, montar
gráficos e tirar o memorial em PDF ou imagem. As listas completas de funções e de unidades estão nas outras abas
da Ajuda.

## A folha: escrever, selecionar e mover

- **Clique num lugar vazio** e aparece o ponto de inserção (um traço verde que pisca, bem onde o número vai aparecer). **Comece a digitar** e a
  fórmula nasce ali. **Enter** fecha a fórmula e leva o ponto para a linha de baixo: uma fórmula por linha.
- **Clique duplo** num lugar vazio já abre uma fórmula. Texto (`Ctrl+T`), imagem (`Ctrl+I`) e gráfico (`Ctrl+G`)
  também entram no ponto de inserção.
- **Clique numa fórmula** seleciona; arraste para mover. Arrastar num lugar vazio desenha um retângulo que seleciona
  tudo o que tocar. Para editar: clique duplo, `Enter` ou `F2`. `Esc` sai da edição; outro `Esc` limpa a seleção.
- **Para continuar na mesma fórmula**, aperte `Esc` para sair da edição e deixe a fórmula selecionada.
  O próximo caractere entra no fim dela. Um espaço sozinho não reabre a edição. Dentro de uma fração,
  raiz, índice ou expoente, o primeiro `Esc` sai da estrutura. Se houver uma lista de sugestões, fecha a lista.
- **Ao cancelar a matriz** com `Esc` ou **Cancelar**, você volta à fórmula. Por exemplo, digite `a:=1`,
  abra a matriz com `Ctrl+M`, cancele e digite `2`. A definição fica `a:=12` e `a+1=` mostra 13.
  O `Tab` avança entre as casas da matriz e pode levar à próxima fórmula. Quando o foco chegar a um botão,
  dê um clique duplo na fórmula ou use `F2` com a fórmula selecionada para voltar a editar.
- **Quando uma região cresce** (um texto que ganha linhas, uma tabela que abre), o que está embaixo dela desce, e
  **a linha desce inteira**: as regiões que começam na mesma linha da que foi empurrada (topo a menos de meio passo
  da grade) descem o mesmo tanto, mesmo fora da largura da que cresceu, e passam de página juntas. Assim, crescer
  nunca muda a ordem das contas. Quem está numa coluna que nada empurrou fica onde está. Desliga em Arquivo →
  Configurar página.
- **Setas** movem o que está selecionado um passo da grade; `Shift`+seta anda 1 mm; `Ctrl`+seta anda cinco passos.
  Sem nada selecionado, as setas movem o ponto de inserção.
- **A barra** da Clássica começa só com ícones. A Profissional também mostra nomes em grupos de botões.
  Pare o mouse sobre um botão para ver o nome e o atalho. Em Exibir → Nomes nos botões da barra, escolha
  se quer os rótulos adicionais. O menu Arquivo reúne Salvar como, PDF, impressão, imagem e Configurar página.
- **Ctrl+rodinha** amplia e reduz a folha; o tamanho aparece em % na barra (um clique volta a 100 %).
- O resultado aparece colado no `=`. Na edição, o espaço "unidade" depois dele escolhe a unidade da resposta.
- **Só vira conta o que tem `:=` ou `=`.** `a := 2` define, `a + b =` mostra o resultado; o resto fica escrito como
  está, sem aviso. Digite uma palavra e um espaço num lugar vazio e você passa a escrever um texto.
- **Alinhar:** selecione duas ou mais regiões (`Ctrl`+clique ou um retângulo) e use os botões que aparecem na barra
  (ou Editar → Alinhar...): esquerda, direita, topo, base, centros; com três ou mais, distribuir com vãos iguais.
- **No ponto de inserção**, a tecla `"` começa um texto e a tecla `@` começa um gráfico, ali mesmo.
- **Quebra de página** (`Ctrl+Enter`, ou Inserir → Quebra de página): o que está abaixo dela vai para a página
  seguinte. Na tela aparece um traço tracejado com o aviso "quebra de página"; no papel e no PDF ele não sai.
- **Desligar uma região** com `Ctrl+Shift+D` funciona nos dois estilos. Na Clássica, use Fórmula → Ligar ou desligar cálculo da região.
  Na Profissional, use Calcular → Ligar ou desligar o cálculo da região. A região fica em cinza e deixa de
  calcular. As contas de baixo deixam de usar o que ela define. O mesmo atalho liga de novo. Serve para guardar
  uma conta que você ainda não quer usar.

## Procurar e Recentes

- **Procurar** (`Ctrl+F`, ou Editar → Procurar): escreva o que quer achar. A busca olha fórmulas (pelo que se lê,
  como `R_1` ou `kΩ`), textos, gráficos e legendas de imagem, sem diferença de maiúscula e de acento. `Enter` vai
  para a próxima, `Shift+Enter` para a anterior, e a folha rola até ela. Acha também o que está dentro de uma seção
  fechada: a seção abre para mostrar (`Ctrl+Z` fecha de novo). `Esc` fecha.
- **Recentes** (Arquivo → Recentes): os últimos 10 memoriais abertos ou salvos. Um clique abre; o × tira da lista
  (o arquivo continua onde está).

## Modelos prontos

Arquivo → Modelos prontos traz folhas de exemplo com dados inventados: um circuito RC, uma viga biapoiada e medidas de laboratório com média, desvio e reta. O modelo
abre como um memorial novo, sem nome. Troque os valores, apague o que não quiser e salve com o seu nome: o modelo continua como era. A viga mostra só o caminho da
conta; ela não substitui a norma nem o projeto.

## Três estilos: Clássica, Profissional e Aula

A mesma folha pode ser vista de três jeitos. O memorial, o cálculo, o PDF e a imagem são sempre os mesmos: trocar de
estilo ou entrar na aula não muda nada no arquivo `.mcl` nem entra no Desfazer.

- **Clássica**: os sete menus e a barra só com ícones, como sempre foram. Quem já usava o MC Livre abre nela.
- **Profissional**: o nome do arquivo e o estado do documento ficam à vista, à esquerda da barra, com um ícone e uma
  palavra: **Salvo**, **Alterações pendentes**, **Calculando** ou **Erro** (e **Somente leitura**, para o arquivo de
  versão mais nova). A barra tem grupos com nome (Fórmula, Texto, Gráfico, Imagem), o botão **PDF** e o **Modo
  aula**. Os menus ficam mais curtos: as contas (Resolver, Derivada, Integral, Simplificar, Resultado simbólico,
  Decimais e notação, Mostrar substituição e Cálculo da região) vão para o menu **Calcular**, e os oito comandos de
  alinhar ficam em **Editar → Alinhar e distribuir**. A paleta mostra os mesmos botões em abas (Geral, Funções,
  Letras e constantes, Unidades, Matrizes e complexos, Gráficos). Instalação nova abre nela.
- **Aula** (Exibir → Modo aula; na Clássica, Modo projetor (aula)): para apresentar. A letra fica maior, o contraste
  mais alto e a folha ampliada (pelo menos 130 %); menus e barra saem da frente e fica uma barra com:
  - **Sair da aula** (ou `Esc`): volta exatamente para onde estava, no mesmo estilo, com o mesmo zoom, a mesma
    rolagem e a mesma região selecionada ou aberta. Se essa região não existir mais, volta para a mais próxima;
  - **Anterior** e **Próxima** (setas, `Page Up`, `Page Down` ou espaço): andam pelas seções da folha, na ordem em
    que estão. Sem seções, a aula mostra só a folha ampliada;
  - **Mostrar substituição** (ou `S`): mostra os valores no lugar das variáveis até a seção atual; ao avançar, a
    próxima seção também aparece com a substituição. Só a tela da aula muda: o arquivo, o Desfazer e o PDF não.

  Na aula a folha só se lê: clicar não cria nem abre região. Salvar, exportar PDF, imprimir e copiar como imagem
  continuam valendo; os três últimos saem da aula antes, para o papel nunca levar o zoom nem a substituição da aula.
  A aula começa sempre fora: o programa não liga a aula sozinho ao abrir.

Troque o estilo em **Exibir → Estilo da interface**; o programa lembra a escolha. O estilo não depende do nível
(básico ou completo) nem das barras compactas: as quatro combinações valem.

O idioma da tela se escolhe em **Exibir → Idioma**: português ou inglês. Espanhol, chinês e russo são experimentais: foram traduzidos com IA, sem revisão de falante nativo. A folha é a mesma: o arquivo não muda, e uma folha feita em
inglês abre em português com as mesmas contas. Em inglês, o número leva ponto e a vírgula separa os argumentos. Ao trocar, a tela se
carrega de novo com a folha aberta, e o Desfazer recomeça dali.

## Níveis e barras compactas

- **Exibir → Nível básico ou completo**: marcado (✓), é o básico, e os menus e a paleta ficam só com o que se usa no
  dia a dia. Clique de novo para voltar ao nível completo, que é o de fábrica e mostra tudo. O básico esconde:
  - na paleta, os grupos Matrizes, Complexos, Sistemas, Estatística, Simbólico e Programação, o botão do gráfico 3D
    e os botões de derivada e integral;
  - no painel do gráfico, os tipos superfície e curva 3D (um traço que já é 3D continua mostrando o tipo dele);
  - nos menus, o menu IA inteiro; em Inserir, Seção e Trancar a seção; em Fórmula, Matriz, Resultado simbólico (→),
    Simplificar, Derivada, Integral, Resolver, Mostrar a substituição e Ligar ou desligar cálculo da região.

  Nada sai da folha: o memorial que já usa matriz, seção ou 3D abre e calcula igual, e os atalhos (`Ctrl+M`, `Ctrl+.`,
  `?`, `&`) continuam valendo.
- **Exibir → Barras compactas**: menus, barra de ferramentas e paleta ficam menores, só com os ícones, para sobrar
  mais folha numa tela pequena. A folha e as fórmulas não mudam de tamanho.

O programa lembra as duas escolhas.

**Exibir → Régua** mostra uma régua em milímetros em cima e à esquerda de cada página, por fora da folha, e marca
nela a faixa da região escolhida. A régua acompanha o zoom. Clique de novo para tirar; o programa lembra.

## Paleta, autocompletar e constantes

- **Paleta de funções** (botão Paleta na barra, Exibir → Paleta de funções ou `Ctrl+Shift+P`): teclado, operadores,
  comparações, funções, letras gregas, constantes e unidades. Já vem aberta ao lado da folha; pode ficar solta,
  flutuando, ou ser fechada. Os botões apagados ainda não
  funcionam ("em breve").
- **Autocompletar:** já na primeira letra, aparece a lista do que combina (variáveis da folha, funções, constantes e
  unidades, e também as funções `f(x)` que você definiu acima, de qualquer nome), com uma ficha ao lado. `Tab` ou um clique insere o item marcado.
  Para escolher outro, ande com as setas para cima e para baixo, e aí o `Enter` também insere. Sem isso, o `Enter` termina a fórmula, com a letra que você digitou. `Esc`, espaço, um operador ou a seta para o lado fecham a lista.
- **Quadro de constantes** (botão Constantes, ou Fórmula → Constantes): 57 constantes por área, com o valor, a
  unidade e a fonte (SI, CODATA 2022, IAU 2015). Valores de costume, como a massa específica da água, levam a
  etiqueta "convenção".

## Teclas dentro da fórmula

Enquanto você escreve uma fórmula, estas teclas fazem mais do que escrever o sinal:

| Tecla | O que faz |
|---|---|
| `:` | Definir: escreve `:=` |
| `*` | Multiplicar: escreve o ponto `·` |
| `/` | Fração |
| `^` | Potência |
| `\` | Raiz quadrada |
| `Ctrl+\` | Raiz de qualquer índice |
| `_` | Índice (subscrito): as letras entram uma a uma, `v_max` |
| `.` | Depois de uma letra, abre o índice (`v.max` vira v com max embaixo); depois de um algarismo, é a vírgula decimal (`12.5` vira 12,5) |
| `'` | Lugar da unidade |
| `?` | Derivada |
| `&` | Integral |
| `Ctrl+G` | Troca a letra antes do cursor pela grega (`a` vira α) e de volta |
| `Ctrl+=` | Igual lógico `≡` |
| `Ctrl+E` | Lista de funções, com busca |
| `Ctrl+Espaço` | Autocompletar |
| `Ctrl+M` | Matriz: abre um quadro pequeno para escolher linhas e colunas (de 1 a 10) |
| `Alt+Enter` | Dentro da matriz: mais uma linha abaixo |
| `Alt+Shift+Enter` | Dentro da matriz: mais uma coluna à direita |
| `Shift+Delete` e `Shift+Backspace` | Dentro da matriz: tira a linha e tira a coluna |
| `[` | Depois de um nome, abre o índice: `v[2]` é o segundo elemento de `v`; vale também depois de um nome com subscrito (`R_2[2]`) |
| `..` | Depois de um algarismo, a faixa: `0..10` |
| `Ctrl+.` | Resultado simbólico: põe o `→` no fim da fórmula |
| `"` | Texto como valor, entre aspas |
| `oo` | `∞` (o `±` vem do menu; `5+-3` é 5 + (−3)) |

**Para sair do expoente, da fração ou da raiz, use a seta `→` do teclado.** O que você digita depois de `^` e de `/` continua lá dentro até você sair: para x² + 1, escreva x^2, aperte a seta e continue com +1. Sem a seta,
o +1 entra no expoente, e a tela mostra isso. Com um termo só, o `=` sai sozinho: `2^3=` dá 8, e `1/2=` dá 0,5. Com conta dentro, ou com outro fator colado no número, como em `1/2x=`, o programa não adivinha: ele recusa e lembra a seta.

`v.max` e `v_max` são o mesmo nome: pode definir de um jeito e usar do outro. Dentro da fórmula valem as teclas do
editor; fora dela, as do menu. Por isso `Ctrl+G` é letra grega na fórmula e Gráfico na folha, e `Ctrl+=` é `≡` na
fórmula e Aumentar na folha. A lista completa está em Ajuda → Atalhos do teclado.

## Números e arredondamento

O MC Livre usa vírgula decimal e `;` para separar os argumentos de uma função: `round(2,675; 2)`.

| Você escreve | O MC lê |
|---|---|
| `1,5` | um e meio |
| `1.234,56` e `1.234.567` | 1234,56 e 1234567: o ponto separa o milhar |
| `12 500` | recusado, digitado na fórmula: o espaço não separa milhar. Escreva `12500`. Colado de um texto, ou numa folha já gravada, vale 12500 |
| `2 3` e `12 50` | recusa e mostra as duas leituras: `23` ou `2*3` |
| `2.5`, `0.001` e `3.1416` | 2,5, 0,001 e 3,1416: o ponto só pode ser decimal |
| `1.000` | recusa e mostra as duas leituras: `1000` (mil) ou `1,000` (um) |
| `1,234.56` | recusa e sugere `1234,56` |

Por padrão, os resultados em português usam vírgula decimal e ponto de milhar a partir de 1000, como em `1.234,5`. Em **Exibir → Números**, você pode mudar o sinal decimal e ligar ou desligar o separador de milhar.

**Regra do arredondamento: meio para longe do zero.** Quando o número está exatamente no meio, ele vai para o lado
que se afasta do zero:

| Conta | Resultado |
|---|---|
| `round(2,5)` | 3 |
| `round(-2,5)` | −3 |
| `round(0,5)` | 1 |
| `round(2,675; 2)` | 2,68 |
| `round(1250; -2)` | 1300 |

- A mesma regra vale quando a tela mostra um número com menos casas decimais. Com zero casas, 2,5 aparece como 3.
- O número que você digita é guardado exatamente como foi escrito. Por isso `round(2,675; 2)` dá 2,68. Em muitos
  programas essa conta dá 2,67, porque 2,675 vira 2,67499... dentro do computador.
- Casas negativas arredondam dezenas, centenas e assim por diante.

### Casas decimais e notação

Para escolher como o resultado aparece, use Fórmula → Casas decimais e notação na Clássica ou
Calcular → Decimais e notação na Profissional. A escolha vale só para a região selecionada.
Sem seleção, vale para a folha toda. O quadro mostra uma prévia com números de exemplo.

| Notação | Como fica |
|---|---|
| Automática | sem zeros sobrando; potência de 10 só para número muito grande ou muito pequeno |
| Fixa | sempre o mesmo número de casas, com zeros: 2,50 |
| Científica | um algarismo antes da vírgula e potência de 10: 1,23·10⁴ |
| Engenharia | potência de 10 de três em três, com o prefixo na unidade: 4,7 kΩ |

Deixe as casas em branco para o programa escolher. O número guardado não muda: só o que aparece.

Com uma região selecionada, o quadro também tem **Resultado simbólico (→)**: **fração exata** (de fábrica: `2,5·x →`
dá `5x/2`) ou **decimal** (`2,5·x →` dá `2,5x`; `π` e `√2` viram o número, com as casas escolhidas). A raiz de `x`
continua raiz. Numa definição (`f(x) := x/3 →`), o nome guarda a forma exata; o decimal é só o que aparece.

### Quando o MC não confirma um valor

Antes de mostrar um resultado, o MC refaz a conta com mais algarismos e compara. É uma conferência, não uma garantia: ela não
prova que o resultado está certo, e não muda o selo de derivadas, integrais e raízes. Se as duas contas não concordam, o MC não
mostra número nenhum e avisa: "Não foi possível confirmar o valor com precisão. Simplifique a expressão."

Isso acontece quando a conta subtrai dois valores iguais, escritos de formas diferentes, e o programa não consegue provar que são
iguais. Ele prova a maioria dos casos de logaritmo, raiz, potência, exponencial e trigonometria: com `x := ln(8)/ln(2)`,
`(x - 3)^2 =` dá 0 e `x == 3` dá 1. Contas mais fundas, como o logaritmo de uma diferença de raízes cúbicas, podem ficar sem
prova.

O que fazer: escreva a conta de um jeito mais simples ou arredonde o valor com `round`. Os nomes que dependem de um valor não
confirmado também ficam sem resultado, com a indicação de onde veio.

A conferência de cada conta tem cerca de 3 segundos. Se ela não termina, o valor aparece com o aviso "O tempo acabou antes de
conferir este valor." Quem usa esse valor, mesmo dentro de um `se` ou de uma comparação, sai com "O tempo acabou antes de
conferir um valor usado nesta conta." O número pode estar certo, mas não foi conferido: confira de outro modo ou divida a conta
em partes. Num computador lento ou ocupado, o aviso pode aparecer mais. Os avisos saem também no PDF, na impressão e na imagem,
a não ser que você escolha "Nenhuma" em Mensagens no PDF e na impressão.

Duas respostas saem sem essa prova, sempre com aviso. A `moda` conta como iguais dois valores que coincidem em 1000 algarismos. E a
integral, a raiz, a derivada ou a série numérica que coincide com um número curto, como 8 ou 2,5, em todos os algarismos conferidos
passa a valer esse número: `==`, `se`, `floor` e as outras funções respondem com ele, e a linha diz que não há prova. Fora desses
casos, o `==`, o `se` e as outras funções não respondem.

Refazer a conta leva tempo, e isso aparece nas contas pesadas. Num computador comum, somar 2.000 senos leva perto de 4 segundos,
uma faixa de 100 valores com seno e exponencial leva menos de 2 décimos de segundo, e uma folha de 300 linhas em que cada uma
depende da anterior leva de 10 a 20 segundos. O Cancelar responde na hora.

## Mostrar a substituição

Numa conta com variáveis, a fórmula aparece também com os valores postos no lugar, antes do resultado:

```
V := 12 [V]
I := 2 [A]
P := V·I = 12 V·2 A = 24 W
```

- Valor negativo, com unidade composta ou que vai numa potência sai entre parênteses: `(−3 m)`, `(2 m)²`.
- Funções e constantes ficam como estão (`sen(30°)`, `π`).
- Conta sem variável (`2 + 3 = 5`) não mostra a linha do meio.
- Para uma região, use Fórmula → Mostrar a substituição na Clássica ou Calcular → Mostrar substituição
  na Profissional. Para a folha toda, use Arquivo → Configurar página → "Mostrar a substituição nas contas".
  As folhas novas já vêm com a substituição ligada.
- A linha sai igual na tela, no PDF e na cópia como imagem.

## Temperatura em °C e °F

Uma temperatura escrita em °C ou °F, sozinha, é uma temperatura absoluta (a do termômetro). As contas seguem estas
regras:

| Conta | Resultado |
|---|---|
| `20 °C + 5 K` | 25 °C (temperatura mais uma variação) |
| `30 °C - 20 °C` | 10 K (a diferença é uma variação, em kelvin) |
| `2·(20 °C)` | 586,3 K, com o aviso "temperatura em °C convertida para kelvin" |
| `20 °C + 30 °C` | 596,3 K, com o mesmo aviso |

Multiplicar uma temperatura, ou somar duas temperaturas absolutas, só tem sentido físico em kelvin. Por isso o
programa faz a conta em kelvin e avisa.

Dentro de uma unidade composta, o °C é uma variação, como no livro: `4,186 [J/(g·°C)]` vale o mesmo que `4,186 [J/(g·K)]`.
Assim, `m·c·(T2 - T1)` sai certo com as temperaturas em °C. Já `m·c·T`, com uma temperatura só, passa para kelvin e avisa.

## Funções prontas

A lista completa, com exemplo de cada função, e a das unidades estão em Ajuda → Funções e unidades.

- **Sair da fração, do expoente e do índice** é com a seta para a direita, uma para cada parte: `x^2`, seta, `+1` dá x² + 1. Depois da seta vem um sinal, e não outro número. Em `m/M_1`, são duas: uma sai do índice, outra do denominador. Em `[N*m^2/C^2]`, dê a seta depois de cada expoente. Para dividir uma
  fração outra vez, digite `12/3`, aperte a seta e continue com `/2=`. O resultado é 2, como em `(12/3)/2`. Para calcular metade de três quartos, digite `3/4`, aperte a seta e continue com `/2=`. O resultado de `(3/4)/2` é 0,375. O `]` de um índice já volta à linha em `u[1]+u[2]`.
- **Unidade depois da fração.** Para obter 10 m/s, digite `36/3,6`, aperte a seta e escreva `[m/s]`. Também vale `(36/3,6) [m/s]`. Se a unidade ficar junto do 3,6 no denominador, o resultado será 10 s/m. O MC avisa quando você digita a unidade ali e o numerador é adimensional. Na raiz, saia com a seta ou escreva `sqrt(9) [m]` para obter 3 m.
  O aviso considera o numerador que aparece na tela. Se um fator ficou à esquerda da fração, ele está fora do numerador. Ponha parênteses em volta do produto antes de dividir para incluir os dois fatores. Na definição de uma função, o parâmetro ainda não tem dimensão conhecida. Confira a posição da unidade antes de chamar a função.
- **Matriz.** Ao abrir o quadro com `Ctrl+M`, a lista de sugestões se fecha. Pressione `Esc` uma vez para cancelar o quadro e retomar a fórmula.
- **O `^` no teclado brasileiro** é também o acento. Depois de um número ou de uma letra sozinha, `x^a` é potência; dentro de uma palavra, como `distância` e `câmara`, é o acento. Para elevar um nome com mais letras, aperte `^` duas vezes, ou `^` e espaço: `vol^^a`. Com algarismo não precisa: `vol^2`.
- Potência `x^2`, raiz `sqrt(x)` (ou `raiz(x)`) e raiz de qualquer índice `root(x; n)`; `ln`, `log` (base 10),
  `log(x; b)` (base b) e `exp`.
  Para um logaritmo real, use argumento positivo e base positiva diferente de 1.
  Por exemplo, `log(8; 2) =` dá 3 e `log(2; 1/2) =` dá −1. O MC recusa as bases
  zero e um, mesmo quando vêm de uma conta ou de uma variável.
  Uma base como 1 + 10⁻⁶⁰ é válida, ainda que a tela arredonde sua escrita para 1.
  Se a precisão não bastar para decidir, simplifique a expressão e confira a base.
  Na folha, um logaritmo pode ter resultado complexo. No gráfico real, o MC exige
  argumento e base positivos e mantém a exclusão da base 1 no ramo em uso.
  Se `b := sin(1)^2 + cos(1)^2`, então `b` vale 1. A escolha
  `se(b == 1; 3; 1/(b-1))` dá 3 sem calcular o ramo da divisão.
  Já `1/(b-1)` isoladamente dá erro de divisão por zero. Se a precisão não
  bastar para escolher o ramo ou confirmar o divisor, confira a expressão.
- Seno, cosseno e tangente, com os nomes em português ou em inglês: `sen` ou `sin`, `cos`, `tg` ou `tan`; também
  `cotg`, `sec`, `cossec` e as inversas (`arcsen`, `arccos`, `arctg`, `atan2(y; x)`). Hiperbólicas: `senh`, `cosh`,
  `tgh` e as inversas.
- Ângulo em grau com o sinal °: `sen(30°)` dá 0,5. Sem o sinal, o ângulo é em radiano.
- `abs`, `sinal`, `round` (com casas), `floor`, `ceil`, `trunc`, `mod(a; b)` (o resto tem o sinal de b: `mod(-7; 3)`
  dá 2), `max` e `min` com quantos números quiser, fatorial `5!`.
- Somatório e produtório com índice: Σ e Π na barra, ou `sum(i; 1; n; ...)` e `prod(...)`.
- Condicional na mesma linha: `se(x > 0; 1; -1)`. As comparações são `<`, `>`, `≤`, `≥`, `==` e `≠`.
- O nome que você escreve fica na fórmula: escrever `sen` continua aparecendo `sen`.

### Mais funções

| Conta | Resultado | O que é |
|---|---|---|
| `mdc(12; 18)` | 6 | máximo divisor comum (também `gcd`) |
| `mmc(4; 6)` | 12 | mínimo múltiplo comum (também `lcm`) |
| `div(-7; 2)` | −4 | divisão inteira, para baixo (fecha com o `mod`) |
| `nCr(5; 2)` | 10 | combinação (também `comb`) |
| `nPr(5; 2)` | 20 | arranjo (também `arranjo`) |
| `hypot(3; 4)` | 5 | hipotenusa |
| `mround(17; 5)` | 15 | arredonda para o múltiplo mais perto |
| `log10(1000)`, `log2(8)` | 3, 3 | logaritmo na base 10 e na base 2 |
| `graus(π)` | 180 | radiano para grau (`rad` faz o contrário) |
| `gama(5)` | 24 | função gama (também `Γ`) |
| `erf(0,5)` | 0,5205 | função erro (também `erfc`) |
| `J0(0)` | 1 | Bessel `J0`, `J1`, `Jn(n; x)`, `Y0`, `Y1`, `Yn(n; x)` |

### Lógica e comparações

- `e`, `ou`, `xor`, `não` e o igual lógico `≡` (`Ctrl+=` na fórmula) valem dentro e fora do `se`:
  `se(a > 0 e b > 0; 1; 0)`.
- Uma comparação solta dá 1 (verdadeiro) ou 0 (falso): `3 < 2 =` mostra 0.
- Números complexos se comparam só com `=` e `≠` (e o `≡`): `3 + 4i ≡ 3 + 4i =` mostra 1. `<`, `>`, `≤` e `≥` dão
  erro com complexo (compare `abs(z)`, `Re(z)` ou `Im(z)`).
- O `se` também aceita um número: zero é falso, o resto é verdadeiro.
- Ordem: primeiro as comparações, depois `não`, depois `e`, por último `ou` e `xor`.
- A letra `e` sozinha, no lugar de um valor, continua sendo o número de Euler.

### Derivada, integral e resolver

Contas numéricas, com unidades:

| Conta | Resultado | Como escrever |
|---|---|---|
| derivada de `x^2` em `x := 3` | 6 | tecla `?` (d/dx) ou `derivada(x^2; x; x)` |
| integral de `sin(t)` de 0 a π | 2 | tecla `&` (∫ com limites) ou `integral(sin(t); t; 0; π)` |
| raiz de `y² = 2` perto de 1 | 1,4142 | `resolver(y^2 = 2; y; 1)` |

- A tecla `?` usa o valor de `x` definido acima. O terceiro argumento de `derivada` também pode ser um número. A unidade do resultado é a da expressão dividida pela de x.
- Na integral, a unidade é a da expressão vezes a de x, e os limites precisam ter a mesma grandeza de x.
- O `resolver` precisa de um chute. A resposta tem a grandeza do chute; para escolher a unidade, escreva-a depois do
  `=`. Se a conta não chegar a uma resposta, o aviso pede outro chute.
- O número do `resolver` só sai se a raiz se prova: a função não tem salto perto dela e troca de sinal ali. Sem essa prova, o valor vem com aviso ou a conta é
  recusada. Isso vale também para números muito pequenos, como um produto de solubilidade: `resolver(4·s^3 = 8·10^(-51); s; 10^(-10))` dá 1,25992105·10⁻¹⁷.
- Se a raiz achada tem o sinal contrário ao do chute, aparece um aviso. Numa concentração ou num comprimento, troque o chute.
- Quando a curva só encosta em zero, como em `(x − 3)^2 = 0`, o valor sai se o zero se demonstra. Senão, a conta é recusada; num polinômio, use
  `raizes(p; x)`, que dá todas as raízes sem chute.
- Os três estão no menu Fórmula da Clássica e em Calcular na Profissional.

### Como o MC confere derivadas e integrais

- **Conferido** indica que o MC provou que o número mostrado está certo.
- **⚠ Não conferido** mantém o número com aviso. Divida a integral nos pontos de mudança ou confira à mão.
  Registre a verificação no memorial.
- **Inconclusivo** indica que não houve número confiável. O cálculo numérico tem prazo de 25 segundos.
  Uma derivada que comprovadamente não existe recebe uma mensagem específica.

**O que o selo conferido garante**

- **O número mostrado está certo em todos os algarismos que aparecem.** O MC cerca o valor verdadeiro entre dois números e só dá o selo
  quando os dois, escritos com as casas da tela, são o mesmo número que você vê. Se você mudar as casas decimais, ele confere de novo.
- **A conferência cobre todo o intervalo.** Um pulso estreito ou uma divisão por zero pode impedir a prova.
  Uma quina nem sempre impede o selo. A integral de |x| de −1 a 2, por exemplo, dá 2,5 e recebe o selo.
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

Confira o selo em cada resultado. De 0 a 1, a integral de `ln(x)` recebe o selo. No mesmo intervalo, a integral de x·ln(x) dá −0,25 com o aviso de que o valor não foi conferido.

O aviso também pode aparecer em contas com `se`, módulo, `max` ou `min`, limites infinitos, temperaturas em °C ou °F,
nomes definidos sem selo e contas que incluem uma derivada ou integral. Oscilações rápidas, valores intermediários acima de 10⁹
ou o fim do prazo de conferência também podem impedir a prova.

A responsabilidade técnica continua com quem assina o memorial.

## Simplificar

O botão **Simplificar** (ou `Ctrl+Shift+M`) simplifica a fórmula escolhida quando ela é uma expressão trigonométrica
simples: `sin(x)^2 + cos(x)^2` vira `1`. As letras ficam como letras: os valores da folha não entram. Para o
resultado simbólico com os valores da folha, use o `→` (veja "Resultado simbólico").

## Unidades

- A unidade vai entre colchetes depois do número: `R_1 := 4,7 [kΩ]`, `g := 9,8 [m/s^2]`. Na tela ela aparece ao lado
  do número.
- Para escolher a unidade da resposta, escreva-a depois do `=`: `V_s = [mV]`. Sem isso, a resposta sai na unidade do
  SI (V, Ω, W, N, Pa...).
- A unidade `[ano]` vale exatamente 365 dias, 8760 horas ou 31 536 000 segundos. Use `1600 [mm/ano] = [mm/d]` para
  calcular a média diária de chuva. Para um período de 366 dias, indique `366 [d]`. Sem colchetes, `ano` é uma variável.
- Prefixos de p (pico) a T (tera), com µ (micro; também se escreve u): `pF`, `nF`, `µF`, `mA`, `kΩ`, `MHz`, `GW`, `TW`.
- Somar ou comparar grandezas que não combinam (volt com ampère) dá um aviso só naquela fórmula.
- **Expoente e unidade:** `5 [m^2]` são 5 metros quadrados, e `(5 [m])^2` é o quadrado de 5 metros, 25 m². `5 [m]^2` deixa dúvida e é recusado. O mesmo vale depois de `%` e de `°`.
- **Porcentagem:** escreva `8%`, sem colchetes; vale 0,08 em qualquer conta. Para aumentar um valor em 8%, multiplique: `1250·(1 + 8%)` dá 1350; para tirar 15%,
  `200·(1 − 15%)` dá 170. `200 + 8%` é a soma de 200 com 0,08 e dá 200,08. Para ver a resposta em porcentagem, `0,08 = [%]` mostra 8 %.
- Já vêm prontos só **π**, **e** (o número de Euler, 2,718…), **i** e **j** (a unidade imaginária). Qualquer outra letra
  sozinha precisa ser definida antes: um `c` esquecido dá o aviso "c ainda não foi definido acima".
- Constantes físicas, sempre com índice, para não confundir com as suas variáveis (quadro **Constantes**, por área):
  - física universal: `c_0` (luz), `h_P` (Planck), `G_N` (gravitação);
  - eletromagnetismo: `q_e` (carga elementar), `ε_0` e `µ_0` (vácuo), `Z_0` (impedância do vácuo), `Φ_0` (quantum de
    fluxo), `R_K` (von Klitzing);
  - atômicas: `m_e`, `m_p`, `m_n` (elétron, próton, nêutron), `m_u` (massa atômica), `a_0` (Bohr), `α_f` (estrutura
    fina);
  - físico-químicas: `N_A` (Avogadro), `k_B` (Boltzmann), `R_u` (gases), `F_a` (Faraday), `σ_SB` (Stefan-Boltzmann);
  - terra e engenharia: `g_n` (gravidade padrão), `p_atm` (atmosfera padrão), `T_0` (273,15 K).

  Os valores são os do SI (exatos) e do CODATA 2022. Quando a fórmula usa uma delas, aparece um
  ◆ discreto ao lado. Se você definir uma variável com o mesmo nome, vale a sua.
- Ângulo: `rad` e `°` são números puros (como no SI). `sen(30°)` dá 0,5.

## Gráfico

No gráfico de uma função, o MC verifica o domínio com as definições da folha. Por exemplo,
se `a := 1/2`, os ramos de `1/(x^2-a^2)` ficam separados em −0,5 e 0,5. A curva de
`x/(x^2+10^(-26))` passa pela origem porque o denominador é sempre positivo.
Nas curvas paramétricas e polares, o MC verifica as expressões no parâmetro. Nos vetores,
ele conserva a ordem dos pontos. Uma escala logarítmica só admite valores positivos no seu eixo.

Uma malha finita pode deixar de mostrar um ramo estreito. Aumente o número de pontos ou
reduza o intervalo em torno da mudança. Quando o MC informa **Continuidade incerta. Só pontos.**
ele mostra as amostras daquela curva sem uni-las. Divida o intervalo e confira a expressão.
Um cruzamento desenhado é uma aproximação. Verifique a raiz na fórmula antes de usá-la.

**Por que um pedaço ficou vazio.** Quando a conta não tem valor num trecho, o gráfico diz de onde até onde, no próprio vazio ou embaixo do eixo: na raiz de x
de −4 a 4, por exemplo, não há curva de −4 a 0. Se a expressão deixa uma causa só, ele diz qual é (raiz de número negativo, logaritmo, arco seno). Numa conta mais
longa, ou com uma função sua, ele diz só onde. Também avisa quando a escala log não mostra os pontos, quando a curva está toda fora do quadro e quando ela continua
para fora dos limites que você escreveu. Esses textos saem do papel junto com as outras mensagens, em Configurar página.

**Ler um valor na curva.** Passe o mouse pelo gráfico. Perto de um ponto calculado, aparecem o x e o y dele, com `=`. Longe dos pontos, aparece a posição do cursor,
com ≈. Para ler mais de perto, aumente o número de pontos. A leitura vale também na aula, no projetor, e não sai no papel nem na imagem. No 3D não há leitura.

Botão **Gráfico** (ou `Ctrl+G`) e clique onde ele vai. Em "Editar o gráfico", escreva uma linha por opção:

```
variavel: R_2
de: 1 [kΩ]
ate: 10 [kΩ]
curva: V_e * R_2 / (R_1 + R_2)
unidade_x: kΩ
```

Pode haver várias `curva:`, pontos soltos (`ponto: 4,7 [kΩ]; 3,84 [V]`), `titulo:` e escala logarítmica
(`escala_x: log`). O gráfico usa as fórmulas de cima dele, como qualquer conta da folha.

**Legenda:** escreva `nome:` logo abaixo da `curva:` ou do `ponto:` (ou preencha "nome na legenda" no painel). Com um
nome ou mais, aparece uma caixa de legenda dentro do gráfico, no canto que cobre menos a curva:

```
curva: V_e * R_2 / (R_1 + R_2)
nome: tensão de saída
```

**Outros tipos de traço** (podem ficar juntos no mesmo gráfico, e a legenda vale para todos):

| Tipo | Como escrever | O que desenha |
|---|---|---|
| Paramétrico | `curva: (cos(t); sin(t))` com `variavel: t`, `de` e `ate` | o ponto (x(t); y(t)) para cada t |
| Polar | `polar: 1 + cos(θ)` | o raio r(θ) numa volta inteira, com a mesma escala nos dois eixos |
| Por vetores | `pontos: vx; vy` | os pontos dos vetores ou faixas `vx` e `vy`, soltos; com `traco:`, ligados |

- `variavel: x` sem `de` e `ate` usa a faixa `x` definida acima.
- Nas linhas do gráfico, o número colado a um nome multiplica (`2π`, `3x`), e `1/2x` segue a convenção comum: é
  `(1/2)·x`, não `1/(2x)`. Para dividir por `2x`, escreva `1/(2x)`.
- No polar, o ângulo sem unidade conta em grau (a unidade de ângulo da folha), mas **com π conta em radiano**:
  `de: 0` e `ate: 2 * π` dão a volta inteira, e `ate: 180` dá meia volta. Com a unidade escrita (`90°`, `[rad]`),
  vale a unidade escrita.
- Nas linhas do gráfico, o número colado a um nome multiplica: `ate: 2π` é `ate: 2 * π`, e `curva: 3x` é
  `curva: 3 * x`. Com espaço no meio (`2 x`), não vale; `2e3` continua sendo 2000. Nas fórmulas da folha, escreva o
  `*`.
- **Mesma escala nos dois eixos:** é a primeira caixa do painel, logo abaixo do título. No polar e na curva paramétrica ela já
  vem ligada, e o círculo sai redondo. Nos outros gráficos, ligue se precisar (`mesma_escala: sim`; `nao` desliga). Com x mín.,
  x máx., y mín. ou y máx. escritos, mandam os limites.
- No painel, cada traço tem o seu tipo, e "Acrescentar" põe um traço novo do tipo escolhido, já pronto para calcular.

Em edição, o painel do gráfico muda os eixos (título, rótulos, limites, escala, grade) e, de cada curva, a cor, o
traço, a espessura e o marcador. Ele escreve as mesmas linhas que você escreveria (`x_max: 5`, `cor: vermelho`,
`traco: tracejado`...), e uma linha de estilo vale para a curva logo acima dela. O painel abre num quadro logo abaixo
do gráfico, por cima do que vem depois: editar não muda o tamanho da região, e nada desce para a outra página.

### Gráfico 3D

Uma superfície `z(x; y)` em malha, pintada pela altura, com a barra de cores ao lado. No painel, escolha
"superfície z(x; y)" em "Acrescentar" (ou no tipo de um traço), ou escreva:

```
superficie: x^2 + y^2
variavel: x
de: -2 [m]
ate: 2 [m]
variavel_y: y
de_y: -2 [m]
ate_y: 2 [m]
malha: 41
```

- `malha:` é o número de pontos em cada direção (de 2 a 80; 31 se faltar), ou `malha: 41; 21` para dois números.
- `unidade_z:` e `rotulo_z:` valem para a altura, como `unidade_x` e `rotulo_x` no 2D.
- **Curva 3D:** `curva3d: (cos(t); sin(t); t)`, com `variavel_t: t`, `de_t` e `ate_t` (num gráfico só com curvas 3D,
  `variavel`, `de` e `ate`). `cor:` e `nome:` logo abaixo, como no 2D.
- **Girar:** em edição (clique duplo no gráfico), arraste o desenho com o mouse. Para os lados, ele gira em volta do
  eixo z; para cima e para baixo, muda a altura do olhar. O ângulo fica na linha `vista: azimute; elevação` e é salvo
  no arquivo; o painel tem os dois números e o botão "Vista de fábrica".
- **Cortar a altura:** `z_min: 0` e `z_max: 4` (ou "z mín." e "z máx." no painel) cortam a superfície e as curvas 3D
  nessa altura; cada um vale sozinho. O corte passa reto no meio das faces.
- **Cortar os lados:** `x_min`, `x_max`, `y_min` e `y_max` (ou "x mín.", "x máx.", "y mín." e "y máx." no painel)
  cortam do mesmo jeito nos lados, e os eixos x e y vão até eles. A malha continua de `de` a `ate`: um limite fora
  do domínio só deixa espaço vazio. A altura automática conta a malha inteira; para a barra de cores justa, escreva
  `z_max`.
- **Escala logarítmica:** `escala_z: log` (e `escala_x: log`, `escala_y: log`), ou "Escala x, y, z" no painel. Num
  eixo log, todo valor tem de ser maior que zero; se não for, o gráfico diz onde (por exemplo "a superfície em
  (0; 0) dá z = 0"). Um `x_min`, `y_min` ou `z_min` maior que zero corta o que fica abaixo dele no seu eixo.
- **Legenda:** com `nome:` logo abaixo da superfície ou da curva 3D, aparece a mesma caixa de legenda do 2D, no
  canto que menos cobre o desenho.
- O 3D não se mistura com curvas 2D no mesmo gráfico. Na tela, no PDF e na cópia como imagem, ele sai igual, na vista
  guardada.

## Texto e imagem

- **Texto:** botão Texto (ou `Ctrl+T`) e clique onde ele vai. Ao escrever, aparece uma barrinha em cima do texto:
  negrito, itálico, sublinhado, títulos de nível 1, 2 e 3, parágrafo, lista com marcadores, lista numerada,
  alinhamento (esquerda, centro, direita, justificado), cor, tamanho e fonte. Dentro do texto, `Ctrl+B` é negrito,
  `Ctrl+I` é itálico e `Ctrl+U` é sublinhado (dentro da fórmula, o `Ctrl+U` continua sendo a unidade). O formato vai
  no arquivo e sai no PDF e na cópia como imagem. O que se cola de outro programa entra só com essas formatações.
  Um `*` sozinho, sem outro que feche, é só o asterisco: aparece na tela, no PDF e na imagem.
- **Fórmula no texto:** no meio do parágrafo, o último botão da barrinha (ou `Ctrl+Shift+F`) abre uma fórmula
  pequena com o editor de sempre, num quadro logo abaixo. `Enter` (ou clicar fora) grava. Para mudar, abra o texto com um clique duplo e
  clique na fórmula; apagar tudo dentro do quadro tira a fórmula. Ela calcula como as outras e mostra o resultado (`b =` vira
  `b = 6`); o que ela define vale para baixo. A ordem é a do lugar do texto: as fórmulas de um texto calculam, na
  ordem em que aparecem, logo depois do que está acima e à esquerda dele. Sai em 2D na tela, no PDF e na imagem, e
  fica salva no memorial.
- **Imagem:** botão Imagem (ou `Ctrl+I`), colar (`Ctrl+V`) ou arrastar o arquivo para a página. PNG, JPG ou SVG,
  até 5 MB. Arraste o quadradinho do canto para mudar o tamanho; escreva a legenda embaixo. A imagem vai dentro do
  próprio arquivo `.mcl`, que continua um arquivo só. O PNG entra no tamanho que os pontos por polegada dele dizem
  (sem essa informação, 96 ppp): a imagem copiada do próprio MC Livre volta no tamanho em que saiu.

## Seções

Uma seção junta várias regiões sob um título, e pode ser recolhida para a folha ficar mais curta.

- **Criar:** selecione as regiões com um clique, `Ctrl+clique` ou um retângulo. Na Profissional, use **Inserir → Criar seção**.
  Na Clássica, use **Inserir → Seção (das regiões selecionadas)**. A seção inclui também as regiões na mesma altura.
  Sem seleção, o comando cria uma seção vazia no ponto de inserção.
- **Título:** clique duplo na linha da seção e escreva; `Enter` termina.
- **Recolher e abrir:** clique na seta. Fechada, a seção vira uma linha só, e o que vem abaixo sobe; aberta de novo,
  o de baixo desce.
- **As contas continuam:** o que está dentro de uma seção fechada continua calculando, e as fórmulas de baixo usam as
  variáveis de dentro. A ordem das contas é a de sempre, de cima para baixo, contando o conteúdo no lugar da seção.
- **Mover:** arraste a linha da seção; tudo o que está dentro vai junto. Uma região criada ou solta dentro da seção
  aberta entra nela; arrastada para longe, sai.
- **Apagar, copiar e colar** a seção levam o que está dentro.
- **Trancar:** com a seção (ou algo dentro dela) selecionado, Inserir → Trancar ou destrancar a seção. Trancada, o
  que está dentro não se edita, não se move e não se apaga, e aparece um cadeado na linha. A seção ainda abre, fecha e
  muda de lugar.
- **PDF e impressão:** em Arquivo → Configurar página, "Seções no PDF e na impressão": como estão na tela, todas
  abertas ou todas fechadas. A tela não muda.
- `Ctrl+Z` desfaz cada uma dessas ações de uma vez.

## Campos para o aluno preencher

- **Marcar um campo:** selecione uma definição, como `m := 2 [kg]`, e use Inserir → Campo do aluno. O aluno escreve o valor, ou escolhe numa lista.
  Marque Deixar em branco para tirar a sua resposta.
- Num campo, só o valor se edita. Para mudar o nome ou a unidade, abra o mesmo quadro e use Deixar de ser campo.
- **Lista de opções:** cada opção tem um nome, um valor e uma unidade. O aluno escolhe aço ou alumínio, e a conta usa o valor ligado ao nome, que aparece ao lado.
- **Trancar o resto:** Inserir → Trancar tudo, menos os campos. A folha passa a aceitar só os campos, e continua assim quando o arquivo é aberto de novo. Uma faixa no
  alto avisa e traz o botão Destrancar. `Enter` leva ao campo seguinte.
- **A trava não é segurança de prova.** Ela evita mudança sem querer. Não há senha: qualquer pessoa destranca pelo mesmo botão, e o arquivo é um texto que se
  lê em outro programa. Não deixe a resposta escrita na folha que vai para a turma.
- Campo em branco não vale zero nem o valor que estava mais acima: o que depende dele mostra que falta preencher.
- Se a unidade já está na fórmula, ela fica fora da caixa e o aluno escreve só o número. Sem unidade na fórmula, ele escreve a unidade também.

## Mensagens no PDF e na impressão

Em Arquivo → Configurar página, "Mensagens no PDF e na impressão" escolhe que selos e avisos das contas vão para o papel:

- **Todas:** como na tela. É o padrão.
- **Só as importantes:** somem o selo "conferido" e os avisos que só informam, como o da temperatura convertida para
  kelvin. Ficam os erros, "não conferido" e "inconclusivo".
- **Nenhuma:** o papel sai limpo. Se houver erro, aviso importante ou resultado não conferido, o programa diz quantos vão
  sair sem marca e deixa cancelar.

A tela mostra sempre tudo, e as contas não mudam. A escolha fica no arquivo e vale também para o PDF pedido pelo agente
de IA, que recebe o número de marcas que não aparecem. A cópia como imagem não muda.

## Números complexos

- `i` e `j` são a unidade imaginária: `z := 3 + 4i`. Se você definir uma variável `i` ou `j`, vale a sua.
- Contas que davam "não é um número real" agora dão o complexo: `sqrt(-4) = 2i`.
- Forma polar com `∠`: `5 ∠ 30°`. Funções: `Re`, `Im`, `arg` (também `âng`), `conj`, `abs` (o módulo), `polar(r; θ)`
  e `ret(z)`. `polar(z)` e `ret(z)` são **forma de mostrar**: por fora da fórmula, escolhem a forma do resultado
  (`polar(z) =` mostra `5∠53,13°`); o valor é o mesmo, e no meio de uma conta elas não mudam nada.
- Unidades valem: um fasor de tensão `V := 10 [V] ∠ 30°` continua em volt (a unidade vai no módulo; o ângulo é só
  número).
- Em Fórmula → Casas decimais e notação (Clássica) ou Calcular → Decimais e notação (Profissional),
  escolha a forma **retangular** (`3 + 4i`, a de fábrica) ou
  **polar** (`5∠53,13°`), e o ângulo em grau ou radiano. Vale para a região ou para a folha.
- `=` e `≠` (e o `≡`) comparam complexos, também dentro do `se`: `se(z ≡ 3 + 4i; 1; 0)`. `<`, `>`, `≤`, `≥`,
  `round` e `floor` não aceitam complexo e dão um aviso claro.

## Vetores e matrizes

- **Criar:** `Ctrl+M` (ou Fórmula → Matriz, ou a paleta) abre um quadro pequeno: escolha linhas e colunas e a matriz
  aparece com as casas vazias. Para mais uma linha ou coluna, ou para tirar, use o botão direito dentro da matriz ou as
  teclas da tabela "Teclas dentro da fórmula".
- No texto do arquivo, `;` separa as colunas e `|` separa as linhas: `A := [1; 2 | 3; 4]`. Um vetor coluna é
  `[1 | 2 | 3]`.
- **Índice**, começando em 1: digite o nome e `[`: `v[2]`, `A[2; 1]`. `v[3] := 5` troca um elemento (o vetor cresce
  com zeros se precisar).
- **Operações:** `+` e `−`; `·` é o produto de matrizes, de número por matriz ou o produto escalar de dois vetores;
  `×` é o produto vetorial (vetores de 3); `A^T` é a transposta; `A^-1` é a inversa.
- **Funções:** `det`, `traço`, `posto`, `norma`, `linhas`, `colunas`, `identidade(n)`, `matriz(m; n; f)` (elemento ij
  igual a f(i; j)), `aumentar` (lado a lado), `empilhar` (uma em cima da outra), `submatriz(M; l1; l2; c1; c2)`,
  `autovalores`, `transposta` e `inversa`.
- Cada elemento pode ter a sua unidade. Tamanhos que não combinam (somar 2×3 com 3×2) dão um aviso que diz os
  tamanhos.
- As funções de número valem elemento a elemento: `sin([0 | π/2])` dá `[0 | 1]`.

## Faixas e tabela

- `x := 0..10` vai de 1 em 1. Com passo, escreva o segundo valor: `x := 0; 0,5..10` vai de meio em meio.
- Com uma função sua também: `f(x) := x^2 + 1`, `x := 1..5` e `f(x) =` mostram a tabela com as colunas de `x` e de `f(x)`.
- Uma conta com a faixa vale para cada valor: `y := x^2` e depois `y =` mostram uma **tabela**, com a coluna de `x` e a
  de `y`. A tela mostra 50 linhas; o resto fica em "mostrar tudo", e a escolha fica salva no memorial. No PDF e na
  impressão, a tabela que passa do fim da página continua no topo da página seguinte, com o título das colunas de
  novo.
- `max`, `min`, `hypot`, `mdc` e `mmc` com uma faixa e outro valor também dão um resultado para cada valor: com `x := -1..3`, `max(0; x) =` mostra 0, 0, 1, 2 e 3.
  Só com a faixa, `max(x)` é o maior de todos. Com um vetor, é sempre um número só: `max(0; [3 | 7 | 5]) =` dá 7.
- Com unidade, o passo é obrigatório: `t := 0 [s]; 0,1 [s]..1 [s]`.
- Σ e Π aceitam faixa e vetor: `sum(i; 1..10; i^2) = 385`, e `sum(v)` soma os elementos.
- Até 100 000 valores.

## Tabela do Excel ou arquivo CSV

- Copie as células na planilha, clique num lugar vazio da folha e aperte `Ctrl+V`. O quadro Tabela de dados abre com a leitura.
  Para um arquivo, use Inserir → Tabela de dados e o botão Abrir arquivo CSV ou Excel. No .xlsx, escolha a planilha e, se quiser,
  a faixa de células, como B3:D20. Nada sai do computador.
- Cada coluna vira um vetor, com o nome e a unidade tirados do título: `Tempo (s)` dá o vetor Tempo em segundos. Mude os dois ali
  mesmo, ou escolha Uma matriz só. Desmarque a coluna que não vai usar.
- **O programa não adivinha número.** Se `1.234` puder ser 1234 ou 1,234, e nada na tabela disser qual, ele pergunta. Se outra célula
  resolver a dúvida, ele diz qual foi.
- Célula vazia, texto, data, porcentagem e erro da planilha não viram número: o quadro diz a linha. Marque Pular as linhas para
  deixar de fora a linha inteira.
- Uma coluna guarda perto de 1.000 números curtos. Acima disso, escolha um trecho em Linhas de… até….
- Na folha, a coluna com mais de oito valores aparece resumida. O botão ao lado (`mais 96 linhas`) abre a lista. A conta usa sempre todos os valores.
- **Ajustar uma curva:** com duas colunas ou mais, escolha reta, parábola ou exponencial no próprio quadro, e quem é x e quem é y. Entram na folha os coeficientes,
  o R², a função ajustada e o gráfico com os pontos. São fórmulas comuns: dá para mudar e para usar a função em outra conta. Se os pontos não bastam ou o
  modelo não serve, o quadro diz por quê.
- **Arquivo `.xlsx`:** entra uma planilha por vez, só as células. A fórmula entra com o último resultado que o arquivo guardou, e macro nunca é executada. Data e hora ficam de fora.
  A porcentagem entra pelo valor guardado: 5% é 0,05. Linha ou coluna escondida entra. O quadro avisa em cada caso.
- O arquivo pode ter até 5 MB, e a planilha, até 50 colunas e 100.000 linhas. Planilha com senha, `.xls`, `.xlsb` e `.ods` não abrem: salve como `.xlsx`.
- O Excel copia o que a célula mostra. Se ela mostra 2,3 e guarda 2,3456, aumente as casas decimais na planilha antes de copiar.

## Mais ou menos e infinito

- `±`, do menu, dá os dois valores: `x := (-b ± sqrt(b^2 - 4·a·c)) / (2·a)` mostra "x = 2 e x = −3". As contas
  seguintes com esse `x` também dão dois valores.
- `∞` (tecla `oo`) vale como limite do Σ, do Π, da integral e do lim: `sum(n; 1; ∞; 1/n^2) = 1,6449…` (π²/6) e a
  integral de `e^(-x)` de 0 a ∞ dá 1. Fora de um limite, `∞` dá aviso.
- Na série até `∞`, o MC soma os primeiros termos e prova que o resto é desprezível. Quando não consegue provar, o valor sai com aviso.

## Sistemas e raízes

| Conta | Resultado | O que é |
|---|---|---|
| `resolverlin([2; 1 \| 1; 3]; [3 \| 5])` | `[0,8 \| 1,4]` | o x de A·x = b, exato |
| `resolver([x + y = 3 \| x - y = 1]; [x \| y]; [0 \| 0])` | `[2 \| 1]` | sistema numérico: equações, incógnitas e chutes |
| `raizes(x^2 - 5·x + 6; x)` | `[2 \| 3]` | raízes do polinômio, reais e complexas |

No `resolver` com vetores, cada incógnita sai na unidade do seu chute.

## Estatística

Todas recebem um vetor (ou uma faixa):

| Função | O que é |
|---|---|
| `media`, `mediana`, `moda` | média, valor do meio e o que mais se repete (no empate, o menor) |
| `soma`, `min`, `max` | soma, menor e maior elemento |
| `desvio` e `desviop` | desvio-padrão da amostra (n − 1) e da população (n) |
| `variancia` e `variancap` | variância da amostra e da população |
| `quartil(v; q)` e `percentil(v; p)` | quartil de 0 a 4 e percentil de 0 a 1 (ou em %), com interpolação linear |
| `correlacao(x; y)` | r de Pearson |
| `regressao(x; y)` | `[inclinação \| intercepto \| r²]` da reta y = a·x + b |
| `ajusteparabola(x; y)` | `[a \| b \| c \| R²]` da parábola y = a·x² + b·x + c, com 3 valores diferentes de x ou mais |
| `ajusteexp(x; y)` | `[A \| k \| R²]` da exponencial y = A·e^(k·x), com todo y maior que zero |

O ajuste é o dos mínimos quadrados. Na exponencial, ele é feito sobre ln(y), como nas planilhas, e o R² mede essa reta. Com o número mínimo de pontos
a curva passa por todos, e R² = 1 não quer dizer que o modelo é bom. Cada coeficiente sai com a sua unidade; pegue um deles com o índice, como em
`regressao([0 | 1 | 2]; [1 | 3 | 5])_[1] = 2`.

Exemplo: `media([1 | 2 | 3 | 4]) = 2,5` e `desvio([1 | 2 | 3 | 4]) = 1,29…`.

## Resultado simbólico (→)

- Use `=` para pedir o número. Para pedir a expressão, use a seta `→` com `Ctrl+.` ou pelo menu
  Fórmula → Resultado simbólico (→) na Clássica e Calcular → Resultado simbólico (→) na Profissional.
  Por exemplo,
  `(a + b)^2 →` fica como está, e `expandir((a + b)^2) →` dá `a² + 2·a·b + b²`.
- Quando a fórmula só vale em alguns casos, a condição sai ao lado: `integral(exp(-b·x); x; 0; ∞) →` dá `1/b`, se `b > 0`. Com casos demais, a linha pede o valor das letras.
- A fórmula guardada (`f(b) := ... →`) leva a condição junto, e `f(2) =` faz a conta escrita com o número. Copiar a fórmula à mão para outra linha perde a condição.
- Nome definido acima entra com o valor; nome sem definição fica como letra. Unidades entram como símbolos. Só o `isolar` é
  diferente: nele todas as letras ficam letras. Com `m := 2` acima, `m·a →` dá `2·a`, e `isolar(F = m·a; a) →` dá `a = F/m`.
- Funções: `simplificar`, `expandir`, `fatorar`, `derivada(expressão; x)` (ou d/dx), `integral(expressão; x)` (ou ∫
  sem limites) e `lim(expressão; x; a)` (ou lim com x → a embaixo; `a` pode ser ∞). O `lim` vale também no `=`.
- Numa definição, a seta vai no fim: `f(x) := x^2·sin(x) →` guarda e mostra a forma.
- A resposta usa o nome de função que você escreveu: `derivada(x·sen(x); x) →` responde com `sen`; com `sin`, responde com `sin`.
- A seta dá frações exatas: `2,5·x →` dá `5x/2`. Para ver em decimal (`2,5x`), escolha "decimal" em Resultado
  simbólico, no quadro de Casas decimais e notação da região.
- Vale com vetor e matriz, elemento a elemento.

### Isolar uma letra

`isolar(equação; letra) →` mostra a fórmula com a letra sozinha de um lado e a condição para ela valer:

| Você escreve | O programa mostra |
|---|---|
| `isolar(F = m·a; a) →` | `a = F/m`, se `m ≠ 0` |
| `isolar(x^2 = a; x) →` | `x = √a` ou `x = −√a`, se `a ≥ 0` |
| `isolar(a·x^2 + b·x + c = 0; x) →` | as duas raízes, se `a ≠ 0` e `b² − 4ac ≥ 0` |
| `isolar(sen(x) = c; x) →` | as duas famílias de ângulos, com `n` inteiro, se `−1 ≤ c ≤ 1` |

- Está em Isolar uma letra, junto do Resolver, no menu e na paleta. O sinal de igual da equação é o `=` comum.
- Para o número, guarde a fórmula e peça com `=`: `r := isolar(F = m·a; a)` e `r =` usam os valores e as unidades da folha.
- Se um valor da folha quebra a condição, como `m := 0`, aparece um aviso ao lado da fórmula.
- Todas as letras são números reais. Quando a condição vale, as soluções mostradas são todas. Fora dela, a fórmula não diz nada: em
  `a·x² + b·x + c = 0` com `a = 0`, por exemplo, a equação é outra.
- A fórmula vale para letras reais. Se uma letra vale um número complexo na folha, a fórmula aparece com a condição `real` ao lado, e o `=` recusa.
- A condição acompanha a fórmula guardada: com `f(a) := isolar(sqrt(x) = a; x)`, `f(-2) =` recusa, porque a equação não tem solução.
- A condição é a da matemática, e a física pode exigir mais. No pêndulo, `isolar(T = 2·π·sqrt(L/g); g) →` dá `g = 4π²L/T²`, se `T > 0` e
  `L ≠ 0`. O programa não sabe que `L` é um comprimento; quem usa a fórmula sabe que `L > 0`.
- A letra pode aparecer em mais de um lugar, se a equação for de 1º ou 2º grau nela. Equação de 3º grau em letras fica de
  fora: use `resolver`, que dá o número a partir de um chute.
- Cada conta tem um prazo; se passar, aparece "cálculo demorou demais" e as contas de baixo continuam.

**Duas ou três letras de um sistema linear.** Ponha as equações num vetor e as letras em outro:

| Você escreve | O programa mostra |
|---|---|
| `isolar([x + y = S \| x - y = D]; [x \| y]) →` | `x = (D + S)/2` e `y = (S − D)/2` |
| `isolar([a·x + b·y = m \| c·x + d·y = n]; [x \| y]) →` | `x = (d·m − b·n)/(a·d − b·c)` e `y = (a·n − c·m)/(a·d − b·c)`, se `a·d ≠ b·c` |

- A condição é a do determinante: se ele for zero, o sistema não tem solução ou tem infinitas. Quando ele é zero para quaisquer valores, o programa diz e não responde.
- Antes de mostrar, o programa põe a resposta de volta em cada equação e confere que ela fecha.
- Só vale sistema linear nas letras pedidas. `x·y`, `x²`, `1/x` e `sen(x)` são recusados: use `resolver`, com os chutes. Os coeficientes podem ser qualquer conta de outras letras.
- `r := isolar([x + y = S | x - y = D]; [x | y])` guarda os valores num vetor: `r_[1] =` é o `x`, e `r_[2] =` é o `y`, cada um na sua unidade.
- Com quatro letras ou mais, a resposta deixa de caber na folha: use `resolverlin`, que dá os números.

## Como os números aparecem

- Nos resultados, o separador de milhar entra a partir de 1000: `1.234,5`. Vale na folha, na tabela, no gráfico, no PDF e na imagem. O que você digita fica como você digitou.
- O sinal segue o idioma: `1.234,5` em português, `1,234.5` em inglês e chinês, e `1 234,5` em espanhol e russo. Em **Exibir → Números**, você escolhe vírgula ou ponto decimal, e liga ou desliga o milhar.
- Com ponto decimal, os argumentos de uma função se separam com vírgula: `round(2.675, 2)`.
- Ao copiar um resultado, o número vai sem o milhar. Ao digitar, `1.000` sozinho continua recusado, porque pode ser mil ou um: escreva `1000` ou `1,000`.
- Com ponto decimal, a vírgula separa valores. Por isso `max(1,000, 2)` e `[999,999, 2]`, com a vírgula colada em três algarismos, são recusados: escreva `1000` para mil, ou `1, 000`, com espaço, para dois valores.
- Uma fórmula copiada no MC Livre e colada nele leva o número certo, mesmo que você troque o idioma no meio. Um texto copiado de outro programa não diz em que notação foi escrito: `1,234` vale 1,234 na tela em
  português, e na tela em inglês o programa pergunta. Confira antes de colar.
- As mensagens que ensinam o que escrever, e o texto feito por `texto(x; casas)`, saem sem o milhar.
- O arquivo é o mesmo em qualquer escolha, e a conta também.

## Texto como valor

- Entre aspas (tecla `"`): `t := "aço 1020"`.
- Funções: `juntar(a; b)`, `comprimento(t)`, `maiusculas(t)`, `minusculas(t)`, `trocar(t; de; para)`,
  `texto(x; casas)` (número para texto, com a unidade: `texto(2,5 [m]; 2)` dá "2,50 m", com o decimal do idioma da tela) e `numero(t)` (texto para
  número: `numero("4,7 [kΩ]")` dá 4,7 kΩ).
- No `se`, compare textos com `==` (ou `≡`) e `<>`: `se(t == "aço 1020"; 1; 0)`.

## Cabeçalho e rodapé

Em Arquivo → Configurar página:

- Cabeçalho e rodapé têm três partes cada: esquerda, centro e direita. Liga e desliga numa caixa só.
- Campos que se preenchem sozinhos: `{titulo}`, `{arquivo}`, `{data}`, `{pagina}`, `{paginas}` e `{autor}`. O autor é
  um campo da folha, que começa vazio e você preenche; o programa nunca adivinha quem é.
- O texto aceita negrito, itálico, sublinhado, cor e tamanho, como o texto da folha.
- Um logo pequeno (PNG, JPG ou SVG), à esquerda, no centro ou à direita.
- "Primeira página diferente": a capa pode ter outro cabeçalho e rodapé, ou nenhum.
- De fábrica: título à esquerda e data à direita no cabeçalho, "página X de Y" no centro do rodapé.
- Aparecem na tela (numa faixa cinza clara na margem), no PDF, na impressão e na imagem da página inteira, e ficam
  salvos no arquivo. A cópia de regiões selecionadas sai sem eles.

Também dá para editar na própria página:

- Clique duas vezes no cabeçalho ou no rodapé: as três partes ficam editáveis ali mesmo, com a barrinha de
  formatação (negrito, itálico, sublinhado, cor, tamanho e fonte) e o botão "Inserir campo" (título, data, "página X
  de Y", autor, arquivo e, no cabeçalho, o logo). `Esc`, `Enter` ou um clique fora terminam; um `Ctrl+Z` desfaz a
  edição inteira.
- Com "Primeira página diferente", a edição vale para a página onde você clicou: na primeira, muda a da capa; nas
  outras, a das outras.
- "Remover cabeçalho" e "Remover rodapé" (na edição ou no botão direito) tiram cada um sozinho; o `Ctrl+Z` traz de
  volta.
- O botão direito no cabeçalho ou no rodapé abre: Editar, Remover e Configurar página.
- Onde não há cabeçalho ou rodapé, ao passar o mouse aparece "clique duas vezes para pôr um cabeçalho" (ou "um
  rodapé"). A dica é só da tela: não sai no PDF nem na impressão.
- Arquivo → Configurar página mostra sempre o mesmo que a página.

## Limites conhecidos da versão 1.1

Aqui está o que o MC Livre 1.1 ainda não faz, ou faz com aviso. Quase tudo tem uma saída simples, ao lado. Derivadas, integrais, limites e métodos numéricos continuam em aperfeiçoamento: em conta difícil, o programa pode demorar, avisar que não conferiu ou recusar. Quando ele avisar, confira por outro caminho.

### Unidades na digitação

Em `f(x):=x/2 [m]`, se a unidade ficou embaixo da fração, `f(6)` dá 3 1/m sem aviso. A dimensão do argumento ainda é desconhecida na definição da função. Para obter 3 m, escreva `f(x):=(x/2) [m]`.

Ao digitar uma unidade entre colchetes, Tab sai pela direita. Fora dos colchetes, confira a sugestão antes de usar Tab. O mesmo começo pode indicar uma variável, função, constante ou unidade. Para pedir uma unidade sem ambiguidade, use colchetes. O símbolo conserva maiúsculas e minúsculas. Para newton vezes metro, use o sinal de multiplicação entre N e m. Para escolher outra opção da lista, use a seta e confirme com Enter ou clique na opção. Em uma tabela, confira a unidade de cada coluna antes de inserir os dados. Se o título trouxer só a taxa, preencha a unidade sugerida. Com `Q [m³/ano]`, a unidade já fica indicada.

Em uma conta com °F, o aviso de conversão para kelvin pode mencionar °C por engano. Por exemplo, ao multiplicar 77 °F por 2, o MC converte 77 °F em 298,15 K e dá 596,3 K. O nome da escala no aviso está errado.

Tab preserva as maiúsculas e minúsculas dos símbolos. Entradas como 5 kpa, 5 kw, 3 Kg e 3 KN podem ser recusadas. Use a seta para escolher kPa, kW, kg ou kN na lista e confirme com Enter.

Em uma folha nova, espere o cursor aparecer antes de aceitar uma sugestão com Tab. Se a digitação terminar antes de a fórmula receber o foco, uma entrada sem colchetes pode virar texto. Para evitar isso, digite a unidade entre colchetes. Em um índice, use o colchete de fechamento antes de pedir o resultado. Depois de desfazer ou refazer, confira onde está o cursor antes de digitar o sinal de igualdade.

Os símbolos `hPa`, `ppm` e `mca` não são reconhecidos nesta versão. Para pressão, use pascal. Um hectopascal equivale a 100 Pa. Um metro de coluna de água convencional equivale a 9.806,65 Pa. Para uma razão em partes por milhão, indique a grandeza e use a fração correspondente.

Ao preencher uma função com vários argumentos, feche cada unidade com o colchete antes de passar ao próximo argumento. Para sair de uma fração, use a seta para a direita. Tab pode selecionar um grupo e a próxima tecla pode substituí-lo. Ao digitar a notação científica e uma unidade, use os colchetes para evitar que a linha vire texto.

Se a folha contém mLodo ou Patm, digitar 3*mL ou 3*Pa e apertar Tab pode inserir a unidade em vez da variável. Ao digitar 3 min, Tab pode escolher a função min. Para usar um nome da folha, continue digitando ou escolha a variável na lista. Para minutos, digite 3 [min].

### Contas que podem ultrapassar o prazo

A expressão `tg(0,7)^21,72/(tg(0,7)^21,72 + 1,84)` pode ultrapassar o prazo. A versão 1.0.0 respondia 0,01289889767. Se bastarem os algarismos exibidos, calcule primeiro a potência, que vale aproximadamente 0,02404411428, e use esse número no numerador e no denominador.

A soma `sen(31,5°) + sen(151,5°) + sen(271,5°)` também pode atingir o prazo. Ela vale zero, pois os três ângulos estão separados por 120°. Use a parte imaginária da soma dos fasores, `Im(polar(1;31,5°)+polar(1;151,5°)+polar(1;271,5°))`.

### Temperatura e diferença de temperatura

Uma temperatura de 20 °C fica 293,15 °C acima do zero absoluto. Se pedir a temperatura em Δ°C, o MC conserva essa leitura e avisa. Para conhecer a diferença em relação a 0 °C, subtraia primeiro a temperatura de referência. Em Fahrenheit, use a referência em °F e peça a diferença em Δ°F.

### Contas com uma integral dentro de outra

Uma integral de uma função definida por outra integral pode esgotar o prazo. Quando isso ocorrer, substitua a chamada à função pela expressão correspondente antes de integrar. A subtração de um número de cada elemento de um vetor também requer escrever a operação por elemento.

### Resto da divisão com divisor muito grande

**O número pode sair errado sem aviso.** Em `mod(a; b)`, se `a` é irracional e `b` é muito maior que `|a|`, a perda de algarismos já pode afetar uma comparação com um divisor de 13 algarismos. Em `mod(-sen(1); 10^30) - 10^30 =`, sai `-0,8414707184`. O correto é `-0,8414709848`. Como `-b < a < 0` neste exemplo, o resto é `b + a`. Calcule diretamente `-sen(1) =`. Com o racional `-7/3` no lugar de `-sen(1)`, a conta com `mod` deu o valor correto.

### Parte imaginária que deveria ser zero

Para o fasor 38,3 ∠ 16°, digite `z := polar(38,3; 16°)`. Nessa situação, a conta `z^2/exp(2*j*arg(z)) =` dá `1466,89 + 2,465190329e-32j`. Os ângulos se cancelam e o resultado é real. Neste caso, use `Re(z^2/exp(2*j*arg(z))) =` para obter `1466,89`. Só descarte a parte imaginária se souber que ela deve ser zero.

### Conferência de matrizes complexas 3×3

Em dois sistemas, `x := resolverlin(A; b)` deu a solução correta. Ao conferir com `A*x =`, o programa recusou uma conta e mostrou uma sobra imaginária da ordem de `10^-115` na outra. O produto `A*A^-1 =` também pode ser recusado. Consulte `x =` para ver a solução. Para conferir o sistema, verifique as partes real e imaginária em outro cálculo independente.

### Integral com muitas oscilações

O programa recusa `integral(sen(377*x)^2; x; 0; 1,57) =` por falta de convergência. Divida o intervalo em `x = 1` e some os resultados de 0 a 1 e de 1 a 1,57. A soma dá `0,7846253331`. Se precisar de apenas um período do seno ao quadrado, use o intervalo de 0 a `π/377`. A integral nesse intervalo dá `0,004166568506`.

### Ordem em folhas antigas

Em folhas antigas, duas regiões fora da grade com os topos a exatos 2,5 mm de distância podiam ser tratadas como se estivessem na mesma linha em algumas alturas. Na versão 1.1 elas ficam em linhas distintas, como prevê o formato. Se uma variável foi redefinida perto de uma conta, confira o valor ao reabrir.

### Cancelar com o motor suspenso no Windows

Se todos os processos do motor forem suspensos à força no Windows, o botão Cancelar pode não encerrar a espera. No teste de suspensão, a folha preservou as linhas digitadas, voltou a calcular sozinha em cerca de 123 segundos e mostrou os resultados corretos. A equipe não observou o aviso de prazo nessa prova. Aguarde a recuperação antes de repetir as contas.

### Integrais

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| A integral tripla passa do tempo com `=` | `integral(integral(integral(x*y*z; x; 0; 1); y; 0; 1); z; 0; 1) =` | Use a seta: com `→`, sai 1/8 em cerca de 1 segundo |
| A derivada segunda com `=` é recusada quando há módulo ou `se` | `derivada(derivada(abs(x)^3; x; x); x; 1) =` | Escreva o ramo que vale no ponto: `derivada(derivada(x^3; x; x); x; 1) =` dá 6 |
| A derivada segunda de exponencial dentro de exponencial, longe da origem, é recusada com `=` | `derivada(derivada(exp(exp(x)); x; x); x; 50) =`; o certo tem perto de 10^21 algarismos | Use a seta sem o ponto: `derivada(derivada(exp(exp(x)); x; x); x) →` dá a derivada em letras |
| A derivada de uma integral com `floor`, `mod`, `round` e parecidas é recusada, mesmo fora do salto | `derivada(integral(mod(t; 1); t; 0; x); x; 2,3)` | O valor é o da própria função no ponto: `mod(2,3; 1)` |
| A derivada de uma integral que tem outra integral dentro passa do tempo com `=` | `V(x) := 15 - integral(3; s; 0; x)`, `M(x) := integral(V(s); s; 0; x)` e `derivada(M(x); x; 2) =` | O valor é o da função de dentro no ponto: `V(2) =` dá 9 |
| Uma onda quadrada num período inteiro, com `=`, é recusada: o certo é 0 | `integral(sign(sen(x)); x; 0; 2*π) =` | Use a seta com `sign`: sai 0 |
| Algumas integrais duplas são recusadas com `=`: com módulo ou até o infinito. Com raiz quadrada, podem levar perto de 20 segundos | `integral(integral(abs(x - y); x; 0; 1); y; 0; 1) =` | Use a seta: sai 1/3 |
| A integral dupla de uma função da folha com unidade no coeficiente leva perto de 25 segundos e, num computador ocupado, pode passar do tempo | com `q(x; y) := 5 [kN/m^4]*x*y`, `integral(integral(q(x; y); y; 0 [m]; 2 [m]); x; 0 [m]; 3 [m]) =` | Escreva a expressão direto na integral, no lugar de `q(x; y)`: sai em 1 a 2 segundos |
| Uma conta maior com integral ou derivada dentro sai com "não conferido" quando tem potência não inteira por fora ou ângulo em graus, mesmo com o valor certo | `integral(x; x; 0; 2)^0,5 =` dá 1,414213562, e `integral(x; x; 0; 2)*3 [°] =` dá 0,1047197551, os dois com o aviso | Guarde a integral num nome e confira a linha dela, que sai conferida; a raiz quadrada escrita como `sqrt(...)` também sai |
| Somatório e produtório de elementos de um vetor não vão na seta | com `v := [1 \| 2 \| 3]`, `sum(k; 1; 3; v_[k]) →` é recusado | Use o `=`: `sum(k; 1; 3; v_[k]) =` dá 6 |
| A integral do módulo de um número complexo é recusada com `=` | `integral(abs(1+i*x)^2; x; 0; 3) =` | Use a seta: sai 12. Ou escreva o módulo sem o i: `integral(1+x^2; x; 0; 3) =` |
| O seno retificado, por muitos ciclos ou em frequência alta, é recusado com `=` | `integral(abs(sin(377*x)); x; 0; 1) =` | Use a seta: sai 241/377 - cos(377)/377. Ou integre meio ciclo e multiplique |
| A seta não resolve o módulo de um seno vezes outra função | `integral(abs(sin(x))*exp(-x); x; 0; 10) →` | Use `=` |
| Até o infinito, a função que oscila sem parar não se confirma com `=` | `integral(sin(x)/x; x; 0; ∞) =` | Use a seta: sai π/2 |
| A função cresce depressa demais numa ponta | `integral(x^(-0,9); x; 0; 1) =` | Guarde a primitiva e subtraia: `F(x) := x^0,1/0,1` e `F(1)-F(0) =` dá 10 |

### Comparar e arredondar

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| O resultado coincide com um número exato em todos os algarismos conferidos, mas não há prova. A resposta sai como igual, com aviso | `integral(floor(x); x; 0; 5) == 10 =` dá 1 e avisa | Nada: o aviso só diz que falta a prova |
| Dois valores quase iguais, sem prova de que são iguais ou diferentes: a linha recusa | `integral(sqrt(1 - x^2); x; -1; 1) == π/2 =` responde "Não foi possível confirmar o valor com precisão" | Arredonde antes de comparar: `round(x; 10) == round(y; 10)` |

### Somas

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Com a taxa mensal tirada da anual, a soma das parcelas a valor presente menos o valor financiado não responde a partir de 11 parcelas: passa do tempo ou é recusada | `i := (1 + 12%)^(1/12) - 1` e `sum(k; 1; 12; PMT/(1 + i)^k) - 1000` | Peça só a soma, que dá 1000, ou o saldo final: `1000*(1 + i)^12 - PMT*((1 + i)^12 - 1)/i` dá 0 |
| `0^0` não tem valor, nem no primeiro termo de uma série de potências | com `x := 0`, `sum(k; 0; 3; x^k)` | Escreva o primeiro termo à parte: `1 + sum(k; 1; 3; x^k)` |

### Números muito grandes

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Inteiro com dezenas de milhões de algarismos passa do tempo | `3^(10^8) =` | Trabalhe com o logaritmo: `10^8*log(3) =` dá 47712125,47: o número tem 47712126 algarismos |
| No gráfico, o ponto acima de 1,8·10³⁰⁸ fica de fora, com aviso. Na fórmula, o número sai certo | `curva: exp(1000*x)` de 0 a 1 | Mude a unidade ou a faixa, ou desenhe o logaritmo: `1000*x` |

### Temperatura e rotação

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Somar ou multiplicar temperaturas passa a conta para kelvin, e o resultado não volta sozinho para °C | `Tm := (T1 + T2)/2` e `Tm = [°C]` | Peça `Tm - 0 [°C] = [Δ°C]`: com 80 °C e 20 °C, dá 50 |
| A faixa em °C ou °F é recusada | `T := 10 [°C]; 20 [°C]..50 [°C]` | Faça a faixa em kelvin: `T := (283,15; 293,15..323,15) [K]`. Ou uma faixa sem unidade, `x := 10; 20..50`, com `(x + 273,15) [K]` na conta |
| A seta não faz conta com uma temperatura em °C ou °F escrita na própria linha | `20 [°C] + 5 [K] →` | Use `=`, que dá 25 °C. Ou guarde a temperatura num nome: `T := 20 [°C]` e `T + 5 [K] →`, que sai em kelvin |
| Uma temperatura escrita em kelvin não sai em °C: o programa não sabe se 300 K é temperatura ou diferença, e pede K ou Δ°C | `T := 300 [K]` e `T = [°C]` | Peça `T - 0 [°C] = [Δ°C]`: dá 26,85, que é a temperatura em °C |
| O programa não sabe se uma conta é velocidade angular ou frequência. Pedida em Hz, `2*π*f` ou uma raiz sem número na frente sai com o número de rad/s, e com um aviso | `f := 60 [Hz]`, `ω := 2*π*f` e `ω = [Hz]` dá 377, com o aviso | Peça `ω = [rad/s]`. Para a frequência, divida por 2π: `ω/(2*π) = [Hz]` dá 60 |
| Não há a unidade rpm, porque `2·π·n` contaria duas vezes o 2π | `n := 1750 [rpm]` | Escreva `ω := (1750*2*π/60) [rad/s]` ou `f := (1750/60) [Hz]` |

### Escrita

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Integral, derivada, soma com limite e fatorial não aceitam uma faixa no limite, no ponto ou no argumento, com `=` | com `x := 1..3`, `integral(t; t; 0; x) =` e `x! =` | Use a seta: `integral(t; t; 0; x) →` dá 1/2, 2 e 9/2, com o aviso de que o `=` não conferiu. A soma e o produto com a faixa no limite não vão na seta: ponha dentro de um `se`, como `se(x > 0; sum(k; 1; x; k); 0) =`, que vale também para as outras três. O gráfico também faz |
| `resolver` não aceita uma faixa na equação | com `x := 1..3`, `resolver(t^2 = x; t; 1) =` | Ponha dentro de um `se`: `se(x > 0; resolver(t^2 = x; t; 1); 0) =`, ou faça o gráfico |
| O gráfico só desenha onde a conta inteira é real. O `=` aceita números complexos no meio | `ln(-1)*0 =` dá 0, e a curva de `ln(x)*0` não aparece com x negativo | Para a curva, escreva a conta sem o logaritmo onde ele não é real |
| Um ponto só, seguido de três algarismos, é recusado, porque pode ser milhar ou decimal | `1.000` | Escreva `1000` (mil) ou `1,000` (um) |
| Uma linha que começa com `não` e um espaço vira texto | `não a^2 > 5 =` | Ponha os parênteses: `não(a^2 > 5) =` |
| Numa seção, depois de arrastar uma região para longe dentro dela, fechar, pôr outra ao lado e abrir, a ordem que se vê pode não ser a do cálculo | A região de fora aparece entre duas da seção e se calcula depois delas | Mova a região para baixo da seção, ou para dentro dela, e confira o resultado |
| Dois números com um espaço entre eles, digitados na fórmula, são recusados: o espaço não separa milhar e não multiplica | `5/1 000=` e `2 3=` | Escreva `5/1000=`, ou ponha o sinal: `2*3=` |
| O número com outro fator colado, no expoente ou embaixo da fração, tem duas leituras: com o `=` digitado direto, a linha recusa e lembra a seta | `x^2y=` | Para x²·y, aperte a seta `→` do teclado depois do 2. Para o expoente inteiro, escreva `x^(2y)=` |
| Uma tecla que não chegou à fórmula numa versão anterior não pode ser recuperada ao abrir o arquivo | Ao cancelar uma matriz entre os dígitos de `a:=12`, podia ficar `a:=1` | Compare a definição com o dado original, corrija e confira as contas que usam esse nome |
| A tecla `Tab` pode tirar o foco do editor quando não há outro campo na fórmula | Ao sair da última casa, o foco pode passar para um botão | Para sair de um expoente e continuar na fórmula, use a seta para a direita |
| O aviso de conta presa não fica guardado no arquivo: depois de salvar, fechar e abrir de novo, a linha aparece sem ele. A conta continua sendo a que está desenhada na linha, com o mesmo resultado | com `k := 4`, `(k^2+9)/5=` digitado direto é k elevado a 2+9, tudo dividido por 5, e dá 838860,8 | Ao ver o aviso, conserte antes de salvar: aperte a seta `→` do teclado depois do 2. Numa folha aberta, confira pelo desenho o que está no expoente, embaixo da fração e dentro da raiz |
| O expoente depois da unidade é recusado, porque tem duas leituras | `5 [m]^2` | Escreva `5 [m^2]` ou `(5 [m])^2` |
| `root(x; 3)` com letra não sai na resposta com a seta | `derivada(root(x; 3); x) →` | Escreva `x^(1/3)`, ou dê o ponto: `derivada(root(x; 3); x; 8) →` |
| O texto colado de um PDF com 10 e um ou dois algarismos colados é recusado, com as duas leituras, porque o PDF costuma perder o expoente | Colar `200·109`: pode ser 200 vezes 10⁹ ou 200 vezes 109 | Escreva uma das duas formas que a mensagem mostra. Com o asterisco, `200*109` é a conta comum; a exceção é o número decimal de 1 a 10, como `2,5*102`, que também é recusado |
| O negativo da planilha, entre parênteses, só é reconhecido sozinho ou antes de mais e de menos. Com vezes, divisão, potência ou unidade depois, vale como positivo | Colar `(120,00)/2` dá 60 | Escreva o sinal: `-120,00/2` |
| Depois de um sinal de conta, o número entre parênteses é o da matemática, e não o negativo da planilha | Colar `50 - (120,00)` dá -70, e `20 + (120,00)` dá 140 | Escreva o sinal dentro: `20 + (-120,00)` |
| A seta não resolve `max` nem `min` entre um nome com unidade e um número com outra escrita da unidade: devolve a própria expressão | com `F := 10 [N]`, `max(F; 2 [kN]) →` | Use `=`: `max(F; 2 [kN]) =` |
| Colunas separadas por vírgula, sem título e com `%` ou unidade no fim da linha, entram como uma coluna só, com aviso | `795,50%` e `743,42%` viram 795,50 e 743,42, em %; podiam ser 795 e 50% | Ponha o título com a unidade e tire o `%` das células: `Lote,Umidade (%)` e `795,50` dão duas colunas |
| No campo do aluno sem unidade na fórmula, o aluno escreve a dele. Depois de salvar e reabrir, essa unidade faz parte da fórmula, e no campo só o número muda | O aluno escreveu `250 [g]`, salvou e queria `250 [kg]` | Escreva o valor na unidade que está lá: com `[g]`, 250 kg são 250000. Ou destranque a folha, selecione a definição, use Inserir → Campo do aluno → Deixar de ser campo e escreva a definição de novo |
| Autovalores que diferem menos de uma parte em 10¹⁶ podem sair fora de ordem | a matriz com 1 + 10⁻²⁰, 1 e 1 − 10⁻²⁰ na diagonal | Os valores estão certos; só a ordem pode trocar |
| Os autovalores de uma matriz 5×5 ou maior com determinante zero são recusados com `=` | `A := [2;-1;0;0;-1\|-1;2;-1;0;0\|0;-1;2;-1;0\|0;0;-1;2;-1\|-1;0;0;-1;2]` e `autovalores(A) =` | Use a seta: `autovalores(A) →` dá os cinco. O zero sai como um número perto de 10⁻⁴⁰ |
| Função sem parênteses com número colado é recusada, e a mensagem mostra as duas leituras | `cos 2x` | Escreva `cos(2x)` ou `cos(2)·x` |

### Idioma da tela

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Em inglês e chinês, com ponto decimal, o MC recusa uma vírgula ambígua numa matriz | `[1,200.50]` pode indicar um número ou dois | Para um número, escreva 1200.50 sem separador de milhar. Para dois, deixe um espaço depois da vírgula, como em [1, 200.50] |
| Os atalhos do menu Iniciar ficam em português na 1.1, também com a tela em inglês | `Desinstalar o MC Livre` | O programa é o mesmo; o idioma da tela se escolhe em Exibir → Idioma |

### Tempo

Cada conta tem até 35 segundos, e a folha inteira, até 90. Uma integral ou derivada tem até 25 segundos de processador. Num computador lento ou ocupado, uma conta que costuma responder pode passar do tempo: calcule de novo com menos programas abertos.
O processo que calcula usa no máximo 1 GB de memória. Se uma conta pede mais, ela para e a linha avisa, sem travar o computador.

### Agente de IA

O uso do MC Livre por um agente de IA é experimental na 1.1. Confira na folha o que o agente escrever.
