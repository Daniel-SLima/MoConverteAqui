$ErrorActionPreference = "Stop"

$repositoryRoot = Split-Path -Parent $PSCommandPath
Set-Location $repositoryRoot

python -m PyInstaller --noconfirm --clean --windowed --name MoOrganizaAqui --icon assets\moorganiza-logo.ico --add-data "assets\moorganiza-logo.ico;assets" --paths src --collect-all fitz --collect-all PIL --collect-all pypdf src/moorganiza/__main__.py

$executable = Join-Path $repositoryRoot "dist\MoOrganizaAqui\MoOrganizaAqui.exe"
if (-not (Test-Path -LiteralPath $executable -PathType Leaf)) {
    throw "PyInstaller completed without creating $executable"
}

Write-Host "Built $executable"
