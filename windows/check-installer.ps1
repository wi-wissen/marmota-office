# SPDX-License-Identifier: AGPL-3.0-only
# Installs the given setup file for the current user, checks the start menu and the start without a window, and
# removes it again.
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

# Started with the computer: no window, but ready for the first file
$env:EO_DESKTOP_PROFILE = Join-Path $env:TEMP 'marmota-check'
New-Item -ItemType Directory -Force $env:EO_DESKTOP_PROFILE | Out-Null
Set-Content (Join-Path $env:EO_DESKTOP_PROFILE 'desktop-settings.json') '{"recents":[],"fontConsent":false,"keepReadyInBackground":true}'
$env:EO_PERF_TRACE = Join-Path $env:EO_DESKTOP_PROFILE 'trace.jsonl'
$app = Start-Process $link.TargetPath '--background' -PassThru
for ($i = 0; $i -lt 120 -and -not ((Test-Path $env:EO_PERF_TRACE) -and (Select-String -Quiet '"warm-editor-ready"' $env:EO_PERF_TRACE)); $i++) { Start-Sleep 1 }
if ($i -ge 120) { throw 'Not ready in the background after two minutes' }
$app.Refresh()
if ($app.HasExited) { throw 'Ended instead of staying in the background' }
if ($app.MainWindowHandle -ne 0) { throw "A window came up: $($app.MainWindowTitle)" }
"Ready in the background after about $i s, without a window"
Stop-Process -Id $app.Id -Force
Start-Sleep 3
Remove-Item Env:EO_DESKTOP_PROFILE, Env:EO_PERF_TRACE

$run = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
if (-not (Test-Path $run)) { New-Item $run -Force | Out-Null }
Set-ItemProperty $run 'net.wi7.MarmotaOffice' "`"$($link.TargetPath)`" --background" # as the option does it
$remove = (Get-ChildItem $folder -Filter 'Uninstall*.exe').FullName
Run $remove @('/S', '/currentuser')
for ($i = 0; $i -lt 90 -and (Test-Path $link.TargetPath); $i++) { Start-Sleep 1 } # it goes on in a copy of itself
Start-Sleep 3
foreach ($name in $apps.Keys) { if (Test-Path (Join-Path $menu "$name.lnk")) { throw "$name is still in the start menu" } }
if ((Get-Item $run).Property -contains 'net.wi7.MarmotaOffice') { throw 'Still starts with the computer after removing it' }
'Installed, checked and removed.'
