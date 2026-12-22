# SPDX-License-Identifier: AGPL-3.0-only
# Installs the given setup file for the current user, checks the start menu and removes it again.
param([Parameter(Mandatory)][string]$Setup)
$ErrorActionPreference = 'Stop'
$menu = [Environment]::GetFolderPath('Programs')
$apps = [ordered]@{ Documents = 'documents'; Spreadsheets = 'spreadsheets'; Presentations = 'presentations' }
function Run($file, $arguments) {
  $p = Start-Process $file -ArgumentList $arguments -PassThru
  if (-not $p.WaitForExit(300000)) { throw "$file did not finish" }
  if ($p.ExitCode) { throw "$file ended with $($p.ExitCode)" }
}
Run (Resolve-Path $Setup).Path @('/S', '/currentuser')
$shell = New-Object -ComObject WScript.Shell
foreach ($name in $apps.Keys) {
  $file = Join-Path $menu "$name.lnk"
  if (-not (Test-Path $file)) { throw "No start menu entry $name" }
  $link = $shell.CreateShortcut($file)
  $icon = $link.IconLocation -replace ',\d+$'
  "$name -> $($link.TargetPath) $($link.Arguments) [$icon]"
  if ($link.Arguments -ne "--app=$($apps[$name])") { throw "Wrong argument: $($link.Arguments)" }
  if (-not (Test-Path $link.TargetPath)) { throw "No program: $($link.TargetPath)" }
  if (-not (Test-Path $icon)) { throw "No icon: $icon" }
}
if (-not (Get-ChildItem $menu -Recurse -Filter 'Marmota Office.lnk')) { throw 'No start menu entry of the suite' }
$folder = Split-Path $link.TargetPath
$remove = (Get-ChildItem $folder -Filter 'Uninstall*.exe').FullName
Run $remove @('/S', '/currentuser')
for ($i = 0; $i -lt 90 -and (Test-Path $link.TargetPath); $i++) { Start-Sleep 1 } # it goes on in a copy of itself
Start-Sleep 3
foreach ($name in $apps.Keys) { if (Test-Path (Join-Path $menu "$name.lnk")) { throw "$name is still in the start menu" } }
'Installed, checked and removed.'
