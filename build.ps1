param(
    [switch]$SkipSmokeTest
)

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$exePath = Join-Path $PSScriptRoot 'dist\Fotoshrink.exe'

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python-Umgebung nicht gefunden: $python"
}

Push-Location $PSScriptRoot
try {
    Remove-Item -LiteralPath $exePath -Force -ErrorAction SilentlyContinue

    & $python -c "import tkinter; print('Tcl', tkinter.Tcl(useTk=False).eval('info patchlevel'))"
    if ($LASTEXITCODE -ne 0) { throw 'Tcl/Tk ist in dieser Python-Installation nicht verwendbar.' }

    & $python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Tests fehlgeschlagen (Exitcode $LASTEXITCODE)." }

    & $python -m PyInstaller --noconfirm --clean --onefile --windowed --name Fotoshrink --specpath build --distpath dist --workpath build fotoshrink.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller fehlgeschlagen (Exitcode $LASTEXITCODE)." }
    if (-not (Test-Path -LiteralPath $exePath -PathType Leaf)) { throw "EXE wurde nicht erstellt: $exePath" }
    if ((Get-Item -LiteralPath $exePath).Length -le 0) { throw "EXE ist leer: $exePath" }

    if (-not $SkipSmokeTest) {
        $smokeLocalAppData = Join-Path $env:TEMP "Fotoshrink-smoke-$PID"
        New-Item -ItemType Directory -Path $smokeLocalAppData -Force | Out-Null
        $previousLocalAppData = $env:LOCALAPPDATA
        try {
            $env:LOCALAPPDATA = $smokeLocalAppData
            $process = Start-Process -FilePath $exePath -PassThru
            Start-Sleep -Seconds 3
            $process.Refresh()
            if ($process.HasExited) {
                throw "EXE wurde gestartet, hat sich aber direkt beendet (Exitcode $($process.ExitCode))."
            }
            if ($process.MainWindowTitle -ne 'Fotoshrink') {
                throw "Das Hauptfenster wurde nicht erkannt (Fenstertitel: '$($process.MainWindowTitle)')."
            }
            Stop-Process -Id $process.Id -Force
        }
        finally {
            $env:LOCALAPPDATA = $previousLocalAppData
            Remove-Item -LiteralPath $smokeLocalAppData -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    Write-Host "Build erfolgreich: $exePath"
}
finally {
    Pop-Location
}
