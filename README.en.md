<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
<p align="center"><img src="docs/img/icone.svg" alt="" width="120"></p>

<h1 align="center">MC Livre <img src="docs/img/bandeira-brasil.svg" alt="Brazil" title="Made in Brazil" width="20" height="14"></h1>

<div align="center">

[Português](README.md) · **English** · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md)

</div>

<p align="center"><b>Free, offline engineering calculations: a worksheet that calculates by itself, from top to bottom.</b><br>
Write formulas in math notation, with units, and see the results right away. Complex numbers, matrices,
systems of equations, 2D and 3D plots, PDF and copy as image. Free and open source, at no cost, with no internet needed.</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/v/release/HeraldoAntunes/mc-livre?include_prereleases&label=version" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License"></a>
  <a href="https://doi.org/10.5281/zenodo.25613766"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25613766.svg" alt="DOI"></a>
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/downloads/HeraldoAntunes/mc-livre/total?label=downloads" alt="Downloads"></a>
  <br>
  <a href="#systems"><img src="https://img.shields.io/badge/tested%20on-Windows%2011-0078D6" alt="Tested on Windows 11"></a>
  <a href="#systems"><img src="https://img.shields.io/badge/made%20for-Windows%2010%20and%2011-0078D6" alt="Made for Windows 10 and 11"></a>
  <img src="https://img.shields.io/badge/internet-not%20needed-2b8a3e" alt="No internet needed">
  <a href="docs/MCP.md"><img src="https://img.shields.io/badge/agents-MCP-6f42c1" alt="Agents: MCP"></a>
  <br>
  <img src="https://img.shields.io/badge/made%20with-Python-3572A5?logo=python&logoColor=white" alt="Made with Python">
  <img src="https://img.shields.io/badge/made%20with-TypeScript-3178C6?logo=typescript&logoColor=white" alt="Made with TypeScript">
  <img src="https://img.shields.io/badge/made%20with-Rust-dea584?logo=rust&logoColor=black" alt="Made with Rust">
  <a href="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml"><img src="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml/badge.svg" alt="Tests"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/HeraldoAntunes/mc-livre"><img src="https://api.scorecard.dev/projects/github.com/HeraldoAntunes/mc-livre/badge" alt="OpenSSF Scorecard"></a>
</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><b>⬇ Download MC Livre</b></a>
  &nbsp;·&nbsp; <a href="docs/GUIA-DE-USO.en.md">User guide</a>
  &nbsp;·&nbsp; <a href="#programas-livres-free-programs-">Programas Livres</a>
</p>

<p align="center"><img src="docs/img/en/capa.png" alt="MC Livre: worksheet with the vibration of a steel plate, the frequency formula, the result of 239.9 Hz and the colored 3D surface of the plate" width="820"></p>

<p align="center">
  <a href="#which-file-to-download">Download</a> · <a href="#what-it-looks-like">What it looks like</a> · <a href="#features">Features</a> ·
  <a href="#keyboard-shortcuts">Shortcuts</a> · <a href="#frequently-asked-questions">Questions</a> ·
  <a href="#tests">Tests</a> · <a href="#privacy">Privacy</a> · <a href="#programas-livres-free-programs-">Programas Livres</a>
</p>

### Which file to download?

**MC Livre 1.1.0** for Windows. To check your installed version, open **Help → About**.

| What for | Download |
|---|---|
| **Install on your computer (Windows)** | [**Instalar-MCLivre-1.1.0.zip**](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/Instalar-MCLivre-1.1.0.zip) |
| Use without installing (portable version, for a USB drive) | [MCLivre-1.1.0-portatil.zip](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/MCLivre-1.1.0-portatil.zip) |

- **Free of charge and open source:** [MIT](LICENSE) license. Use it, copy it, install it on as many computers as you
  like and share it, as long as you keep the license notice.
- **No internet, no account, no ads:** the calculations are done on your computer.

> **Notice:** independent project, provided as is, **without warranty of any kind**. Check the results before using
> them in a real project. MC Livre is not related to other engineering calculation programs; the trademarks
> mentioned belong to their owners.

> **Language:** from version 1.1, choose the program language in **View → Language**: Portuguese or English. Spanish,
> Simplified Chinese and Russian are **experimental**: translated with AI and not reviewed by a native speaker. The
> calculations and the file are the same in every language. Version 1.0.0 is only in Portuguese, with a decimal comma and
> `;` between arguments: `round(2,675; 2)`. This page shows formulas in the English form: `round(2.675, 2)`.

## Installing

1. Download **Instalar-MCLivre-1.1.0.zip** and extract the whole zip (right-click, **Extract All**). The program
   needs the `mc-motor` folder, which comes next to it; the `LEIA-ME.txt` file in the zip repeats these steps (in
   Portuguese).
2. Open **Instalar-MCLivre-1.1.0.exe**. It asks whether to install:
   - **Yes** (Sim): installs only for your account (does not ask for an administrator), creates the **MC Livre**
     shortcut in the Start menu and on the Desktop, and appears in Installed apps, where you can uninstall it;
   - **No** (Não): just opens the program from where it is, without installing (good for a USB drive).
3. If Windows warns that the publisher is unknown, click **More info** and then **Run anyway**: the program does not
   have a paid digital signature.

Uninstalling does not delete any worksheet.

### Checking the downloaded file

Each version comes with `SHA256SUMS.txt`. In PowerShell, `Get-FileHash .\Instalar-MCLivre-1.1.0.zip` shows the
SHA-256, which must match the one on the line for that file.

## What's new in version 1.1

The previous version is 1.0.0. **If you use it, please update:** in some cases it could give a wrong number without a
warning. What to review in old worksheets is listed in the [release notes](CHANGELOG.md) (in Portuguese).

In 1.1, the unit `[ano]` (year) is exactly 365 days: `1600 [mm/ano] = [mm/d]` gives 4.383561644 mm per day. It is written
`[ano]` in all five languages. The program also warns you when a unit is left next to the number in the denominator and the numerator has no unit: to get
10 m/s, type `(36/3.6) [m/s]` or press the right arrow after `36/3.6`.

## What it looks like

| RLC circuit: matrix and eigenvalues | Beam: integrals, reactions and moment |
|---|---|
| ![MC Livre worksheet with a series RLC circuit connected to 12 V: data with units, circuit matrix, complex eigenvalues and the capacitor voltage for three resistances, with the peaks marked](docs/img/en/folha-rlc.png) | ![MC Livre worksheet with a beam under triangular load: two verified integrals, a system solved with the inverse matrix, reactions of 12 and 24 kN and the bending moment for three loads, with the maximums marked](docs/img/en/folha-viga.png) |

| Worksheet with units and conversions | 3D plot |
|---|---|
| ![Synthetic worksheet of a simply supported beam: load in kN/m, maximum moment in kN·m and bending stress in MPa](docs/img/memorial-unidades.png) | ![Pressure surface p(x, y) on a plate, with a color scale and axes with units](docs/img/grafico-3d.png) |
| **Complex numbers and matrices** | **Collapsed section, header and plot** |
| ![Phasor in polar form, complex impedance and mesh system solved with the inverse matrix](docs/img/matriz-complexos.png) | ![RC circuit with the data section collapsed, first-page header and plot of the capacitor charging](docs/img/secao-cabecalho.png) |

The demonstration worksheets were drawn with the program's own drawing code, with the text translated, and the screens
were captured in the program. The four images in the second table show the interface in Portuguese. All the worksheets
are synthetic, made for the demonstration.
The worksheets for the cover, the circuit and the beam are in [docs/exemplos](docs/exemplos): download the `.mcl` and
open it in the program.

## Features

- **Free-form worksheet:** formulas, text, images and plots anywhere on the page; the calculation goes from top to
  bottom, and a variable can be redefined further down.
- **2D math notation** as you type: fractions, powers, roots, subscripts, summations, matrices and Greek letters, with
  a function palette and autocomplete.
- **Units** in every calculation, with conversion in the result (`σ = [MPa]`) and a warning when the units do not
  match.
- **Built-in functions** (trigonometry, logarithms, rounding, statistics, text, logic), complex numbers (rectangular
  and polar), vectors and matrices, systems and roots, derivative, integral, limits and the symbolic result.
- **Show substitution:** the line with the values in place of the variables, so you can check the calculation.
- **Plots** in 2D (functions, parametric, polar, points) and 3D (surfaces and curves), with units on the axes.
- **Data table:** paste cells from Excel, open an .xlsx or a CSV, and fit a line, a parabola or an exponential, with the plot of
  the points. A number that could be read in two ways becomes a question.
- **Student fields:** the student fills in a value or picks from a list, and the rest of the worksheet is protected
  from accidental changes. This is not exam security.
- **Collapsible sections**, which can also be locked, and a header and footer you can edit on the page itself, with
  fields (title, date, page X of Y, author) and a logo.
- **PDF** of the worksheet and **copy as image** (300 or 600 dpi) to paste into Word or another program.
- **Never lose work:** continuous recovery copy; if the window crashes, the worksheet comes back when you open the
  program.
- **AI agent (optional, off by default):** through the MCP protocol, an agent can read, calculate and create
  worksheets in a folder you choose, with permission levels. Details in [docs/MCP.md](docs/MCP.md) (in Portuguese).
- **Plain text `.mcl` file**, easy to store and compare. Format in [docs/FORMATO.md](docs/FORMATO.md) (in Portuguese).

## How to use it

1. Click on the worksheet and type: `R := 10 [kΩ]` defines; `I = ` asks for the value; `/` makes a fraction and `^` a
   power.
2. To see the result in another unit, write it after the equals sign: `I = [mA]`.
3. `Ctrl+G` creates a plot, `Ctrl+T` a text; `Ctrl+Shift+E` exports the PDF.
4. Save with `Ctrl+S`: the worksheet becomes an `.mcl` file.

The full step-by-step is in the [User guide](docs/GUIA-DE-USO.en.md). It also opens inside the
program (`F1`) when the interface is in English.

## How MC calculates derivatives and integrals, and what it does not promise

To check a derivative or an integral, MC does the calculation again in another way and compares it with the value it is
going to show. Not every expression allows this check.

- **Verified** (Conferido) means that MC proved that the number shown is right.
- **⚠ Not verified** (Não conferido) comes with a number that MC does not guarantee. Split the interval at the points
  of change or check it by hand.
- **Inconclusive** (Inconclusivo) means that MC did not find a reliable number. The numerical calculation has a time
  limit of 25 seconds. If MC proves that the derivative does not exist, it gives that reason.

**What the verified badge guarantees**

- **The number shown is right in every digit that appears.** MC encloses the true value between two numbers and only
  gives the badge when both, written with the decimal places on the screen, are the same number you see. If you change
  the decimal places, it checks again.
- **MC checks the entire interval.** A narrow pulse or a division by zero can prevent verification. A corner can still pass the check: for example, the integral of |x| from −1 to 2 gives 2.5 and gets the verified badge.
- **In the symbolic answer** (`derivative(x^3·sin(x), x) →`), the equality is proved by algebra and checked with
  numbers. It holds where both sides exist.

The badge appears when you ask for a derivative at a point, a definite integral or their symbolic answer, with `+`,
`−`, `·`, `/`, powers with a numeric exponent, roots, `sin`, `cos`, `tan`, `exp`, `ln`, `π` and `e`. Examples:
`integral(sin(x), x, 0, π) =` gives 2, `integral(e^(-x^2), x, 0, 2) =` gives 0.8820813908 and
`derivative(x^3·sin(x), x, 2) =` gives 7.58239443.
The derivative at a point and the definite integral also work with units, with names and with functions from the
worksheet: `integral(q(x), x, 0, L) = [kN]`. The values you gave to the names are taken as they are; the badge checks
the calculation done with them.

**What the badge does not guarantee**

- That the formula is the right one for your problem. MC checks the calculation, not the choice of equation, data or
  units.
- That a calculation without the badge is wrong. "Not verified" means that MC has no way to prove it.

The warning can appear with `if`, absolute values, `max` or `min`, infinite limits, temperatures in °C or °F, names defined without the badge and calculations that include a derivative or integral. Rapid oscillations, intermediate values above 10⁹ or the time limit can also prevent verification. Check the badge on each result: from 0 to 1, the integral of `ln(x)` gets the badge, and that of `x·ln(x)` gives −0.25 with the warning.

**What to do when “not verified” appears**

1. Split the integral at the points where the function changes, such as the start and end of a pulse or the points of
   the `if`.
2. Check it against a hand calculation or a known case.
3. Record in the worksheet how the value was checked.

**Why MC is like this**

An engineering calculation report exists so that someone can trust the result. A wrong number that looks right is worse
than a warning. The badge shows when you can trust the calculation and when you need to look again.
Technical responsibility for the report remains with the person who signs it.

## How to read the plot

In the plot of a function, MC checks the domain using the definitions in the worksheet. For example,
if `a := 1/2`, the branches of `1/(x^2-a^2)` are separated at −0.5 and 0.5. The curve of
`x/(x^2+10^(-26))` passes through the origin because the denominator is always positive.
In parametric and polar curves, MC checks the expressions in the parameter. In vectors,
it keeps the order of the points. A logarithmic scale only accepts positive values on its axis.

In a real plot, the argument and the base of a logarithm must be positive. The base
must also be different from 1. For example, in `log(1, x) + x + 1/2`, the first
term is zero only where the calculation is allowed. The curve leaves out x ≤ 0 and x = 1.
The worksheet also calculates complex numbers. That feature does not extend the domain of the plot.

A finite mesh may fail to show a narrow branch. Increase the number of points or
reduce the interval around the change. When MC reports **Uncertain continuity. Points only.**
(Continuidade incerta. Só pontos.), it shows the samples of that curve without joining them. Split the interval and
check the expression.
A crossing drawn on the plot is an approximation. Verify the root in a formula before using it.

## Systems

Made for Windows 10 and 11, in its own window with the Windows WebView2 (already installed on both). The tests of this
version were done on Windows 11, also in a virtual machine; it should work on Windows 10, but that has not yet been
checked in this version.

## Tests

**Automated tests.** On every change to the public code, GitHub runs the tests of the engine, the interface and the
window. The result appears in the **Tests** badge at the top of this page, and the history is in
[Actions](https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml).

**While preparing 1.0.0:**

| What was tested | How |
|---|---|
| Calculation engine | more than 11,500 tests |
| Interface and window | more than 1,000 tests |
| Calculations | more than 36 thousand randomly generated calculations, compared with the right value, with none wrong |
| Typing | 1,002 lines typed by simulation in each of the three interface styles, and trials on seven keyboard layouts |
| Real use | installing, typing, saving, recovering after a crash, generating a PDF, installing over an older copy and uninstalling, in a virtual machine with Windows 11 |
| Review | 27 rounds of review done by AI assistants separate from the ones that helped write the code |

**What was not tested:** Windows 10 and long-term classroom use. Passing the tests does not guarantee that there are no
errors: check the important results. The known cases are in the
[limits of version 1.1](docs/LIMITES-CONHECIDOS-1.1.md) (in Portuguese; the [User guide](docs/GUIA-DE-USO.en.md) has them in English).

To run the tests on your computer, see [how to contribute](.github/CONTRIBUTING.md) (in Portuguese).

## Keyboard shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| `Ctrl+N` / `Ctrl+O` | new / open | `Ctrl+S` | save |
| `Ctrl+Z` / `Ctrl+Y` | undo / redo | `Ctrl+F` | find |
| `/` / `^` / `_` | fraction / power / subscript (in a formula) | `Ctrl+U` | unit (in a formula) |
| `Ctrl+M` | matrix | `Ctrl+.` | symbolic result (→) |
| `Ctrl+T` / `Ctrl+G` | text / plot | `Ctrl+Enter` | page break |
| `Ctrl+Shift+E` | export PDF | `Ctrl+Shift+C` | copy as image |
| `Ctrl+Shift+D` | turn region calculation on or off | `F9` | recalculate |
| `Ctrl+Shift+P` | function palette | `F1` | user guide |

The full list is in the program: **Help → Keyboard shortcuts** (Ajuda → Atalhos do teclado).

## Frequently asked questions

**Is it really free?** Yes. It is free and open source software (MIT license): you can use it, copy it, install it on as
many computers as you like and share it.

**Does it need the internet?** No. **Check for a new version** (Ver se há versão nova), in About, only opens the
downloads page in the browser. WebView2 may open its own connection to Microsoft; see the Privacy section.

**Where are my worksheets?** Wherever you save them: each worksheet is an `.mcl` file. The recovery copy of the open
worksheet is in `%LOCALAPPDATA%\br.gizlivre.mclivre`. With the AI agent turned on, the folder chosen for the worksheets
also gets the `.mc-livre` folder (see the Privacy section).

**Are the results reliable?** The engine uses SymPy and mpmath, with exact numbers for as long as possible and 30 digits
after that, and each function has reference cases from public sources in the tests. Before showing a value, MC redoes the
calculation with more digits and compares; if it cannot confirm the value, it warns you or shows no number. Even so, the
person who signs the project must check: the program is provided without warranty.

**Why did Save take so long?** During a slow calculation (up to 35 s), Save, Open, Simplify and the AI menu wait for the
calculation to finish. If you edit several times in a row during the calculation, the worksheet may redo calculations
that are already out of date before showing the last one. Cancel responds right away.

**Can it open files from other calculation programs?** No. MC Livre has its own format (`.mcl`, plain text) and does not
read or write the format of other programs.

**My antivirus complained. Is it safe?** Each version is checked on VirusTotal before it is published, and you can check
the SHA-256 of the downloaded file. The "unknown publisher" warning appears because there is no paid digital signature.
See [SECURITY.md](.github/SECURITY.md) (in Portuguese).

**I found an error or have an idea.** Open an [issue](https://github.com/HeraldoAntunes/mc-livre/issues/new/choose)
or use **Help → Report a problem** (Ajuda → Relatar problema). Send a small worksheet, made only to show the problem.

## Technologies

- **Interface:** Svelte 5 and TypeScript, with MathLive (2D formula editor) and MathJax (formulas in copy as image).
- **Calculation engine:** official embedded Python 3.13, with SymPy and mpmath; closed grammars, written by hand,
  without `eval`. It talks to the window through standard input and output, with no network port.
- **Window:** Tauri 2 (Rust) and the Windows WebView2; the executable itself installs and uninstalls, without an
  administrator.
- **Study reference and inspiration:** [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz) (MIT).
- **Libraries:** see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) (in Portuguese).

To understand the code, see [docs/ARQUITETURA.md](docs/ARQUITETURA.md) (in Portuguese).

## Privacy

MC Livre works without the internet and has no account, ads or data collection: the program sends nothing.

MC Livre does not connect on its own. **Check for a new version**, in About, opens the downloads page in your browser:
the program does not look up, download or install anything. To update, download the install zip and install over the
current version; your worksheets stay.

The window uses WebView2, a Microsoft component that may open its own connection to Microsoft. MC Livre turns off its
network services, but that does not guarantee that there is no traffic.

Your worksheets stay wherever you save them. The `%LOCALAPPDATA%\br.gizlivre.mclivre` folder holds the recovery copy of
the open worksheet, the window position and, if you turn on the AI agent, its settings and the record of what it
changed; the interface preferences (level, palette, recent files) are in the window's own storage. The AI agent comes
turned off; when on, it only sees the chosen folder and talks to the program on the same computer, without a network.

With the agent on, the folder chosen for the worksheets also holds, in the `.mc-livre` subfolder:
`historico/`, the previous copy of each worksheet the agent changed (up to 50 copies or 30 days per worksheet, never the
last one), and `agente.log`, the record of each action (time, tool, file and block ids, without the text of the
formulas). A worksheet deleted by the agent goes to `lixeira/`, in the same folder. The copies have the content of the
worksheets: if the folder is synced (OneDrive, Google Drive and the like), they are synced too. To delete them, close MC
Livre and delete the `.mc-livre` folder (and `lixeira`, if you like). What the agent reads goes to the AI program you
use, which follows its own rules.

## Contributing

Suggestions and fixes are welcome. See [CONTRIBUTING.md](.github/CONTRIBUTING.md) and the security policy in
[SECURITY.md](.github/SECURITY.md) (both in Portuguese). Use synthetic worksheets to report problems and do not publish
data from clients or construction projects.

## How to cite

If you use MC Livre in a paper, article or teaching material, cite the version you used. The data is in
[CITATION.cff](CITATION.cff); on GitHub, the **Cite this repository** button generates the reference (APA or BibTeX).
The DOI [10.5281/zenodo.25613766](https://doi.org/10.5281/zenodo.25613766) always leads to the newest version; the one
for 1.1.0 is [10.5281/zenodo.25735449](https://doi.org/10.5281/zenodo.25735449), and the one for 1.0.0 is
[10.5281/zenodo.25613767](https://doi.org/10.5281/zenodo.25613767).

> Antunes, H. (2026). *MC Livre: memória de cálculo livre* (v1.1.0) [Software]. https://github.com/HeraldoAntunes/mc-livre

## Registration in Brazil

Computer program registered with INPI, the Brazilian National Institute of Industrial Property, under no.
**BR 51 2026 013511-7** (registration based on version 1.0.0). The certificate was published in the Industrial Property
Journal no. 2921, of December 29, 2026. The registration proves authorship and date; the program remains free, under the
MIT license.

## License and credits

[MIT](LICENSE) © 2026 Heraldo Antunes. Third-party components keep their own licenses, listed in
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) (in Portuguese), with the full texts in [licencas/](licencas/).

**Credits:** MC Livre had [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz), by
Engineering Paper LLC, under the MIT license, as a study reference and inspiration (the idea of a worksheet with units
and the formula grammar). How it was used, and which version, is in
[NOTICE-EngineeringPaper.md](NOTICE-EngineeringPaper.md) (in Portuguese). The icon and the interface drawings were made
for MC Livre.

**How it was made:** developed by Heraldo Antunes with the support of artificial intelligence programming assistants
(Claude by Anthropic and Codex by OpenAI), used as a tool. The concept, the decisions, the review and the tests are the author's, who is
responsible for the program. The contributions and the statement on AI use are in [AUTORES.md](AUTORES.md) (in
Portuguese).

## Programas Livres (free programs) <img src="docs/img/bandeira-brasil.svg" alt="Brazil" title="Made in Brazil" width="20" height="14">

Free, open source programs, made by a teacher to solve everyday needs: teaching, working with calculations and
documents, and taking care of personal tasks. Each one works on its own, without internet and without an account.

### For teaching

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-livre/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;Livre</b></td><td width="480">Digital whiteboard for teaching with a pen, touch or mouse</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-livre/releases/latest">Download</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-na-tela/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;na&nbsp;Tela</b></td><td width="480">Write on top of any program open on your computer</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-na-tela">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-na-tela/releases/latest">Download</a></td></tr>
</table>

### For engineering and calculation

<table>
<tr><td width="44"><img src="docs/img/icone.png" alt="" width="36"></td><td width="150"><b>MC&nbsp;Livre</b></td><td width="480"><b>Engineering calculation worksheet: formulas with units, matrices, plots and a PDF report · you are here</b></td><td width="150"><a href="https://github.com/HeraldoAntunes/mc-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/mc-livre/releases">Try it</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/bancada-livre/main/src/assets/icone.svg" alt="" width="36"></td><td width="150"><b>Bancada&nbsp;Livre</b></td><td width="480">Digital logic simulator: gates, 74xx ICs, flip-flops and truth tables</td><td width="150"><a href="https://github.com/HeraldoAntunes/bancada-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/bancada-livre/releases/latest">Download</a></td></tr>
</table>

### Utilities

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/tarja-livre/main/docs/img/icone.svg" alt="" width="36"></td><td width="150"><b>Tarja&nbsp;Livre</b></td><td width="480">Redact personal data in PDFs, in a way that cannot be undone</td><td width="150"><a href="https://github.com/HeraldoAntunes/tarja-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/tarja-livre/releases/latest">Download</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/amplia/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Amplia</b></td><td width="480">Enlarge images into posters to print on A4 sheets</td><td width="150"><a href="https://github.com/HeraldoAntunes/amplia">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/amplia/releases">Try it</a></td></tr>
</table>
