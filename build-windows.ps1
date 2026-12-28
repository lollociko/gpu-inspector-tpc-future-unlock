param(
    [ValidateSet('CLI', 'Desktop', 'Both')][string]$Edition = 'Both',
    [string]$Destination = (Join-Path $PSScriptRoot 'dist'),
    [string]$BuildDirectory = (Join-Path $PSScriptRoot 'build')
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $gpuReportTemplate = (Resolve-Path -LiteralPath 'report_template.html').Path
    $gpuAppIcon = (Resolve-Path -LiteralPath 'assets/gpu-inspector.ico').Path
    New-Item -ItemType Directory -Path $BuildDirectory -Force | Out-Null
    if ($Edition -in @('CLI', 'Both')) {
        python -m PyInstaller --noconfirm --clean --onefile --console --noupx --exclude-module tkinter --name gpu-inspector --icon $gpuAppIcon --add-data "$gpuReportTemplate;." --distpath (Join-Path $Destination 'CLI') --workpath (Join-Path $BuildDirectory 'CLI') --specpath $BuildDirectory gpu_cli.py
        if ($LASTEXITCODE -ne 0) { throw 'CLI build failed.' }
    }
    if ($Edition -in @('Desktop', 'Both')) {
        python -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --name GPU-Inspector-Desktop --icon $gpuAppIcon --add-data "$gpuAppIcon;." --add-data "$gpuReportTemplate;." --distpath (Join-Path $Destination 'Desktop') --workpath (Join-Path $BuildDirectory 'Desktop') --specpath $BuildDirectory gpu_desktop.py
        if ($LASTEXITCODE -ne 0) { throw 'Desktop build failed.' }
    }
    Write-Output $Destination
} finally {
    Pop-Location
}
