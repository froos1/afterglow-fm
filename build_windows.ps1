$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Write-Host "== AFTERGLOW FM: building Windows application ==" -ForegroundColor Cyan

python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }

python -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Installing build requirements failed." }

python -m PyInstaller --noconfirm --clean AFTERGLOW_FM.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

python -m PyInstaller --noconfirm --clean --distpath dist-diagnostics --workpath build-diagnostics AFTERGLOW_FM_DIAGNOSTICS.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller diagnostic build failed." }

$testExe = "dist-diagnostics\AFTERGLOW FM Diagnostics\AFTERGLOW FM Diagnostics.exe"
$testLog = Join-Path $env:TEMP "afterglow_fm_self_test.log"
$consoleLog = Join-Path $env:TEMP "afterglow_fm_self_test_console.log"
if (-not (Test-Path -LiteralPath $testExe)) { throw "Diagnostic executable not found: $testExe" }
if (Test-Path -LiteralPath $testLog) { Remove-Item -LiteralPath $testLog -Force }
if (Test-Path -LiteralPath $consoleLog) { Remove-Item -LiteralPath $consoleLog -Force }
& $testExe --self-test 2>&1 | Tee-Object -FilePath $consoleLog
$testExit = $LASTEXITCODE
if ($testExit -ne 0) {
    if (Test-Path -LiteralPath $consoleLog) { Get-Content -LiteralPath $consoleLog }
    if (Test-Path -LiteralPath $testLog) { Get-Content -LiteralPath $testLog }
    throw "Frozen diagnostic self-test failed with exit code $testExit"
}
if (-not (Select-String -Path $testLog -Pattern "^RESULT: SUCCESS$" -Quiet)) {
    throw "Frozen diagnostic self-test report did not succeed."
}


$buildDir = "dist\AFTERGLOW FM"
$installerExe = Join-Path $buildDir "AFTERGLOW FM.exe"
$pythonDll = Join-Path $buildDir "_internal\python311.dll"
if (-not (Test-Path -LiteralPath $installerExe)) { throw "PyInstaller app executable is missing: $installerExe" }
if (-not (Test-Path -LiteralPath $pythonDll)) { throw "PyInstaller Python runtime DLL is missing: $pythonDll" }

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

$installer = "installer-output\AFTERGLOW-FM-Setup-1.0.6.exe"
if (-not (Test-Path -LiteralPath $installer)) {
    throw "Installer output was not created: $installer"
}

$hash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
$checksumFile = "$installer.sha256"
"$hash  $([System.IO.Path]::GetFileName($installer))" | Set-Content -LiteralPath $checksumFile -Encoding ascii -NoNewline

Write-Host ""
Write-Host "SUCCESS: $installer" -ForegroundColor Green
Write-Host "SHA256: $hash" -ForegroundColor Green
