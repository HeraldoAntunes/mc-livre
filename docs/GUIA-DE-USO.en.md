<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
# MC Livre user guide

> This guide describes the English interface, available from version 1.1 in **View → Language**. Version 1.0.0 has its screen in
> Portuguese only, with a decimal comma and `;` between arguments.

MC Livre is a worksheet that calculates by itself, from top to bottom. This guide shows how to write, calculate, build
plots and export the worksheet as a PDF or an image. The complete lists of functions and units are in the other tabs
of Help.

## The worksheet: writing, selecting and moving

- **Click an empty spot** and the insertion point appears (a blinking green line, right where the number will appear). **Start typing** and the
  formula is created right there. **Enter** closes the formula and moves the point to the line below: one formula per line.
- **Double-click** an empty spot to open a formula directly. Text (`Ctrl+T`), images (`Ctrl+I`) and plots (`Ctrl+G`)
  also go in at the insertion point.
- **Click a formula** to select it; drag to move it. Dragging on an empty spot draws a rectangle that selects
  everything it touches. To edit: double-click, `Enter` or `F2`. `Esc` leaves editing; another `Esc` clears the selection.
- **To continue in the same formula**, press `Esc` to leave editing and keep the formula selected.
  The next character goes at the end. A space alone does not reopen the editor. Inside a fraction, root,
  subscript or exponent, the first `Esc` leaves that structure. If suggestions are open, it closes the list.
- **When you cancel the matrix dialog** with `Esc` or **Cancel**, typing resumes in the formula. Type `a:=1`,
  open the dialog with `Ctrl+M`, cancel and type `2`. The definition becomes `a:=12` and `a+1=` gives 13.
  `Tab` moves between matrix cells and can take you to the next formula. If focus moves to a button,
  double-click the formula or select it and press `F2` to resume editing.
- **When a region grows** (a text that gains lines, a table that opens), whatever is below it moves down, and
  **the whole line moves down**: the regions that start on the same line as the one that was pushed (tops less than half a
  grid step apart) move down by the same amount, even outside the width of the one that grew, and they change pages together. This way, growing
  never changes the order of the calculations. Anything in a column that nothing pushed stays where it is. You can turn this off in File →
  Page setup.
- **Arrow keys** move the selection by one grid step; `Shift`+arrow moves 1 mm; `Ctrl`+arrow moves five steps.
  With nothing selected, the arrow keys move the insertion point.
- **The toolbar** in Classic starts with icons only. Professional also shows names on groups of buttons.
  Rest the mouse on a button to see its name and shortcut. In View → Toolbar button labels, choose
  whether you want the additional labels. The File menu brings together Save as, PDF, printing, image and Page setup.
- **Ctrl+mouse wheel** zooms the worksheet in and out; the size appears in % on the toolbar (one click returns to 100%).
- The result appears right next to the `=`. While editing, the "unit" space after it sets the unit of the answer.
- **Only what has `:=` or `=` becomes a calculation.** `a := 2` defines, `a + b =` shows the result; everything else stays as
  written, with no warning. Type a word and a space on an empty spot and you switch to writing text.
- **Align:** select two or more regions (`Ctrl`+click or a rectangle) and use the buttons that appear on the toolbar
  (or Edit → Align...): left, right, top, bottom, centers; with three or more, distribute with equal gaps.
- **At the insertion point**, the `"` key starts a text and the `@` key starts a plot, right there.
- **Page break** (`Ctrl+Enter`, or Insert → Page break): whatever is below it goes to the next
  page. The screen shows a dashed line with the note "page break"; it does not appear on paper or in the PDF.
- **Turning off a region** with `Ctrl+Shift+D` works in both styles. In Classic, use Formula → Turn region calculation on or off.
  In Professional, use Calculate → Turn region calculation on or off. The region turns gray and stops
  calculating. The calculations below stop using what it defines. The same shortcut turns it back on. This is useful for keeping
  a calculation you do not want to use yet.

## Find and Recent

- **Find** (`Ctrl+F`, or Edit → Find): type what you are looking for. The search covers formulas (by what you read,
  such as `R_1` or `kΩ`), texts, plots and image captions, ignoring case and accents. `Enter` goes
  to the next match, `Shift+Enter` to the previous one, and the worksheet scrolls to it. It also finds what is inside a closed
  section: the section opens to show it (`Ctrl+Z` closes it again). `Esc` closes the search.
- **Recent** (File → Recent): the last 10 worksheets opened or saved. One click opens a worksheet; the × removes it from the list
  (the file stays where it is).

## Templates

File → Templates has example worksheets with made-up data: an RC circuit, a simply supported beam and lab measurements with mean, standard deviation and a fitted line. The template
opens as a new, unnamed worksheet. Change the values, delete what you do not want and save it under your own name: the template stays as it was. The beam only shows the steps of the
calculation; it does not replace the design code or the design itself.

## Three styles: Classic, Professional and Class

The same worksheet can be viewed in three ways. The worksheet, the calculation, the PDF and the image are always the same: changing
styles or entering class mode changes nothing in the `.mcl` file and does not go into Undo.

- **Classic**: the seven menus and the icon-only toolbar, as they have always been. Existing MC Livre users start in this style.
- **Professional**: the file name and the document status are in view, to the left of the toolbar, with an icon and a
  word: **Saved**, **Unsaved changes**, **Calculating** or **Error** (and **Read-only**, for a file from a
  newer version). The toolbar has named groups (Formula, Text, Plot, Image), the **PDF** button and **Class
  mode**. The menus are shorter: the calculations (Solve, Derivative, Integral, Simplify, Symbolic result,
  Decimals and notation, Show substitution and Region calculation) go to the **Calculate** menu, and the eight alignment
  commands are in **Edit → Align and distribute**. The palette shows the same buttons in tabs (General, Functions,
  Letters and constants, Units, Matrices and complex numbers, Plots). A new installation opens in this style.
- **Class** (View → Class mode; in Classic, Projector mode (class)): for presenting. The text is larger, the contrast
  is higher and the worksheet is zoomed in (at least 130%); menus and toolbar get out of the way, leaving a bar with:
  - **Exit class mode** (or `Esc`): returns exactly to where you were, in the same style, with the same zoom, the same
    scroll position and the same region selected or open. If that region no longer exists, it returns to the nearest one;
  - **Previous** and **Next** (arrow keys, `Page Up`, `Page Down` or space): move through the sections of the worksheet, in the order
    they appear. Without sections, class mode just shows the enlarged worksheet;
  - **Show substitution** (or `S`): shows the values in place of the variables up to the current section; when you move forward, the
    next section also appears with the substitution. Only the class mode screen changes: the file, Undo and the PDF do not.

  In class mode the worksheet is read-only: clicking does not create or open a region. Saving, exporting a PDF, printing and copying as an image
  still work; the last three leave class mode first, so that the class zoom and substitution never reach the paper.
  Class mode always starts off: the program does not turn it on by itself when it opens.

Change the style in **View → Interface style**; the program remembers your choice. The style does not depend on the level
(basic or full) or on the compact toolbars: all four combinations are valid.

Choose the screen language in **View → Language**: Portuguese or English. Spanish, Chinese and Russian are experimental: they were translated with AI, without review by a native speaker. The worksheet is the same: the file does not change, and a
worksheet made in English opens in Portuguese with the same calculations. In English, numbers use a decimal point and the comma
separates the arguments. When you switch, the screen reloads with the worksheet open, and Undo starts again from there.

## Levels and compact toolbars

- **View → Basic or full level**: when checked (✓), the level is basic, and the menus and palette keep only what you use
  every day. Click again to return to the full level, which is the factory setting and shows everything. The basic level hides:
  - in the palette, the groups Matrices, Complex numbers, Systems, Statistics, Symbolic and Programming, the 3D plot button
    and the derivative and integral buttons;
  - in the plot panel, the surface and 3D curve types (a trace that is already 3D still shows its type);
  - in the menus, the entire AI menu; in Insert, Section and Lock section; in Formula, Matrix, Symbolic result (→),
    Simplify, Derivative, Integral, Solve, Show substitution and Turn region calculation on or off.

  Nothing leaves the worksheet: one that already uses a matrix, a section or 3D opens and calculates the same way, and the shortcuts (`Ctrl+M`, `Ctrl+.`,
  `?`, `&`) still work.
- **View → Compact toolbars**: the menus, toolbar and palette become smaller, with icons only, leaving
  more room for the worksheet on a small screen. The worksheet and the formulas do not change size.

The program remembers both choices.

**View → Ruler** shows a ruler in millimeters above and to the left of each page, outside the sheet, and marks
on it the span of the selected region. The ruler follows the zoom. Click again to remove it; the program remembers.

## Palette, autocomplete and constants

- **Function palette** (Palette button on the toolbar, View → Function palette or `Ctrl+Shift+P`): keypad, operators,
  comparisons, functions, Greek letters, constants and units. It starts open beside the worksheet; it can be undocked,
  floating, or closed. The grayed-out buttons do not work
  yet ("coming soon").
- **Autocomplete:** from the very first letter, a list of matches appears (worksheet variables, functions, constants and
  units, and also the `f(x)` functions you defined above, with any name), with an information card beside it. `Tab` or a click inserts the marked item.
  To choose another one, move with the up and down arrow keys, and then `Enter` inserts too. Otherwise, `Enter` finishes the formula, with the letter you typed. `Esc`, space, an operator or a side arrow key closes the list.
- **Constants dialog** (Constants button, or Formula → Constants): 57 constants by field, with the value, the
  unit and the source (SI, CODATA 2022, IAU 2015). Customary values, such as the density of water, carry the
  label "convention".

## Keys inside a formula

While you write a formula, these keys do more than type their character:

| Key | What it does |
|---|---|
| `:` | Define: writes `:=` |
| `*` | Multiply: writes the dot `·` |
| `/` | Fraction |
| `^` | Power |
| `\` | Square root |
| `Ctrl+\` | Root of any index |
| `_` | Subscript: the letters go in one by one, `v_max` |
| `.` | After a letter, opens the subscript (`v.max` becomes v with max below); after a digit, it is the decimal point (`12.5` is 12.5) |
| `'` | Unit placeholder |
| `?` | Derivative |
| `&` | Integral |
| `Ctrl+G` | Changes the letter before the cursor to the Greek one (`a` becomes α) and back |
| `Ctrl+=` | Logical equals `≡` |
| `Ctrl+E` | List of functions, with search |
| `Ctrl+Space` | Autocomplete |
| `Ctrl+M` | Matrix: opens a small dialog to choose rows and columns (1 to 10) |
| `Alt+Enter` | Inside a matrix: one more row below |
| `Alt+Shift+Enter` | Inside a matrix: one more column to the right |
| `Shift+Delete` and `Shift+Backspace` | Inside a matrix: removes the row and removes the column |
| `[` | After a name, opens the index: `v[2]` is the second element of `v`; it also works after a name with a subscript (`R_2[2]`) |
| `..` | After a digit, the range: `0..10` |
| `Ctrl+.` | Symbolic result: puts the `→` at the end of the formula |
| `"` | Text value, in quotation marks |
| `oo` | `∞` (the `±` comes from the menu; `5+-3` is 5 + (−3)) |

**To leave an exponent, a fraction or a root, use the `→` key on the keyboard.** What you type after `^` and `/` stays inside until you leave: for x² + 1, type x^2, press the arrow key and continue with +1. Without the arrow key,
the +1 goes into the exponent, and the screen shows it. With a single term, the `=` gets out by itself: `2^3=` gives 8, and `1/2=` gives 0.5. With a calculation inside, or with another factor attached to the number, as in `1/2x=`, the program does not guess: it refuses and reminds you of the arrow key.

`v.max` and `v_max` are the same name: you can define it one way and use it the other. Inside a formula, the editor's
keys apply; outside it, the menu's. That is why `Ctrl+G` is a Greek letter in a formula and Plot on the worksheet, and `Ctrl+=` is `≡` in a
formula and Zoom in on the worksheet. The complete list is in Help → Keyboard shortcuts.

## Numbers and rounding

In English, MC Livre uses a decimal point and `,` to separate the arguments of a function: `round(2.675, 2)`.

| You write | MC reads |
|---|---|
| `1.5` | one and a half |
| `1234.56` and `1234567` | 1234.56 and 1234567: do not use a comma as a thousands separator, because the comma separates arguments |
| `12 500` | refused when typed in a formula: a space does not separate thousands. Write `12500`. Pasted from a text, or in a worksheet already saved, it is 12500 |
| `2 3` and `12 50` | refuses and shows both readings: `23` or `2*3` |
| `2.5`, `0.001` and `3.1416` | 2.5, 0.001 and 3.1416: the point is the decimal point |
| `1.000` | one: the point is the decimal point. For one thousand, write `1000` |
| `1,000` | refused, and both ways out are shown: `1000` (one thousand) or `1.000` (one) |
| `1,234.56` | not one number: the comma separates arguments. Write `1234.56` |

By default, results in English use a decimal point and a comma to group thousands starting at 1000, as in `1,234.5`. In **View → Numbers**, you can change the decimal separator and turn digit grouping on or off.

**Rounding rule: half away from zero.** When the number is exactly halfway, it goes to the side
farther from zero:

| Calculation | Result |
|---|---|
| `round(2.5)` | 3 |
| `round(-2.5)` | −3 |
| `round(0.5)` | 1 |
| `round(2.675, 2)` | 2.68 |
| `round(1250, -2)` | 1300 |

- The same rule applies when the screen shows a number with fewer decimal places. With zero places, 2.5 appears as 3.
- The number you type is stored exactly as written. That is why `round(2.675, 2)` gives 2.68. In many
  programs this calculation gives 2.67, because 2.675 becomes 2.67499... inside the computer.
- Negative places round to tens, hundreds and so on.

### Decimal places and notation

To choose how the result appears, use Formula → Decimal places and notation in Classic or
Calculate → Decimals and notation in Professional. The choice applies only to the selected region.
With no selection, it applies to the whole worksheet. The dialog shows a preview with sample numbers.

| Notation | How it looks |
|---|---|
| Automatic | no trailing zeros; power of 10 only for very large or very small numbers |
| Fixed | always the same number of places, with zeros: 2.50 |
| Scientific | one digit before the decimal point and a power of 10: 1.23·10⁴ |
| Engineering | powers of 10 in steps of three, with the prefix on the unit: 4.7 kΩ |

Leave the places blank to let the program choose. The stored number does not change: only what is displayed.

With a region selected, the dialog also has **Symbolic result (→)**: **exact fraction** (factory setting: `2.5·x →`
gives `5x/2`) or **decimal** (`2.5·x →` gives `2.5x`; `π` and `√2` become the number, with the chosen places). The root of `x`
remains a root. In a definition (`f(x) := x/3 →`), the name stores the exact form; the decimal is only what is displayed.

### When MC does not confirm a value

Before showing a result, MC repeats the calculation with more digits and compares. This is a check, not a guarantee: it does not
prove that the result is right, and it does not change the badge of derivatives, integrals and roots. If the two calculations do not agree, MC
shows no number and warns: "Could not confirm the value precisely. Simplify the expression."

This happens when the calculation subtracts two equal values written in different ways and the program cannot prove that they are
equal. It proves most cases of logarithm, root, power, exponential and trigonometry: with `x := ln(8)/ln(2)`,
`(x - 3)^2 =` gives 0 and `x == 3` gives 1. Deeper calculations, such as the logarithm of a difference of cube roots, may remain without
proof.

What to do: write the calculation in a simpler way or round the value with `round`. Names that depend on an unconfirmed
value also have no result, with an indication of where the problem came from.

The check of each calculation has about 3 seconds. If it does not finish, the value appears with the warning "Time ran out before
this value could be checked." Anything that uses this value, even inside an `if` or a comparison, comes out with "Time ran out before
a value used in this calculation could be checked." The number may be right, but it was not checked: check it some other way or split the calculation
into parts. On a slow or busy computer, the warning may appear more often. The warnings also appear in the PDF, in print and in the image,
unless you choose "None" in Messages in PDF and print.

Two kinds of answer come out without this proof, always with a warning. `mode` counts as equal two values that match to 1000 digits. And an
integral, root, derivative or numeric series that matches a short number, such as 8 or 2.5, in all the digits checked
is taken to be that number: `==`, `if`, `floor` and the other functions answer with it, and the line says that there is no proof. Outside these
cases, `==`, `if` and the other functions do not answer.

Repeating the calculation takes time, and this shows in heavy calculations. On an ordinary computer, adding 2,000 sines takes about 4 seconds,
a range of 100 values with sine and exponential takes less than 2 tenths of a second, and a worksheet of 300 lines in which each one
depends on the previous one takes 10 to 20 seconds. Cancel responds immediately.

## Show substitution

In a calculation with variables, the formula also appears with the values put in their place, before the result:

```
V := 12 [V]
I := 2 [A]
P := V·I = 12 V·2 A = 24 W
```

- A value that is negative, has a compound unit or goes into a power appears in parentheses: `(−3 m)`, `(2 m)²`.
- Functions and constants stay as they are (`sin(30°)`, `π`).
- A calculation without variables (`2 + 3 = 5`) does not show the middle step.
- For one region, use Formula → Show substitution in Classic or Calculate → Show substitution
  in Professional. For the whole worksheet, use File → Page setup → "Show substitution in calculations".
  New worksheets already come with substitution turned on.
- The line looks the same on the screen, in the PDF and in the copy as an image.

## Temperature in °C and °F

A temperature written in °C or °F, on its own, is an absolute temperature (what a thermometer shows). Calculations follow these
rules:

| Calculation | Result |
|---|---|
| `20 °C + 5 K` | 25 °C (temperature plus a change) |
| `30 °C - 20 °C` | 10 K (the difference is a change, in kelvins) |
| `2·(20 °C)` | 586.3 K, with the warning "temperature in °C converted to kelvins" |
| `20 °C + 30 °C` | 596.3 K, with the same warning |

Multiplying a temperature, or adding two absolute temperatures, only makes physical sense in kelvins. That is why the
program does the calculation in kelvins and warns you.

Inside a compound unit, °C is a change, as in textbooks: `4.186 [J/(g·°C)]` is the same as `4.186 [J/(g·K)]`.
So `m·c·(T2 - T1)` comes out right with the temperatures in °C. But `m·c·T`, with a single temperature, converts to kelvins and warns you.

## Built-in functions

The complete list, with an example of each function, and the list of units are in Help → Functions and units.

- **To leave a fraction, an exponent or an index,** press the right arrow, once for each part. In `m/M_1` it takes two: one leaves the index, the other the denominator. In `[N*m^2/C^2]`, press it after each exponent. After the arrow comes a sign, not another number. To divide a
  fraction again, type `12/3`, press the right arrow and type `/2=`. The result is 2, as in `(12/3)/2`. For half of three quarters, type `3/4`, press the right arrow, then type `/2=`. The result of `(3/4)/2` is 0.375. Closing an index with `]` returns to the line automatically in `u[1]+u[2]`.
- **Units after fractions.** To get 10 m/s, type `36/3.6`, press the right arrow, then type `[m/s]`. You can also type `(36/3.6) [m/s]`. If you type the unit next to 3.6 in the denominator, the result is 10 s/m. MC warns you when the numerator is dimensionless. For a square root, use the arrow or type `sqrt(9) [m]` to get 3 m.
  The warning uses the numerator shown on screen. A factor to the left of the fraction is outside the numerator. Enclose the product in parentheses before dividing to include both factors. A function parameter has no known dimension at definition time. Check the position of the unit before calling the function.
- **Matrices.** Opening the matrix dialog with `Ctrl+M` closes the suggestion list. Press `Esc` once to cancel the dialog and return to the formula.
- Power `x^2`, square root `sqrt(x)` and root of any index `root(x, n)`; `ln`, `log` (base 10),
  `log(x, b)` (base b) and `exp`.
  For a real logarithm, use a positive argument and a positive base other than 1.
  For example, `log(8, 2) =` gives 3 and `log(2, 1/2) =` gives −1. MC refuses the bases
  zero and one, even when they come from a calculation or a variable.
  A base such as 1 + 10⁻⁶⁰ is valid, even if the screen rounds it to 1.
  If the precision is not enough to decide, simplify the expression and check the base.
  On the worksheet, a logarithm can have a complex result. In a real plot, MC requires
  a positive argument and base and keeps base 1 excluded in the branch in use.
  If `b := sin(1)^2 + cos(1)^2`, then `b` is 1. The choice
  `if(b == 1, 3, 1/(b-1))` gives 3 without calculating the branch with the division.
  But `1/(b-1)` on its own gives a division by zero error. If the precision is not
  enough to choose the branch or confirm the divisor, check the expression.
- Sine, cosine and tangent: `sin`, `cos`, `tan`; also
  `cot`, `sec`, `csc` and the inverses (`asin`, `acos`, `atan`, `atan2(y, x)`). Hyperbolic: `sinh`, `cosh`,
  `tanh` and the inverses.
- Angle in degrees with the ° sign: `sin(30°)` gives 0.5. Without the sign, the angle is in radians.
- `abs`, `sign`, `round` (with decimal places), `floor`, `ceil`, `trunc`, `mod(a, b)` (the remainder has the sign of b: `mod(-7, 3)`
  gives 2), `max` and `min` with as many numbers as you like, factorial `5!`.
- Summation and product with an index: Σ and Π on the toolbar, or `sum(i, 1, n, ...)` and `prod(...)`.
- Conditional on a single line: `if(x > 0, 1, -1)`. The comparisons are `<`, `>`, `≤`, `≥`, `==` and `≠`.
- Portuguese function names appear in English: `sen` is displayed as `sin`.

### More functions

| Calculation | Result | What it is |
|---|---|---|
| `gcd(12, 18)` | 6 | greatest common divisor |
| `lcm(4, 6)` | 12 | least common multiple |
| `div(-7, 2)` | −4 | integer division, rounded down (consistent with `mod`) |
| `nCr(5, 2)` | 10 | combination (also `comb`) |
| `nPr(5, 2)` | 20 | permutation |
| `hypot(3, 4)` | 5 | hypotenuse |
| `mround(17, 5)` | 15 | rounds to the nearest multiple |
| `log10(1000)`, `log2(8)` | 3, 3 | base 10 and base 2 logarithms |
| `deg(π)` | 180 | radians to degrees (`rad` does the opposite) |
| `gamma(5)` | 24 | gamma function (also `Γ`) |
| `erf(0.5)` | 0.5205 | error function (also `erfc`) |
| `J0(0)` | 1 | Bessel `J0`, `J1`, `Jn(n, x)`, `Y0`, `Y1`, `Yn(n, x)` |

### Logic and comparisons

- `and`, `or`, `xor`, `not` and the logical equals `≡` (`Ctrl+=` in a formula) work inside and outside `if`:
  `if(a > 0 and b > 0, 1, 0)`.
- A comparison on its own gives 1 (true) or 0 (false): `3 < 2 =` shows 0.
- Complex numbers can only be compared with `=` and `≠` (and `≡`): `3 + 4i ≡ 3 + 4i =` shows 1. `<`, `>`, `≤` and `≥` give
  an error with complex numbers (compare `abs(z)`, `Re(z)` or `Im(z)`).
- `if` also accepts a number: zero is false, anything else is true.
- Order: comparisons first, then `not`, then `and`, and finally `or` and `xor`.
- The letter `e` on its own, where a value goes, is Euler's number.

### Derivative, integral and solve

Numeric calculations, with units:

| Calculation | Result | How to write it |
|---|---|---|
| derivative of `x^2` at `x := 3` | 6 | `?` key (d/dx) or `derivative(x^2, x, x)` |
| integral of `sin(t)` from 0 to π | 2 | `&` key (∫ with limits) or `integral(sin(t), t, 0, π)` |
| root of `y² = 2` near 1 | 1.4142 | `solve(y^2 = 2, y, 1)` |

- The `?` key uses the value of `x` defined above. The third argument of `derivative` can also be a number. The unit of the result is that of the expression divided by that of x.
- In an integral, the unit is that of the expression times that of x, and the limits must have the same quantity as x.
- `solve` needs an initial guess. The answer has the same quantity as the guess; to choose the unit, write it after the
  `=`. If the calculation does not reach an answer, the warning asks for another guess.
- The number from `solve` only comes out if the root is proved: the function has no jump near it and changes sign there. Without this proof, the value comes with a warning or the calculation is
  refused. This also applies to very small numbers, such as a solubility product: `solve(4·s^3 = 8·10^(-51), s, 10^(-10))` gives 1.25992105·10⁻¹⁷.
- If the root found has the opposite sign to the guess, a warning appears. For a concentration or a length, change the guess.
- When the curve only touches zero, as in `(x − 3)^2 = 0`, the value comes out if the zero can be proved. Otherwise, the calculation is refused; for a polynomial, use
  `roots(p, x)`, which gives all the roots without a guess.
- All three are in the Formula menu in Classic and in Calculate in Professional.

### How MC checks derivatives and integrals

- **Verified** means that MC proved that the number shown is right.
- **⚠ Not verified** keeps the number, with a warning. Split the integral at the points where it changes or check it by hand.
  Record the check in the worksheet.
- **Inconclusive** means that there was no reliable number. The numeric calculation has a limit of 25 seconds.
  A derivative that is proved not to exist gets a specific message.

**What the verified badge guarantees**

- **The number shown is right in every digit that appears.** MC encloses the true value between two numbers and only gives the badge
  when both, written with the decimal places on the screen, are the same number you see. If you change the decimal places, it checks again.
- **MC checks the entire interval.** A narrow pulse or division by zero can prevent verification.
  A corner can still pass the check. For example, the integral of |x| from −1 to 2 gives 2.5 and gets the verified badge.
- **For an answer in letters** (`derivative(x^3·sin(x), x) →`), the equality is proved by algebra and checked with numbers. It holds where
  both sides exist.

The badge appears when you ask for a derivative at a point, a definite integral or their answer in letters, with `+`, `−`, `·`, `/`, powers with a
numeric exponent, roots, `sin`, `cos`, `tan`, `exp`, `ln`, `π` and `e`. Examples: `integral(sin(x), x, 0, π) =` gives 2,
`integral(e^(-x^2), x, 0, 2) =` gives 0.8820813908 and `derivative(x^3·sin(x), x, 2) =` gives 7.58239443.
The derivative at a point and the definite integral also work with units, with names and with worksheet functions: `integral(q(x), x, 0, L) = [kN]`. The values
you gave to the names are taken as they are; the badge checks the calculation made with them.

**What the badge does not guarantee**

- That the formula is the right one for your problem. MC checks the calculation, not the choice of equation, data or units.
- That a calculation without the badge is wrong. "Not verified" means that MC has no way to prove it.

Check the badge on each result. From 0 to 1, the integral of `ln(x)` gets the verified badge. Over the same interval, the integral of x·ln(x) gives −0.25 with a warning that the value was not verified.

The warning can also appear with `if`, absolute values, `max` or `min`, infinite limits, temperatures in °C or °F,
unverified variables and expressions that include a derivative or integral. Rapid oscillations, intermediate values above 10⁹
or the time limit can also prevent verification.

Technical responsibility remains with whoever signs the worksheet.

## Simplify

The **Simplify** button (or `Ctrl+Shift+M`) simplifies the chosen formula when it is a simple trigonometric
expression: `sin(x)^2 + cos(x)^2` becomes `1`. The letters stay as letters: the worksheet values are not used. For the
symbolic result with the worksheet values, use `→` (see "Symbolic result").

## Units

- The unit goes in brackets after the number: `R_1 := 4.7 [kΩ]`, `g := 9.8 [m/s^2]`. On the screen it appears next to
  the number.
- To choose the unit of the answer, write it after the `=`: `V_s = [mV]`. Without it, the answer comes out in the SI
  unit (V, Ω, W, N, Pa...).
- The unit `[ano]` (Portuguese for “year”) is exactly 365 days, 8760 hours or 31 536 000 seconds. Use `1600 [mm/ano] = [mm/d]` to calculate
  average daily rainfall. For a 366-day period, enter `366 [d]`. Without brackets, `ano` is a variable.
- Prefixes from p (pico) to T (tera), with µ (micro; it can also be written u): `pF`, `nF`, `µF`, `mA`, `kΩ`, `MHz`, `GW`, `TW`.
- Adding or comparing quantities that do not match (volt with ampere) gives a warning only in that formula.
- **Exponent and unit:** `5 [m^2]` is 5 square meters, and `(5 [m])^2` is the square of 5 meters, 25 m². `5 [m]^2` is ambiguous and is refused. The same goes after `%` and after `°`.
- **Percentage:** write `8%`, without brackets; it is worth 0.08 in any calculation. To increase a value by 8%, multiply: `1250·(1 + 8%)` gives 1350; to take off 15%,
  `200·(1 − 15%)` gives 170. `200 + 8%` is the sum of 200 and 0.08 and gives 200.08. To see the answer as a percentage, `0.08 = [%]` shows 8 %.
- Only **π**, **e** (Euler's number, 2.718…), **i** and **j** (the imaginary unit) come ready to use. Any other letter
  on its own must be defined first: a forgotten `c` gives the warning "c has not been defined above yet".
- Physical constants, always with a subscript, so they are not confused with your variables (**Constants** dialog, by field):
  - universal constants: `c_0` (light), `h_P` (Planck), `G_N` (gravitation);
  - electromagnetism: `q_e` (elementary charge), `ε_0` and `µ_0` (vacuum), `Z_0` (impedance of vacuum), `Φ_0` (flux
    quantum), `R_K` (von Klitzing);
  - atomic: `m_e`, `m_p`, `m_n` (electron, proton, neutron), `m_u` (atomic mass), `a_0` (Bohr), `α_f` (fine
    structure);
  - physicochemical: `N_A` (Avogadro), `k_B` (Boltzmann), `R_u` (gases), `F_a` (Faraday), `σ_SB` (Stefan-Boltzmann);
  - earth and engineering: `g_n` (standard gravity), `p_atm` (standard atmosphere), `T_0` (273.15 K).

  The values are those of the SI (exact) and of CODATA 2022. When the formula uses one of them, a discreet
  ◆ appears next to it. If you define a variable with the same name, yours is used.
- Angle: `rad` and `°` are pure numbers (as in the SI). `sin(30°)` gives 0.5.

## Plot

In the plot of a function, MC checks the domain with the worksheet definitions. For example,
if `a := 1/2`, the branches of `1/(x^2-a^2)` are separated at −0.5 and 0.5. The curve of
`x/(x^2+10^(-26))` passes through the origin because the denominator is always positive.
In parametric and polar curves, MC checks the expressions over the parameter. In vectors,
it keeps the order of the points. A logarithmic scale only accepts positive values on its axis.

A finite mesh may fail to show a narrow branch. Increase the number of points or
reduce the interval around the change. When MC reports **Uncertain continuity. Points only.**
it shows the samples of that curve without joining them. Split the interval and check the expression.
A crossing in the drawing is an approximation. Check the root in the formula before using it.

**Why a piece is empty.** When the calculation has no value over a stretch, the plot says from where to where, in the gap itself or below the axis: for the square root of x
from −4 to 4, for example, there is no curve from −4 to 0. If the expression leaves only one cause, it says which one (root of a negative number, logarithm, arcsine). In a longer
calculation, or with a function of yours, it only says where. It also warns when the log scale does not show the points, when the curve is entirely outside the frame and when it continues
beyond the limits you wrote. These texts are left off the paper together with the other messages, in Page setup.

**Reading a value on the curve.** Move the mouse over the plot. Near a calculated point, its x and y appear, with `=`. Away from the points, the cursor position appears,
with ≈. To read more closely, increase the number of points. The reading also works in class, on the projector, and does not appear on paper or in the image. In 3D there is no reading.

Click the **Plot** button (or `Ctrl+G`) and click where it goes. In "Edit plot", write one line per option (the
`.mcl` file keeps these words in Portuguese, so it opens in any language):

```
variable: R_2
from: 1 [kΩ]
to: 10 [kΩ]
curve: V_e * R_2 / (R_1 + R_2)
unit_x: kΩ
```

There can be several `curve:` lines, separate points (`point: 4.7 [kΩ], 3.84 [V]`), `title:` and logarithmic scale
(`scale_x: log`). The plot uses the formulas above it, like any calculation in the worksheet.

**Legend:** write `name:` right below the `curve:` or the `point:` (or fill in "name in the legend" in the panel). With one
name or more, a legend box appears inside the plot, in the corner that covers the curve the least:

```
curve: V_e * R_2 / (R_1 + R_2)
name: output voltage
```

**Other trace types** (they can be together in the same plot, and the legend works for all of them):

| Type | How to write it | What it draws |
|---|---|---|
| Parametric | `curve: (cos(t), sin(t))` with `variable: t`, `from` and `to` | the point (x(t), y(t)) for each t |
| Polar | `polar: 1 + cos(θ)` | the radius r(θ) over a full turn, with the same scale on both axes |
| By vectors | `points: vx, vy` | the points of the vectors or ranges `vx` and `vy`, separate; with `line:`, joined |

- `variable: x` without `from` and `to` uses the range `x` defined above.
- In the plot lines, a number attached to a name multiplies (`2π`, `3x`), and `1/2x` follows the common convention: it is
  `(1/2)·x`, not `1/(2x)`. To divide by `2x`, write `1/(2x)`.
- In polar plots, an angle without a unit counts in degrees (the angle unit of the worksheet), but **with π it counts in radians**:
  `from: 0` and `to: 2 * π` make the full turn, and `to: 180` makes half a turn. With the unit written (`90°`, `[rad]`),
  the written unit is used.
- In the plot lines, a number attached to a name multiplies: `to: 2π` is `to: 2 * π`, and `curve: 3x` is
  `curve: 3 * x`. With a space in between (`2 x`), it does not work; `2e3` is still 2000. In the worksheet formulas, write the
  `*`.
- **Same scale on both axes:** it is the first box in the panel, right below the title. In polar plots and parametric curves it
  is already on, and the circle comes out round. In the other plots, turn it on if you need it (`same_scale: yes`; `no` turns it off). With x min.,
  x max., y min. or y max. written, the limits rule.
- In the panel, each trace has its own type, and "Add" puts in a new trace of the chosen type, ready to calculate.

While editing, the plot panel changes the axes (title, labels, limits, scale, grid) and, for each curve, the color, the
line style, the thickness and the marker. It writes the same lines you would write (`x_max: 5`, `color: red`,
`line: dashed`...), and a style line applies to the curve right above it. The panel opens in a box right below
the plot, on top of what comes after: editing does not change the size of the region, and nothing moves down to the next page.

### 3D plot

A surface `z(x, y)` on a mesh, colored by height, with the color bar next to it. In the panel, choose
"surface z(x, y)" in "Add" (or in the type of a trace), or write:

```
surface: x^2 + y^2
variable: x
from: -2 [m]
to: 2 [m]
variable_y: y
from_y: -2 [m]
to_y: 2 [m]
mesh: 41
```

- `mesh:` is the number of points in each direction (from 2 to 80; 31 if missing), or `mesh: 41, 21` for two numbers.
- `unit_z:` and `label_z:` apply to the height, like `unit_x` and `label_x` in 2D.
- **3D curve:** `curve3d: (cos(t), sin(t), t)`, with `variable_t: t`, `from_t` and `to_t` (in a plot with only 3D curves,
  `variable`, `from` and `to`). `color:` and `name:` right below, as in 2D.
- **Rotate:** while editing (double-click the plot), drag the drawing with the mouse. Sideways, it turns around the
  z axis; up and down, it changes the viewing height. The angle is kept in the line `view: azimuth, elevation` and is saved
  in the file; the panel has the two numbers and the "Default view" button.
- **Cut the height:** `z_min: 0` and `z_max: 4` (or "z min." and "z max." in the panel) cut the surface and the 3D curves
  at that height; each one works on its own. The cut goes straight through the middle of the faces.
- **Cut the sides:** `x_min`, `x_max`, `y_min` and `y_max` (or "x min.", "x max.", "y min." and "y max." in the panel)
  cut the sides in the same way, and the x and y axes go up to them. The mesh still runs from `from` to `to`: a limit outside
  the domain only leaves empty space. The automatic height counts the whole mesh; for a tight color bar, write
  `z_max`.
- **Logarithmic scale:** `scale_z: log` (and `scale_x: log`, `scale_y: log`), or "x scale", "y scale" and "z scale" in the panel. On a
  log axis, every value must be greater than zero; if it is not, the plot says where (for example "the surface at
  (0, 0) gives z = 0"). An `x_min`, `y_min` or `z_min` greater than zero cuts what is below it on its axis.
- **Legend:** with `name:` right below the surface or the 3D curve, the same legend box as in 2D appears, in the
  corner that covers the drawing the least.
- 3D does not mix with 2D curves in the same plot. On the screen, in the PDF and in the copy as image, it comes out the same, in the saved
  view.

## Text and image

- **Text:** click the Text button (or `Ctrl+T`) and click where it goes. While you write, a small toolbar appears above the text:
  bold, italic, underline, headings of level 1, 2 and 3, paragraph, bulleted list, numbered list,
  alignment (left, center, right, justified), color, size and font. Inside the text, `Ctrl+B` is bold,
  `Ctrl+I` is italic and `Ctrl+U` is underline (inside the formula, `Ctrl+U` is still the unit). The formatting goes
  in the file and appears in the PDF and in the copy as image. What you paste from another program comes in with only these formats.
  A single `*`, without another one to close it, is just the asterisk: it appears on the screen, in the PDF and in the image.
- **Formula in text:** in the middle of the paragraph, the last button of the small toolbar (or `Ctrl+Shift+F`) opens a small
  formula with the usual editor, in a box right below. `Enter` (or clicking outside) saves it. To change it, open the text with a double-click and
  click the formula; deleting everything inside the box removes the formula. It calculates like the others and shows the result (`b =` becomes
  `b = 6`); what it defines is valid below it. The order is that of the text's position: the formulas of a text calculate, in the
  order in which they appear, right after what is above and to the left of it. It comes out in 2D on the screen, in the PDF and in the image, and
  is saved in the worksheet.
- **Image:** click the Image button (or `Ctrl+I`), paste (`Ctrl+V`) or drag the file onto the page. PNG, JPG or SVG,
  up to 5 MB. Drag the small square in the corner to change the size; write the caption below. The image goes inside the
  `.mcl` file itself, which is still a single file. The PNG comes in at the size its dots per inch say
  (without this information, 96 dpi): an image copied from MC Livre itself comes back at the size it left with.

## Sections

A section groups several regions under a title, and can be collapsed to make the worksheet shorter.

- **Create:** select the regions with a click, `Ctrl+click` or a selection rectangle. In Professional, choose **Insert → Create section**.
  In Classic, choose **Insert → Section (from selected regions)**. The section also includes regions at the same height.
  With no selection, the command creates an empty section at the insertion point.
- **Title:** double-click the section line and write; `Enter` finishes.
- **Collapse and open:** click the arrow. Closed, the section becomes a single line, and what comes below moves up; opened again,
  what is below moves down.
- **The calculations go on:** what is inside a closed section keeps calculating, and the formulas below use the
  variables inside it. The order of the calculations is the usual one, from top to bottom, counting the content at the section's position.
- **Move:** drag the section line; everything inside goes along. A region created or dropped inside the open
  section becomes part of it; dragged away, it leaves.
- **Deleting, copying and pasting** the section take what is inside.
- **Lock:** with the section (or something inside it) selected, Insert → Lock or unlock section. When locked, what
  is inside cannot be edited, moved or deleted, and a padlock appears on the line. The section still opens, closes and
  changes place.
- **PDF and printing:** in File → Page setup, "Sections in the PDF and in print": as they are on the screen, all
  open or all closed. The screen does not change.
- `Ctrl+Z` undoes each of these actions at once.

## Fields for the student to fill in

- **Mark a field:** select a definition, such as `m := 2 [kg]`, and use Insert → Student field. The student writes the value, or chooses from a list.
  Check Leave blank to remove your answer.
- In a field, only the value can be edited. To change the name or the unit, open the same dialog and use Unmark as field.
- **List of options:** each option has a name, a value and a unit. The student chooses steel or aluminum, and the calculation uses the value tied to the name, which appears next to it.
- **Lock the rest:** Insert → Lock everything except fields. The worksheet then accepts only the fields, and stays that way when the file is opened again. A strip at the
  top gives notice and has the Unlock button. `Enter` goes to the next field.
- **The lock is not exam security.** It prevents accidental changes. There is no password: anyone can unlock it with the same button, and the file is a text that can be
  read in another program. Do not leave the answer written in the worksheet that goes to the class.
- A blank field is not worth zero, nor the value that was further up: what depends on it shows that it still has to be filled in.
- If the unit is already in the formula, it stays outside the box and the student writes only the number. With no unit in the formula, the student writes the unit too.

## Messages in the PDF and in print

In File → Page setup, "Messages in the PDF and in print" chooses which badges and warnings of the calculations go to paper:

- **All:** as on the screen. This is the default.
- **Important only:** the "verified" badge and the warnings that only inform, such as the one about temperature converted to
  kelvin, disappear. The errors, "not verified" and "inconclusive" stay.
- **None:** the paper comes out clean. If there is an error, an important warning or a result that is not verified, the program says how many will
  come out unmarked and lets you cancel.

The screen always shows everything, and the calculations do not change. The choice is kept in the file and also applies to the PDF requested by the AI
agent, which receives the number of marks that do not appear. The copy as image does not change.

## Complex numbers

- `i` and `j` are the imaginary unit: `z := 3 + 4i`. If you define a variable `i` or `j`, yours is used.
- Calculations that used to give "not a real number" now give the complex number: `sqrt(-4) = 2i`.
- Polar form with `∠`: `5 ∠ 30°`. Functions: `Re`, `Im`, `arg` (also `ang`), `conj`, `abs` (the modulus), `polar(r, θ)`
  and `rect(z)`. `polar(z)` and `rect(z)` are a **way of displaying**: on the outside of the formula, they choose the form of the result
  (`polar(z) =` shows `5∠53.13°`); the value is the same, and in the middle of a calculation they change nothing.
- Units work: a voltage phasor `V := 10 [V] ∠ 30°` stays in volts (the unit goes in the modulus; the angle is only a
  number).
- In Formula → Decimal places and notation (Classic) or Calculate → Decimals and notation (Professional),
  choose the **rectangular** form (`3 + 4i`, the default) or
  the **polar** form (`5∠53.13°`), and the angle in degrees or radians. It applies to the region or to the worksheet.
- `=` and `≠` (and `≡`) compare complex numbers, also inside `if`: `if(z ≡ 3 + 4i, 1, 0)`. `<`, `>`, `≤`, `≥`,
  `round` and `floor` do not accept complex numbers and give a clear warning.

## Vectors and matrices

- **Create:** `Ctrl+M` (or Formula → Matrix, or the palette) opens a small dialog: choose rows and columns and the matrix
  appears with empty cells. For one more row or column, or to remove one, use the right button inside the matrix or the
  keys in the table "Keys inside the formula".
- When you type, `,` separates the columns and `|` separates the rows (the `.mcl` file stores `;` between the columns): `A := [1, 2 | 3, 4]`. A column vector is
  `[1 | 2 | 3]`.
- **Index**, starting at 1: type the name and `[`: `v[2]`, `A[2, 1]`. `v[3] := 5` replaces an element (the vector grows
  with zeros if needed).
- **Operations:** `+` and `−`; `·` is the product of matrices, of a number and a matrix, or the dot product of two vectors;
  `×` is the cross product (vectors of 3); `A^T` is the transpose; `A^-1` is the inverse.
- **Functions:** `det`, `trace`, `rank`, `norm`, `rows`, `cols`, `identity(n)`, `matrix(m, n, f)` (element ij
  equal to f(i, j)), `augment` (side by side), `stack` (one on top of the other), `submatrix(M, l1, l2, c1, c2)`,
  `eigenvals`, `transpose` and `inverse`.
- Each element can have its own unit. Sizes that do not match (adding 2×3 to 3×2) give a warning that states the
  sizes.
- Number functions work element by element: `sin([0 | π/2])` gives `[0 | 1]`.

## Ranges and table

- `x := 0..10` goes in steps of 1. For another step, write the second value: `x := 0, 0.5..10` goes in steps of one half.
- It also works with a function of yours: `f(x) := x^2 + 1`, `x := 1..5` and `f(x) =` show the table with the columns of `x` and `f(x)`.
- A calculation with the range applies to each value: `y := x^2` and then `y =` show a **table**, with the column of `x` and that
  of `y`. The screen shows 50 rows; the rest is under "show all", and the choice is saved in the worksheet. In the PDF and in
  print, a table that goes past the end of the page continues at the top of the next page, with the column titles
  again.
- `max`, `min`, `hypot`, `gcd` and `lcm` with a range and another value also give one result for each value: with `x := -1..3`, `max(0, x) =` shows 0, 0, 1, 2 and 3.
  With the range alone, `max(x)` is the largest of all. With a vector, it is always a single number: `max(0, [3 | 7 | 5]) =` gives 7.
- With a unit, the step is required: `t := 0 [s], 0.1 [s]..1 [s]`.
- Σ and Π accept ranges and vectors: `sum(i, 1..10, i^2) = 385`, and `sum(v)` adds the elements.
- Up to 100,000 values.

## Excel table or CSV file

- Copy the cells in the spreadsheet, click an empty spot in the worksheet and press `Ctrl+V`. The Data table dialog opens with the reading.
  For a file, use Insert → Data table and the Open CSV or Excel file button. In an .xlsx, choose the sheet and, if you want,
  the cell range, such as B3:D20. Nothing leaves the computer.
- Each column becomes a vector, with the name and the unit taken from the title: `Tempo (s)` gives the vector Tempo in seconds. Change both right
  there, or choose A single matrix. Uncheck the column you will not use.
- **The program does not guess numbers.** If `1.234` can be 1234 or 1.234, and nothing in the table says which, it asks. If another cell
  settles the doubt, it says which one.
- An empty cell, text, date, percentage and spreadsheet error do not become a number: the dialog says the row. Check Skip the rows to
  leave out the whole row.
- A column holds about 1,000 short numbers. Above that, choose a stretch in Rows from… to….
- In the worksheet, a column with more than eight values appears summarized. The button next to it (`96 more rows`) opens the list. The calculation always uses all the values.
- **Fit a curve:** with two columns or more, choose line, parabola or exponential in the dialog itself, and which one is x and which one is y. The coefficients,
  R², the fitted function and the plot with the points go into the worksheet. They are ordinary formulas: you can change them and use the function in another calculation. If the points are not enough or the
  model does not fit, the dialog says why.
- **`.xlsx` file:** one sheet at a time comes in, only the cells. A formula comes in with the last result the file saved, and macros are never run. Dates and times are left out.
  A percentage comes in with the stored value: 5% is 0.05. Hidden rows and columns come in. The dialog warns in each case.
- The file can have up to 5 MB, and the sheet, up to 50 columns and 100,000 rows. Spreadsheets with a password, `.xls`, `.xlsb` and `.ods` do not open: save them as `.xlsx`.
- Excel copies what the cell shows. If it shows 2.3 and stores 2.3456, increase the decimal places in the spreadsheet before copying.

## Plus or minus and infinity

- `±`, from the menu, gives both values: `x := (-b ± sqrt(b^2 - 4·a·c)) / (2·a)` shows "x = 2 and x = −3". The following
  calculations with this `x` also give two values.
- `∞` (key `oo`) works as a limit of Σ, of Π, of the integral and of lim: `sum(n, 1, ∞, 1/n^2) = 1.6449…` (π²/6) and the
  integral of `e^(-x)` from 0 to ∞ gives 1. Outside a limit, `∞` gives a warning.
- In a series up to `∞`, MC adds the first terms and proves that the rest is negligible. When it cannot prove it, the value comes out with a warning.

## Systems and roots

| Calculation | Result | What it is |
|---|---|---|
| `linsolve([2, 1 \| 1, 3], [3 \| 5])` | `[0.8 \| 1.4]` | the x of A·x = b, exact |
| `solve([x + y = 3 \| x - y = 1], [x \| y], [0 \| 0])` | `[2 \| 1]` | numeric system: equations, unknowns and initial guesses |
| `roots(x^2 - 5·x + 6, x)` | `[2 \| 3]` | roots of the polynomial, real and complex |

In `solve` with vectors, each unknown comes out in the unit of its initial guess.

## Statistics

All of them take a vector (or a range):

| Function | What it is |
|---|---|
| `mean`, `median`, `mode` | mean, middle value and the most repeated one (in a tie, the smallest) |
| `total`, `min`, `max` | sum, smallest and largest element |
| `stdev` and `stdevp` | standard deviation of the sample (n − 1) and of the population (n) |
| `var` and `varp` | variance of the sample and of the population |
| `quartile(v, q)` and `percentile(v, p)` | quartile from 0 to 4 and percentile from 0 to 1 (or in %), with linear interpolation |
| `correl(x, y)` | Pearson's r |
| `linfit(x, y)` | `[slope \| intercept \| r²]` of the line y = a·x + b |
| `quadfit(x, y)` | `[a \| b \| c \| R²]` of the parabola y = a·x² + b·x + c, with 3 different values of x or more |
| `expfit(x, y)` | `[A \| k \| R²]` of the exponential y = A·e^(k·x), with every y greater than zero |

The fit is by least squares. For the exponential, it is done on ln(y), as in spreadsheets, and R² measures that line. With the minimum number of points
the curve passes through all of them, and R² = 1 does not mean that the model is good. Each coefficient comes out with its unit; take one of them with the index, as in
`linfit([0 | 1 | 2], [1 | 3 | 5])_[1] = 2`.

Example: `mean([1 | 2 | 3 | 4]) = 2.5` and `stdev([1 | 2 | 3 | 4]) = 1.29…`.

## Symbolic result (→)

- Use `=` to ask for the number. To ask for the expression, use the arrow `→` with `Ctrl+.` or through the menu
  Formula → Symbolic result (→) in Classic and Calculate → Symbolic result (→) in Professional.
  For example,
  `(a + b)^2 →` stays as it is, and `expand((a + b)^2) →` gives `a² + 2·a·b + b²`.
- When the formula is valid only in some cases, the condition appears next to it: `integral(exp(-b·x), x, 0, ∞) →` gives `1/b`, if `b > 0`. With too many cases, the line asks for the value of the letters.
- The stored formula (`f(b) := ... →`) takes the condition along, and `f(2) =` does the written calculation with the number. Copying the formula by hand to another line loses the condition.
- A name defined above goes in with its value; a name without a definition stays as a letter. Units go in as symbols. Only `isolate` is
  different: in it all the letters stay letters. With `m := 2` above, `m·a →` gives `2·a`, and `isolate(F = m·a, a) →` gives `a = F/m`.
- Functions: `simplify`, `expand`, `factor`, `derivative(expression, x)` (or d/dx), `integral(expression, x)` (or ∫
  without limits) and `lim(expression, x, a)` (or lim with x → a below; `a` can be ∞). `lim` also works with `=`.
- In a definition, the arrow goes at the end: `f(x) := x^2·sin(x) →` stores and shows the form.
- The answer uses the English function names: `derivative(x·sin(x), x) →` answers with `sin`.
- The arrow gives exact fractions: `2.5·x →` gives `5x/2`. To see it in decimal (`2.5x`), choose "decimal" in Symbolic
  result, in the region's Decimal places and notation dialog.
- It works with vectors and matrices, element by element.

### Isolate a variable

`isolate(equation, letter) →` shows the formula with the letter alone on one side and the condition for it to be valid:

| You write | The program shows |
|---|---|
| `isolate(F = m·a, a) →` | `a = F/m`, if `m ≠ 0` |
| `isolate(x^2 = a, x) →` | `x = √a` or `x = −√a`, if `a ≥ 0` |
| `isolate(a·x^2 + b·x + c = 0, x) →` | both roots, if `a ≠ 0` and `b² − 4ac ≥ 0` |
| `isolate(sin(x) = c, x) →` | both families of angles, with integer `n`, if `−1 ≤ c ≤ 1` |

- It is in Isolate a variable, next to Solve, in the menu and in the palette. The equals sign of the equation is the ordinary `=`.
- For the number, store the formula and ask with `=`: `r := isolate(F = m·a, a)` and `r =` use the values and the units of the worksheet.
- If a worksheet value breaks the condition, such as `m := 0`, a warning appears next to the formula.
- All the letters are real numbers. When the condition holds, the solutions shown are all of them. Outside it, the formula says nothing: in
  `a·x² + b·x + c = 0` with `a = 0`, for example, the equation is a different one.
- The formula is valid for real letters. If a letter has a complex value in the worksheet, the formula appears with the condition `real` next to it, and `=` refuses.
- The condition goes along with the stored formula: with `f(a) := isolate(sqrt(x) = a, x)`, `f(-2) =` refuses, because the equation has no solution.
- The condition is the mathematical one, and physics may require more. For the pendulum, `isolate(T = 2·π·sqrt(L/g), g) →` gives `g = 4π²L/T²`, if `T > 0` and
  `L ≠ 0`. The program does not know that `L` is a length; whoever uses the formula knows that `L > 0`.
- The letter can appear in more than one place, if the equation is of the 1st or 2nd degree in it. A 3rd-degree equation in letters is left
  out: use `solve`, which gives the number from an initial guess.
- Each calculation has a time limit; if it goes over, "calculation took too long" appears and the calculations below continue.

**Two or three letters of a linear system.** Put the equations in one vector and the letters in another:

| You write | The program shows |
|---|---|
| `isolate([x + y = S \| x - y = D], [x \| y]) →` | `x = (D + S)/2` and `y = (S − D)/2` |
| `isolate([a·x + b·y = m \| c·x + d·y = n], [x \| y]) →` | `x = (d·m − b·n)/(a·d − b·c)` and `y = (a·n − c·m)/(a·d − b·c)`, if `a·d ≠ b·c` |

- The condition is that of the determinant: if it is zero, the system has no solution or has infinitely many. When it is zero for any values, the program says so and does not answer.
- Before showing it, the program puts the answer back into each equation and checks that it holds.
- It only works for systems that are linear in the requested letters. `x·y`, `x²`, `1/x` and `sin(x)` are refused: use `solve`, with the initial guesses. The coefficients can be any calculation with other letters.
- `r := isolate([x + y = S | x - y = D], [x | y])` stores the values in a vector: `r_[1] =` is `x`, and `r_[2] =` is `y`, each in its own unit.
- With four letters or more, the answer no longer fits on the worksheet: use `linsolve`, which gives the numbers.

## How numbers appear

- In results, the thousands separator appears from 1000 on: `1,234.5`. This holds in the worksheet, in tables, in plots, in the PDF and in images. What you type stays as you typed it.
- The signs follow the language: `1,234.5` in English and Chinese, `1.234,5` in Portuguese, and `1 234,5` in Spanish and Russian. In **View → Numbers**, you choose a decimal comma or a decimal point, and turn the thousands separator on or off.
- With a decimal comma, the arguments of a function are separated by a semicolon: `round(2,675; 2)`.
- When you copy a result, the number goes without the thousands separator. When you type, `1,000` alone is still refused, because it can be one thousand or one: write `1000` or `1.000`.
- With a decimal point, the comma separates values. That is why `max(1,000, 2)` and `[999,999, 2]`, with the comma glued to three digits, are refused: write `1000` for one thousand, or `1, 000`, with a space, for two values.
- A formula copied in MC Livre and pasted into it carries the right number, even if you change the language in between. Text copied from another program does not say which notation it was written in: check it before pasting.
- The messages that teach what to write, and the text made by `text(x, places)`, come out without the thousands separator.
- The file is the same with any choice, and so is the calculation.

## Text as a value

- In quotation marks (key `"`): `t := "steel 1020"`.
- Functions: `concat(a, b)`, `length(t)`, `upper(t)`, `lower(t)`, `replace(t, from, to)`,
  `text(x, places)` (number to text, with the unit: `text(2.5 [m], 2)` gives "2.50 m", with the decimal sign of the interface language) and `number(t)` (text to
  number: `number("4,7 [kΩ]")` gives 4.7 kΩ).
- In `if`, compare texts with `==` (or `≡`) and `<>`: `if(t == "steel 1020", 1, 0)`.

## Header and footer

In File → Page setup:

- The header and the footer have three parts each: left, center and right. A single box turns them on and off.
- Fields that fill themselves in: `{titulo}`, `{arquivo}`, `{data}`, `{pagina}`, `{paginas}` and `{autor}`. The author is
  a field of the worksheet, which starts empty and you fill in; the program never guesses who it is.
- The text accepts bold, italic, underline, color and size, like the worksheet text.
- A small logo (PNG, JPG or SVG), on the left, in the center or on the right.
- "Different first page": the cover can have another header and footer, or none.
- By default: title on the left and date on the right in the header, "page X of Y" in the center of the footer.
- They appear on the screen (in a light gray strip in the margin), in the PDF, in print and in the image of the whole page, and are
  saved in the file. The copy of selected regions comes out without them.

You can also edit on the page itself:

- Double-click the header or the footer: the three parts become editable right there, with the small formatting
  toolbar (bold, italic, underline, color, size and font) and the "Insert field" button (title, date, "page X
  of Y", author, file and, in the header, the logo). `Esc`, `Enter` or a click outside finish; one `Ctrl+Z` undoes the
  whole edit.
- With "Different first page", the edit applies to the page where you clicked: on the first one, it changes the cover's; on the
  others, that of the others.
- "Remove header" and "Remove footer" (while editing or with the right button) remove each one on its own; `Ctrl+Z` brings it
  back.
- The right button on the header or the footer opens: Edit, Remove and Page setup.
- Where there is no header or footer, moving the mouse over it shows "double-click to add a header" (or "a
  footer"). The hint is only on the screen: it does not appear in the PDF or in print.
- File → Page setup always shows the same as the page.

## Known limits of version 1.1

Here is what MC Livre 1.1 does not do yet, or does with a warning. Almost everything has a simple way out, next to it. Derivatives, integrals, limits and numerical methods are still being improved: in a hard calculation, the program may take long, warn that it did not verify, or refuse. When it warns, check in another way.

### Entering units

If the unit in `f(x):=x/2 [m]` appears in the denominator, `f(6)` returns 3 1/m without a warning. The dimension of the argument is unknown when the function is defined. For 3 m, use `f(x):=(x/2) [m]`.

Press Tab to leave the unit brackets. Outside brackets, check the suggestion before pressing Tab. The same letters may begin a variable, function, constant or unit. Use brackets to specify a unit unambiguously. The symbol keeps its original case. To enter newton metres, use a multiplication sign between N and m. To select an alternative, use the arrow keys and press Enter or click the option. Check the units before inserting a table. For a heading that contains only a rate, fill in the suggested unit. A heading such as `Q [m³/ano]` already specifies the unit.

In a calculation using °F, the conversion warning may incorrectly mention °C. For instance, when multiplying 77 °F by 2, MC converts 77 °F to 298.15 K and returns 596.3 K. The scale named in the warning is incorrect.

Tab preserves the case of unit symbols. Entries such as 5 kpa, 5 kw, 3 Kg and 3 KN may be rejected. Use the arrow keys to choose kPa, kW, kg or kN from the list and press Enter.

On a new worksheet, wait for the cursor before accepting a suggestion with Tab. If all keystrokes arrive before the formula gets focus, input without brackets may become text. Type units in brackets to avoid this. Close an index with the right bracket before requesting a result. After undo or redo, check the cursor position before typing the equals sign.

This version does not recognize `hPa`, `ppm` or `mca`. For pressure, use pascals. One hectopascal equals 100 Pa. One conventional metre of water equals 9,806.65 Pa. For a ratio in parts per million, specify the quantity and use the corresponding fraction.

When entering several arguments, close each unit with a bracket before moving to the next argument. Use the right arrow to leave a fraction. Tab can select a group and the next keystroke may replace it. In scientific notation, put the unit in brackets to keep the line from turning into text.

If a worksheet defines mLodo or Patm, typing 3*mL or 3*Pa and pressing Tab may insert the unit instead of the variable. After 3 min, Tab may select the min function. Keep typing or choose the variable from the list. For minutes, type 3 [min].

### Calculations that may time out

The expression `tan(0.7)^21.72/(tan(0.7)^21.72 + 1.84)` may time out. Version 1.0.0 returned 0.01289889767. If the displayed precision is sufficient, evaluate the power first and use its approximate value of 0.02404411428 in both numerator and denominator.

The sum `sin(31.5°) + sin(151.5°) + sin(271.5°)` may also time out. It equals zero because the three angles are 120° apart. Take the imaginary part of the phasor sum, `Im(polar(1,31.5°)+polar(1,151.5°)+polar(1,271.5°))`.

### Temperatures and temperature differences

A temperature of 20 °C is 293.15 Celsius degrees above absolute zero. Asking for Δ°C preserves that reading and displays a warning. To measure the difference from 0 °C, subtract the reference temperature first. For Fahrenheit, use the reference in °F and request the difference in Δ°F.

### Nested integrals

Integrating a function defined by another integral can time out. In that case, replace the function call with the corresponding expression before integrating. To subtract a number from each element of a vector, write the operation for each element.

### Remainders with a very large divisor

**The result can be wrong without warning.** In `mod(a, b)`, if `a` is irrational and `b` is much larger than `|a|`, the loss of precision can affect a comparison even with a 13-digit divisor. The expression `mod(-sin(1), 10^30) - 10^30 =` gives `-0.8414707184`. The correct result is `-0.8414709848`. Since `-b < a < 0` in this example, the remainder is `b + a`. Calculate `-sin(1) =` directly. With the rational number `-7/3` in place of `-sin(1)`, the expression with `mod` gave the correct result.

### An imaginary part that should be zero

For the phasor 38.3 ∠ 16°, enter `z := polar(38.3, 16°)`. The expression `z^2/exp(2*j*arg(z)) =` gives `1466.89 + 2.465190329e-32j`. The angles cancel, so the result is real. In this case, use `Re(z^2/exp(2*j*arg(z))) =` to get `1466.89`. Discard the imaginary part only if you know it should be zero.

### Checking complex 3×3 matrices

In two systems, `x := linsolve(A, b)` gave the correct solution. When we checked with `A*x =`, the program refused one calculation and returned an imaginary part of about `10^-115` in the other. It can also refuse `A*A^-1 =`. Use `x =` to see the solution. To check the system, verify both the real and imaginary parts independently.

### Integrals over many cycles

The program reports that `integral(sin(377*x)^2, x, 0, 1.57) =` fails to converge. Split the interval at `x = 1` and add the integrals from 0 to 1 and from 1 to 1.57. The sum is `0.7846253331`. If you need just one period of the squared sine, integrate from 0 to `π/377`. The integral over that interval is `0.004166568506`.

### Calculation order in older worksheets

In older worksheets, two regions placed off the grid with their tops exactly 2.5 mm apart could end up on the same line at certain heights. In version 1.1, the two regions are on separate lines as specified by the file format. If a variable was redefined near a calculation, check the result when reopening the worksheet.

### Cancel when the calculation engine is suspended in Windows

If all engine processes are forcibly suspended in Windows, Cancel may leave the sheet waiting. In the suspension test, the sheet retained the input, resumed calculation on its own after about 123 seconds and showed the correct results. The team did not observe the timeout message during this test. Wait for the sheet to recover before repeating calculations.

### Integrals

| What happens | Example | What to do |
|---|---|---|
| The triple integral runs out of time with `=` | `integral(integral(integral(x*y*z, x, 0, 1), y, 0, 1), z, 0, 1) =` | Use the arrow: with `→`, it gives 1/8 in about 1 second |
| The second derivative with `=` is refused when there is an absolute value or `if` | `derivative(derivative(abs(x)^3, x, x), x, 1) =` | Write the branch that is valid at the point: `derivative(derivative(x^3, x, x), x, 1) =` gives 6 |
| The second derivative of an exponential inside an exponential, far from the origin, is refused with `=` | `derivative(derivative(exp(exp(x)), x, x), x, 50) =`; the right one has about 10^21 digits | Use the arrow without the point: `derivative(derivative(exp(exp(x)), x, x), x) →` gives the derivative in letters |
| The derivative of an integral with `floor`, `mod`, `round` and similar ones is refused, even away from the jump | `derivative(integral(mod(t, 1), t, 0, x), x, 2.3)` | The value is that of the function itself at the point: `mod(2.3, 1)` |
| The derivative of an integral that has another integral inside runs out of time with `=` | `V(x) := 15 - integral(3, s, 0, x)`, `M(x) := integral(V(s), s, 0, x)` and `derivative(M(x), x, 2) =` | The value is that of the inner function at the point: `V(2) =` gives 9 |
| A square wave over a whole period, with `=`, is refused: the right one is 0 | `integral(sign(sin(x)), x, 0, 2*π) =` | Use the arrow with `sign`: it gives 0 |
| Some double integrals are refused with `=`: with an absolute value or up to infinity. With a square root, they may take about 20 seconds | `integral(integral(abs(x - y), x, 0, 1), y, 0, 1) =` | Use the arrow: it gives 1/3 |
| The double integral of a worksheet function with a unit in the coefficient takes about 25 seconds and, on a busy computer, may run out of time | with `q(x, y) := 5 [kN/m^4]*x*y`, `integral(integral(q(x, y), y, 0 [m], 2 [m]), x, 0 [m], 3 [m]) =` | Write the expression straight in the integral, instead of `q(x, y)`: it takes 1 to 2 seconds |
| A non-integer power or an angle in degrees can leave an expression containing an integral or derivative unverified | `integral(x, x, 0, 2)^0.5 =` gives 1.414213562 and `integral(x, x, 0, 2)*3 [°] =` gives 0.1047197551. Both show a warning | Check the integral on a separate line. For the square root, `sqrt(integral(x, x, 0, 2)) =` gives the same value with the verified badge |
| The arrow cannot sum or multiply vector elements using a variable index | With `v := [1 \| 2 \| 3]`, MC rejects `sum(k, 1, 3, v_[k]) →` | Use `sum(k, 1, 3, v_[k]) =` to get 6 |
| The integral of the absolute value of a complex number is refused with `=` | `integral(abs(1+i*x)^2, x, 0, 3) =` | Use the arrow: it gives 12. Or write the absolute value without the i: `integral(1+x^2, x, 0, 3) =` |
| The rectified sine, over many cycles or at high frequency, is refused with `=` | `integral(abs(sin(377*x)), x, 0, 1) =` | Use the arrow: it gives 241/377 - cos(377)/377. Or integrate half a cycle and multiply |
| The arrow does not solve the absolute value of a sine times another function | `integral(abs(sin(x))*exp(-x), x, 0, 10) →` | Use `=` |
| Up to infinity, a function that oscillates without stopping is not confirmed with `=` | `integral(sin(x)/x, x, 0, ∞) =` | Use the arrow: it gives π/2 |
| The function grows too fast at one end | `integral(x^(-0.9), x, 0, 1) =` | Store the antiderivative and subtract: `F(x) := x^0.1/0.1` and `F(1)-F(0) =` gives 10 |

### Comparing and rounding

| What happens | Example | What to do |
|---|---|---|
| The result matches an exact number in all the digits checked, but there is no proof. The answer comes out as equal, with a warning | `integral(floor(x), x, 0, 5) == 10 =` gives 1 and warns | Nothing: the warning only says that the proof is missing |
| Two almost equal values, without proof that they are equal or different: the line refuses | `integral(sqrt(1 - x^2), x, -1, 1) == π/2 =` answers "Could not confirm the value precisely" | Round before comparing: `round(x, 10) == round(y, 10)` |

### Sums

| What happens | Example | What to do |
|---|---|---|
| With the monthly rate taken from the annual one, the sum of the payments at present value minus the financed amount gives no answer from 11 payments on: it runs out of time or is refused | `i := (1 + 12%)^(1/12) - 1` and `sum(k, 1, 12, PMT/(1 + i)^k) - 1000` | Ask only for the sum, which gives 1000, or the final balance: `1000*(1 + i)^12 - PMT*((1 + i)^12 - 1)/i` gives 0 |
| `0^0` has no value, not even in the first term of a power series | with `x := 0`, `sum(k, 0, 3, x^k)` | Write the first term separately: `1 + sum(k, 1, 3, x^k)` |

### Very large numbers

| What happens | Example | What to do |
|---|---|---|
| An integer with tens of millions of digits runs out of time | `3^(10^8) =` | Work with the logarithm: `10^8*log(3) =` gives 47712125.47: the number has 47712126 digits |
| On a plot, a point above 1.8·10³⁰⁸ is left out, with a notice. In a formula, the number comes out right | `curve: exp(1000*x)` from 0 to 1 | Change the unit or the range, or plot the logarithm: `1000*x` |

### Temperature and rotation

| What happens | Example | What to do |
|---|---|---|
| Adding or multiplying temperatures moves the calculation to kelvin, and the result does not go back to °C on its own | `Tm := (T1 + T2)/2` and `Tm = [°C]` | Ask for `Tm - 0 [°C] = [Δ°C]`: with 80 °C and 20 °C, it gives 50 |
| MC rejects ranges of temperatures in °C or °F | `T := 10 [°C], 20 [°C]..50 [°C]` | Use kelvins, as in `T := (283.15, 293.15..323.15) [K]` |
| The arrow cannot calculate with °C or °F written directly in the expression | `20 [°C] + 5 [K] →` | Use `20 [°C] + 5 [K] =` to get 25 °C. To use the arrow, define `T := 20 [°C]` first. Then `T + 5 [K] →` gives the result in kelvins |
| A temperature written in kelvin does not come out in °C: the program does not know whether 300 K is a temperature or a difference, and asks for K or Δ°C | `T := 300 [K]` and `T = [°C]` | Ask for `T - 0 [°C] = [Δ°C]`: it gives 26.85, which is the temperature in °C |
| The program does not know whether a result is an angular velocity or a frequency. Asked for in Hz, `2*π*f` or a root with no number in front comes out with the rad/s number, and with a notice | `f := 60 [Hz]`, `ω := 2*π*f` and `ω = [Hz]` gives 377, with the notice | Ask for `ω = [rad/s]`. For the frequency, divide by 2π: `ω/(2*π) = [Hz]` gives 60 |
| There is no rpm unit, because `2·π·n` would count the 2π twice | `n := 1750 [rpm]` | Write `ω := (1750*2*π/60) [rad/s]` or `f := (1750/60) [Hz]` |

### Writing

| What happens | Example | What to do |
|---|---|---|
| A comma followed by three digits, outside a function, is refused, because it can be a thousands separator | `1,000` | Write `1000` (one thousand) or `1.000` (one) |
| With `=`, a range cannot serve as an integration or summation limit, a differentiation point or a factorial argument | With `x := 1..3`, MC rejects `integral(t, t, 0, x) =` and `x! =` | `integral(t, t, 0, x) →` gives 1/2, 2 and 9/2 with a warning that `=` did not verify them. For a sum or product, evaluate each value with `if`, as in `if(x > 0, sum(k, 1, x, k), 0) =` |
| `solve` rejects a range in the equation | With `x := 1..3`, MC rejects `solve(t^2 = x, t, 1) =` | Evaluate each value separately with `if(x > 0, solve(t^2 = x, t, 1), 0) =` |
| A plot requires real intermediate values, even when the final value is real | `ln(-1)*0 =` gives 0, but the plot of `ln(x)*0` has no points for negative x | Plot only the part where the logarithm is defined, or specify a separate expression for the rest of the domain |
| A line that starts with `not` and a space becomes text | `not a^2 > 5 =` | Use parentheses: `not(a^2 > 5) =` |
| In a section, after you drag a region far away inside it, close it, put another region beside it and open it, the order you see may not be the order of calculation | The outside region appears between two of the section and is calculated after them | Move the region below the section, or into it, and check the result |
| Two numbers typed in a formula with a space between them are refused: the space does not separate thousands and does not multiply | `5/1 000=` and `2 3=` | Write `5/1000=`, or add the sign: `2*3=` |
| Inside a function or a matrix, a comma glued to three digits is refused, because it has two readings | `log(1,024) =` | For a single number, write `log(1024)` or `log(1.024)`. For two values, put a space: `log(1, 024)` |
| A number with another factor attached, in an exponent or below a fraction bar, has two readings: with `=` typed right away, the line refuses it and reminds you of the arrow key | `x^2y=` | For x²·y, press the `→` key after the 2. For the whole exponent, write `x^(2y)=` |
| The notice about a trapped calculation is not kept in the file: after you save, close and open the sheet again, the line shows without it. The calculation is still the one drawn on the line, with the same result | with `k := 4`, `(k^2+9)/5=` typed straight through is k to the power 2+9, all divided by 5, and gives 838860.8 | When you see the notice, fix the line before saving: press the `→` key after the 2. In a sheet you have opened, check in the drawing what is in the exponent, below the fraction bar and inside the root |
| In the calculation, the text made by `text` always has a decimal comma, whatever the language shows, so that the worksheet gives the same result in every language | `text(2.5, 1) == "2.5"` gives 0 | Compare two calculated texts, or compare the numbers: `text(2.5, 1) == text(x, 1)` |
| The exponent after the unit is refused, because it has two readings | `5 [m]^2` | Write `5 [m^2]` or `(5 [m])^2` |
| `root(x, 3)` with a letter does not come out in the answer with the arrow | `derivative(root(x, 3), x) →` | Write `x^(1/3)`, or give the point: `derivative(root(x, 3), x, 8) →` |
| Text pasted from a PDF with a 10 and one or two digits stuck to it is refused, with the two readings, because PDFs often lose the exponent | Pasting `200·109`: it can be 200 times 10⁹ or 200 times 109 | Write one of the two forms the message shows. With an asterisk, `200*109` is an ordinary product. MC still rejects ambiguous pasted expressions such as `2.5*102` when the coefficient has a decimal point and is at least 1 but less than 10 |
| The spreadsheet negative, in parentheses, is only recognized alone or before a plus or a minus. Followed by times, division, a power or a unit, it counts as positive | Pasting `(120.00)/2` gives 60 | Write the sign: `-120.00/2` |
| After an operator, parentheses around a pasted number do not make it negative | Pasting `50 - (120.00)` gives −70 and `20 + (120.00)` gives 140 | Include the minus sign, as in `20 + (-120.00)` |
| With a variable and a quantity in different units of the same dimension, the arrow may leave `max` or `min` unevaluated | With `F := 10 [N]`, `max(F, 2 [kN]) →` returns the expression | Use `max(F, 2 [kN]) =` to get 2000 N |
| Columns separated by commas, without a title and with `%` or a unit at the end of the line, come in as a single column, with a warning | `795,50%` and `743,42%` become 795.50 and 743.42, in %; they could be 795 and 50% | Put in the title with the unit and remove the `%` from the cells: `Lote,Umidade (%)` and `795,50` give two columns |
| In a student field without a unit in the formula, the student writes their own. After saving and reopening, that unit is part of the formula, and in the field only the number changes | The student wrote `250 [g]`, saved and wanted `250 [kg]` | Write the value in the unit that is there: with `[g]`, 250 kg are 250000. Or unlock the worksheet, select the definition, use Insert → Student field → Unmark as field and write the definition again |
| Eigenvalues that differ by less than one part in 10¹⁶ may come out of order | the matrix with 1 + 10⁻²⁰, 1 and 1 − 10⁻²⁰ on the diagonal | The values are right; only the order may change |
| The eigenvalues of a 5×5 or larger matrix with determinant zero are refused with `=` | `A := [2,-1,0,0,-1\|-1,2,-1,0,0\|0,-1,2,-1,0\|0,0,-1,2,-1\|-1,0,0,-1,2]` and `eigenvals(A) =` | Use the arrow: `eigenvals(A) →` gives all five. The zero comes out as a number near 10⁻⁴⁰ |
| A function without parentheses with a number attached is refused, and the message shows both readings | `cos 2x` | Write `cos(2x)` or `cos(2)·x` |

### Screen language

| What happens | Example | What to do |
|---|---|---|
| In English and Chinese, when the decimal separator is a point, MC rejects an ambiguous comma in a matrix | `[1,200.50]` could mean one number or two | For one number, write `1200.50` without a thousands separator. For two, add a space after the comma, as in `[1, 200.50]` |
| The Start menu shortcuts stay in Portuguese in 1.1, also with the screen in English | `Desinstalar o MC Livre` (Uninstall MC Livre) | The program is the same; choose the screen language in View → Language |

### Time

Each calculation has up to 35 seconds, and the whole worksheet, up to 90. An integral or derivative has up to 25 seconds of processor time. On a slow or busy computer, a calculation that usually answers may run out of time: calculate again with fewer programs open.
The process that calculates uses at most 1 GB of memory. If a calculation asks for more, it stops and the line warns, without freezing the computer.

### AI agent

The use of MC Livre by an AI agent is experimental in 1.1. Check in the worksheet what the agent writes.
