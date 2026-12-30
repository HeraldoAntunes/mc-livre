<!-- MC Livre · © 2026 Heraldo Antunes · SPDX-License-Identifier: MIT -->
<p align="center"><img src="docs/img/icone.svg" alt="" width="120"></p>

<h1 align="center">MC Livre <img src="docs/img/bandeira-brasil.svg" alt="巴西" title="巴西制作" width="20" height="14"></h1>

<p align="center"><a href="README.md">Português</a> · <a href="README.en.md">English</a> · <a href="README.es.md">Español</a> · <b>简体中文</b> · <a href="README.ru.md">Русский</a></p>

<p align="center"><b>自由、离线的工程计算书：一张从上到下自动计算的计算表。</b><br>
用数学记法书写带单位的公式，结果立即显示。支持复数、矩阵、方程组、二维和三维图形、PDF 以及复制为图像。
自由、免费，无需联网。</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/v/release/HeraldoAntunes/mc-livre?include_prereleases&label=%E7%89%88%E6%9C%AC" alt="版本"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/%E8%AE%B8%E5%8F%AF%E8%AF%81-MIT-blue" alt="MIT 许可证"></a>
  <a href="https://doi.org/10.5281/zenodo.25613766"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25613766.svg" alt="DOI"></a>
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><img src="https://img.shields.io/github/downloads/HeraldoAntunes/mc-livre/total?label=%E4%B8%8B%E8%BD%BD%E9%87%8F" alt="下载量"></a>
  <br>
  <a href="#系统要求"><img src="https://img.shields.io/badge/%E6%B5%8B%E8%AF%95%E7%8E%AF%E5%A2%83-Windows%2011-0078D6" alt="已在 Windows 11 上测试"></a>
  <a href="#系统要求"><img src="https://img.shields.io/badge/%E9%80%82%E7%94%A8%E4%BA%8E-Windows%2010%20%E5%92%8C%2011-0078D6" alt="适用于 Windows 10 和 11"></a>
  <img src="https://img.shields.io/badge/%E8%81%94%E7%BD%91-%E4%B8%8D%E9%9C%80%E8%A6%81-2b8a3e" alt="无需联网">
  <a href="docs/MCP.md"><img src="https://img.shields.io/badge/%E6%99%BA%E8%83%BD%E4%BD%93-MCP-6f42c1" alt="智能体：MCP"></a>
  <br>
  <img src="https://img.shields.io/badge/%E5%BC%80%E5%8F%91%E8%AF%AD%E8%A8%80-Python-3572A5?logo=python&logoColor=white" alt="使用 Python 开发">
  <img src="https://img.shields.io/badge/%E5%BC%80%E5%8F%91%E8%AF%AD%E8%A8%80-TypeScript-3178C6?logo=typescript&logoColor=white" alt="使用 TypeScript 开发">
  <img src="https://img.shields.io/badge/%E5%BC%80%E5%8F%91%E8%AF%AD%E8%A8%80-Rust-dea584?logo=rust&logoColor=black" alt="使用 Rust 开发">
  <a href="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml"><img src="https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml/badge.svg" alt="测试"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/HeraldoAntunes/mc-livre"><img src="https://api.scorecard.dev/projects/github.com/HeraldoAntunes/mc-livre/badge" alt="OpenSSF Scorecard"></a>
</p>

<p align="center">
  <a href="https://github.com/HeraldoAntunes/mc-livre/releases"><b>⬇ 下载 MC Livre</b></a>
  &nbsp;·&nbsp; <a href="docs/GUIA-DE-USO.zh-CN.md">使用指南</a>
  &nbsp;·&nbsp; <a href="#programas-livres自由软件-">Programas Livres</a>
</p>

<p align="center"><img src="docs/img/zh-CN/capa.png" alt="MC Livre：钢板振动的计算表，包含频率公式、239.9 Hz 的结果以及钢板的彩色三维曲面" width="820"></p>

<p align="center">
  <a href="#下载哪个文件">下载</a> · <a href="#界面展示">界面展示</a> · <a href="#功能">功能</a> ·
  <a href="#键盘快捷键">快捷键</a> · <a href="#常见问题">常见问题</a> ·
  <a href="#测试">测试</a> · <a href="#隐私">隐私</a> · <a href="#programas-livres自由软件-">Programas Livres</a>
</p>

### 下载哪个文件？

**MC Livre 1.1.0**，适用于 Windows。要查看已安装的版本，请打开**帮助 → 关于**。

| 用途 | 下载 |
|---|---|
| **安装到电脑（Windows）** | [**Instalar-MCLivre-1.1.0.zip**](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/Instalar-MCLivre-1.1.0.zip) |
| 免安装使用（便携版，适合 U 盘） | [MCLivre-1.1.0-portatil.zip](https://github.com/HeraldoAntunes/mc-livre/releases/download/v1.1.0/MCLivre-1.1.0-portatil.zip) |

- **免费且自由**：采用 [MIT](LICENSE) 许可证。可以使用、复制、安装到任意数量的电脑上，也可以分发，只需保留许可声明。
- **无需联网，无需账号，没有广告**：计算都在您的电脑上完成。

> **声明**：这是一个独立项目，按现状提供，**不附带任何形式的担保**。用于实际项目之前，请先核对结果。MC Livre 与其他工程计算软件
> 没有关系；文中提到的商标归各自所有者所有。

> **语言**：从 1.1 版起，在 **视图 → 语言** 中选择程序语言：葡萄牙语或英语。西班牙语、简体中文和俄语为**实验性**：由 AI 翻译，未经母语者审校。
> 计算和文件在任何语言下都相同。1.0.0 版只有葡萄牙语界面。本页的公式使用葡萄牙语写法：函数名为 `sen`、`se`、`derivada`，小数用逗号，参数之间用 `;`，
> 例如 `round(2,675; 2)`。在中文界面中，函数名为英语（`sin`、`if`、`derivative`），并写成 `round(2.675, 2)`。正文中的数字使用小数点。

## 安装

1. 下载 **Instalar-MCLivre-1.1.0.zip** 并解压整个压缩包（右键，**全部解压缩**）。程序需要旁边的 `mc-motor` 文件夹；压缩包中的
   `LEIA-ME.txt`（葡萄牙语）也写有这些步骤。
2. 打开 **Instalar-MCLivre-1.1.0.exe**。它会询问是否安装：
   - **是**（Sim）：只为您的账户安装（不需要管理员权限），在开始菜单和桌面创建 **MC Livre** 快捷方式，并出现在“已安装的应用”中，
     可以从那里卸载；
   - **否**（Não）：直接从当前位置打开程序，不安装（适合 U 盘）。
3. 如果 Windows 提示发布者未知，请点击**更多信息**，再点击**仍要运行**：程序没有付费的数字签名。

卸载不会删除任何计算书。

### 校验下载的文件

每个版本都附带 `SHA256SUMS.txt`。在 PowerShell 中运行 `Get-FileHash .\Instalar-MCLivre-1.1.0.zip` 会显示 SHA-256，
它应与该文件对应行中的值相同。

## 1.1 版的新内容

上一个版本是 1.0.0。**如果您在使用它，请更新**：在某些情况下，它可能给出错误的数字而不提示。旧计算表中需要检查的内容见
[更新日志](CHANGELOG.md)（葡萄牙语）。

在 1.1 版中，单位 `[ano]`（年）等于整 365 天：`1600 [mm/ano] = [mm/d]` 得到每天 4.383561644 mm。五种语言都写作 `[ano]`。
另外，如果单位留在分母的数字旁边，而分子没有单位，程序会提示：要得到 10 m/s，请输入 `(36/3,6) [m/s]`，或在 `36/3,6` 之后按右箭头键。

## 界面展示

| RLC 电路：矩阵与特征值 | 梁：积分、支座反力与弯矩 |
|---|---|
| ![MC Livre 计算表：接在 12 V 上的 RLC 串联电路，包含带单位的数据、电路矩阵、复特征值，以及三种电阻下的电容电压，并标出峰值](docs/img/zh-CN/folha-rlc.png) | ![MC Livre 计算表：承受三角形分布荷载的梁，包含两个已验证的积分、用逆矩阵求解的方程组、12 kN 和 24 kN 的支座反力，以及三种荷载下的弯矩，并标出最大值](docs/img/zh-CN/folha-viga.png) |

| 带单位和换算的计算书 | 三维图形 |
|---|---|
| ![简支梁的示例计算书：荷载单位为 kN/m，最大弯矩单位为 kN·m，弯曲应力单位为 MPa](docs/img/memorial-unidades.png) | ![板上的压力曲面 p(x; y)，带色标和带单位的坐标轴](docs/img/grafico-3d.png) |
| **复数与矩阵** | **折叠的节、页眉与图形** |
| ![极坐标形式的相量、复阻抗，以及用逆矩阵求解的网孔方程组](docs/img/matriz-complexos.png) | ![RC 电路：数据节已折叠，带首页页眉和电容充电曲线](docs/img/secao-cabecalho.png) |

演示计算表（封面、电路和梁）是用程序的绘图代码绘制的，文字已翻译；其余画面是在程序中截取的。后四张图显示的是葡萄牙语界面。
所有计算书都是为演示而编写的示例。
封面、电路和梁的计算表在 [docs/exemplos](docs/exemplos) 中：下载 `.mcl` 文件，用程序打开即可。

## 功能

- **自由排布的计算表**：公式、文本、图像和图形可以放在页面的任意位置；计算从上到下进行，变量可以在下方重新定义。
- **二维数学记法**，边输入边排版：分数、幂、根式、下标、求和、矩阵和希腊字母，并带有函数面板和自动补全。
- **单位**贯穿所有计算，结果可以换算（`σ = [MPa]`），单位不匹配时会给出警告。
- **内置函数**（三角函数、对数、舍入、统计、文本、逻辑），复数（直角坐标和极坐标形式），向量和矩阵，方程组和求根，导数、积分、极限以及
  符号结果。
- **显示代入过程**：在一行中用数值代替变量，便于核对计算。
- **图形**：二维（函数、参数曲线、极坐标、点）和三维（曲面和曲线），坐标轴带单位。
- **数据表**：粘贴 Excel 单元格，或打开 `.xlsx` 电子表格或 CSV，并拟合直线、抛物线或指数曲线，同时绘出数据点。读法有歧义的数字，程序会询问。
- **学生填写栏**：学生填入一个值或从列表中选择，计算表的其余部分受到保护，避免误改。这不是考试防作弊措施。
- **可折叠的节**，也可以锁定；页眉和页脚可以直接在页面上编辑，支持字段（标题、日期、第 X 页共 Y 页、作者）和徽标。
- 将计算书导出为 **PDF**，或**复制为图像**（300 或 600 dpi），粘贴到 Word 或其他程序中。
- **不丢失工作**：持续保存恢复副本；如果窗口崩溃，再次打开时计算书会恢复。
- **AI 智能体（可选，默认关闭）**：通过 MCP 协议，智能体可以在选定的文件夹中读取、计算和创建计算书，并按权限级别控制。详情见
  [docs/MCP.md](docs/MCP.md)（葡萄牙语）。
- **`.mcl` 文件是纯文本**，便于保存和比较。格式见 [docs/FORMATO.md](docs/FORMATO.md)（葡萄牙语）。

## 使用方法

1. 点击计算表并输入：`R := 10 [kΩ]` 用于定义；`I = ` 用于求值；`/` 生成分数，`^` 生成幂。
2. 要以其他单位查看结果，请把单位写在等号后面：`I = [mA]`。
3. `Ctrl+G` 创建图形，`Ctrl+T` 创建文本；`Ctrl+Shift+E` 导出 PDF。
4. 用 `Ctrl+S` 保存：计算书会存为一个 `.mcl` 文件。

完整的分步说明见[使用指南](docs/GUIA-DE-USO.zh-CN.md)。在程序中按 `F1` 打开的指南目前只有葡萄牙语和英语。

## MC 如何计算导数和积分，以及它不保证什么

为了验证导数或积分，MC 会用另一种方法重新计算，并与将要显示的值进行比较。并非所有表达式都能这样验证。

- **已验证**（Conferido）表示 MC 已证明所显示的数是正确的。
- **⚠ 未验证**（Não conferido）表示 MC 不能保证这个数。请在变化点处拆分区间，或手工核对。
- **无定论**（Inconclusivo）表示 MC 没有得到可靠的数。数值计算的时限为 25 秒。如果 MC 证明导数不存在，会说明这一原因。

**“已验证”标记保证什么**

- **显示的数，每一位都是正确的**。MC 用两个数把真实值夹在中间，只有当这两个数按屏幕上的小数位数书写后都与您看到的数相同时，才给出标记。
  如果您更改小数位数，它会重新验证。
- **检查覆盖整个区间**。很窄的脉冲或除以零可能使证明无法完成。折点并不总会妨碍标记：例如，|x| 从 −1 到 2 的积分得 2.5，并获得标记。
- **对于符号形式的答案**（`derivada(x^3·sen(x); x) →`），等式通过代数方法证明，并用数值核对。它在两边都有定义的地方成立。

当您求某一点的导数、定积分，或它们的符号形式答案时，就可能得到标记；表达式可以包含 `+`、`−`、`·`、`/`、指数为数字的幂、根式、`sen`、`cos`、
`tg`、`exp`、`ln`、`π` 和 `e`。例如：`integral(sen(x); x; 0; π) =` 得 2，`integral(e^(-x^2); x; 0; 2) =` 得 0.8820813908，
`derivada(x^3·sen(x); x; 2) =` 得 7.58239443。
某一点的导数和定积分也支持单位、名称和计算表中的函数：`integral(q(x); x; 0; L) = [kN]`。您赋给名称的值按原样使用；标记验证的是用这些值
进行的计算。

**标记不保证什么**

- 不保证公式适用于您的问题。MC 验证的是计算，而不是方程、数据或单位的选择。
- 没有标记不代表计算是错的。“未验证”表示 MC 无法证明。

在含有 `se`、绝对值、`max` 或 `min`、无穷限、以 °C 或 °F 表示的温度、没有标记的名称，以及包含导数或积分的计算中，可能出现警告。快速振荡、超过 10⁹ 的中间值或验证时间用尽，也可能使证明无法完成。请查看每个结果的标记：从 0 到 1，`ln(x)` 的积分获得标记，而 `x·ln(x)` 的积分得 −0.25，并带有警告。

**出现“未验证”时怎么办**

1. 在函数发生变化的点处拆分积分，例如脉冲的起点和终点，或 `se` 的分界点。
2. 用手工计算或已知的例子核对。
3. 在计算书中记录该值是如何核对的。

**MC 为什么这样设计**

计算书的意义在于让人能够信任结果。一个看似正确的错误数字，比一条警告更糟糕。标记告诉您什么时候可以信任计算，什么时候需要再检查一遍。
计算书的技术责任仍由签署人承担。

## 如何解读图形

绘制函数图形时，MC 会根据计算表中的定义检查定义域。例如，如果 `a := 1/2`，`1/(x^2-a^2)` 的各分支会在 −0.5 和 0.5 处分开。
`x/(x^2+10^(-26))` 的曲线经过原点，因为分母始终为正。
对于参数曲线和极坐标曲线，MC 检查以参数表示的表达式。对于向量，它保持点的顺序。对数刻度在其坐标轴上只接受正值。

在实数图形中，对数的真数和底数必须为正，底数还必须不等于 1。例如，在 `log(1; x) + x + 1/2` 中，第一项只在计算有定义的地方为零。
曲线不包括 x ≤ 0 和 x = 1。
计算表也能计算复数，但这一功能不会扩大图形的定义域。

有限的网格可能显示不出很窄的分支。请增加点数，或缩小变化处附近的区间。当 MC 提示**连续性不确定，仅显示点**
（Continuidade incerta. Só pontos.）时，它会显示该曲线的采样点而不连线。请拆分区间并检查表达式。
图中画出的交点只是近似值。使用之前，请在公式中核实该根。

## 系统要求

适用于 Windows 10 和 11，使用 Windows 的 WebView2（两个系统均已预装）在独立窗口中运行。本版本在 Windows 11 上测试，也包括虚拟机；
在 Windows 10 上应当可以运行，但本版本尚未在该系统上验证。

## 测试

**自动测试**。公开代码每次改动后，GitHub 都会运行引擎、界面和窗口的测试。结果显示在本页顶部的**测试**徽章中，历史记录见
[Actions](https://github.com/HeraldoAntunes/mc-livre/actions/workflows/testes.yml)。

**1.0.0 准备阶段：**

| 测试内容 | 方式 |
|---|---|
| 计算引擎 | 超过 11,500 项测试 |
| 界面和窗口 | 超过 1,000 项测试 |
| 计算 | 超过 3.6 万个随机生成的计算，与正确值比较，没有一个出错 |
| 输入 | 在三种界面样式中各模拟输入 1,002 行，并在七种键盘布局下试验 |
| 实际使用 | 在 Windows 11 虚拟机中安装、输入、保存、崩溃后恢复、生成 PDF、覆盖安装和卸载 |
| 审查 | 27 轮审查，由未参与编写代码的其他 AI 助手完成 |

**未测试的内容**：Windows 10 和课堂上的长期使用。通过测试并不保证没有错误：请核对重要的结果。已知情况见
[1.1 版的限制](docs/LIMITES-CONHECIDOS-1.1.md)（葡萄牙语）。

要在您的电脑上运行测试，请参阅[如何贡献](.github/CONTRIBUTING.md)（葡萄牙语）。

## 键盘快捷键

| 按键 | 操作 | 按键 | 操作 |
|---|---|---|---|
| `Ctrl+N` / `Ctrl+O` | 新建 / 打开 | `Ctrl+S` | 保存 |
| `Ctrl+Z` / `Ctrl+Y` | 撤销 / 重做 | `Ctrl+F` | 查找 |
| `/` / `^` / `_` | 分数 / 幂 / 下标（在公式中） | `Ctrl+U` | 单位（在公式中） |
| `Ctrl+M` | 矩阵 | `Ctrl+.` | 符号结果（→） |
| `Ctrl+T` / `Ctrl+G` | 文本 / 图形 | `Ctrl+Enter` | 分页符 |
| `Ctrl+Shift+E` | 导出 PDF | `Ctrl+Shift+C` | 复制为图像 |
| `Ctrl+Shift+D` | 开启或关闭区域的计算 | `F9` | 重新计算 |
| `Ctrl+Shift+P` | 函数面板 | `F1` | 使用指南 |

完整列表在程序中：**帮助 → 键盘快捷键**（Ajuda → Atalhos do teclado）。

## 常见问题

**真的免费吗**？是的。它是自由软件（MIT 许可证）：可以使用、复制、安装到任意数量的电脑上，也可以分发。

**需要联网吗**？不需要。“关于”中的**检查是否有新版本**（Ver se há versão nova）只会在浏览器中打开下载页面。WebView2 可能会自行与 Microsoft
建立连接；请参阅“隐私”一节。

**我的计算书保存在哪里**？保存在您选择的位置：每份计算书是一个 `.mcl` 文件。当前打开的计算书的恢复副本在
`%LOCALAPPDATA%\br.gizlivre.mclivre` 中。启用 AI 智能体后，为计算书选定的文件夹中还会出现 `.mc-livre` 文件夹（请参阅“隐私”一节）。

**结果可靠吗**？引擎使用 SymPy 和 mpmath，尽可能使用精确数，之后使用 30 位数字；每个函数在测试中都有来自公开资料的参考案例。显示数值之前，
MC 会用更多位数重新计算并比较；如果无法确认，会给出警告或不显示数值。即便如此，项目的签署人仍需核对：程序不附带担保。

**为什么保存花了很长时间**？在进行较慢的计算时（最长 35 秒），保存、打开、化简和 AI 菜单都要等计算结束。如果您在计算期间连续编辑多次，
计算表可能会先重做已经过时的计算，然后才显示最后一次的结果。“取消”会立即响应。

**能打开其他计算软件的文件吗**？不能。MC Livre 有自己的格式（`.mcl`，纯文本），不读取也不写入其他软件的格式。

**杀毒软件报警了，安全吗**？每个版本在发布前都会在 VirusTotal 上检查，您也可以校验所下载文件的 SHA-256。出现“未知发布者”警告，是因为没有
付费的数字签名。请参阅 [SECURITY.md](.github/SECURITY.md)（葡萄牙语）。

**我发现了错误或有建议**。请提交 [issue](https://github.com/HeraldoAntunes/mc-livre/issues/new/choose)，或使用
**帮助 → 报告问题**（Ajuda → Relatar problema）。请发送一份专门用来说明问题的小型计算书。

## 技术

- **界面**：Svelte 5 和 TypeScript，配合 MathLive（二维公式编辑器）和 MathJax（复制为图像时的公式）。
- **计算引擎**：官方嵌入式 Python 3.13，配合 SymPy 和 mpmath；使用手写的封闭语法，不使用 `eval`。通过标准输入和输出与窗口通信，不使用网络端口。
- **窗口**：Tauri 2（Rust）和 Windows 的 WebView2；可执行文件自身完成安装和卸载，无需管理员权限。
- **学习参考与灵感来源**：[EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz)（MIT）。
- **库**：见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)（葡萄牙语）。

要了解代码，请参阅 [docs/ARQUITETURA.md](docs/ARQUITETURA.md)（葡萄牙语）。

## 隐私

MC Livre 无需联网即可使用，没有账号、广告或数据收集：程序不发送任何内容。

MC Livre 不会自行联网。“关于”中的**检查是否有新版本**会在您的浏览器中打开下载页面：程序不查询、不下载，也不安装任何内容。要更新，请下载安装用的
压缩包并覆盖安装；计算书会保留。

窗口使用 WebView2，这是 Microsoft 的组件，可能会自行与 Microsoft 建立连接。MC Livre 关闭了它的网络服务，但这并不保证完全没有网络流量。

计算书保存在您选择的位置。`%LOCALAPPDATA%\br.gizlivre.mclivre` 文件夹中存放当前打开的计算书的恢复副本、窗口位置，以及在您启用 AI 智能体时，
它的设置和它所做更改的记录；界面偏好（级别、面板、最近使用的文件）存放在窗口自身的存储中。AI 智能体默认关闭；启用后，它只能看到选定的文件夹，
并与本机上的程序通信，不经过网络。

启用智能体后，为计算书选定的文件夹还会在 `.mc-livre` 子文件夹中保存：`historico/`，即智能体更改过的每份计算书的先前副本（每份计算书最多
50 个副本或 30 天，最后一个副本永不删除）；以及 `agente.log`，即每次操作的记录（时间、工具、文件和区块 id，不含公式文本）。智能体删除的计算书会移到
同一文件夹中的 `lixeira/`。这些副本包含计算书的内容：如果该文件夹被同步（OneDrive、Google Drive 等），副本也会一起同步。要删除它们，请关闭
MC Livre 并删除 `.mc-livre` 文件夹（如有需要，也可删除 `lixeira`）。智能体读取的内容会发送给您使用的 AI 程序，由该程序按其自身的规则处理。

## 参与贡献

欢迎提出建议和修正。请参阅 [CONTRIBUTING.md](.github/CONTRIBUTING.md) 和 [SECURITY.md](.github/SECURITY.md) 中的安全政策（均为葡萄牙语）。
报告问题时请使用示例计算书，不要公开客户或工程项目的数据。

## 如何引用

如果在论文、文章或教学材料中使用了 MC Livre，请引用所用的版本。相关数据在 [CITATION.cff](CITATION.cff) 中；在 GitHub 上，
**Cite this repository** 按钮可以生成现成的引用（APA 或 BibTeX）。
DOI [10.5281/zenodo.25613766](https://doi.org/10.5281/zenodo.25613766) 始终指向最新版本；1.1.0 版的 DOI 是
[10.5281/zenodo.25735449](https://doi.org/10.5281/zenodo.25735449)，1.0.0 版的 DOI 是
[10.5281/zenodo.25613767](https://doi.org/10.5281/zenodo.25613767)。

> Antunes, H. (2026). *MC Livre: memória de cálculo livre* (v1.1.0) [Software]. https://github.com/HeraldoAntunes/mc-livre

## 在巴西的登记

本程序已在巴西国家工业产权局（INPI）登记，编号 **BR 51 2026 013511-7**（依据 1.0.0 版登记）。证书公布于 2026 年 12 月 29 日第 2921 期
《工业产权公报》。登记用于证明作者身份和日期；程序仍是自由软件，采用 MIT 许可证。

## 许可证与致谢

[MIT](LICENSE) © 2026 Heraldo Antunes。第三方组件保留各自的许可证，列于 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)（葡萄牙语），
全文见 [licencas/](licencas/)。

**致谢**：MC Livre 以 Engineering Paper LLC 的 [EngineeringPaper.xyz](https://github.com/mgreminger/EngineeringPaper.xyz)（MIT 许可证）
作为学习参考和灵感来源（带单位的计算表的构想和公式语法）。如何使用以及使用了哪个版本，见
[NOTICE-EngineeringPaper.md](NOTICE-EngineeringPaper.md)（葡萄牙语）。图标和界面图形是为 MC Livre 制作的。

**开发方式**：由 Heraldo Antunes 开发，并借助人工智能编程助手（Anthropic 的 Claude 和 OpenAI 的 Codex）作为工具。构思、决策、审查和测试均由作者完成，作者对程序负责。
参与情况和 AI 使用声明见 [AUTORES.md](AUTORES.md)（葡萄牙语）。

## Programas Livres（自由软件） <img src="docs/img/bandeira-brasil.svg" alt="巴西" title="巴西制作" width="20" height="14">

免费的开源程序，由一位教师为解决自己的日常需求而制作：授课、处理计算和文档，以及打理个人事务。每个程序都可独立运行，无需联网，无需账号。

### 用于授课

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-livre/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;Livre</b></td><td width="480">用触控笔、触摸或鼠标授课的电子白板</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-livre/releases/latest">下载</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/giz-na-tela/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Giz&nbsp;na&nbsp;Tela</b></td><td width="480">在电脑上打开的任何程序上方书写</td><td width="150"><a href="https://github.com/HeraldoAntunes/giz-na-tela">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/giz-na-tela/releases/latest">下载</a></td></tr>
</table>

### 用于工程与计算

<table>
<tr><td width="44"><img src="docs/img/icone.png" alt="" width="36"></td><td width="150"><b>MC&nbsp;Livre</b></td><td width="480"><b>工程计算表：带单位的公式、矩阵、图形和 PDF 计算书 · 您在这里</b></td><td width="150"><a href="https://github.com/HeraldoAntunes/mc-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/mc-livre/releases">试用</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/bancada-livre/main/src/assets/icone.svg" alt="" width="36"></td><td width="150"><b>Bancada&nbsp;Livre</b></td><td width="480">数字逻辑仿真器：逻辑门、74xx 集成电路、触发器和真值表</td><td width="150"><a href="https://github.com/HeraldoAntunes/bancada-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/bancada-livre/releases/latest">下载</a></td></tr>
</table>

### 实用工具

<table>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/tarja-livre/main/docs/img/icone.svg" alt="" width="36"></td><td width="150"><b>Tarja&nbsp;Livre</b></td><td width="480">遮盖 PDF 中的个人数据，遮盖后无法去除</td><td width="150"><a href="https://github.com/HeraldoAntunes/tarja-livre">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/tarja-livre/releases/latest">下载</a></td></tr>
<tr><td width="44"><img src="https://raw.githubusercontent.com/HeraldoAntunes/amplia/main/docs/img/icone.png" alt="" width="36"></td><td width="150"><b>Amplia</b></td><td width="480">将图像放大为海报，用 A4 纸打印</td><td width="150"><a href="https://github.com/HeraldoAntunes/amplia">GitHub</a>&nbsp;·&nbsp;<a href="https://github.com/HeraldoAntunes/amplia/releases">试用</a></td></tr>
</table>
