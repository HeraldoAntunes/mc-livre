# MC Livre — © 2026 Heraldo Antunes — Licença MIT (ver LICENSE)
# SPDX-FileCopyrightText: 2026 Heraldo Antunes
# SPDX-License-Identifier: MIT
# Monta o mc-motor com o Python embutido oficial do python.org, sem PyInstaller (a receita do Giz Livre desde a 1.16.0,
# zero alertas no VirusTotal; o pacote com PyInstaller a59c2512 deu 2 de 73). Ambiente de build recriado do zero com
# as dependências fixadas por hash; o Python embutido vem de build\cache, conferido pelo SHA-256 fixado.
# Não envia nada a lugar nenhum: a conferência no VirusTotal é feita à parte, antes de publicar.
# Uso (PowerShell 7, dentro de motor\):  pwsh -NoProfile -File empacotar\montar.ps1
$ErrorActionPreference = 'Stop'
$motor = Split-Path $PSScriptRoot -Parent
Set-Location $motor
$py313 = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
Remove-Item -Recurse -Force .venv-build -ErrorAction SilentlyContinue
uv venv .venv-build --python $py313 | Out-Host
uv pip install --python .venv-build\Scripts\python.exe --require-hashes -r empacotar\requirements-build.txt | Out-Host
if ($LASTEXITCODE) { throw 'não instalou as dependências do build' }
Remove-Item -Recurse -Force build\dist -ErrorAction SilentlyContinue
& .venv-build\Scripts\python.exe -I empacotar\montar_embutido.py
if ($LASTEXITCODE) { throw 'a montagem falhou' }
# Inventário do pacote (quarta auditoria, B04): cada arquivo do mc-motor com o resumo SHA-256, o tamanho e o caminho
# relativo com /, separados por dois espaços. O instalador da janela (janela/src/instalador.rs) confere a pasta mc-motor
# do zip contra ele antes de trocar o programa instalado: um arquivo que falta ou truncado recusa a atualização.
$dist = (Resolve-Path build\dist\mc-motor).Path
$inventario = Join-Path $dist 'INVENTARIO.txt'
Remove-Item $inventario -ErrorAction SilentlyContinue
$linhas = Get-ChildItem -LiteralPath $dist -Recurse -File | Where-Object { $_.FullName -ne $inventario } |
  Sort-Object FullName | ForEach-Object {
    $rel = $_.FullName.Substring($dist.Length).TrimStart('\').Replace('\', '/')
    '{0}  {1}  {2}' -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.Length, $rel
  }
# Linha de fim (quinta auditoria, C04): a última linha diz quantas linhas vêm acima e o SHA-256 dos bytes delas; o
# instalador recusa a lista cortada, sem esta linha ou com a contagem ou o resumo que não batem (resumo.rs,
# ler_inventario_fechado).
$utf8 = [Text.UTF8Encoding]::new($false)
$corpo = ($linhas -join "`n") + "`n"
$resumoCorpo = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($utf8.GetBytes($corpo))).ToLower()
$fim = 'fim  {0}  {1}' -f $linhas.Count, $resumoCorpo
[IO.File]::WriteAllText($inventario, ($corpo + $fim + "`n"), $utf8)
"INVENTARIO.txt: $($linhas.Count) arquivos, $fim"
