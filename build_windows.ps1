$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Write-Host "== AFTERGLOW FM: building Windows application ==" -ForegroundColor Cyan

python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }

python -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Installing build requirements failed." }

python -m PyInstaller --noconfirm --clean AFTERGLOW_FM.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

$testExe = "dist\AFTERGLOW FM\AFTERGLOW FM.exe"
if (-not (Test-Path -LiteralPath $testExe)) { throw "Frozen app executable not found: $testExe" }
& $testExe --self-test
if ($LASTEXITCODE -ne 0) { throw "Frozen app self-test failed with exit code $LASTEXITCODE" }

New-Item -ItemType Directory -Force -Path "installer-output" | Out-Null

$innoCandidates = @(
    (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 7\ISCC.exe"),
    (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
    (Join-Path $env:ProgramFiles "Inno Setup 7\ISCC.exe"),
    (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe")
)
$iscc = $innoCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1

if (-not $iscc) {
    $command = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($command) { $iscc = $command.Source }
}

if (-not $iscc) {
    throw "Inno Setup 6 or 7 was not found. Install it from https://jrsoftware.org/isdl.php and run this script again."
}

Write-Host "Using Inno Setup compiler: $iscc" -ForegroundColor Cyan
& $iscc "installer\AFTERGLOW_FM.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }

$installer = "installer-output\AFTERGLOW-FM-Setup-1.0.2.exe"
if (-not (Test-Path -LiteralPath $installer)) {
    throw "Installer output was not created: $installer"
}

Write-Host ""
Write-Host "SUCCESS: $installer" -ForegroundColor Green
