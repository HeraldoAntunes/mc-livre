<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
<p align="center"><img src="docs/img/icone.svg" alt="" width="120"></p>

<h1 align="center">MC Livre <img src="docs/img/bandeira-brasil.svg" alt="Brasil" title="Hecho en Brasil" width="20" height="14"></h1>

<div align="center">

[Português](README.md) · [English](README.en.md) · **Español** · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)

</div>

<p align="center"><b>Memoria de cálculo libre y sin conexión: una hoja que calcula sola, de arriba abajo.</b><br>
Escriba las fórmulas en notación matemática, con unidades, y vea los resultados al instante. Números complejos, matrices,
sistemas, gráficos 2D y 3D, PDF y copia como imagen. Libre, gratuito y sin internet.</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/v/release/HeraldoAntunes/mc-livre?include_prereleases&label=versi%C3%B3n" alt="Versión"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licencia-MIT-blue" alt="Licencia MIT"></a>
  <a href="https://doi.org/10.5281/zenodo.25613766"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25613766.svg" alt="DOI"></a>
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/downloads/HeraldoAntunes/mc-livre/total?label=descargas" alt="Descargas"></a>
  <br>
  <a href="#sistemas"><img src="https://img.shields.io/badge/probado%20en-Windows%2011-0078D6" alt="Probado en Windows 11"></a>
  <a href="#sistemas"><img src="https://img.shields.io/badge/hecho%20para-Windows%2010%20y%2011-0078D6" alt="Hecho para Windows 10 y 11"></a>
  <img src="https://img.shields.io/badge/internet-no%20necesita-2b8a3e" alt="No necesita internet">
  <a href="docs/MCP.md"><img src="https://img.shields.io/badge/agentes-MCP-6f42c1" alt="Agentes: MCP"></a>
  <br>
  <img src="https://img.shields.io/badge/hecho%20en-Python-3572A5?logo=python&logoColor=white" alt="Hecho en Python">
  <img src="https://img.shields.io/badge/hecho%20en-TypeScript-3178C6?logo=typescript&logoColor=white" alt="Hecho en TypeScript">
  <img src="https://img.shields.io/badge/hecho%20en-Rust-dea584?logo=rust&logoColor=black" alt="Hecho en Rust">
  <a href="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml"><img src="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml/badge.svg" alt="Pruebas"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/HeraldoAntunes/mc-livre"><img src="https://api.scorecard.dev/projects/github.com/HeraldoAntunes/mc-livre/badge" alt="OpenSSF Scorecard"></a>
</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><b>⬇ Descargar MC Livre</b></a>
  &nbsp;·&nbsp; <a href="docs/GUIA-DE-USO.es.md">Guía de uso</a>
  &nbsp;·&nbsp; <a href="#programas-livres-programas-libres-">Programas Livres</a>
</p>

<p align="center"><img src="docs/img/es/capa.png" alt="MC Livre: hoja con la vibración de una placa de acero, la fórmula de la frecuencia, el resultado de 239,9 Hz y la superficie 3D en colores de la placa" width="820"></p>

<p align="center">
  <a href="#qué-archivo-descargar">Descargar</a> · <a href="#cómo-es">Cómo es</a> · <a href="#funcionalidades">Funcionalidades</a> ·
  <a href="#atajos-de-teclado">Atajos</a> · <a href="#preguntas-frecuentes">Preguntas</a> ·
  <a href="#pruebas">Pruebas</a> · <a href="#privacidad">Privacidad</a> · <a href="#programas-livres-programas-libres-">Programas Livres</a>
</p>

### ¿Qué archivo descargar?

**MC Livre 1.1.0** para Windows. Para saber qué versión tiene instalada, abra **Ayuda → Acerca de**.

| Para qué | Descargar |
|---|---|
| **Instalar en el equipo (Windows)** | [**Instalar-MCLivre-1.1.0.zip**](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/Instalar-MCLivre-1.1.0.zip) |
| Usar sin instalar (versión portátil, para memoria USB) | [MCLivre-1.1.0-portatil.zip](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/MCLivre-1.1.0-portatil.zip) |

- **Gratis y libre:** licencia [MIT](LICENSE). Úselo, cópielo, instálelo en todos los equipos que quiera y
  distribúyalo, manteniendo el aviso de licencia.
- **Sin internet, sin cuenta, sin anuncios:** los cálculos se hacen en su equipo.

> **Aviso:** proyecto independiente, ofrecido en el estado en que se encuentra, **sin garantía de ningún tipo**.
> Verifique los resultados antes de usarlos en un proyecto real. MC Livre no tiene relación con otros programas de
> memoria de cálculo; las marcas citadas pertenecen a sus dueños.

> **Idioma:** desde la versión 1.1, el idioma del programa se elige en **Ver → Idioma**: portugués o inglés. El español,
> el chino simplificado y el ruso son **experimentales**: se tradujeron con IA y sin revisión de un hablante nativo. Los
> cálculos y el archivo son los mismos en cualquier idioma. La versión 1.0.0 está solo en portugués. Las fórmulas de esta
> página usan los nombres de funciones en portugués (`sen`, `se`, `derivada`), coma decimal y `;` entre argumentos, como en
> `round(2,675; 2)`; en la pantalla en español, los nombres son los del inglés (`sin`, `if`, `derivative`).

## Instalar

1. Descargue **Instalar-MCLivre-1.1.0.zip** y extraiga el zip completo (botón derecho, **Extraer todo**). El programa
   necesita la carpeta `mc-motor`, que viene a su lado; el archivo `LEIA-ME.txt` del zip repite estos pasos (en
   portugués).
2. Abra **Instalar-MCLivre-1.1.0.exe**. Le pregunta si desea instalar:
   - **Sí** (Sim): instala solo para su cuenta (no pide administrador), crea el acceso directo **MC Livre** en el menú
     Inicio y en el Escritorio, y aparece en Aplicaciones instaladas, desde donde se desinstala;
   - **No** (Não): solo abre el programa desde ahí mismo, sin instalar (útil para una memoria USB).
3. Si Windows avisa que el editor es desconocido, haga clic en **Más información** y en **Ejecutar de todas formas**: el
   programa no tiene firma digital de pago.

Desinstalar no borra ninguna memoria de cálculo.

### Verificar el archivo descargado

Cada versión trae el archivo `SHA256SUMS.txt`. En PowerShell, `Get-FileHash .\Instalar-MCLivre-1.1.0.zip` muestra el
SHA-256, que debe ser igual al de la línea del archivo.

## Novedades de la versión 1.1

La versión anterior es la 1.0.0. **Si la usa, actualice:** en algunos casos podía dar un número equivocado sin avisar. La
lista de lo que conviene revisar en las hojas antiguas está en las [notas de la versión](CHANGELOG.md) (en portugués).

En la 1.1, la unidad `[ano]` (año) vale 365 días exactos: `1600 [mm/ano] = [mm/d]` da 4,383561644 mm por día. Se escribe
`[ano]` en los cinco idiomas. El programa también avisa cuando una unidad queda junto al número del denominador y el numerador no tiene unidad: para
calcular 10 m/s, escriba `(36/3,6) [m/s]` o use la flecha derecha después de `36/3,6`.

## Cómo es

| Circuito RLC: matriz y autovalores | Viga: integrales, reacciones y momento |
|---|---|
| ![Hoja de MC Livre con un circuito RLC en serie conectado a 12 V: datos con unidades, matriz del circuito, autovalores complejos y la tensión en el capacitor para tres resistencias, con los picos marcados](docs/img/es/folha-rlc.png) | ![Hoja de MC Livre con una viga de carga triangular: dos integrales verificadas, sistema con matriz inversa, reacciones de 12 y 24 kN y el momento flector para tres cargas, con los máximos marcados](docs/img/es/folha-viga.png) |

| Memoria de cálculo con unidades y conversiones | Gráfico 3D |
|---|---|
| ![Memoria de cálculo sintética de una viga biapoyada: carga en kN/m, momento máximo en kN·m y tensión de flexión en MPa](docs/img/memorial-unidades.png) | ![Superficie de presión p(x; y) en una placa, con escala de colores y ejes con unidades](docs/img/grafico-3d.png) |
| **Números complejos y matrices** | **Sección plegada, encabezado y gráfico** |
| ![Fasor en forma polar, impedancia compleja y sistema de mallas resuelto con la matriz inversa](docs/img/matriz-complexos.png) | ![Circuito RC con la sección de datos plegada, encabezado de la primera página y gráfico de la carga del capacitor](docs/img/secao-cabecalho.png) |

Las hojas de demostración se dibujaron con el código de dibujo del programa, con los textos traducidos, y las pantallas
se capturaron en el programa. Las cuatro imágenes de la segunda tabla muestran la interfaz en portugués. Todas las hojas
son sintéticas, hechas para la demostración.
Las hojas de la portada, del circuito y de la viga están en [docs/exemplos](docs/exemplos): descargue el `.mcl` y ábralo
en el programa.

## Funcionalidades

- **Hoja libre:** fórmulas, textos, imágenes y gráficos en cualquier lugar de la página; el cálculo va de arriba abajo,
  y una variable se puede redefinir más abajo.
- **Notación matemática 2D** al escribir: fracciones, potencias, raíces, subíndices, sumatorias, matrices y letras
  griegas, con paleta de funciones y autocompletado.
- **Unidades** en todos los cálculos, con conversión en el resultado (`σ = [MPa]`) y aviso cuando las unidades no
  coinciden.
- **Funciones listas para usar** (trigonométricas, logaritmos, redondeo, estadística, texto, lógica), números complejos
  (rectangular y polar), vectores y matrices, sistemas y raíces, derivada, integral, límites y el resultado simbólico.
- **Mostrar la sustitución:** la línea con los valores en lugar de las variables, para revisar el cálculo.
- **Gráficos** 2D (funciones, paramétricos, polares, puntos) y 3D (superficies y curvas), con unidades en los ejes.
- **Tabla de datos:** pegue las celdas de Excel o abra una hoja de cálculo `.xlsx` o un CSV, y ajuste una recta, una parábola o una exponencial, con el
  gráfico de los puntos. Un número de lectura dudosa se convierte en pregunta.
- **Campos para el alumno:** el alumno completa un valor o elige de una lista, y el resto de la hoja queda protegido
  contra cambios accidentales. No es seguridad para exámenes.
- **Secciones plegables**, que también se pueden bloquear, y encabezado y pie de página editables en la propia página,
  con campos (título, fecha, página X de Y, autor) y logotipo.
- **PDF** de la memoria de cálculo y **copia como imagen** (300 o 600 ppp) para pegar en Word o en otro programa.
- **Nunca perder trabajo:** copia de recuperación continua; si la ventana se cierra por un fallo, la memoria de cálculo
  vuelve al abrir.
- **Agente de IA (opcional, desactivado de fábrica):** mediante el protocolo MCP, un agente puede leer, calcular y crear
  memorias de cálculo en una carpeta elegida, por niveles de permiso. Detalles en [docs/MCP.md](docs/MCP.md) (en portugués).
- **Archivo `.mcl` en texto simple**, fácil de guardar y comparar. Formato en [docs/FORMATO.md](docs/FORMATO.md) (en
  portugués).

## Cómo usar

1. Haga clic en la hoja y escriba: `R := 10 [kΩ]` define; `I = ` pregunta el valor; `/` hace la fracción y `^` la potencia.
2. Para ver el resultado en otra unidad, escríbala después del igual: `I = [mA]`.
3. `Ctrl+G` crea un gráfico, `Ctrl+T` un texto; `Ctrl+Shift+E` exporta el PDF.
4. Guarde con `Ctrl+S`: la memoria de cálculo se convierte en un archivo `.mcl`.

El paso a paso completo está en la [guía de uso](docs/GUIA-DE-USO.es.md).
La guía también se abre dentro del programa (`F1`), en portugués o en inglés, según el idioma de la interfaz.

## Cómo MC calcula derivadas e integrales, y lo que no promete

Para verificar una derivada o una integral, MC hace el cálculo de nuevo por otro camino y lo compara con el valor que va
a mostrar. No todas las expresiones permiten esta verificación.

- **Verificado** (Conferido) significa que MC demostró que el número mostrado es correcto.
- **⚠ No verificado** (Não conferido) acompaña a un número que MC no garantiza. Divida el intervalo en los puntos de
  cambio o verifique a mano.
- **No concluyente** (Inconclusivo) indica que MC no encontró un número confiable. El cálculo numérico tiene un plazo de
  25 segundos. Si MC demuestra que la derivada no existe, informa ese motivo.

**Lo que garantiza el sello de verificado**

- **El número mostrado es correcto en todas las cifras que aparecen.** MC encierra el valor verdadero entre dos números y
  solo da el sello cuando ambos, escritos con los decimales de la pantalla, son el mismo número que usted ve. Si usted
  cambia los decimales, vuelve a verificar.
- **La verificación cubre todo el intervalo.** Un pulso estrecho o una división por cero puede impedir la prueba. Una esquina no siempre impide el sello: la integral de |x| de −1 a 2, por ejemplo, da 2,5 y recibe el sello.
- **En la respuesta simbólica** (`derivada(x^3·sen(x); x) →`), la igualdad se demuestra por álgebra y se comprueba con
  números. Vale donde existen los dos lados.

El sello aparece cuando se pide una derivada en un punto, una integral definida o su respuesta simbólica, con `+`, `−`,
`·`, `/`, potencia de exponente numérico, raíz, `sen`, `cos`, `tg`, `exp`, `ln`, `π` y `e`. Ejemplos:
`integral(sen(x); x; 0; π) =` da 2, `integral(e^(-x^2); x; 0; 2) =` da 0,8820813908 y
`derivada(x^3·sen(x); x; 2) =` da 7,58239443.
La derivada en un punto y la integral definida también valen con unidades, con nombres y con funciones de la hoja:
`integral(q(x); x; 0; L) = [kN]`. Los valores que usted dio a los nombres se toman tal como están; el sello verifica el
cálculo hecho con ellos.

**Lo que el sello no garantiza**

- Que la fórmula sea la de su problema. MC verifica el cálculo, y no la elección de la ecuación, de los datos o de las
  unidades.
- Que el cálculo sin sello esté mal. "No verificado" quiere decir que MC no tiene cómo demostrarlo.

El aviso puede aparecer en cálculos con `se`, valor absoluto, `max` o `min`, límites infinitos, temperaturas en °C o °F, nombres definidos sin sello y cálculos que incluyen una derivada o una integral. Las oscilaciones rápidas, los valores intermedios por encima de 10⁹ o el fin del plazo de verificación también pueden impedir la prueba. Mire el sello en cada resultado: de 0 a 1, la integral de `ln(x)` recibe el sello, y la de `x·ln(x)` da −0,25 con el aviso.

**Qué hacer cuando aparece “no verificado”**

1. Divida la integral en los puntos donde la función cambia, como el inicio y el fin de un pulso o los puntos del `se`.
2. Verifique con un cálculo a mano o con un caso conocido.
3. Registre en la memoria de cálculo cómo se verificó el valor.

**Por qué MC es así**

Una memoria de cálculo sirve para que alguien confíe en el resultado. Un número equivocado que parece correcto es peor
que un aviso. El sello muestra cuándo puede confiar en el cálculo y cuándo necesita revisarlo.
La responsabilidad técnica por la memoria de cálculo sigue siendo de quien la firma.

## Cómo interpretar el gráfico

En el gráfico de una función, MC verifica el dominio con las definiciones de la hoja. Por ejemplo,
si `a := 1/2`, las ramas de `1/(x^2-a^2)` quedan separadas en −0,5 y 0,5. La curva de
`x/(x^2+10^(-26))` pasa por el origen porque el denominador es siempre positivo.
En las curvas paramétricas y polares, MC verifica las expresiones en el parámetro. En los vectores,
conserva el orden de los puntos. Una escala logarítmica solo admite valores positivos en su eje.

En un gráfico real, el argumento y la base de un logaritmo deben ser positivos. La base
también debe ser diferente de 1. Por ejemplo, en `log(1; x) + x + 1/2`, el primer
término vale cero solo donde el cálculo está permitido. La curva deja fuera x ≤ 0 y x = 1.
La hoja también calcula números complejos. Esa función no amplía el dominio del gráfico.

Una malla finita puede dejar de mostrar una rama estrecha. Aumente el número de puntos o
reduzca el intervalo alrededor del cambio. Cuando MC informa **Continuidad incierta. Solo puntos.**
(Continuidade incerta. Só pontos.), muestra las muestras de esa curva sin unirlas. Divida el intervalo y revise la
expresión.
Un cruce dibujado es una aproximación. Verifique la raíz en una fórmula antes de usarla.

## Sistemas

Hecho para Windows 10 y 11, en una ventana propia con el WebView2 de Windows (ya instalado en ambos). Las pruebas de esta
versión se hicieron en Windows 11, también en máquina virtual; en Windows 10 debería funcionar, pero todavía no se
comprobó en esta versión.

## Pruebas

**Pruebas automáticas.** Con cada cambio en el código público, GitHub ejecuta las pruebas del motor, de la interfaz y de
la ventana. El resultado aparece en el sello **Pruebas**, en la parte superior de esta página, y el historial está en
[Actions](https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml).

**En la preparación de la 1.0.0:**

| Qué se probó | Cómo |
|---|---|
| Motor de cálculo | más de 11 500 pruebas |
| Interfaz y ventana | más de 1000 pruebas |
| Cálculos | más de 36 mil cálculos generados al azar, comparados con el valor correcto, sin ninguno equivocado |
| Escritura | 1002 líneas escritas por simulación en cada uno de los tres estilos de la interfaz, y ensayos con siete distribuciones de teclado |
| Uso real | instalar, escribir, guardar, recuperar después de un fallo, generar PDF, instalar encima y desinstalar, en una máquina virtual con Windows 11 |
| Revisión | 27 rondas de revisión hechas por asistentes de IA distintos de los que ayudaron a escribir el código |

**Lo que no se probó:** Windows 10 y el uso prolongado en clase. Pasar las pruebas no garantiza que no haya errores:
verifique los resultados importantes. Los casos conocidos están en los
[límites de la versión 1.1](docs/LIMITES-CONHECIDOS-1.1.md) (en portugués).

Para ejecutar las pruebas en su equipo, vea [cómo contribuir](.github/CONTRIBUTING.md) (en portugués).

## Atajos de teclado

| Tecla | Acción | Tecla | Acción |
|---|---|---|---|
| `Ctrl+N` / `Ctrl+O` | nuevo / abrir | `Ctrl+S` | guardar |
| `Ctrl+Z` / `Ctrl+Y` | deshacer / rehacer | `Ctrl+F` | buscar |
| `/` / `^` / `_` | fracción / potencia / subíndice (en la fórmula) | `Ctrl+U` | unidad (en la fórmula) |
| `Ctrl+M` | matriz | `Ctrl+.` | resultado simbólico (→) |
| `Ctrl+T` / `Ctrl+G` | texto / gráfico | `Ctrl+Enter` | salto de página |
| `Ctrl+Shift+E` | exportar PDF | `Ctrl+Shift+C` | copiar como imagen |
| `Ctrl+Shift+D` | activar o desactivar el cálculo de la región | `F9` | recalcular |
| `Ctrl+Shift+P` | paleta de funciones | `F1` | guía de uso |

La lista completa está en el programa: **Ayuda → Atajos de teclado** (Ajuda → Atalhos do teclado).

## Preguntas frecuentes

**¿De verdad es gratis?** Sí. Es software libre (licencia MIT): puede usarlo, copiarlo, instalarlo en todos los
equipos que quiera y distribuirlo.

**¿Necesita internet?** No. **Ver si hay una versión nueva** (Ver se há versão nova), en Acerca de, solo abre la página de
descargas en el navegador. WebView2 puede abrir su propia conexión con Microsoft; vea la sección Privacidad.

**¿Dónde quedan mis memorias de cálculo?** Donde usted las guarde: cada una es un archivo `.mcl`. La copia de recuperación
de la memoria abierta queda en `%LOCALAPPDATA%\br.gizlivre.mclivre`. Con el agente de IA activado, la carpeta elegida para
las memorias también recibe la carpeta `.mc-livre` (vea la sección Privacidad).

**¿Los resultados son confiables?** El motor usa SymPy y mpmath, con números exactos mientras sea posible y 30 cifras
después, y cada función tiene casos de referencia de fuentes públicas en las pruebas. Antes de mostrar un valor, MC rehace
el cálculo con más cifras y compara; si no consigue confirmarlo, avisa o no muestra ningún número. Aun así, quien firma el
proyecto debe verificar: el programa se ofrece sin garantía.

**¿Por qué tardó Guardar?** Durante un cálculo lento (hasta 35 s), Guardar, Abrir, Simplificar y el menú IA esperan a que
el cálculo termine. Si usted edita varias veces seguidas durante el cálculo, la hoja puede rehacer cálculos que ya
quedaron atrás antes de mostrar el último. Cancelar responde al instante.

**¿Se pueden abrir archivos de otros programas de cálculo?** No. MC Livre tiene su propio formato (`.mcl`, texto simple) y
no lee ni graba el formato de otros programas.

**El antivirus dio un aviso. ¿Es seguro?** Cada versión se revisa en VirusTotal antes de publicarse, y usted puede
verificar el SHA-256 del archivo descargado. El aviso de "editor desconocido" aparece porque no hay firma digital de pago.
Vea [SECURITY.md](.github/SECURITY.md) (en portugués).

**Encontré un error o tengo una idea.** Abra una [issue](https://github.com/HeraldoAntunes/mc-livre/issues/new/choose)
o use **Ayuda → Informar de un problema** (Ajuda → Relatar problema). Envíe una memoria de cálculo pequeña, hecha solo
para mostrar el problema.

## Tecnologías

- **Interfaz:** Svelte 5 y TypeScript, con MathLive (editor de fórmulas 2D) y MathJax (fórmulas en la copia como imagen).
- **Motor de cálculo:** Python 3.13 embebido oficial, con SymPy y mpmath; gramáticas cerradas, escritas a mano, sin
  `eval`. Se comunica con la ventana por la entrada y la salida estándar, sin puerto de red.
- **Ventana:** Tauri 2 (Rust) y el WebView2 de Windows; el propio ejecutable instala y desinstala, sin administrador.
- **Referencia de estudio e inspiración:** [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz) (MIT).
- **Bibliotecas:** vea [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) (en portugués).

Para entender el código, vea [docs/ARQUITETURA.md](docs/ARQUITETURA.md) (en portugués).

## Privacidad

MC Livre funciona sin internet y no tiene cuenta, anuncios ni recopilación de datos: el programa no envía nada.

MC Livre no se conecta por su cuenta. **Ver si hay una versión nueva**, en Acerca de, abre la página de descargas en su
navegador: el programa no consulta, no descarga y no instala nada. Para actualizar, descargue el zip de instalación e
instale encima; sus memorias de cálculo se conservan.

La ventana usa WebView2, un componente de Microsoft que puede abrir su propia conexión con Microsoft. MC Livre desactiva
sus servicios de red, pero eso no garantiza que no haya tráfico.

Las memorias de cálculo quedan donde usted las guarde. En la carpeta `%LOCALAPPDATA%\br.gizlivre.mclivre` quedan la copia
de recuperación de la memoria abierta, la posición de la ventana y, si usted activa el agente de IA, sus opciones y el
registro de lo que cambió; las preferencias de la interfaz (nivel, paleta, recientes) quedan en el almacenamiento de la
propia ventana. El agente de IA viene desactivado; activado, solo ve la carpeta elegida y se comunica con el programa en el
mismo equipo, sin red.

Con el agente activado, la carpeta elegida para las memorias también guarda, en la subcarpeta `.mc-livre`:
`historico/`, la copia anterior de cada memoria que el agente cambió (hasta 50 copias o 30 días por memoria, nunca la
última), y `agente.log`, el registro de cada acción (hora, herramienta, archivo e identificadores de los bloques, sin el
texto de las fórmulas). Una memoria que el agente borra va a `lixeira/`, en la misma carpeta. Las copias tienen el
contenido de las memorias: si la carpeta se sincroniza (OneDrive, Google Drive y similares), también se sincronizan. Para
borrarlas, cierre MC Livre y borre la carpeta `.mc-livre` (y `lixeira`, si quiere). Lo que el agente lee va al programa de
IA que usted usa, que sigue sus propias reglas.

## Contribuir

Las sugerencias y correcciones son bienvenidas. Vea [CONTRIBUTING.md](.github/CONTRIBUTING.md) y la política de seguridad
en [SECURITY.md](.github/SECURITY.md) (ambos en portugués). Use memorias de cálculo sintéticas para informar de problemas
y no publique datos de clientes ni de obras.

## Cómo citar

Si usa MC Livre en un trabajo, artículo o material didáctico, cite la versión usada. Los datos están en
[CITATION.cff](CITATION.cff); en GitHub, el botón **Cite this repository** genera la referencia lista (APA o BibTeX).
El DOI [10.5281/zenodo.25613766](https://doi.org/10.5281/zenodo.25613766) lleva siempre a la versión más nueva; el de la
1.1.0 es [10.5281/zenodo.25735449](https://doi.org/10.5281/zenodo.25735449), y el de la 1.0.0,
[10.5281/zenodo.25613767](https://doi.org/10.5281/zenodo.25613767).

> Antunes, H. (2026). *MC Livre: memória de cálculo livre* (v1.1.0) [Software]. https://github.com/HeraldoAntunes/mc-livre

## Registro en Brasil

Programa de computadora registrado en el INPI (Instituto Nacional de la Propiedad Industrial de Brasil) con el n.º
**BR 51 2026 013511-7** (registro hecho sobre la versión 1.0.0). El certificado se publicó en la Revista de la Propiedad
Industrial n.º 2921, del 29/12/2026. El registro prueba la autoría y la fecha; el programa sigue siendo libre, bajo la
licencia MIT.

## Licencia y créditos

[MIT](LICENSE) © 2026 Heraldo Antunes. Los componentes de terceros mantienen sus propias licencias, listadas en
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) (en portugués), con los textos completos en [licencas/](licencas/).

**Créditos:** MC Livre tuvo a [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz), de
Engineering Paper LLC, bajo la licencia MIT, como referencia de estudio e inspiración (la idea de la hoja con unidades y la
gramática de las fórmulas). Cómo se usó, y de qué versión, está en
[NOTICE-EngineeringPaper.md](NOTICE-EngineeringPaper.md) (en portugués). El ícono y los dibujos de la interfaz se hicieron
para MC Livre.

**Cómo se hizo:** desarrollado por Heraldo Antunes con el apoyo de asistentes de programación de inteligencia artificial
(Claude, de Anthropic, y Codex, de OpenAI), usados como herramienta. La concepción, las decisiones, la revisión y las pruebas son del autor,
que responde por el programa. La participación y la declaración de uso de IA están en [AUTORES.md](AUTORES.md) (en
portugués).

## Programas Livres (programas libres) <img src="docs/img/bandeira-brasil.svg" alt="Brasil" title="Hecho en Brasil" width="20" height="14">

Programas gratuitos y de código abierto, hechos por un profesor para resolver su propio día a día: dar clase, trabajar con
cálculos y documentos y ocuparse de tareas personales. Cada uno funciona solo, sin internet y sin cuenta.

### Para dar clase

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-livre/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;Livre</b></td><td width="480">Pizarra digital para dar clase con lápiz, toque o ratón</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-livre/releases/latest">Descargar</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-na-tela/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;na&nbsp;Tela</b></td><td width="480">Escribir encima de cualquier programa abierto en el equipo</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-na-tela">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-na-tela/releases/latest">Descargar</a></td></tr>
</table>

### Para ingeniería y cálculo

<table>
<tr><td width="44"><img src="docs/img/icone.png" alt="" width="36"></td><td width="150"><b>MC&nbsp;Livre</b></td><td width="480"><b>Hoja de cálculo de ingeniería: fórmulas con unidades, matrices, gráficos y memoria de cálculo en PDF · usted está aquí</b></td><td width="150"><a href="https://github.com/HeraldoAntunes/mc-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/mc-livre/releases">Probar</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/bancada-livre/main/src/assets/icone.svg" alt="" width="36"></td><td width="150"><b>Bancada&nbsp;Livre</b></td><td width="480">Simulador de lógica digital: compuertas, circuitos integrados 74xx, flip-flops y tabla de verdad</td><td width="150"><a href="https://github.com/HeraldoAntunes/bancada-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/bancada-livre/releases/latest">Descargar</a></td></tr>
</table>

### Utilidades

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/tarja-livre/main/docs/img/icone.svg" alt="" width="36"></td><td width="150"><b>Tarja&nbsp;Livre</b></td><td width="480">Tachar datos personales en PDF, de modo que la tachadura no se pueda quitar</td><td width="150"><a href="https://github.com/HeraldoAntunes/tarja-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/tarja-livre/releases/latest">Descargar</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/amplia/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Amplia</b></td><td width="480">Ampliar imágenes en pósteres para imprimir en hojas A4</td><td width="150"><a href="https://github.com/HeraldoAntunes/amplia">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/amplia/releases">Probar</a></td></tr>
</table>
