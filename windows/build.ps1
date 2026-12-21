# Genera ZORIA para Windows en dist\: servidor, lanzador e instalador.
# Requiere Python 3.9+, el SDK de .NET 10 e Inno Setup 6.
# Uso: powershell -ExecutionPolicy Bypass -File windows\build.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$build = Join-Path $root 'build\windows'
$dist = Join-Path $root 'dist'

function Invoke-Checked([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe termino con codigo $LASTEXITCODE" }
}

$init = Get-Content "$root\zoria\__init__.py" -Raw
$version = [regex]::Match($init, '__version__ = "([^"]+)"').Groups[1].Value
if (-not $version) { throw 'No se encontro la version en zoria\__init__.py' }
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) { throw 'Falta Inno Setup 6 (https://jrsoftware.org/isinfo.php)' }
Write-Host "ZORIA $version"

$python = "$build\venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Invoke-Checked 'python' @('-m', 'venv', "$build\venv") }
$pip = @('-m', 'pip', 'install', '-q', '--disable-pip-version-check')
Invoke-Checked $python ($pip + @('pyinstaller>=6', $root))
# Aunque la version no cambie, usar siempre el codigo actual
Invoke-Checked $python ($pip + @('--no-deps', '--force-reinstall', $root))

Push-Location $PSScriptRoot
try {
    Invoke-Checked $python @('-m', 'PyInstaller', '--noconfirm', '--log-level', 'ERROR',
        '--distpath', $dist, '--workpath', "$build\server", 'server.spec')
    Invoke-Checked 'dotnet' @('publish', 'launcher\ZORIA.Launcher.csproj', '-c', 'Release',
        '-o', $dist, "-p:Version=$version", '-v', 'quiet', '--nologo')
    Invoke-Checked $iscc @('/Q', "/DMyAppVersion=$version", 'zoria.iss')
} finally {
    Pop-Location
}
Write-Host "Listo: $dist\ZORIA-Setup-v$version.exe"
