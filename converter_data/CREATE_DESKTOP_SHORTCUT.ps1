$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$app = Join-Path $root 'converter_STL_to_Blueprint.pyw'
$pythonw = Get-Command 'pythonw.exe' -ErrorAction SilentlyContinue
if (-not $pythonw) {
    $python = Get-Command 'python.exe' -ErrorAction Stop
    $candidate = Join-Path (Split-Path -Parent $python.Source) 'pythonw.exe'
    if (-not (Test-Path $candidate)) { throw 'pythonw.exe was not found. Install Python with the Windows GUI launcher.' }
    $pythonwPath = $candidate
} else {
    $pythonwPath = $pythonw.Source
}
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'Approximately Up Converter.lnk'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonwPath
$shortcut.Arguments = '"' + $app + '"'
$shortcut.WorkingDirectory = $root
$shortcut.Description = 'Approximately Up STL to Blueprint Converter'
$icon = Join-Path $PSScriptRoot 'assets\AU_Converter.ico'
if (Test-Path $icon) { $shortcut.IconLocation = $icon }
$shortcut.Save()
Write-Host "Desktop shortcut created: $shortcutPath"
