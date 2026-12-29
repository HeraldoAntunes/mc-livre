<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
# Guía de uso de MC Livre

[Português](GUIA-DE-USO.md) · [English](GUIA-DE-USO.en.md) · **Español** · [简体中文](GUIA-DE-USO.zh-CN.md) · [Русский](GUIA-DE-USO.ru.md)

> Traducción hecha con IA, sin revisión de un hablante nativo. Esta guía describe la interfaz en español, disponible desde la versión
> 1.1 en **Ver → Idioma**. La versión 1.0.0 tiene la pantalla solo en portugués.

MC Livre es una hoja que calcula sola, de arriba hacia abajo. Esta guía muestra cómo escribir, calcular, hacer
gráficos y exportar la hoja como PDF o imagen. Las listas completas de funciones y unidades están en las otras pestañas
de la Ayuda.

## La hoja: escribir, seleccionar y mover

- **Haga clic en un lugar vacío** y aparece el punto de inserción (un trazo verde que parpadea, justo donde saldrá el número). **Empiece a escribir** y la
  fórmula se crea allí mismo. **Enter** cierra la fórmula y lleva el punto a la línea de abajo: una fórmula por línea.
- **Haga doble clic** en un lugar vacío para abrir una fórmula directamente. El texto (`Ctrl+T`), la imagen (`Ctrl+I`) y el gráfico (`Ctrl+G`)
  también entran en el punto de inserción.
- **Haga clic en una fórmula** para seleccionarla; arrástrela para moverla. Al arrastrar en un lugar vacío se dibuja un rectángulo que selecciona
  todo lo que toca. Para editar: doble clic, `Enter` o `F2`. `Esc` sale de la edición; otro `Esc` quita la selección.
- **Para continuar en la misma fórmula**, pulse `Esc` para salir de la edición y conservar la fórmula seleccionada.
  El siguiente carácter entra al final. Un espacio solo no vuelve a abrir el editor. Dentro de una fracción, una raíz,
  un subíndice o un exponente, el primer `Esc` sale de esa estructura. Si las sugerencias están abiertas, cierra la lista.
- **Al cancelar el cuadro de la matriz** con `Esc` o **Cancelar**, la escritura sigue en la fórmula. Escriba `a:=1`,
  abra el cuadro con `Ctrl+M`, cancele y escriba `2`. La definición queda `a:=12` y `a+1=` da 13.
  `Tab` pasa de una casilla a otra de la matriz y puede llevar a la fórmula siguiente. Si el foco pasa a un botón,
  haga doble clic en la fórmula o selecciónela y pulse `F2` para volver a editar.
- **Cuando una región crece** (un texto que gana líneas, una tabla que se abre), lo que está debajo baja, y
  **baja la línea entera**: las regiones que empiezan en la misma línea que la empujada (con los bordes superiores a menos de medio
  paso de cuadrícula) bajan lo mismo, aunque estén fuera del ancho de la que creció, y cambian de página juntas. Así, crecer
  nunca cambia el orden de los cálculos. Lo que está en una columna que nada empujó se queda donde está. Se puede desactivar en Archivo →
  Configurar página.
- **Las flechas** mueven la selección un paso de cuadrícula; `Shift`+flecha mueve 1 mm; `Ctrl`+flecha mueve cinco pasos.
  Sin nada seleccionado, las flechas mueven el punto de inserción.
- **La barra de herramientas** de la Clásica empieza solo con iconos. La Profesional muestra también nombres en grupos de botones.
  Deje el ratón sobre un botón para ver su nombre y su atajo. En Ver → Nombres en los botones de la barra, elija
  si quiere los nombres adicionales. El menú Archivo reúne Guardar como, PDF, impresión, imagen y Configurar página.
- **Ctrl+rueda del ratón** aumenta y reduce la hoja; el tamaño aparece en % en la barra (un clic vuelve al 100 %).
- El resultado aparece justo al lado del `=`. Durante la edición, el espacio "unidad" que hay después elige la unidad de la respuesta.
- **Solo lo que lleva `:=` o `=` se convierte en cálculo.** `a := 2` define, `a + b =` muestra el resultado; lo demás queda como se
  escribió, sin aviso. Escriba una palabra y un espacio en un lugar vacío y pasará a escribir texto.
- **Alinear:** seleccione dos o más regiones (`Ctrl`+clic o un rectángulo) y use los botones que aparecen en la barra
  (o Editar → Alinear): izquierda, derecha, arriba, abajo, centros; con tres o más, distribuya con espacios iguales.
- **En el punto de inserción**, la tecla `"` empieza un texto y la tecla `@` empieza un gráfico, allí mismo.
- **Salto de página** (`Ctrl+Enter`, o Insertar → Salto de página): lo que está debajo pasa a la página
  siguiente. En la pantalla aparece una línea discontinua con la nota "salto de página"; no sale en el papel ni en el PDF.
- **Desactivar una región** con `Ctrl+Shift+D` funciona en los dos estilos. En la Clásica, use Fórmula → Activar o desactivar el cálculo de la región.
  En la Profesional, use Calcular → Activar o desactivar el cálculo de la región. La región queda gris y deja de
  calcular. Los cálculos de abajo dejan de usar lo que ella define. El mismo atajo la vuelve a activar. Sirve para guardar
  un cálculo que todavía no quiere usar.

## Buscar y Recientes

- **Buscar** (`Ctrl+F`, o Editar → Buscar): escriba lo que busca. La búsqueda abarca fórmulas (por lo que se lee,
  como `R_1` o `kΩ`), textos, gráficos y leyendas de imágenes, sin distinguir mayúsculas ni acentos. `Enter` va
  a la siguiente coincidencia, `Shift+Enter` a la anterior, y la hoja se desplaza hasta ella. También encuentra lo que está dentro de una sección
  cerrada: la sección se abre para mostrarlo (`Ctrl+Z` la cierra de nuevo). `Esc` cierra la búsqueda.
- **Recientes** (Archivo → Recientes): las últimas 10 memorias abiertas o guardadas. Un clic abre una; la × la quita de la lista
  (el archivo sigue donde está).

## Plantillas

Archivo → Plantillas trae hojas de ejemplo con datos inventados: un circuito RC, una viga simplemente apoyada y medidas de laboratorio con media, desviación y recta. La plantilla
se abre como una memoria nueva, sin nombre. Cambie los valores, borre lo que no quiera y guarde con su propio nombre: la plantilla sigue como era. La viga muestra solo el camino del
cálculo; no sustituye a la norma ni al proyecto.

## Tres estilos: Clásica, Profesional y Clase

La misma hoja se puede ver de tres maneras. La memoria, el cálculo, el PDF y la imagen son siempre los mismos: cambiar de
estilo o entrar en el modo clase no cambia nada en el archivo `.mcl` ni entra en Deshacer.

- **Clásica**: los siete menús y la barra solo con iconos, como siempre fueron. Quien ya usaba MC Livre abre en ella.
- **Profesional**: el nombre del archivo y el estado del documento quedan a la vista, a la izquierda de la barra, con un icono y un
  texto corto: **Guardado**, **Cambios pendientes**, **Calculando** o **Error** (y **Solo lectura**, para un archivo de
  una versión más nueva). La barra tiene grupos con nombre (Fórmula, Texto, Gráfico, Imagen), el botón **PDF** y el **Modo
  clase**. Los menús son más cortos: los cálculos (Resolver, Derivada, Integral, Simplificar, Resultado simbólico,
  Decimales y notación, Mostrar sustitución y el cálculo de la región) pasan al menú **Calcular**, y los ocho comandos de
  alinear quedan en **Editar → Alinear y distribuir**. La paleta muestra los mismos botones en pestañas (General, Funciones,
  Letras y constantes, Unidades, Matrices y complejos, Gráficos). Una instalación nueva abre en ella.
- **Clase** (Ver → Modo clase; en la Clásica, Modo proyector (clase)): para presentar. La letra es más grande, el contraste
  más alto y la hoja se amplía (al menos 130 %); los menús y la barra desaparecen y queda una barra con:
  - **Salir de la clase** (o `Esc`): vuelve exactamente adonde estaba, en el mismo estilo, con el mismo zoom, el mismo
    desplazamiento y la misma región seleccionada o abierta. Si esa región ya no existe, vuelve a la más cercana;
  - **Anterior** y **Siguiente** (flechas, `Page Up`, `Page Down` o espacio): recorren las secciones de la hoja, en el orden en
    que están. Sin secciones, el modo clase muestra solo la hoja ampliada;
  - **Mostrar sustitución** (o `S`): muestra los valores en lugar de las variables hasta la sección actual; al avanzar, la
    sección siguiente también aparece con la sustitución. Solo cambia la pantalla de la clase: el archivo, Deshacer y el PDF no.

  En el modo clase la hoja es solo para leer: un clic no crea ni abre regiones. Guardar, exportar a PDF, imprimir y copiar como imagen
  siguen funcionando; los tres últimos salen antes del modo clase, para que el papel nunca lleve el zoom ni la sustitución de la clase.
  El programa siempre empieza fuera del modo clase: no lo activa solo al abrir.

Cambie el estilo en **Ver → Estilo de la interfaz**; el programa recuerda la elección. El estilo no depende del nivel
(básico o completo) ni de las barras compactas: las cuatro combinaciones funcionan.

El idioma de la pantalla se elige en **Ver → Idioma**: portugués o inglés. El español, el chino y el ruso son experimentales: se tradujeron con IA, sin revisión de un hablante nativo. La hoja es la misma: el archivo no cambia, y una hoja hecha en
español se abre en portugués con los mismos cálculos. En inglés, el número lleva punto y la coma separa los argumentos. Al cambiar, la pantalla se
carga de nuevo con la hoja abierta, y Deshacer empieza otra vez desde allí.

## Niveles y barras compactas

- **Ver → Nivel básico o completo**: marcado (✓), es el básico, y los menús y la paleta quedan solo con lo que se usa a
  diario. Haga clic de nuevo para volver al nivel completo, que es el de fábrica y muestra todo. El básico oculta:
  - en la paleta, los grupos Matrices, Complejos, Sistemas, Estadística, Simbólico y Programación, el botón del gráfico 3D
    y los botones de derivada e integral;
  - en el panel del gráfico, los tipos superficie y curva 3D (un trazo que ya es 3D sigue mostrando su tipo);
  - en los menús, todo el menú IA; en Insertar, Sección y el bloqueo de la sección; en Fórmula, Matriz, Resultado simbólico (→),
    Simplificar, Derivada, Integral, Resolver, Mostrar la sustitución y Activar o desactivar el cálculo de la región.

  Nada sale de la hoja: una memoria que ya usa matriz, sección o 3D se abre y calcula igual, y los atajos (`Ctrl+M`, `Ctrl+.`,
  `?`, `&`) siguen funcionando.
- **Ver → Barras compactas**: los menús, la barra de herramientas y la paleta se hacen más pequeños, solo con iconos, para dejar
  más hoja en una pantalla pequeña. La hoja y las fórmulas no cambian de tamaño.

El programa recuerda las dos elecciones.

**Ver → Regla** muestra una regla en milímetros arriba y a la izquierda de cada página, por fuera de la hoja, y marca
en ella el tramo de la región seleccionada. La regla sigue el zoom. Haga clic de nuevo para quitarla; el programa lo recuerda.

## Paleta, autocompletar y constantes

- **Paleta de funciones** (botón Paleta de la barra, Ver → Paleta de funciones o `Ctrl+Shift+P`): teclado numérico, operadores,
  comparaciones, funciones, letras griegas, constantes y unidades. Empieza abierta al lado de la hoja; se puede soltar,
  dejar flotante o cerrar. Los botones en gris todavía no funcionan
  ("próximamente").
- **Autocompletar:** desde la primera letra aparece una lista de coincidencias (variables de la hoja, funciones, constantes y
  unidades, y también las funciones `f(x)` que usted definió arriba, con cualquier nombre), con una ficha de información al lado. `Tab` o un clic inserta el elemento marcado.
  Para elegir otro, muévase con las flechas arriba y abajo, y entonces `Enter` también inserta. Si no, `Enter` termina la fórmula, con la letra que usted escribió. `Esc`, el espacio, un operador o una flecha lateral cierran la lista.
- **Cuadro de constantes** (botón Constantes, o Fórmula → Constantes): 57 constantes por área, con el valor, la
  unidad y la fuente (SI, CODATA 2022, IAU 2015). Los valores de costumbre, como la densidad del agua, llevan la
  etiqueta "convención".

## Teclas dentro de la fórmula

Mientras escribe una fórmula, estas teclas hacen algo más que escribir su carácter:

| Tecla | Qué hace |
|---|---|
| `:` | Definir: escribe `:=` |
| `*` | Multiplicar: escribe el punto `·` |
| `/` | Fracción |
| `^` | Potencia |
| `\` | Raíz cuadrada |
| `Ctrl+\` | Raíz de cualquier índice |
| `_` | Subíndice: las letras entran una a una, `v_max` |
| `.` | Después de una letra, abre el subíndice (`v.max` se convierte en v con max abajo); después de una cifra, es el decimal (`12.5` se convierte en 12,5) |
| `'` | Espacio para la unidad |
| `?` | Derivada |
| `&` | Integral |
| `Ctrl+G` | Cambia la letra anterior al cursor por la griega (`a` se convierte en α) y al revés |
| `Ctrl+=` | Igual lógico `≡` |
| `Ctrl+E` | Lista de funciones, con búsqueda |
| `Ctrl+Space` | Autocompletar |
| `Ctrl+M` | Matriz: abre un cuadro para elegir filas y columnas (de 1 a 10) |
| `Alt+Enter` | Dentro de una matriz: una fila más abajo |
| `Alt+Shift+Enter` | Dentro de una matriz: una columna más a la derecha |
| `Shift+Delete` y `Shift+Backspace` | Dentro de una matriz: quita la fila y quita la columna |
| `[` | Después de un nombre, abre el índice: `v[2]` es el segundo elemento de `v`; también funciona después de un nombre con subíndice (`R_2[2]`) |
| `..` | Después de una cifra, el rango: `0..10` |
| `Ctrl+.` | Resultado simbólico: pone la `→` al final de la fórmula |
| `"` | Valor de texto, entre comillas |
| `oo` | `∞` (el `±` viene del menú; `5+-3` es 5 + (−3)) |

**Para salir del exponente, de la fracción o de la raíz, use la tecla `→` del teclado.** Lo que escribe después de `^` y de `/` sigue dentro hasta que usted sale: para x² + 1, escriba x^2, pulse la flecha y continúe con +1. Sin la flecha,
el +1 entra en el exponente, y la pantalla lo muestra. Con un solo término, el `=` sale por sí mismo: `2^3=` da 8, y `1/2=` da 0,5. Con un cálculo dentro, o con otro factor pegado al número, como en `1/2x=`, el programa no adivina: lo rechaza y recuerda la flecha.

`v.max` y `v_max` son el mismo nombre: puede definirlo de una forma y usarlo de la otra. Dentro de la fórmula valen las teclas del
editor; fuera de ella, las del menú. Por eso `Ctrl+G` es letra griega en la fórmula y Gráfico en la hoja, y `Ctrl+=` es `≡` en la
fórmula y Aumentar en la hoja. La lista completa está en Ayuda → Atajos de teclado.

## Números y redondeo

En español, MC Livre usa coma decimal y `;` para separar los argumentos de una función: `round(2,675; 2)`.

| Usted escribe | MC lee |
|---|---|
| `1,5` | uno y medio |
| `1.234,56` y `1.234.567` | 1234,56 y 1234567: el punto separa los miles |
| `12 500` | rechazado si se escribe en la fórmula: el espacio no separa los miles. Escriba `12500`. Pegado desde un texto, o en una hoja ya guardada, vale 12500 |
| `2 3` y `12 50` | lo rechaza y muestra las dos lecturas: `23` o `2*3` |
| `2.5`, `0.001` y `3.1416` | 2,5, 0,001 y 3,1416: el punto solo puede ser decimal |
| `1.000` | lo rechaza y muestra las dos lecturas: `1000` (mil) o `1,000` (uno) |
| `1,234.56` | lo rechaza y sugiere `1234,56` |

De fábrica, los resultados en español usan coma decimal y un espacio para separar los miles a partir de 1000, como en `1 234,5`. En **Ver → Números**, puede cambiar el signo decimal y activar o desactivar el separador de miles.

**Regla del redondeo: la mitad se aleja de cero.** Cuando el número está exactamente en la mitad, va hacia el lado
que se aleja de cero:

| Cálculo | Resultado |
|---|---|
| `round(2,5)` | 3 |
| `round(-2,5)` | −3 |
| `round(0,5)` | 1 |
| `round(2,675; 2)` | 2,68 |
| `round(1250; -2)` | 1300 |

- La misma regla vale cuando la pantalla muestra un número con menos decimales. Con cero decimales, 2,5 aparece como 3.
- El número que usted escribe se guarda exactamente como lo escribió. Por eso `round(2,675; 2)` da 2,68. En muchos
  programas ese cálculo da 2,67, porque 2,675 se convierte en 2,67499... dentro del ordenador.
- Los decimales negativos redondean a decenas, centenas y así sucesivamente.

### Decimales y notación

Para elegir cómo aparece el resultado, use Fórmula → Decimales y notación en la Clásica o
Calcular → Decimales y notación en la Profesional. La elección vale solo para la región seleccionada.
Sin selección, vale para toda la hoja. El cuadro muestra una vista previa con números de ejemplo.

| Notación | Cómo queda |
|---|---|
| Automática | sin ceros sobrantes; potencia de 10 solo para números muy grandes o muy pequeños |
| Fija | siempre la misma cantidad de decimales, con ceros: 2,50 |
| Científica | una cifra antes de la coma y potencia de 10: 1,23·10⁴ |
| Ingeniería | potencias de 10 de tres en tres, con el prefijo en la unidad: 4,7 kΩ |

Deje los decimales en blanco para que el programa elija. El número guardado no cambia: solo lo que aparece.

Con una región seleccionada, el cuadro también tiene **Resultado simbólico (→)**: **fracción exacta** (de fábrica: `2,5·x →`
da `5x/2`) o **decimal** (`2,5·x →` da `2,5x`; `π` y `√2` se convierten en el número, con los decimales elegidos). La raíz de `x`
sigue siendo raíz. En una definición (`f(x) := x/3 →`), el nombre guarda la forma exacta; el decimal es solo lo que aparece.

### Cuando MC no confirma un valor

Antes de mostrar un resultado, MC repite el cálculo con más cifras y compara. Es una verificación, no una garantía: no
prueba que el resultado sea correcto, y no cambia el sello de derivadas, integrales y raíces. Si los dos cálculos no coinciden, MC no
muestra ningún número y avisa: "No fue posible confirmar el valor con precisión. Simplifique la expresión."

Esto ocurre cuando el cálculo resta dos valores iguales, escritos de formas diferentes, y el programa no logra probar que son
iguales. Prueba la mayoría de los casos de logaritmo, raíz, potencia, exponencial y trigonometría: con `x := ln(8)/ln(2)`,
`(x - 3)^2 =` da 0 y `x == 3` da 1. Los cálculos más profundos, como el logaritmo de una diferencia de raíces cúbicas, pueden quedar sin
prueba.

Qué hacer: escriba el cálculo de una forma más simple o redondee el valor con `round`. Los nombres que dependen de un valor no
confirmado también quedan sin resultado, con la indicación de dónde vino el problema.

La verificación de cada cálculo dispone de unos 3 segundos. Si no termina, el valor aparece con el aviso "El tiempo se agotó antes de
verificar este valor." Lo que usa ese valor, incluso dentro de un `if` o de una comparación, sale con "El tiempo se agotó antes de
verificar un valor usado en este cálculo." El número puede ser correcto, pero no se verificó: compruébelo de otra forma o divida el cálculo
en partes. En un ordenador lento u ocupado, el aviso puede aparecer más. Los avisos salen también en el PDF, en la impresión y en la imagen,
salvo que elija "Ninguno" en Mensajes en el PDF y en la impresión.

Dos clases de respuesta salen sin esa prueba, siempre con aviso. `mode` cuenta como iguales dos valores que coinciden hasta 1000 cifras. Y una
integral, raíz, derivada o serie numérica que coincide con un número corto, como 8 o 2,5, en todas las cifras verificadas
se toma como ese número: `==`, `if`, `floor` y las demás funciones responden con él, y la línea dice que falta la prueba. Fuera de esos
casos, `==`, `if` y las demás funciones no responden.

Repetir el cálculo lleva tiempo, y se nota en los cálculos pesados. En un ordenador común, sumar 2 000 senos tarda unos 4 segundos,
un rango de 100 valores con seno y exponencial tarda menos de 2 décimas de segundo, y una hoja de 300 líneas en que cada una
depende de la anterior tarda de 10 a 20 segundos. Cancelar responde enseguida.

## Mostrar la sustitución

En un cálculo con variables, la fórmula aparece también con los valores en su lugar, antes del resultado:

```
V := 12 [V]
I := 2 [A]
P := V·I = 12 V·2 A = 24 W
```

- Un valor negativo, con unidad compuesta o que va en una potencia aparece entre paréntesis: `(−3 m)`, `(2 m)²`.
- Las funciones y las constantes quedan como están (`sin(30°)`, `π`).
- Un cálculo sin variables (`2 + 3 = 5`) no muestra el paso intermedio.
- Para una región, use Fórmula → Mostrar la sustitución en la Clásica o Calcular → Mostrar sustitución
  en la Profesional. Para toda la hoja, use Archivo → Configurar página → "Mostrar la sustitución en los cálculos".
  Las hojas nuevas ya vienen con la sustitución activada.
- La línea sale igual en la pantalla, en el PDF y en la copia como imagen.

## Temperatura en °C y °F

Una temperatura escrita en °C o °F, sola, es una temperatura absoluta (la que marca un termómetro). Los cálculos siguen estas
reglas:

| Cálculo | Resultado |
|---|---|
| `20 °C + 5 K` | 25 °C (temperatura más una variación) |
| `30 °C - 20 °C` | 10 K (la diferencia es una variación, en kelvin) |
| `2·(20 °C)` | 586,3 K, con el aviso "temperatura en °C convertida a kelvin" |
| `20 °C + 30 °C` | 596,3 K, con el mismo aviso |

Multiplicar una temperatura, o sumar dos temperaturas absolutas, solo tiene sentido físico en kelvin. Por eso el
programa hace el cálculo en kelvin y avisa.

Dentro de una unidad compuesta, °C es una variación, como en los libros: `4,186 [J/(g·°C)]` es lo mismo que `4,186 [J/(g·K)]`.
Así, `m·c·(T2 - T1)` sale bien con las temperaturas en °C. Pero `m·c·T`, con una sola temperatura, convierte a kelvin y avisa.

## Funciones disponibles

La lista completa, con un ejemplo de cada función, y la lista de unidades están en Ayuda → Funciones y unidades.

- **Para salir de una fracción, de un exponente o de un índice,** pulse la flecha derecha, una vez por cada parte. En `m/M_1` son dos: una sale del índice y la otra del denominador. En `[N*m^2/C^2]`, púlsela después de cada exponente. Después de la flecha viene un signo, no otro número. Para volver a dividir una
  fracción, escriba `12/3`, pulse la flecha derecha y escriba `/2=`. El resultado es 2, como en `(12/3)/2`. Para la mitad de tres cuartos, escriba `3/4`, pulse la flecha derecha y luego escriba `/2=`. El resultado de `(3/4)/2` es 0,375. Al cerrar un índice con `]` se vuelve a la línea automáticamente en `u[1]+u[2]`.
- **Unidades después de fracciones.** Para obtener 10 m/s, escriba `36/3,6`, pulse la flecha derecha y luego escriba `[m/s]`. También puede escribir `(36/3,6) [m/s]`. Si escribe la unidad junto al 3,6 del denominador, el resultado es 10 s/m. MC avisa cuando el numerador es adimensional. Para una raíz cuadrada, use la flecha o escriba `sqrt(9) [m]` para obtener 3 m.
  El aviso usa el numerador que se ve en la pantalla. Un factor a la izquierda de la fracción queda fuera del numerador. Ponga el producto entre paréntesis antes de dividir para incluir los dos factores. El parámetro de una función no tiene una dimensión conocida al definirla. Compruebe la posición de la unidad antes de llamar a la función.
- **Matrices.** Al abrir el cuadro de la matriz con `Ctrl+M` se cierra la lista de sugerencias. Pulse `Esc` una vez para cancelar el cuadro y volver a la fórmula.
- Potencia `x^2`, raíz cuadrada `sqrt(x)` y raíz de cualquier índice `root(x; n)`; `ln`, `log` (base 10),
  `log(x; b)` (base b) y `exp`.
  Para un logaritmo real, use un argumento positivo y una base positiva distinta de 1.
  Por ejemplo, `log(8; 2) =` da 3 y `log(2; 1/2) =` da −1. MC rechaza las bases
  cero y uno, incluso cuando vienen de un cálculo o de una variable.
  Una base como 1 + 10⁻⁶⁰ es válida, aunque la pantalla la redondee a 1.
  Si la precisión no basta para decidir, simplifique la expresión y compruebe la base.
  En la hoja, un logaritmo puede tener un resultado complejo. En un gráfico real, MC exige
  argumento y base positivos y mantiene excluida la base 1 en la rama en uso.
  Si `b := sin(1)^2 + cos(1)^2`, entonces `b` vale 1. La elección
  `if(b == 1; 3; 1/(b-1))` da 3 sin calcular la rama de la división.
  Pero `1/(b-1)` por separado da un error de división por cero. Si la precisión no
  basta para elegir la rama o confirmar el divisor, revise la expresión.
- Seno, coseno y tangente: `sin`, `cos`, `tan`; también
  `cot`, `sec`, `csc` y las inversas (`asin`, `acos`, `atan`, `atan2(y; x)`). Hiperbólicas: `sinh`, `cosh`,
  `tanh` y las inversas.
- Ángulo en grados con el signo °: `sin(30°)` da 0,5. Sin el signo, el ángulo está en radianes.
- `abs`, `sign`, `round` (con decimales), `floor`, `ceil`, `trunc`, `mod(a; b)` (el resto tiene el signo de b: `mod(-7; 3)`
  da 2), `max` y `min` con tantos números como quiera, factorial `5!`.
- Sumatorio y productorio con índice: Σ y Π en la barra, o `sum(i; 1; n; ...)` y `prod(...)`.
- Condicional en una sola línea: `if(x > 0; 1; -1)`. Las comparaciones son `<`, `>`, `≤`, `≥`, `==` y `≠`.
- Las funciones llevan su nombre en inglés: `sen`, en portugués, aparece como `sin`.

### Más funciones

| Cálculo | Resultado | Qué es |
|---|---|---|
| `gcd(12; 18)` | 6 | máximo común divisor |
| `lcm(4; 6)` | 12 | mínimo común múltiplo |
| `div(-7; 2)` | −4 | división entera, redondeada hacia abajo (coherente con `mod`) |
| `nCr(5; 2)` | 10 | combinación (también `comb`) |
| `nPr(5; 2)` | 20 | variación sin repetición |
| `hypot(3; 4)` | 5 | hipotenusa |
| `mround(17; 5)` | 15 | redondea al múltiplo más cercano |
| `log10(1000)`, `log2(8)` | 3, 3 | logaritmos en base 10 y en base 2 |
| `deg(π)` | 180 | radianes a grados (`rad` hace lo contrario) |
| `gamma(5)` | 24 | función gamma (también `Γ`) |
| `erf(0,5)` | 0,5205 | función error (también `erfc`) |
| `J0(0)` | 1 | Bessel `J0`, `J1`, `Jn(n; x)`, `Y0`, `Y1`, `Yn(n; x)` |

### Lógica y comparaciones

- `and`, `or`, `xor`, `not` y el igual lógico `≡` (`Ctrl+=` en la fórmula) funcionan dentro y fuera de `if`:
  `if(a > 0 and b > 0; 1; 0)`.
- Una comparación sola da 1 (verdadero) o 0 (falso): `3 < 2 =` muestra 0.
- Los números complejos solo se comparan con `=` y `≠` (y `≡`): `3 + 4i ≡ 3 + 4i =` muestra 1. `<`, `>`, `≤` y `≥` dan
  error con números complejos (compare `abs(z)`, `Re(z)` o `Im(z)`).
- `if` también acepta un número: cero es falso, cualquier otro es verdadero.
- Orden: primero las comparaciones, luego `not`, luego `and` y al final `or` y `xor`.
- La letra `e` sola, donde va un valor, es el número de Euler.

### Derivada, integral y solve

Cálculos numéricos, con unidades:

| Cálculo | Resultado | Cómo escribirlo |
|---|---|---|
| derivada de `x^2` en `x := 3` | 6 | tecla `?` (d/dx) o `derivative(x^2; x; x)` |
| integral de `sin(t)` de 0 a π | 2 | tecla `&` (∫ con límites) o `integral(sin(t); t; 0; π)` |
| raíz de `y² = 2` cerca de 1 | 1,4142 | `solve(y^2 = 2; y; 1)` |

- La tecla `?` usa el valor de `x` definido arriba. El tercer argumento de `derivative` también puede ser un número. La unidad del resultado es la de la expresión dividida por la de x.
- En la integral, la unidad es la de la expresión por la de x, y los límites deben tener la misma magnitud que x.
- `solve` necesita un valor inicial. La respuesta tiene la misma magnitud que ese valor; para elegir la unidad, escríbala después del
  `=`. Si el cálculo no llega a una respuesta, el aviso pide otro valor inicial.
- El número de `solve` solo sale si se prueba la raíz: la función no tiene saltos cerca y cambia de signo allí. Sin esa prueba, el valor sale con aviso o el cálculo se
  rechaza. Esto vale también para números muy pequeños, como un producto de solubilidad: `solve(4·s^3 = 8·10^(-51); s; 10^(-10))` da 1,25992105·10⁻¹⁷.
- Si la raíz encontrada tiene el signo contrario al del valor inicial, aparece un aviso. Para una concentración o una longitud, cambie el valor inicial.
- Cuando la curva solo toca el cero, como en `(x − 3)^2 = 0`, el valor sale si se puede probar el cero. Si no, el cálculo se rechaza; para un polinomio, use
  `roots(p; x)`, que da todas las raíces sin valor inicial.
- Las tres están en el menú Fórmula en la Clásica y en Calcular en la Profesional.

### Cómo verifica MC las derivadas y las integrales

- **Verificado** quiere decir que MC probó que el número mostrado es correcto.
- **⚠ No verificado** conserva el número, con aviso. Divida la integral en los puntos donde cambia o compruébela a mano.
  Anote la comprobación en la memoria.
- **No concluyente** quiere decir que no hubo un número fiable. El cálculo numérico tiene un límite de 25 segundos.
  Una derivada que se prueba que no existe recibe un mensaje propio.

**Qué garantiza el sello verificado**

- **El número mostrado es correcto en todas las cifras que aparecen.** MC encierra el valor verdadero entre dos números y solo da el sello
  cuando los dos, escritos con los decimales de la pantalla, son el mismo número que usted ve. Si cambia los decimales, verifica de nuevo.
- **La verificación cubre todo el intervalo.** Un pulso estrecho o una división por cero puede impedir la prueba.
  Una esquina no siempre impide el sello. La integral de |x| de −1 a 2, por ejemplo, da 2,5 y recibe el sello.
- **En una respuesta con letras** (`derivative(x^3·sin(x); x) →`), la igualdad se prueba con álgebra y se comprueba con números. Vale donde
  existen los dos lados.

El sello aparece cuando pide una derivada en un punto, una integral definida o su respuesta con letras, con `+`, `−`, `·`, `/`, potencias de
exponente numérico, raíces, `sin`, `cos`, `tan`, `exp`, `ln`, `π` y `e`. Ejemplos: `integral(sin(x); x; 0; π) =` da 2,
`integral(e^(-x^2); x; 0; 2) =` da 0,8820813908 y `derivative(x^3·sin(x); x; 2) =` da 7,58239443.
La derivada en un punto y la integral definida también funcionan con unidades, con nombres y con funciones de la hoja: `integral(q(x); x; 0; L) = [kN]`. Los valores
que usted dio a los nombres se toman como están; el sello verifica el cálculo hecho con ellos.

**Qué no garantiza el sello**

- Que la fórmula sea la de su problema. MC verifica el cálculo, no la elección de la ecuación, de los datos o de las unidades.
- Que un cálculo sin sello sea incorrecto. "No verificado" quiere decir que MC no tiene cómo probarlo.

Mire el sello en cada resultado. De 0 a 1, la integral de `ln(x)` recibe el sello. En el mismo intervalo, la integral de x·ln(x) da −0,25 con el aviso de que el valor no se verificó.

El aviso también puede aparecer en cálculos con `if`, valor absoluto, `max` o `min`, límites infinitos, temperaturas en °C o °F,
nombres definidos sin sello y cálculos que incluyen una derivada o una integral. Las oscilaciones rápidas, los valores intermedios por encima de 10⁹
o el fin del plazo de verificación también pueden impedir la prueba.

La responsabilidad técnica sigue siendo de quien firma la memoria.

## Simplificar

El botón **Simplificar** (o `Ctrl+Shift+M`) simplifica la fórmula elegida cuando es una expresión trigonométrica
simple: `sin(x)^2 + cos(x)^2` se convierte en `1`. Las letras quedan como letras: los valores de la hoja no entran. Para el
resultado simbólico con los valores de la hoja, use la `→` (vea "Resultado simbólico").

## Unidades

- La unidad va entre corchetes después del número: `R_1 := 4,7 [kΩ]`, `g := 9,8 [m/s^2]`. En la pantalla aparece al lado
  del número.
- Para elegir la unidad de la respuesta, escríbala después del `=`: `V_s = [mV]`. Sin eso, la respuesta sale en la unidad del
  SI (V, Ω, W, N, Pa...).
- La unidad `[ano]` (año, en portugués) vale exactamente 365 días, 8760 horas o 31 536 000 segundos. Use `1600 [mm/ano] = [mm/d]` para
  calcular la media diaria de lluvia. Para un período de 366 días, indique `366 [d]`. Sin corchetes, `ano` es una variable.
- Prefijos de p (pico) a T (tera), con µ (micro; también se escribe u): `pF`, `nF`, `µF`, `mA`, `kΩ`, `MHz`, `GW`, `TW`.
- Sumar o comparar magnitudes que no concuerdan (voltio con amperio) da un aviso solo en esa fórmula.
- **Exponente y unidad:** `5 [m^2]` son 5 metros cuadrados, y `(5 [m])^2` es el cuadrado de 5 metros, 25 m². `5 [m]^2` es ambiguo y se rechaza. Lo mismo vale después de `%` y de `°`.
- **Porcentaje:** escriba `8%`, sin corchetes; vale 0,08 en cualquier cálculo. Para aumentar un valor un 8 %, multiplique: `1250·(1 + 8%)` da 1350; para quitar un 15 %,
  `200·(1 − 15%)` da 170. `200 + 8%` es la suma de 200 y 0,08 y da 200,08. Para ver la respuesta en porcentaje, `0,08 = [%]` muestra 8 %.
- Solo vienen listos **π**, **e** (el número de Euler, 2,718…), **i** y **j** (la unidad imaginaria). Cualquier otra letra
  sola se tiene que definir antes: una `c` olvidada da el aviso "c todavía no se definió arriba".
- Constantes físicas, siempre con subíndice, para no confundirlas con sus variables (cuadro **Constantes**, por área):
  - física universal: `c_0` (luz), `h_P` (Planck), `G_N` (gravitación);
  - electromagnetismo: `q_e` (carga elemental), `ε_0` y `µ_0` (vacío), `Z_0` (impedancia del vacío), `Φ_0` (cuanto de
    flujo), `R_K` (von Klitzing);
  - atómicas: `m_e`, `m_p`, `m_n` (electrón, protón, neutrón), `m_u` (masa atómica), `a_0` (Bohr), `α_f` (estructura
    fina);
  - fisicoquímicas: `N_A` (Avogadro), `k_B` (Boltzmann), `R_u` (gases), `F_a` (Faraday), `σ_SB` (Stefan-Boltzmann);
  - tierra e ingeniería: `g_n` (gravedad estándar), `p_atm` (atmósfera estándar), `T_0` (273,15 K).

  Los valores son los del SI (exactos) y los de CODATA 2022. Cuando la fórmula usa una de ellas, aparece un
  ◆ discreto al lado. Si define una variable con el mismo nombre, vale la suya.
- Ángulo: `rad` y `°` son números puros (como en el SI). `sin(30°)` da 0,5.

## Gráfico

En el gráfico de una función, MC comprueba el dominio con las definiciones de la hoja. Por ejemplo,
si `a := 1/2`, las ramas de `1/(x^2-a^2)` quedan separadas en −0,5 y 0,5. La curva de
`x/(x^2+10^(-26))` pasa por el origen porque el denominador es siempre positivo.
En las curvas paramétricas y polares, MC comprueba las expresiones en el parámetro. En los vectores,
conserva el orden de los puntos. Una escala logarítmica solo admite valores positivos en su eje.

Una malla finita puede dejar de mostrar una rama estrecha. Aumente la cantidad de puntos o
reduzca el intervalo alrededor del cambio. Cuando MC informa **Continuidad incierta. Solo puntos.**
muestra las muestras de esa curva sin unirlas. Divida el intervalo y revise la expresión.
Un cruce dibujado es una aproximación. Compruebe la raíz en la fórmula antes de usarla.

**Por qué un tramo queda vacío.** Cuando el cálculo no tiene valor en un tramo, el gráfico dice desde dónde hasta dónde, en el propio hueco o debajo del eje: en la raíz cuadrada de x
de −4 a 4, por ejemplo, no hay curva de −4 a 0. Si la expresión deja una sola causa, dice cuál es (raíz de un número negativo, logaritmo, arco seno). En un cálculo más
largo, o con una función suya, solo dice dónde. También avisa cuando la escala log no muestra los puntos, cuando la curva está toda fuera del cuadro y cuando continúa
más allá de los límites que usted escribió. Estos textos se quitan del papel junto con los demás mensajes, en Configurar página.

**Leer un valor en la curva.** Pase el ratón por el gráfico. Cerca de un punto calculado aparecen su x y su y, con `=`. Lejos de los puntos aparece la posición del cursor,
con ≈. Para leer más de cerca, aumente la cantidad de puntos. La lectura también funciona en el modo clase, en el proyector, y no sale en el papel ni en la imagen. En 3D no hay lectura.

Haga clic en el botón **Gráfico** (o `Ctrl+G`) y luego donde quiera ponerlo. En "Editar el gráfico", escriba una línea por opción (el
archivo `.mcl` guarda estas palabras en portugués, y así se abre en cualquier idioma):

```
variable: R_2
desde: 1 [kΩ]
hasta: 10 [kΩ]
curva: V_e * R_2 / (R_1 + R_2)
unidad_x: kΩ
```

Puede haber varias líneas `curva:`, puntos sueltos (`punto: 4,7 [kΩ]; 3,84 [V]`), `título:` y escala logarítmica
(`escala_x: log`). El gráfico usa las fórmulas que están arriba, como cualquier cálculo de la hoja.

**Leyenda:** escriba `nombre:` justo debajo de la `curva:` o del `punto:` (o rellene "nombre en la leyenda" en el panel). Con un
nombre o más, aparece un cuadro de leyenda dentro del gráfico, en la esquina que menos tapa la curva:

```
curva: V_e * R_2 / (R_1 + R_2)
nombre: tensión de salida
```

**Otros tipos de trazo** (pueden estar juntos en el mismo gráfico, y la leyenda vale para todos):

| Tipo | Cómo escribirlo | Qué dibuja |
|---|---|---|
| Paramétrico | `curva: (cos(t); sin(t))` con `variable: t`, `desde` y `hasta` | el punto (x(t); y(t)) para cada t |
| Polar | `polar: 1 + cos(θ)` | el radio r(θ) en una vuelta completa, con la misma escala en los dos ejes |
| Por vectores | `puntos: vx; vy` | los puntos de los vectores o rangos `vx` y `vy`, sueltos; con `trazo:`, unidos |

- `variable: x` sin `desde` ni `hasta` usa el rango `x` definido arriba.
- En las líneas del gráfico, el número pegado a un nombre multiplica (`2π`, `3x`), y `1/2x` sigue la convención común: es
  `(1/2)·x`, no `1/(2x)`. Para dividir por `2x`, escriba `1/(2x)`.
- En el polar, el ángulo sin unidad cuenta en grados (la unidad de ángulo de la hoja), pero **con π cuenta en radianes**:
  `desde: 0` y `hasta: 2 * π` dan la vuelta completa, y `hasta: 180` da media vuelta. Con la unidad escrita (`90°`, `[rad]`),
  vale la unidad escrita.
- En las líneas del gráfico, el número pegado a un nombre multiplica: `hasta: 2π` es `hasta: 2 * π`, y `curva: 3x` es
  `curva: 3 * x`. Con un espacio en medio (`2 x`), no vale; `2e3` sigue siendo 2000. En las fórmulas de la hoja, escriba el
  `*`.
- **Misma escala en los dos ejes:** es la primera casilla del panel, justo debajo del título. En el polar y en la curva paramétrica ya
  viene activada, y el círculo sale redondo. En los demás gráficos, actívela si la necesita (`misma_escala: sí`; `no` la desactiva). Con x mín.,
  x máx., y mín. o y máx. escritos, mandan los límites.
- En el panel, cada trazo tiene su tipo, y "Agregar" pone un trazo nuevo del tipo elegido, ya listo para calcular.

Durante la edición, el panel del gráfico cambia los ejes (título, etiquetas, límites, escala, cuadrícula) y, de cada curva, el color, el
trazo, el grosor y el marcador. Escribe las mismas líneas que usted escribiría (`x_max: 5`, `color: rojo`,
`trazo: discontinuo`...), y una línea de estilo vale para la curva que está justo arriba. El panel se abre en un cuadro justo debajo
del gráfico, por encima de lo que viene después: editar no cambia el tamaño de la región, y nada baja a la otra página.

### Gráfico 3D

Una superficie `z(x; y)` en malla, coloreada por la altura, con la barra de colores al lado. En el panel, elija
"superficie z(x; y)" en "Agregar" (o en el tipo de un trazo), o escriba:

```
superficie: x^2 + y^2
variable: x
desde: -2 [m]
hasta: 2 [m]
variable_y: y
desde_y: -2 [m]
hasta_y: 2 [m]
malla: 41
```

- `malla:` es la cantidad de puntos en cada dirección (de 2 a 80; 31 si falta), o `malla: 41; 21` para dos números.
- `unidad_z:` y `etiqueta_z:` valen para la altura, como `unidad_x` y `etiqueta_x` en 2D.
- **Curva 3D:** `curva3d: (cos(t); sin(t); t)`, con `variable_t: t`, `desde_t` y `hasta_t` (en un gráfico solo con curvas 3D,
  `variable`, `desde` y `hasta`). `color:` y `nombre:` justo debajo, como en 2D.
- **Girar:** durante la edición (doble clic en el gráfico), arrastre el dibujo con el ratón. Hacia los lados, gira alrededor del
  eje z; hacia arriba y hacia abajo, cambia la altura de la mirada. El ángulo queda en la línea `vista: azimut; elevación` y se guarda
  en el archivo; el panel tiene los dos números y el botón "Vista de fábrica".
- **Cortar la altura:** `z_min: 0` y `z_max: 4` (o "z mín." y "z máx." en el panel) cortan la superficie y las curvas 3D
  a esa altura; cada uno vale por separado. El corte pasa recto por el medio de las caras.
- **Cortar los lados:** `x_min`, `x_max`, `y_min` e `y_max` (o "x mín.", "x máx.", "y mín." e "y máx." en el panel)
  cortan de la misma manera en los lados, y los ejes x e y llegan hasta ellos. La malla sigue de `desde` a `hasta`: un límite fuera
  del dominio solo deja espacio vacío. La altura automática cuenta la malla entera; para una barra de colores ajustada, escriba
  `z_max`.
- **Escala logarítmica:** `escala_z: log` (y `escala_x: log`, `escala_y: log`), o "Escala x, y, z" en el panel. En un
  eje log, todos los valores tienen que ser mayores que cero; si no lo son, el gráfico dice dónde (por ejemplo, que la superficie en
  (0; 0) da z = 0). Un `x_min`, `y_min` o `z_min` mayor que cero corta lo que queda por debajo en su eje.
- **Leyenda:** con `nombre:` justo debajo de la superficie o de la curva 3D, aparece el mismo cuadro de leyenda del 2D, en la
  esquina que menos tapa el dibujo.
- El 3D no se mezcla con curvas 2D en el mismo gráfico. En la pantalla, en el PDF y en la copia como imagen sale igual, en la vista
  guardada.

## Texto e imagen

- **Texto:** haga clic en el botón Texto (o `Ctrl+T`) y luego donde quiera ponerlo. Al escribir, aparece una barra pequeña encima del texto:
  negrita, cursiva, subrayado, títulos de nivel 1, 2 y 3, párrafo, lista con viñetas, lista numerada,
  alineación (izquierda, centro, derecha, justificada), color, tamaño y fuente. Dentro del texto, `Ctrl+B` es negrita,
  `Ctrl+I` es cursiva y `Ctrl+U` es subrayado (dentro de la fórmula, `Ctrl+U` sigue siendo la unidad). El formato va
  en el archivo y sale en el PDF y en la copia como imagen. Lo que se pega de otro programa entra solo con estos formatos.
  Un `*` solo, sin otro que lo cierre, es simplemente el asterisco: aparece en la pantalla, en el PDF y en la imagen.
- **Fórmula en el texto:** en medio del párrafo, el último botón de la barra pequeña (o `Ctrl+Shift+F`) abre una fórmula
  pequeña con el editor de siempre, en un cuadro justo debajo. `Enter` (o un clic fuera) la guarda. Para cambiarla, abra el texto con doble clic y
  haga clic en la fórmula; borrar todo lo que hay en el cuadro quita la fórmula. Calcula como las demás y muestra el resultado (`b =` pasa a ser
  `b = 6`); lo que define vale más abajo. El orden es el de la posición del texto: las fórmulas de un texto calculan, en el
  orden en que aparecen, justo después de lo que está arriba y a la izquierda. Sale en 2D en la pantalla, en el PDF y en la imagen, y
  se guarda en la hoja.
- **Imagen:** haga clic en el botón Imagen (o `Ctrl+I`), pegue (`Ctrl+V`) o arrastre el archivo a la página. PNG, JPG o SVG,
  de hasta 5 MB. Arrastre el cuadradito de la esquina para cambiar el tamaño; escriba la leyenda debajo. La imagen va dentro del
  propio archivo `.mcl`, que sigue siendo un solo archivo. El PNG entra con el tamaño que indican sus puntos por pulgada
  (sin ese dato, 96 ppp): una imagen copiada del propio MC Livre vuelve con el tamaño con que salió.

## Secciones

Una sección agrupa varias regiones bajo un título y se puede plegar para que la hoja quede más corta.

- **Crear:** seleccione las regiones con un clic, `Ctrl+clic` o un rectángulo. En la Profesional, use **Insertar → Crear sección**.
  En la Clásica, use **Insertar → Sección (de las regiones seleccionadas)**. La sección incluye también las regiones que están a la misma altura.
  Sin selección, el comando crea una sección vacía en el punto de inserción.
- **Título:** haga doble clic en la línea de la sección y escriba; `Enter` termina.
- **Plegar y abrir:** haga clic en la flecha. Cerrada, la sección queda en una sola línea, y lo que viene debajo sube; abierta de nuevo,
  lo de abajo baja.
- **Los cálculos siguen:** lo que está dentro de una sección cerrada sigue calculando, y las fórmulas de abajo usan las
  variables que hay dentro. El orden de los cálculos es el de siempre, de arriba hacia abajo, contando el contenido en la posición de la sección.
- **Mover:** arrastre la línea de la sección; todo lo de dentro va con ella. Una región creada o soltada dentro de la sección
  abierta pasa a formar parte de ella; si la arrastra fuera, sale.
- **Borrar, copiar y pegar** la sección se lleva lo que está dentro.
- **Bloquear:** con la sección (o algo de dentro) seleccionada, Insertar → Bloquear o desbloquear la sección. Bloqueada, lo que
  está dentro no se puede editar, mover ni borrar, y aparece un candado en la línea. La sección sigue abriéndose, cerrándose y
  cambiando de lugar.
- **PDF e impresión:** en Archivo → Configurar página, "Secciones en el PDF y en la impresión": como están en la pantalla, todas
  abiertas o todas cerradas. La pantalla no cambia.
- `Ctrl+Z` deshace cada una de estas acciones de una vez.

## Campos para que el alumno los rellene

- **Marcar un campo:** seleccione una definición, como `m := 2 [kg]`, y use Insertar → Campo para el alumno. El alumno escribe el valor, o lo elige en una lista.
  Marque Dejar en blanco para el alumno para quitar la respuesta de usted.
- En un campo solo se puede editar el valor. Para cambiar el nombre o la unidad, abra el mismo cuadro y use Dejar de ser campo.
- **Lista de opciones:** cada opción tiene un nombre, un valor y una unidad. El alumno elige acero o aluminio, y el cálculo usa el valor ligado al nombre, que aparece al lado.
- **Bloquear el resto:** Insertar → Bloquear todo, menos los campos. La hoja pasa a aceptar solo los campos, y sigue así cuando se abre de nuevo el archivo. Una franja en la parte
  de arriba avisa y tiene el botón Desbloquear. `Enter` va al campo siguiente.
- **El bloqueo no es seguridad para un examen.** Evita cambios sin querer. No hay contraseña: cualquiera lo desbloquea con el mismo botón, y el archivo es un texto que se puede
  leer en otro programa. No deje la respuesta escrita en la hoja que va a la clase.
- Un campo en blanco no vale cero, ni el valor que estaba más arriba: lo que depende de él muestra que falta rellenarlo.
- Si la unidad ya está en la fórmula, queda fuera de la casilla y el alumno escribe solo el número. Sin unidad en la fórmula, el alumno escribe también la unidad.

## Mensajes en el PDF y en la impresión

En Archivo → Configurar página, "Mensajes en el PDF y en la impresión" elige qué sellos y avisos de los cálculos van al papel:

- **Todos:** como en la pantalla. Es la opción de fábrica.
- **Solo los importantes:** desaparecen el sello "verificado" y los avisos que solo informan, como el de la temperatura convertida a
  kelvin. Se quedan los errores, "no verificado" y "no concluyente".
- **Ninguno:** el papel sale limpio. Si hay un error, un aviso importante o un resultado no verificado, el programa dice cuántos van a
  salir sin marca y le deja cancelar.

La pantalla siempre muestra todo, y los cálculos no cambian. La elección queda en el archivo y vale también para el PDF que pide el agente de
IA, que recibe la cantidad de marcas que no aparecen. La copia como imagen no cambia.

## Números complejos

- `i` y `j` son la unidad imaginaria: `z := 3 + 4i`. Si define una variable `i` o `j`, vale la suya.
- Los cálculos que antes daban "no es un número real" ahora dan el número complejo: `sqrt(-4) = 2i`.
- Forma polar con `∠`: `5 ∠ 30°`. Funciones: `Re`, `Im`, `arg` (también `ang`), `conj`, `abs` (el módulo), `polar(r; θ)`
  y `rect(z)`. `polar(z)` y `rect(z)` son una **forma de mostrar**: por fuera de la fórmula, eligen la forma del resultado
  (`polar(z) =` muestra `5∠53,13°`); el valor es el mismo, y en medio de un cálculo no cambian nada.
- Las unidades funcionan: un fasor de tensión `V := 10 [V] ∠ 30°` sigue en voltios (la unidad va en el módulo; el ángulo es solo un
  número).
- En Fórmula → Decimales y notación (Clásica) o Calcular → Decimales y notación (Profesional),
  elija la forma **rectangular** (`3 + 4i`, la de fábrica) o
  la **polar** (`5∠53,13°`), y el ángulo en grados o radianes. Vale para la región o para la hoja.
- `=` y `≠` (y `≡`) comparan números complejos, también dentro de `if`: `if(z ≡ 3 + 4i; 1; 0)`. `<`, `>`, `≤`, `≥`,
  `round` y `floor` no aceptan números complejos y dan un aviso claro.

## Vectores y matrices

- **Crear:** `Ctrl+M` (o Fórmula → Matriz, o la paleta) abre un cuadro pequeño: elija filas y columnas y la matriz
  aparece con las casillas vacías. Para una fila o columna más, o para quitar una, use el botón derecho dentro de la matriz o las
  teclas de la tabla "Teclas dentro de la fórmula".
- Al escribir, `;` separa las columnas y `|` separa las filas: `A := [1; 2 | 3; 4]`. Un vector columna es
  `[1 | 2 | 3]`.
- **Índice**, empezando en 1: escriba el nombre y `[`: `v[2]`, `A[2; 1]`. `v[3] := 5` cambia un elemento (el vector crece
  con ceros si hace falta).
- **Operaciones:** `+` y `−`; `·` es el producto de matrices, de un número por una matriz, o el producto escalar de dos vectores;
  `×` es el producto vectorial (vectores de 3); `A^T` es la traspuesta; `A^-1` es la inversa.
- **Funciones:** `det`, `trace`, `rank`, `norm`, `rows`, `cols`, `identity(n)`, `matrix(m; n; f)` (elemento ij
  igual a f(i; j)), `augment` (lado a lado), `stack` (uno encima de otro), `submatrix(M; l1; l2; c1; c2)`,
  `eigenvals`, `transpose` e `inverse`.
- Cada elemento puede tener su propia unidad. Los tamaños que no concuerdan (sumar 2×3 con 3×2) dan un aviso que dice los
  tamaños.
- Las funciones de número actúan elemento por elemento: `sin([0 | π/2])` da `[0 | 1]`.

## Rangos y tabla

- `x := 0..10` va de 1 en 1. Para otro paso, escriba el segundo valor: `x := 0; 0,5..10` va de medio en medio.
- También funciona con una función suya: `f(x) := x^2 + 1`, `x := 1..5` y `f(x) =` muestran la tabla con las columnas de `x` y de `f(x)`.
- Un cálculo con el rango vale para cada valor: `y := x^2` y después `y =` muestran una **tabla**, con la columna de `x` y la
  de `y`. La pantalla muestra 50 filas; el resto está en "mostrar todo", y la elección se guarda en la hoja. En el PDF y en la
  impresión, una tabla que pasa del final de la página continúa al principio de la siguiente, con los títulos de las columnas
  otra vez.
- `max`, `min`, `hypot`, `gcd` y `lcm` con un rango y otro valor también dan un resultado para cada valor: con `x := -1..3`, `max(0; x) =` muestra 0, 0, 1, 2 y 3.
  Con el rango solo, `max(x)` es el mayor de todos. Con un vector, es siempre un solo número: `max(0; [3 | 7 | 5]) =` da 7.
- Con unidad, el paso es obligatorio: `t := 0 [s]; 0,1 [s]..1 [s]`.
- Σ y Π aceptan rangos y vectores: `sum(i; 1..10; i^2) = 385`, y `sum(v)` suma los elementos.
- Hasta 100 000 valores.

## Tabla de Excel o archivo CSV

- Copie las celdas en la planilla de cálculo, haga clic en un lugar vacío de la hoja y pulse `Ctrl+V`. Se abre el cuadro Tabla de datos con la lectura.
  Para un archivo, use Insertar → Tabla de datos y el botón Abrir archivo CSV o Excel. En un .xlsx, elija la planilla y, si quiere,
  el rango de celdas, como B3:D20. Nada sale del ordenador.
- Cada columna se convierte en un vector, con el nombre y la unidad tomados del título: `Tiempo (s)` da el vector Tiempo en segundos. Cambie los dos allí
  mismo, o elija Una sola matriz. Desmarque la columna que no vaya a usar.
- **El programa no adivina números.** Si `1.234` puede ser 1234 o 1,234, y nada en la tabla dice cuál, pregunta. Si otra celda
  resuelve la duda, dice cuál fue.
- Una celda vacía, un texto, una fecha, un porcentaje o un error de la planilla no se convierten en número: el cuadro dice la fila. Marque Omitir las filas para
  dejar fuera la fila entera.
- Una columna guarda cerca de 1000 números cortos. Por encima de eso, elija un tramo en Filas de… hasta….
- En la hoja, una columna con más de ocho valores aparece resumida. El botón de al lado (`96 filas más`) abre la lista. El cálculo usa siempre todos los valores.
- **Ajustar una curva:** con dos columnas o más, elija recta, parábola o exponencial en el propio cuadro, y cuál es x y cuál es y. Entran en la hoja los coeficientes,
  el R², la función ajustada y el gráfico con los puntos. Son fórmulas comunes: se pueden cambiar, y la función se puede usar en otro cálculo. Si los puntos no bastan o el
  modelo no sirve, el cuadro dice por qué.
- **Archivo `.xlsx`:** entra una planilla cada vez, solo las celdas. La fórmula entra con el último resultado que guardó el archivo, y las macros nunca se ejecutan. La fecha y la hora quedan fuera.
  El porcentaje entra con el valor guardado: 5% es 0,05. Las filas y columnas ocultas entran. El cuadro avisa en cada caso.
- El archivo puede tener hasta 5 MB, y la planilla, hasta 50 columnas y 100 000 filas. Las planillas con contraseña, `.xls`, `.xlsb` y `.ods` no se abren: guárdelas como `.xlsx`.
- Excel copia lo que muestra la celda. Si muestra 2,3 y guarda 2,3456, aumente los decimales en la planilla antes de copiar.

## Más o menos e infinito

- `±`, del menú, da los dos valores: `x := (-b ± sqrt(b^2 - 4·a·c)) / (2·a)` muestra "x = 2 y x = −3". Los cálculos
  siguientes con ese `x` también dan dos valores.
- `∞` (tecla `oo`) sirve como límite del Σ, del Π, de la integral y del lim: `sum(n; 1; ∞; 1/n^2) = 1,6449…` (π²/6), y la
  integral de `e^(-x)` de 0 a ∞ da 1. Fuera de un límite, `∞` da un aviso.
- En la serie hasta `∞`, MC suma los primeros términos y prueba que el resto es despreciable. Cuando no logra probarlo, el valor sale con aviso.

## Sistemas y raíces

| Cálculo | Resultado | Qué es |
|---|---|---|
| `linsolve([2; 1 \| 1; 3]; [3 \| 5])` | `[0,8 \| 1,4]` | la x de A·x = b, exacta |
| `solve([x + y = 3 \| x - y = 1]; [x \| y]; [0 \| 0])` | `[2 \| 1]` | sistema numérico: ecuaciones, incógnitas y valores iniciales |
| `roots(x^2 - 5·x + 6; x)` | `[2 \| 3]` | raíces del polinomio, reales y complejas |

En `solve` con vectores, cada incógnita sale en la unidad de su valor inicial.

## Estadística

Todas reciben un vector (o un rango):

| Función | Qué es |
|---|---|
| `mean`, `median`, `mode` | media, valor central y el que más se repite (en caso de empate, el menor) |
| `total`, `min`, `max` | suma, menor y mayor elemento |
| `stdev` y `stdevp` | desviación estándar de la muestra (n − 1) y de la población (n) |
| `var` y `varp` | varianza de la muestra y de la población |
| `quartile(v; q)` y `percentile(v; p)` | cuartil de 0 a 4 y percentil de 0 a 1 (o en %), con interpolación lineal |
| `correl(x; y)` | r de Pearson |
| `linfit(x; y)` | `[pendiente \| ordenada \| r²]` de la recta y = a·x + b |
| `quadfit(x; y)` | `[a \| b \| c \| R²]` de la parábola y = a·x² + b·x + c, con 3 valores diferentes de x o más |
| `expfit(x; y)` | `[A \| k \| R²]` de la exponencial y = A·e^(k·x), con toda y mayor que cero |

El ajuste es el de mínimos cuadrados. En la exponencial se hace sobre ln(y), como en las planillas de cálculo, y el R² mide esa recta. Con la cantidad mínima de puntos
la curva pasa por todos, y R² = 1 no quiere decir que el modelo sea bueno. Cada coeficiente sale con su unidad; tome uno de ellos con el índice, como en
`linfit([0 | 1 | 2]; [1 | 3 | 5])_[1] = 2`.

Ejemplo: `mean([1 | 2 | 3 | 4]) = 2,5` y `stdev([1 | 2 | 3 | 4]) = 1,29…`.

## Resultado simbólico (→)

- Use `=` para pedir el número. Para pedir la expresión, use la flecha `→` con `Ctrl+.` o por el menú
  Fórmula → Resultado simbólico (→) en la Clásica y Calcular → Resultado simbólico (→) en la Profesional.
  Por ejemplo,
  `(a + b)^2 →` queda como está, y `expand((a + b)^2) →` da `a² + 2·a·b + b²`.
- Cuando la fórmula solo vale en algunos casos, la condición sale al lado: `integral(exp(-b·x); x; 0; ∞) →` da `1/b`, si `b > 0`. Con demasiados casos, la línea pide el valor de las letras.
- La fórmula guardada (`f(b) := ... →`) lleva consigo la condición, y `f(2) =` hace el cálculo escrito con el número. Copiar la fórmula a mano a otra línea pierde la condición.
- Un nombre definido arriba entra con su valor; un nombre sin definición queda como letra. Las unidades entran como símbolos. Solo `isolate` es
  diferente: en él todas las letras quedan como letras. Con `m := 2` arriba, `m·a →` da `2·a`, e `isolate(F = m·a; a) →` da `a = F/m`.
- Funciones: `simplify`, `expand`, `factor`, `derivative(expresión; x)` (o d/dx), `integral(expresión; x)` (o ∫
  sin límites) y `lim(expresión; x; a)` (o lim con x → a debajo; `a` puede ser ∞). `lim` también funciona con `=`.
- En una definición, la flecha va al final: `f(x) := x^2·sin(x) →` guarda y muestra la forma.
- La respuesta usa los nombres de función de la pantalla: `derivative(x·sin(x); x) →` responde con `sin`.
- La flecha da fracciones exactas: `2,5·x →` da `5x/2`. Para verla en decimal (`2,5x`), elija "decimal" en Resultado
  simbólico, en el cuadro Decimales y notación de la región.
- Funciona con vectores y matrices, elemento por elemento.

### Despejar una letra

`isolate(ecuación; letra) →` muestra la fórmula con la letra sola de un lado y la condición para que valga:

| Usted escribe | El programa muestra |
|---|---|
| `isolate(F = m·a; a) →` | `a = F/m`, si `m ≠ 0` |
| `isolate(x^2 = a; x) →` | `x = √a` o `x = −√a`, si `a ≥ 0` |
| `isolate(a·x^2 + b·x + c = 0; x) →` | las dos raíces, si `a ≠ 0` y `b² − 4ac ≥ 0` |
| `isolate(sin(x) = c; x) →` | las dos familias de ángulos, con `n` entero, si `−1 ≤ c ≤ 1` |

- Está en Despejar una letra, al lado de Resolver, en el menú y en la paleta. El igual de la ecuación es el `=` común.
- Para el número, guarde la fórmula y pida con `=`: `r := isolate(F = m·a; a)` y `r =` usan los valores y las unidades de la hoja.
- Si un valor de la hoja no cumple la condición, como `m := 0`, aparece un aviso al lado de la fórmula.
- Todas las letras son números reales. Cuando la condición se cumple, las soluciones mostradas son todas. Fuera de ella, la fórmula no dice nada: en
  `a·x² + b·x + c = 0` con `a = 0`, por ejemplo, la ecuación es otra.
- La fórmula vale para letras reales. Si una letra tiene un valor complejo en la hoja, la fórmula aparece con la condición `real` al lado, y el `=` se rechaza.
- La condición acompaña a la fórmula guardada: con `f(a) := isolate(sqrt(x) = a; x)`, `f(-2) =` se rechaza, porque la ecuación no tiene solución.
- La condición es la de las matemáticas, y la física puede exigir más. En el péndulo, `isolate(T = 2·π·sqrt(L/g); g) →` da `g = 4π²L/T²`, si `T > 0` y
  `L ≠ 0`. El programa no sabe que `L` es una longitud; quien usa la fórmula sabe que `L > 0`.
- La letra puede aparecer en más de un lugar, si la ecuación es de 1.er o de 2.º grado en ella. Una ecuación de 3.er grado con letras queda
  fuera: use `solve`, que da el número a partir de un valor inicial.
- Cada cálculo tiene un límite de tiempo; si lo pasa, aparece "el cálculo tardó demasiado" y los cálculos de abajo siguen.

**Dos o tres letras de un sistema lineal.** Ponga las ecuaciones en un vector y las letras en otro:

| Usted escribe | El programa muestra |
|---|---|
| `isolate([x + y = S \| x - y = D]; [x \| y]) →` | `x = (D + S)/2` e `y = (S − D)/2` |
| `isolate([a·x + b·y = m \| c·x + d·y = n]; [x \| y]) →` | `x = (d·m − b·n)/(a·d − b·c)` e `y = (a·n − c·m)/(a·d − b·c)`, si `a·d ≠ b·c` |

- La condición es la del determinante: si vale cero, el sistema no tiene solución o tiene infinitas. Cuando es cero para cualquier valor, el programa lo dice y no responde.
- Antes de mostrarla, el programa pone la respuesta de nuevo en cada ecuación y comprueba que se cumple.
- Solo vale para sistemas lineales en las letras pedidas. `x·y`, `x²`, `1/x` y `sin(x)` se rechazan: use `solve`, con los valores iniciales. Los coeficientes pueden ser cualquier cálculo con otras letras.
- `r := isolate([x + y = S | x - y = D]; [x | y])` guarda los valores en un vector: `r_[1] =` es `x`, y `r_[2] =` es `y`, cada uno en su unidad.
- Con cuatro letras o más, la respuesta deja de caber en la hoja: use `linsolve`, que da los números.

## Cómo aparecen los números

- En los resultados, el separador de miles entra a partir de 1000: `1 234,5`. Vale en la hoja, en la tabla, en el gráfico, en el PDF y en la imagen. Lo que usted escribe queda como lo escribió.
- El signo sigue el idioma: `1 234,5` en español y ruso, `1.234,5` en portugués, y `1,234.5` en inglés y chino. En **Ver → Números** se elige coma o punto decimal, y se activa o desactiva el separador de miles.
- Con punto decimal, los argumentos de una función se separan con coma: `round(2.675, 2)`.
- Al copiar un resultado, el número va sin el separador de miles. Al escribir, `1.000` solo se sigue rechazando, porque puede ser mil o uno: escriba `1000` o `1,000`.
- Con punto decimal, la coma separa valores. Por eso `max(1,000, 2)` y `[999,999, 2]`, con la coma pegada a tres cifras, se rechazan: escriba `1000` para mil, o `1, 000`, con espacio, para dos valores.
- Una fórmula copiada en MC Livre y pegada en él lleva el número correcto, aunque cambie el idioma entre medias. Un texto copiado de otro programa no dice en qué notación se escribió: compruébelo antes de pegar.
- Los mensajes que enseñan qué escribir, y el texto hecho por `text(x; decimales)`, salen sin el separador de miles.
- El archivo es el mismo con cualquier elección, y el cálculo también.

## Texto como valor

- Entre comillas (tecla `"`): `t := "acero 1020"`.
- Funciones: `concat(a; b)`, `length(t)`, `upper(t)`, `lower(t)`, `replace(t; de; a)`,
  `text(x; decimales)` (de número a texto, con la unidad: `text(2,5 [m]; 2)` da "2,50 m", con el signo decimal del idioma de la pantalla) y `number(t)` (de texto a
  número: `number("4,7 [kΩ]")` da 4,7 kΩ).
- En `if`, compare textos con `==` (o `≡`) y `<>`: `if(t == "acero 1020"; 1; 0)`.

## Encabezado y pie de página

En Archivo → Configurar página:

- El encabezado y el pie de página tienen tres partes cada uno: izquierda, centro y derecha. Una sola casilla los activa y los desactiva.
- Campos que se rellenan solos: `{titulo}`, `{arquivo}`, `{data}`, `{pagina}`, `{paginas}` y `{autor}`. El autor es
  un campo de la hoja, que empieza vacío y usted rellena; el programa nunca adivina quién es.
- El texto acepta negrita, cursiva, subrayado, color y tamaño, como el texto de la hoja.
- Un logotipo pequeño (PNG, JPG o SVG), a la izquierda, en el centro o a la derecha.
- "Primera página diferente": la portada puede tener otro encabezado y otro pie, o ninguno.
- De fábrica: el título a la izquierda y la fecha a la derecha en el encabezado, "página X de Y" en el centro del pie.
- Aparecen en la pantalla (en una franja gris clara en el margen), en el PDF, en la impresión y en la imagen de la página entera, y se
  guardan en el archivo. La copia de regiones seleccionadas sale sin ellos.

También se puede editar en la propia página:

- Haga doble clic en el encabezado o en el pie: las tres partes se pueden editar allí mismo, con la barra pequeña de
  formato (negrita, cursiva, subrayado, color, tamaño y fuente) y el botón "Insertar campo" (título, fecha, "página X
  de Y", autor, archivo y, en el encabezado, el logotipo). `Esc`, `Enter` o un clic fuera terminan; un `Ctrl+Z` deshace
  toda la edición.
- Con "Primera página diferente", la edición vale para la página donde hizo clic: en la primera, cambia el de la portada; en las
  demás, el de las demás.
- "Quitar encabezado" y "Quitar pie de página" (durante la edición o con el botón derecho) quitan cada uno por separado; `Ctrl+Z` lo
  recupera.
- El botón derecho en el encabezado o en el pie abre: Editar, Quitar y Configurar página.
- Donde no hay encabezado ni pie, al pasar el ratón aparece "haga doble clic para poner un encabezado" (o "un pie de
  página"). La indicación es solo de la pantalla: no sale en el PDF ni en la impresión.
- Archivo → Configurar página muestra siempre lo mismo que la página.

## Límites conocidos de la versión 1.1

Aquí está lo que MC Livre 1.1 todavía no hace, o hace con aviso. Casi todo tiene una salida sencilla, al lado. Las derivadas, las integrales, los límites y los métodos numéricos siguen mejorando: en un cálculo difícil, el programa puede tardar, avisar que no verificó o rechazarlo. Cuando avise, compruébelo por otro camino.

### Unidades al escribir

En `f(x):=x/2 [m]`, si la unidad quedó debajo de la fracción, `f(6)` da 3 1/m sin aviso. La dimensión del argumento todavía no se conoce al definir la función. Para obtener 3 m, escriba `f(x):=(x/2) [m]`.

Al escribir una unidad entre corchetes, Tab sale por la derecha. Fuera de los corchetes, mire la sugerencia antes de usar Tab. El mismo comienzo puede indicar una variable, una función, una constante o una unidad. Para pedir una unidad sin ambigüedad, use corchetes. El símbolo conserva mayúsculas y minúsculas. Para newton por metro, use el signo de multiplicación entre N y m. Para elegir otra opción de la lista, use la flecha y confirme con Enter o haga clic en la opción. En una tabla, compruebe la unidad de cada columna antes de insertar los datos. Si el título trae solo la tasa, rellene la unidad sugerida. Con `Q [m³/ano]`, la unidad ya queda indicada.

En un cálculo con °F, el aviso de conversión a kelvin puede mencionar °C por error. Por ejemplo, al multiplicar 77 °F por 2, MC convierte 77 °F en 298,15 K y da 596,3 K. El nombre de la escala en el aviso es incorrecto.

Tab conserva las mayúsculas y minúsculas de los símbolos. Entradas como 5 kpa, 5 kw, 3 Kg y 3 KN se pueden rechazar. Use la flecha para elegir kPa, kW, kg o kN en la lista y confirme con Enter.

En una hoja nueva, espere a que aparezca el cursor antes de aceptar una sugerencia con Tab. Si termina de escribir antes de que la fórmula reciba el foco, una entrada sin corchetes puede convertirse en texto. Para evitarlo, escriba la unidad entre corchetes. En un índice, use el corchete de cierre antes de pedir el resultado. Después de deshacer o rehacer, mire dónde está el cursor antes de escribir el signo igual.

Los símbolos `hPa`, `ppm` y `mca` no se reconocen en esta versión. Para la presión, use pascal. Un hectopascal equivale a 100 Pa. Un metro de columna de agua convencional equivale a 9 806,65 Pa. Para una razón en partes por millón, indique la magnitud y use la fracción correspondiente.

Al rellenar una función con varios argumentos, cierre cada unidad con el corchete antes de pasar al argumento siguiente. Para salir de una fracción, use la flecha derecha. Tab puede seleccionar un grupo, y la tecla siguiente puede sustituirlo. Al escribir la notación científica y una unidad, use los corchetes para evitar que la línea se convierta en texto.

Si la hoja contiene mLodo o Patm, escribir 3*mL o 3*Pa y pulsar Tab puede insertar la unidad en lugar de la variable. Al escribir 3 min, Tab puede elegir la función min. Para usar un nombre de la hoja, siga escribiendo o elija la variable en la lista. Para minutos, escriba 3 [min].

### Cálculos que pueden superar el plazo

La expresión `tan(0,7)^21,72/(tan(0,7)^21,72 + 1,84)` puede superar el plazo. La versión 1.0.0 respondía 0,01289889767. Si bastan las cifras mostradas, calcule primero la potencia, que vale aproximadamente 0,02404411428, y use ese número en el numerador y en el denominador.

La suma `sin(31,5°) + sin(151,5°) + sin(271,5°)` también puede llegar al plazo. Vale cero, porque los tres ángulos están separados 120°. Use la parte imaginaria de la suma de los fasores, `Im(polar(1;31,5°)+polar(1;151,5°)+polar(1;271,5°))`.

### Temperatura y diferencia de temperatura

Una temperatura de 20 °C está 293,15 °C por encima del cero absoluto. Si pide la temperatura en Δ°C, MC conserva esa lectura y avisa. Para conocer la diferencia respecto de 0 °C, reste primero la temperatura de referencia. En Fahrenheit, use la referencia en °F y pida la diferencia en Δ°F.

### Cálculos con una integral dentro de otra

La integral de una función definida por otra integral puede agotar el plazo. Cuando ocurra, sustituya la llamada a la función por la expresión correspondiente antes de integrar. Para restar un número de cada elemento de un vector también hay que escribir la operación elemento por elemento.

### Resto de la división con un divisor muy grande

**El número puede salir mal sin aviso.** En `mod(a; b)`, si `a` es irracional y `b` es mucho mayor que `|a|`, la pérdida de cifras ya puede afectar a una comparación con un divisor de 13 cifras. En `mod(-sin(1); 10^30) - 10^30 =` sale `-0,8414707184`. Lo correcto es `-0,8414709848`. Como `-b < a < 0` en este ejemplo, el resto es `b + a`. Calcule directamente `-sin(1) =`. Con el racional `-7/3` en lugar de `-sin(1)`, el cálculo con `mod` dio el valor correcto.

### Parte imaginaria que debería ser cero

Para el fasor 38,3 ∠ 16°, escriba `z := polar(38,3; 16°)`. En ese caso, el cálculo `z^2/exp(2*j*arg(z)) =` da `1466,89 + 2,465190329e-32j`. Los ángulos se cancelan y el resultado es real. Use entonces `Re(z^2/exp(2*j*arg(z))) =` para obtener `1466,89`. Descarte la parte imaginaria solo si sabe que debe ser cero.

### Comprobación de matrices complejas 3×3

En dos sistemas, `x := linsolve(A; b)` dio la solución correcta. Al comprobar con `A*x =`, el programa rechazó un cálculo y mostró un resto imaginario del orden de `10^-115` en el otro. El producto `A*A^-1 =` también se puede rechazar. Mire `x =` para ver la solución. Para comprobar el sistema, verifique las partes real e imaginaria en otro cálculo independiente.

### Integral con muchas oscilaciones

El programa rechaza `integral(sin(377*x)^2; x; 0; 1,57) =` por falta de convergencia. Divida el intervalo en `x = 1` y sume los resultados de 0 a 1 y de 1 a 1,57. La suma da `0,7846253331`. Si necesita solo un período del seno al cuadrado, use el intervalo de 0 a `π/377`. La integral en ese intervalo da `0,004166568506`.

### Orden en hojas antiguas

En hojas antiguas, dos regiones fuera de la cuadrícula con los bordes superiores a exactamente 2,5 mm de distancia podían tratarse como si estuvieran en la misma línea a ciertas alturas. En la versión 1.1 quedan en líneas distintas, como prevé el formato. Si una variable se redefinió cerca de un cálculo, compruebe el valor al volver a abrir la hoja.

### Cancelar con el motor suspendido en Windows

Si todos los procesos del motor se suspenden a la fuerza en Windows, el botón Cancelar puede no terminar la espera. En la prueba de suspensión, la hoja conservó las líneas escritas, volvió a calcular sola en unos 123 segundos y mostró los resultados correctos. El equipo no observó el aviso de plazo en esa prueba. Espere a que se recupere antes de repetir los cálculos.

### Integrales

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| La integral triple pasa del tiempo con `=` | `integral(integral(integral(x*y*z; x; 0; 1); y; 0; 1); z; 0; 1) =` | Use la flecha: con `→`, sale 1/8 en cerca de 1 segundo |
| La segunda derivada con `=` se rechaza cuando hay valor absoluto o `if` | `derivative(derivative(abs(x)^3; x; x); x; 1) =` | Escriba la rama que vale en el punto: `derivative(derivative(x^3; x; x); x; 1) =` da 6 |
| La segunda derivada de una exponencial dentro de otra, lejos del origen, se rechaza con `=` | `derivative(derivative(exp(exp(x)); x; x); x; 50) =`; la correcta tiene cerca de 10^21 cifras | Use la flecha sin el punto: `derivative(derivative(exp(exp(x)); x; x); x) →` da la derivada con letras |
| La derivada de una integral con `floor`, `mod`, `round` y similares se rechaza, incluso lejos del salto | `derivative(integral(mod(t; 1); t; 0; x); x; 2,3)` | El valor es el de la propia función en el punto: `mod(2,3; 1)` |
| La derivada de una integral que tiene otra integral dentro pasa del tiempo con `=` | `V(x) := 15 - integral(3; s; 0; x)`, `M(x) := integral(V(s); s; 0; x)` y `derivative(M(x); x; 2) =` | El valor es el de la función de dentro en el punto: `V(2) =` da 9 |
| Una onda cuadrada en un período entero, con `=`, se rechaza: lo correcto es 0 | `integral(sign(sin(x)); x; 0; 2*π) =` | Use la flecha con `sign`: sale 0 |
| Algunas integrales dobles se rechazan con `=`: con valor absoluto o hasta infinito. Con raíz cuadrada, pueden tardar unos 20 segundos | `integral(integral(abs(x - y); x; 0; 1); y; 0; 1) =` | Use la flecha: sale 1/3 |
| La integral doble de una función de la hoja con unidad en el coeficiente tarda unos 25 segundos y, en un ordenador ocupado, puede pasar del tiempo | con `q(x; y) := 5 [kN/m^4]*x*y`, `integral(integral(q(x; y); y; 0 [m]; 2 [m]); x; 0 [m]; 3 [m]) =` | Escriba la expresión directamente en la integral, en lugar de `q(x; y)`: sale en 1 a 2 segundos |
| Un cálculo mayor con una integral o derivada dentro sale con "no verificado" cuando tiene una potencia no entera por fuera o un ángulo en grados, incluso con el valor correcto | `integral(x; x; 0; 2)^0,5 =` da 1,414213562, e `integral(x; x; 0; 2)*3 [°] =` da 0,1047197551, los dos con el aviso | Verifique la integral en una línea aparte. Para la raíz cuadrada, `sqrt(integral(x; x; 0; 2)) =` da el mismo valor con el sello verificado |
| El sumatorio y el productorio de elementos de un vector no van con la flecha | con `v := [1 \| 2 \| 3]`, `sum(k; 1; 3; v_[k]) →` se rechaza | Use el `=`: `sum(k; 1; 3; v_[k]) =` da 6 |
| La integral del módulo de un número complejo se rechaza con `=` | `integral(abs(1+i*x)^2; x; 0; 3) =` | Use la flecha: sale 12. O escriba el módulo sin la i: `integral(1+x^2; x; 0; 3) =` |
| El seno rectificado, en muchos ciclos o a alta frecuencia, se rechaza con `=` | `integral(abs(sin(377*x)); x; 0; 1) =` | Use la flecha: sale 241/377 - cos(377)/377. O integre medio ciclo y multiplique |
| La flecha no resuelve el valor absoluto de un seno por otra función | `integral(abs(sin(x))*exp(-x); x; 0; 10) →` | Use `=` |
| Hasta infinito, la función que oscila sin parar no se confirma con `=` | `integral(sin(x)/x; x; 0; ∞) =` | Use la flecha: sale π/2 |
| La función crece demasiado deprisa en un extremo | `integral(x^(-0,9); x; 0; 1) =` | Guarde la primitiva y reste: `F(x) := x^0,1/0,1` y `F(1)-F(0) =` da 10 |

### Comparar y redondear

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| El resultado coincide con un número exacto en todas las cifras verificadas, pero no hay prueba. La respuesta sale como igual, con aviso | `integral(floor(x); x; 0; 5) == 10 =` da 1 y avisa | Nada: el aviso solo dice que falta la prueba |
| Dos valores casi iguales, sin prueba de que sean iguales o diferentes: la línea lo rechaza | `integral(sqrt(1 - x^2); x; -1; 1) == π/2 =` responde "No fue posible confirmar el valor con precisión" | Redondee antes de comparar: `round(x; 10) == round(y; 10)` |

### Sumas

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| Con la tasa mensual sacada de la anual, la suma de las cuotas a valor presente menos el valor financiado no responde a partir de 11 cuotas: pasa del tiempo o se rechaza | `i := (1 + 12%)^(1/12) - 1` y `sum(k; 1; 12; PMT/(1 + i)^k) - 1000` | Pida solo la suma, que da 1000, o el saldo final: `1000*(1 + i)^12 - PMT*((1 + i)^12 - 1)/i` da 0 |
| `0^0` no tiene valor, ni en el primer término de una serie de potencias | con `x := 0`, `sum(k; 0; 3; x^k)` | Escriba el primer término aparte: `1 + sum(k; 1; 3; x^k)` |

### Números muy grandes

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| Un entero con decenas de millones de cifras pasa del tiempo | `3^(10^8) =` | Trabaje con el logaritmo: `10^8*log(3) =` da 47712125,47: el número tiene 47712126 cifras |
| En el gráfico, el punto por encima de 1,8·10³⁰⁸ queda fuera, con aviso. En la fórmula, el número sale bien | `curva: exp(1000*x)` de 0 a 1 | Cambie la unidad o el rango, o dibuje el logaritmo: `1000*x` |

### Temperatura y rotación

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| Sumar o multiplicar temperaturas pasa el cálculo a kelvin, y el resultado no vuelve solo a °C | `Tm := (T1 + T2)/2` y `Tm = [°C]` | Pida `Tm - 0 [°C] = [Δ°C]`: con 80 °C y 20 °C, da 50 |
| El rango en °C o °F se rechaza | `T := 10 [°C]; 20 [°C]..50 [°C]` | Haga el rango en kelvin: `T := (283,15; 293,15..323,15) [K]`. O un rango sin unidad, `x := 10; 20..50`, con `(x + 273,15) [K]` en el cálculo |
| La flecha no calcula con una temperatura en °C o °F escrita en la propia línea | `20 [°C] + 5 [K] →` | Use `=`, que da 25 °C. O guarde la temperatura en un nombre: `T := 20 [°C]` y `T + 5 [K] →`, que sale en kelvin |
| Una temperatura escrita en kelvin no sale en °C: el programa no sabe si 300 K es temperatura o diferencia, y pide K o Δ°C | `T := 300 [K]` y `T = [°C]` | Pida `T - 0 [°C] = [Δ°C]`: da 26,85, que es la temperatura en °C |
| El programa no sabe si un cálculo es velocidad angular o frecuencia. Pedido en Hz, `2*π*f` o una raíz sin número delante sale con el número de rad/s, y con un aviso | `f := 60 [Hz]`, `ω := 2*π*f` y `ω = [Hz]` da 377, con el aviso | Pida `ω = [rad/s]`. Para la frecuencia, divida por 2π: `ω/(2*π) = [Hz]` da 60 |
| No existe la unidad rpm, porque `2·π·n` contaría dos veces el 2π | `n := 1750 [rpm]` | Escriba `ω := (1750*2*π/60) [rad/s]` o `f := (1750/60) [Hz]` |

### Escritura

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| La integral, la derivada, la suma con límite y el factorial no aceptan un rango en el límite, en el punto o en el argumento, con `=` | con `x := 1..3`, `integral(t; t; 0; x) =` y `x! =` | Use la flecha: `integral(t; t; 0; x) →` da 1/2, 2 y 9/2, con el aviso de que el `=` no lo verificó. La suma y el producto con el rango en el límite no van con la flecha: póngalos dentro de un `if`, como `if(x > 0; sum(k; 1; x; k); 0) =` |
| `solve` no acepta un rango en la ecuación | con `x := 1..3`, `solve(t^2 = x; t; 1) =` | Póngalo dentro de un `if`: `if(x > 0; solve(t^2 = x; t; 1); 0) =`, o haga el gráfico |
| El gráfico solo dibuja donde todo el cálculo es real. El `=` acepta números complejos en medio | `ln(-1)*0 =` da 0, y la curva de `ln(x)*0` no aparece con x negativo | Dibuje solo la parte donde existe el logaritmo, o escriba otra expresión para el resto |
| Un punto solo, seguido de tres cifras, se rechaza, porque puede ser separador de miles o decimal | `1.000` | Escriba `1000` (mil) o `1,000` (uno) |
| Una línea que empieza con `not` y un espacio se convierte en texto | `not a^2 > 5 =` | Ponga los paréntesis: `not(a^2 > 5) =` |
| En una sección, después de arrastrar una región lejos dentro de ella, cerrarla, poner otra al lado y abrirla, el orden que se ve puede no ser el del cálculo | La región de fuera aparece entre dos de la sección y se calcula después de ellas | Mueva la región debajo de la sección, o dentro de ella, y compruebe el resultado |
| Dos números con un espacio entre ellos, escritos en la fórmula, se rechazan: el espacio no separa los miles y no multiplica | `5/1 000=` y `2 3=` | Escriba `5/1000=`, o ponga el signo: `2*3=` |
| El número con otro factor pegado, en el exponente o debajo de la fracción, tiene dos lecturas: con el `=` escrito directamente, la línea lo rechaza y recuerda la flecha | `x^2y=` | Para x²·y, pulse la tecla `→` del teclado después del 2. Para el exponente entero, escriba `x^(2y)=` |
| Una tecla que no llegó a la fórmula en una versión anterior no se puede recuperar al abrir el archivo | Al cancelar una matriz entre las cifras de `a:=12`, podía quedar `a:=1` | Compare la definición con el dato original, corríjala y compruebe los cálculos que usan ese nombre |
| La tecla `Tab` puede sacar el foco del editor cuando no hay otro campo en la fórmula | Al salir de la última casilla, el foco puede pasar a un botón | Para salir de un exponente y continuar en la fórmula, use la flecha derecha |
| El aviso de cálculo atrapado no se guarda en el archivo: después de guardar, cerrar y abrir de nuevo, la línea aparece sin él. El cálculo sigue siendo el que está dibujado en la línea, con el mismo resultado | con `k := 4`, `(k^2+9)/5=` escrito de corrido es k elevado a 2+9, todo dividido por 5, y da 838860,8 | Al ver el aviso, corrija antes de guardar: pulse la tecla `→` del teclado después del 2. En una hoja abierta, compruebe en el dibujo qué está en el exponente, debajo de la fracción y dentro de la raíz |
| El exponente después de la unidad se rechaza, porque tiene dos lecturas | `5 [m]^2` | Escriba `5 [m^2]` o `(5 [m])^2` |
| `root(x; 3)` con letra no sale en la respuesta con la flecha | `derivative(root(x; 3); x) →` | Escriba `x^(1/3)`, o dé el punto: `derivative(root(x; 3); x; 8) →` |
| El texto pegado de un PDF con 10 y una o dos cifras pegadas se rechaza, con las dos lecturas, porque el PDF suele perder el exponente | Pegar `200·109`: puede ser 200 por 10⁹ o 200 por 109 | Escriba una de las dos formas que muestra el mensaje. Con el asterisco, `200*109` es el producto común; la excepción es el número decimal de 1 a 10, como `2,5*102`, que también se rechaza |
| El negativo de la planilla, entre paréntesis, solo se reconoce solo o antes de más y de menos. Seguido de multiplicación, división, potencia o unidad, vale como positivo | Pegar `(120,00)/2` da 60 | Escriba el signo: `-120,00/2` |
| Después de un signo de cálculo, el número entre paréntesis es el de las matemáticas, y no el negativo de la planilla | Pegar `50 - (120,00)` da −70, y `20 + (120,00)` da 140 | Escriba el signo dentro: `20 + (-120,00)` |
| La flecha no resuelve `max` ni `min` entre un nombre con unidad y un número con otra escritura de la unidad: devuelve la propia expresión | con `F := 10 [N]`, `max(F; 2 [kN]) →` | Use `=`: `max(F; 2 [kN]) =` |
| Las columnas separadas por coma, sin título y con `%` o unidad al final de la línea, entran como una sola columna, con aviso | `795,50%` y `743,42%` se convierten en 795,50 y 743,42, en %; podían ser 795 y 50% | Ponga el título con la unidad y quite el `%` de las celdas: `Lote,Humedad (%)` y `795,50` dan dos columnas |
| En el campo del alumno sin unidad en la fórmula, el alumno escribe la suya. Después de guardar y volver a abrir, esa unidad forma parte de la fórmula, y en el campo solo cambia el número | El alumno escribió `250 [g]`, guardó y quería `250 [kg]` | Escriba el valor en la unidad que está allí: con `[g]`, 250 kg son 250000. O desbloquee la hoja, seleccione la definición, use Insertar → Campo para el alumno → Dejar de ser campo y escriba la definición de nuevo |
| Los autovalores que difieren en menos de una parte en 10¹⁶ pueden salir fuera de orden | la matriz con 1 + 10⁻²⁰, 1 y 1 − 10⁻²⁰ en la diagonal | Los valores son correctos; solo el orden puede cambiar |
| Los autovalores de una matriz 5×5 o mayor con determinante cero se rechazan con `=` | `A := [2;-1;0;0;-1\|-1;2;-1;0;0\|0;-1;2;-1;0\|0;0;-1;2;-1\|-1;0;0;-1;2]` y `eigenvals(A) =` | Use la flecha: `eigenvals(A) →` da los cinco. El cero sale como un número cercano a 10⁻⁴⁰ |
| Una función sin paréntesis con un número pegado se rechaza, y el mensaje muestra las dos lecturas | `cos 2x` | Escriba `cos(2x)` o `cos(2)·x` |

### Idioma de la pantalla

| Qué ocurre | Ejemplo | Qué hacer |
|---|---|---|
| En inglés y en chino, con punto decimal, MC rechaza una coma ambigua en una matriz | `[1,200.50]` puede indicar un número o dos | Para un número, escriba `1200.50` sin separador de miles. Para dos, ponga un espacio después de la coma, como en `[1, 200.50]` |
| Los accesos directos del menú Inicio quedan en portugués en la 1.1, también con la pantalla en otro idioma | `Desinstalar o MC Livre` (Desinstalar MC Livre) | El programa es el mismo; el idioma de la pantalla se elige en Ver → Idioma |

### Tiempo

Cada cálculo dispone de hasta 35 segundos, y la hoja entera, de hasta 90. Una integral o derivada dispone de hasta 25 segundos de procesador. En un ordenador lento u ocupado, un cálculo que suele responder puede pasar del tiempo: calcule de nuevo con menos programas abiertos.
El proceso que calcula usa como máximo 1 GB de memoria. Si un cálculo pide más, se detiene y la línea avisa, sin bloquear el ordenador.

### Agente de IA

El uso de MC Livre por un agente de IA es experimental en la 1.1. Compruebe en la hoja lo que escriba el agente.
