$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (!(Test-Path -LiteralPath $python)) {
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Python ortamı oluşturulamadı." }
}
& $python -c "import struct; raise SystemExit(0 if struct.calcsize('P') == 8 else 1)"
if ($LASTEXITCODE -ne 0) { throw "64 bit Python gerekiyor." }
& $python -m pip install "PySide6>=6.6,<7" "psutil>=5.9,<8" "PyInstaller>=6,<7"
if ($LASTEXITCODE -ne 0) { throw "Paketler yüklenemedi." }
$work = Join-Path ([IO.Path]::GetTempPath()) ("YAVER-build-" + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $work | Out-Null
try {
    $icon = Join-Path $PSScriptRoot "yaver.ico"
    $source = Join-Path $PSScriptRoot "yaver.py"
    & $python -m PyInstaller --noconfirm --clean --onefile --windowed --name YAVER --icon $icon --add-data ($icon + ";.") --distpath $PSScriptRoot --workpath (Join-Path $work "work") --specpath $work $source
    if ($LASTEXITCODE -ne 0) { throw "EXE oluşturulamadı. YAVER açıksa kapatın." }
} finally {
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host ("Hazır: " + (Join-Path $PSScriptRoot "YAVER.exe"))
Write-Host "Paylaşmak için yalnızca bu EXE yeterli. Kurulum, açılış ekranındaki Bilgisayara kur düğmesindedir."
