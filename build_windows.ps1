$ErrorActionPreference = "Stop"

$repositoryRoot = Split-Path -Parent $PSCommandPath
Set-Location $repositoryRoot

python -m PyInstaller --noconfirm --clean --windowed --name MoConverteAqui --icon assets\moconverte-logo.ico --add-data "assets\moconverte-logo.ico;assets" --paths src --collect-all fitz --collect-all PIL --collect-all pypdf src/moconverte/__main__.py

$executable = Join-Path $repositoryRoot "dist\MoConverteAqui\MoConverteAqui.exe"
if (-not (Test-Path -LiteralPath $executable -PathType Leaf)) {
    throw "PyInstaller completed without creating $executable"
}

Write-Host "Built $executable"
