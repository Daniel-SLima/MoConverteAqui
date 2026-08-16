$ErrorActionPreference = 'Stop'

& "$PSScriptRoot\build_windows.ps1"
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" "$PSScriptRoot\installer\MoOrganizaAqui.iss"
