<!-- MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
SPDX-FileCopyrightText: 2026 Heraldo Antunes
SPDX-License-Identifier: MIT -->

# Limites conhecidos da versão 1.1

Aqui está o que o MC Livre 1.1 ainda não faz, ou faz com aviso. Quase tudo tem uma saída simples, ao lado. Derivadas, integrais, limites e métodos numéricos continuam em aperfeiçoamento: em conta difícil, o programa pode demorar, avisar que não conferiu ou recusar. Quando ele avisar, confira por outro caminho.

## Unidade digitada no denominador ou na raiz

O MC calcula o que está desenhado. Ao digitar `36/3,6` e continuar com `[m/s]` sem sair do denominador, a unidade fica embaixo da barra. O aviso na tela ajuda a corrigir a posição. Use a seta para a direita antes da unidade ou escreva `(36/3,6) [m/s]`. Para a raiz, escreva `sqrt(9) [m]`.

A dica depende da digitação e da dimensão conhecida do numerador. Ela não acompanha a colagem, a impressão ou a reabertura do arquivo. Confira o desenho nas folhas recebidas. O valor de uma fórmula antiga continua seguindo a posição da unidade.

O aviso considera o numerador escalar desenhado. Ao digitar `a*2/3 [s]`, a letra pode ficar à esquerda da fração e o numerador será apenas 2. Para incluir o produto no numerador, escreva `(a*2)/3 [s]`. A dica pode faltar com matrizes ou parâmetros de dimensão desconhecida. Por exemplo, ao definir `f(x):=x/2 [m]` com a unidade embaixo da barra, `f(6)` dá 3 1/m sem aviso. Para obter 3 m, escreva `f(x):=(x/2) [m]`.

## Símbolos e tabelas

Ao digitar uma unidade entre colchetes, Tab sai pela direita. Fora dos colchetes, confira a sugestão antes de usar Tab. O mesmo começo pode indicar uma variável, função, constante ou unidade. Para pedir uma unidade sem ambiguidade, use colchetes. O símbolo conserva maiúsculas e minúsculas. Para newton vezes metro, use o sinal de multiplicação entre N e m. Para escolher outra opção da lista, use a seta e confirme com Enter ou clique na opção. Em uma tabela, confira a unidade de cada coluna antes de inserir os dados. Se o título trouxer só a taxa, preencha a unidade sugerida. Com `Q [m³/ano]`, a unidade já fica indicada.

Em uma conta com °F, o aviso de conversão para kelvin pode mencionar °C por engano. Por exemplo, ao multiplicar 77 °F por 2, o MC converte 77 °F em 298,15 K e dá 596,3 K. O nome da escala no aviso está errado.

Tab preserva as maiúsculas e minúsculas dos símbolos. Entradas como 5 kpa, 5 kw, 3 Kg e 3 KN podem ser recusadas. Use a seta para escolher kPa, kW, kg ou kN na lista e confirme com Enter.

Em uma folha nova, espere o cursor aparecer antes de aceitar uma sugestão com Tab. Se a digitação terminar antes de a fórmula receber o foco, uma entrada sem colchetes pode virar texto. Para evitar isso, digite a unidade entre colchetes. Em um índice, use o colchete de fechamento antes de pedir o resultado. Depois de desfazer ou refazer, confira onde está o cursor antes de digitar o sinal de igualdade.

Os símbolos `hPa`, `ppm` e `mca` não são reconhecidos nesta versão. Para pressão, use pascal. Um hectopascal equivale a 100 Pa. Um metro de coluna de água convencional equivale a 9.806,65 Pa. Para uma razão em partes por milhão, indique a grandeza e use a fração correspondente.

Ao preencher uma função com vários argumentos, feche cada unidade com o colchete antes de passar ao próximo argumento. Para sair de uma fração, use a seta para a direita. Tab pode selecionar um grupo e a próxima tecla pode substituí-lo. Ao digitar a notação científica e uma unidade, use os colchetes para evitar que a linha vire texto.

Se a folha contém mLodo ou Patm, digitar 3*mL ou 3*Pa e apertar Tab pode inserir a unidade em vez da variável. Ao digitar 3 min, Tab pode escolher a função min. Para usar um nome da folha, continue digitando ou escolha a variável na lista. Para minutos, digite 3 [min].

## Contas que podem ultrapassar o prazo

A expressão `tg(0,7)^21,72/(tg(0,7)^21,72 + 1,84)` pode ultrapassar o prazo. A versão 1.0.0 respondia 0,01289889767. Se bastarem os algarismos exibidos, calcule primeiro a potência, que vale aproximadamente 0,02404411428, e use esse número no numerador e no denominador.

A soma `sen(31,5°) + sen(151,5°) + sen(271,5°)` também pode atingir o prazo. Ela vale zero, pois os três ângulos estão separados por 120°. Use a parte imaginária da soma dos fasores, `Im(polar(1;31,5°)+polar(1;151,5°)+polar(1;271,5°))`.

## Temperatura e diferença de temperatura

Uma temperatura de 20 °C fica 293,15 °C acima do zero absoluto. Se pedir a temperatura em Δ°C, o MC conserva essa leitura e avisa. Para conhecer a diferença em relação a 0 °C, subtraia primeiro a temperatura de referência. Em Fahrenheit, use a referência em °F e peça a diferença em Δ°F.

## Contas com uma integral dentro de outra

Uma integral de uma função definida por outra integral pode esgotar o prazo. Quando isso ocorrer, substitua a chamada à função pela expressão correspondente antes de integrar. A subtração de um número de cada elemento de um vetor também requer escrever a operação por elemento.

## Resto da divisão com divisor muito grande

**O número pode sair errado sem aviso.** Em `mod(a; b)`, se `a` é irracional e `b` é muito maior que `|a|`, a perda de algarismos já pode afetar uma comparação com um divisor de 13 algarismos. Em `mod(-sen(1); 10^30) - 10^30 =`, sai `-0,8414707184`. O correto é `-0,8414709848`. Como `-b < a < 0` neste exemplo, o resto é `b + a`. Calcule diretamente `-sen(1) =`. Com o racional `-7/3` no lugar de `-sen(1)`, a conta com `mod` deu o valor correto.

## Parte imaginária que deveria ser zero

Para o fasor 38,3 ∠ 16°, digite `z := polar(38,3; 16°)`. Nessa situação, a conta `z^2/exp(2*j*arg(z)) =` dá `1466,89 + 2,465190329e-32j`. Os ângulos se cancelam e o resultado é real. Neste caso, use `Re(z^2/exp(2*j*arg(z))) =` para obter `1466,89`. Só descarte a parte imaginária se souber que ela deve ser zero.

## Conferência de matrizes complexas 3×3

Em dois sistemas, `x := resolverlin(A; b)` deu a solução correta. Ao conferir com `A*x =`, o programa recusou uma conta e mostrou uma sobra imaginária da ordem de `10^-115` na outra. O produto `A*A^-1 =` também pode ser recusado. Consulte `x =` para ver a solução. Para conferir o sistema, verifique as partes real e imaginária em outro cálculo independente.

## Integral com muitas oscilações

O programa recusa `integral(sen(377*x)^2; x; 0; 1,57) =` por falta de convergência. Divida o intervalo em `x = 1` e some os resultados de 0 a 1 e de 1 a 1,57. A soma dá `0,7846253331`. Se precisar de apenas um período do seno ao quadrado, use o intervalo de 0 a `π/377`. A integral nesse intervalo dá `0,004166568506`.

## Taxas por ano

A partir de 1.1, `[ano]` significa 365 dias exatos. Para calcular uma taxa em um período de duração diferente, indique a quantidade de dias. A letra `a` não abrevia ano. O ano-luz continua baseado no ano juliano.

## Ordem em folhas antigas

Em folhas antigas, duas regiões fora da grade com os topos a exatos 2,5 mm de distância podiam ser tratadas como se estivessem na mesma linha em algumas alturas. Na versão 1.1 elas ficam em linhas distintas, como prevê o formato. Se uma variável foi redefinida perto de uma conta, confira o valor ao reabrir.

## Cancelar com o motor suspenso no Windows

Se todos os processos do motor forem suspensos à força no Windows, o botão Cancelar pode não encerrar a espera. No teste de suspensão, a folha preservou as linhas digitadas, voltou a calcular sozinha em cerca de 123 segundos e mostrou os resultados corretos. A equipe não observou o aviso de prazo nessa prova. Aguarde a recuperação antes de repetir as contas.

## Integrais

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

## Comparar e arredondar

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| O resultado coincide com um número exato em todos os algarismos conferidos, mas não há prova. A resposta sai como igual, com aviso | `integral(floor(x); x; 0; 5) == 10 =` dá 1 e avisa | Nada: o aviso só diz que falta a prova |
| Dois valores quase iguais, sem prova de que são iguais ou diferentes: a linha recusa | `integral(sqrt(1 - x^2); x; -1; 1) == π/2 =` responde "Não foi possível confirmar o valor com precisão" | Arredonde antes de comparar: `round(x; 10) == round(y; 10)` |

## Somas

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Com a taxa mensal tirada da anual, a soma das parcelas a valor presente menos o valor financiado não responde a partir de 11 parcelas: passa do tempo ou é recusada | `i := (1 + 12%)^(1/12) - 1` e `sum(k; 1; 12; PMT/(1 + i)^k) - 1000` | Peça só a soma, que dá 1000, ou o saldo final: `1000*(1 + i)^12 - PMT*((1 + i)^12 - 1)/i` dá 0 |
| `0^0` não tem valor, nem no primeiro termo de uma série de potências | com `x := 0`, `sum(k; 0; 3; x^k)` | Escreva o primeiro termo à parte: `1 + sum(k; 1; 3; x^k)` |

## Números muito grandes

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Inteiro com dezenas de milhões de algarismos passa do tempo | `3^(10^8) =` | Trabalhe com o logaritmo: `10^8*log(3) =` dá 47712125,47: o número tem 47712126 algarismos |
| No gráfico, o ponto acima de 1,8·10³⁰⁸ fica de fora, com aviso. Na fórmula, o número sai certo | `curva: exp(1000*x)` de 0 a 1 | Mude a unidade ou a faixa, ou desenhe o logaritmo: `1000*x` |

## Temperatura e rotação

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Somar ou multiplicar temperaturas passa a conta para kelvin, e o resultado não volta sozinho para °C | `Tm := (T1 + T2)/2` e `Tm = [°C]` | Peça `Tm - 0 [°C] = [Δ°C]`: com 80 °C e 20 °C, dá 50 |
| A faixa em °C ou °F é recusada | `T := 10 [°C]; 20 [°C]..50 [°C]` | Faça a faixa em kelvin: `T := (283,15; 293,15..323,15) [K]`. Ou uma faixa sem unidade, `x := 10; 20..50`, com `(x + 273,15) [K]` na conta |
| A seta não faz conta com uma temperatura em °C ou °F escrita na própria linha | `20 [°C] + 5 [K] →` | Use `=`, que dá 25 °C. Ou guarde a temperatura num nome: `T := 20 [°C]` e `T + 5 [K] →`, que sai em kelvin |
| Uma temperatura escrita em kelvin não sai em °C: o programa não sabe se 300 K é temperatura ou diferença, e pede K ou Δ°C | `T := 300 [K]` e `T = [°C]` | Peça `T - 0 [°C] = [Δ°C]`: dá 26,85, que é a temperatura em °C |
| O programa não sabe se uma conta é velocidade angular ou frequência. Pedida em Hz, `2*π*f` ou uma raiz sem número na frente sai com o número de rad/s, e com um aviso | `f := 60 [Hz]`, `ω := 2*π*f` e `ω = [Hz]` dá 377, com o aviso | Peça `ω = [rad/s]`. Para a frequência, divida por 2π: `ω/(2*π) = [Hz]` dá 60 |
| Não há a unidade rpm, porque `2·π·n` contaria duas vezes o 2π | `n := 1750 [rpm]` | Escreva `ω := (1750*2*π/60) [rad/s]` ou `f := (1750/60) [Hz]` |

## Escrita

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

## Idioma da tela

| O que acontece | Exemplo | O que fazer |
|---|---|---|
| Em inglês e chinês, com ponto decimal, o MC recusa uma vírgula ambígua numa matriz | `[1,200.50]` pode indicar um número ou dois | Para um número, escreva 1200.50 sem separador de milhar. Para dois, deixe um espaço depois da vírgula, como em [1, 200.50] |
| Os atalhos do menu Iniciar ficam em português na 1.1, também com a tela em inglês | `Desinstalar o MC Livre` | O programa é o mesmo; o idioma da tela se escolhe em Exibir → Idioma |

## Tempo

Cada conta tem até 35 segundos, e a folha inteira, até 90. Uma integral ou derivada tem até 25 segundos de processador. Num computador lento ou ocupado, uma conta que costuma responder pode passar do tempo: calcule de novo com menos programas abertos.
O processo que calcula usa no máximo 1 GB de memória. Se uma conta pede mais, ela para e a linha avisa, sem travar o computador.

## Agente de IA

O uso do MC Livre por um agente de IA é experimental na 1.1. Confira na folha o que o agente escrever.
