# Builds MusicBot.exe from launcher\Launcher.cs with the C# compiler that ships with Windows.
#   powershell -ExecutionPolicy Bypass -File launcher\build.ps1
# With -Client it also makes the client dist\MusicBot.exe: the token from .env and the
# GitHub repository are sewn into it (see src\music_bot\host\client_exe.py):
#   powershell -ExecutionPolicy Bypass -File launcher\build.ps1 -Client -Repo owner/music-bot
# (ASCII only on purpose: Windows PowerShell 5.1 misreads UTF-8 scripts without a BOM.)

param(
    [switch]$Client,
    [string]$Repo = '',
    [string]$Branch = ''
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path $csc)) {
    $csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
}
if (-not (Test-Path $csc)) { throw 'The .NET Framework C# compiler (csc.exe) was not found.' }

$icon = Join-Path $root 'src\music_bot\assets\icon.ico'
if (-not (Test-Path $icon)) { throw "No icon at $icon. Run: uv run python tools\make_icon.py" }

& $csc /nologo /target:winexe /platform:anycpu /optimize+ /codepage:65001 `
    "/out:$root\MusicBot.exe" "/win32icon:$icon" "/win32manifest:$PSScriptRoot\app.manifest" `
    /r:System.dll /r:System.Core.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll `
    /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll `
    "$PSScriptRoot\Launcher.cs"
if ($LASTEXITCODE -ne 0) { throw "csc failed with exit code $LASTEXITCODE" }

$exe = Get-Item "$root\MusicBot.exe"
Write-Host "Built $($exe.FullName) ($($exe.Length) bytes)"

if ($Client) {
    $uvArgs = @('run', '--no-dev', 'music-bot', 'build-exe')
    if ($Repo) { $uvArgs += @('--repo', $Repo) }
    if ($Branch) { $uvArgs += @('--branch', $Branch) }
    Push-Location $root
    try {
        & uv @uvArgs
        if ($LASTEXITCODE -ne 0) { throw "build-exe failed with exit code $LASTEXITCODE" }
    } finally {
        Pop-Location
    }
}
