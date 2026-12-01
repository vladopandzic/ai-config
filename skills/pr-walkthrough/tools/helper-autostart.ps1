<#
  Starts the walkthrough helper (ask_server.py) at every Windows sign-in, hidden, serving the walkthrough pages from the
  pr-review reviews folder, so pages opened through http://127.0.0.1:8799/ never ask for the key.

  pwsh -File helper-autostart.ps1            # add the sign-in shortcut and start the helper now
  pwsh -File helper-autostart.ps1 -Remove    # remove the shortcut and stop the helper
#>
param(
  [string]$Pages,
  [string]$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path,
  [int]$Port = 8799,
  [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$SHORTCUT_PATH = Join-Path ([Environment]::GetFolderPath('Startup')) 'pr-walkthrough-helper.lnk'
$SERVER_SCRIPT = Join-Path $PSScriptRoot 'ask_server.py'

function Stop-Helper {
  Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}

if ($Remove) {
  Remove-Item $SHORTCUT_PATH -ErrorAction SilentlyContinue
  Stop-Helper
  Write-Output 'Pomoćnik se više ne pokreće pri prijavi i zaustavljen je.'
  exit 0
}

if (-not $Pages) {
  $config = Join-Path $PSScriptRoot '..\..\pr-review\config.local.ps1'
  if (Test-Path $config) { . $config; $Pages = $ReviewsDir }
}
if (-not $Pages -or -not (Test-Path $Pages)) { throw 'Nema foldera sa stranicama: dodaj -Pages <folder> (inače ReviewsDir iz pr-review config.local.ps1).' }

$python = (Get-Command python -ErrorAction Stop).Source
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { throw "Nema pythonw.exe pokraj $python." }
$arguments = "-I `"$SERVER_SCRIPT`" --repo `"$Repo`" --pages `"$Pages`" --port $Port"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($SHORTCUT_PATH)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $Repo
$shortcut.WindowStyle = 7
$shortcut.Description = 'PR walkthrough pomoćnik'
$shortcut.Save()

Stop-Helper
Start-Process -FilePath $pythonw -ArgumentList $arguments -WorkingDirectory $Repo -WindowStyle Hidden
Write-Output "Pomoćnik se pokreće pri svakoj prijavi i sad radi: http://127.0.0.1:$Port/<putanja stranice u $Pages>"
