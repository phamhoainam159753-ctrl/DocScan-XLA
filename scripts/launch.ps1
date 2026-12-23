param(
    [switch]$CheckOnly,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

$SkipBrowser = $NoBrowser.IsPresent -or ($env:DOCSCAN_NO_BROWSER -eq "1")
$Port = if ($env:PORT) { $env:PORT } else { "5000" }
$Url = "http://127.0.0.1:$Port"
$HealthUrl = "$Url/api/settings"
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$VenvPip = Join-Path $ProjectRoot ".venv\Scripts\pip.exe"
$RequirementsFile = Join-Path $ProjectRoot "requirements.txt"
$ProjectTessdata = Join-Path $ProjectRoot "tessdata"

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   DocScan XLA - Khoi chay tu dong 1-Click" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

# 1. Kiem tra & tao moi truong ao Python (.venv)
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Host "[1/4] Dang tao moi truong ao Python (.venv)..." -ForegroundColor Yellow
    $Created = $false
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try {
            & py -3.11 -m venv ".venv" 2>&1 | Out-Null
            if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $VenvPython)) {
                $Created = $true
            }
        } catch {} finally {
            $ErrorActionPreference = $prevPref
        }
    }
    if (-not $Created -and (Get-Command python -ErrorAction SilentlyContinue)) {
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try {
            & python -m venv ".venv"
            if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $VenvPython)) {
                $Created = $true
            }
        } finally {
            $ErrorActionPreference = $prevPref
        }
    }
    if (-not $Created) {
        Write-Host "[LOI] Khong tim thay Python 3.11 (hoac Python 3)." -ForegroundColor Red
        Write-Host "Vui long cai dat Python 3.11 tu https://www.python.org/downloads/ roi chay lai start.bat." -ForegroundColor Yellow
        exit 1
    }
    Write-Host "      -> Da tao .venv thanh cong." -ForegroundColor Green
} else {
    Write-Host "[1/4] Moi truong ao Python (.venv): OK" -ForegroundColor Green
}

# 2. Kiem tra & cai dat thu vien Python (chi cai khi thieu)
$CheckPkgsCmd = "import importlib.util, sys; pkgs = ('flask', 'cv2', 'numpy', 'PIL', 'reportlab', 'pytesseract', 'pypdf'); sys.exit(0 if all(importlib.util.find_spec(p) for p in pkgs) else 1)"
$prevPref = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    & $VenvPython -c $CheckPkgsCmd *> $null
    $PkgsExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevPref
}
if ($PkgsExitCode -ne 0) {
    Write-Host "[2/4] Dang cai dat cac thu vien Python can thiet..." -ForegroundColor Yellow
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $VenvPip install -r $RequirementsFile
        $PipExitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevPref
    }
    if ($PipExitCode -ne 0) {
        Write-Host "[LOI] Cai dat thu vien Python that bai. Kiem tra ket noi mang va thu lai." -ForegroundColor Red
        exit 1
    }
    Write-Host "      -> Da cai dat xong thu vien Python." -ForegroundColor Green
} else {
    Write-Host "[2/4] Thu vien Python: OK" -ForegroundColor Green
}

# 3. Kiem tra & cai dat Tesseract OCR + goi ngon ngu vie/eng
function Find-TesseractExe {
    $cmd = Get-Command tesseract -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -and (Test-Path -LiteralPath $cmd.Source)) {
        return $cmd.Source
    }
    $candidates = @(
        "C:\Program Files\Tesseract-OCR\tesseract.exe",
        "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        (Join-Path $env:LOCALAPPDATA "Programs\Tesseract-OCR\tesseract.exe")
    )
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    return $null
}

$TesseractExe = Find-TesseractExe
if (-not $TesseractExe) {
    Write-Host "[3/4] Chua co Tesseract OCR. Dang tai va cai dat tu dong (khong can quyen Admin)..." -ForegroundColor Yellow
    $InstallerUrl = "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe"
    $InstallerPath = Join-Path $env:TEMP "tesseract-ocr-setup.exe"
    $InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Tesseract-OCR"
    try {
        if (-not (Test-Path -LiteralPath $InstallerPath)) {
            Invoke-WebRequest -Uri $InstallerUrl -OutFile $InstallerPath
        }
        $proc = Start-Process -FilePath $InstallerPath -ArgumentList "/S", "/CURRENTUSER", "/D=$InstallDir" -Wait -PassThru
        if ($proc.ExitCode -ne 0) {
            throw "Bo cai Tesseract tra ve ma loi $($proc.ExitCode)"
        }
        $TesseractExe = Find-TesseractExe
    } catch {
        Write-Host "[CANH BAO] Khong the tu dong cai Tesseract OCR: $_" -ForegroundColor Yellow
        Write-Host "           Ung dung van chay duoc chuc nang quet & xuat PDF, nhung OCR se tam ngung." -ForegroundColor Yellow
    }
}

if ($TesseractExe) {
    $TessDir = Join-Path (Split-Path -Parent $TesseractExe) "tessdata"
    if (-not (Test-Path -LiteralPath $TessDir)) {
        New-Item -ItemType Directory -Force -Path $TessDir | Out-Null
    }
    foreach ($lang in @("eng", "vie")) {
        $targetFile = Join-Path $TessDir "$lang.traineddata"
        if (-not (Test-Path -LiteralPath $targetFile)) {
            $localBackup = Join-Path $ProjectTessdata "$lang.traineddata"
            if (Test-Path -LiteralPath $localBackup) {
                Copy-Item -LiteralPath $localBackup -Destination $targetFile -Force
                Write-Host "      -> Da sao chep $lang.traineddata tu thu muc du an." -ForegroundColor Green
            } else {
                Write-Host "      -> Dang tai mo hinh ngon ngu $lang.traineddata..." -ForegroundColor Yellow
                $langUrl = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/$lang.traineddata"
                try {
                    Invoke-WebRequest -Uri $langUrl -OutFile $targetFile
                } catch {
                    Write-Host "[CANH BAO] Khong tai duoc $lang.traineddata: $_" -ForegroundColor Yellow
                }
            }
        }
    }
    $hasEng = Test-Path -LiteralPath (Join-Path $TessDir "eng.traineddata")
    $hasVie = Test-Path -LiteralPath (Join-Path $TessDir "vie.traineddata")
    if ($hasEng -and $hasVie) {
        Write-Host "[3/4] Tesseract OCR (vie+eng): OK" -ForegroundColor Green
    } else {
        Write-Host "[3/4] Tesseract OCR: Da tim thay, nhung thieu goi ngon ngu vie/eng." -ForegroundColor Yellow
    }
}

if ($CheckOnly) {
    Write-Host "[4/4] Che do kiem tra (-CheckOnly): Moi thu da san sang!" -ForegroundColor Green
    exit 0
}

# 4. Khoi chay server Flask & tu dong mo trinh duyet
function Test-ServerReady {
    param([string]$CheckUrl)
    try {
        $resp = Invoke-WebRequest -Uri $CheckUrl -UseBasicParsing -TimeoutSec 2
        return ($resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

if (Test-ServerReady -CheckUrl $HealthUrl) {
    Write-Host "[4/4] Ung dung da dang chay tai $Url" -ForegroundColor Green
    if (-not $SkipBrowser) {
        Start-Process $Url
    }
    exit 0
}

Write-Host "[4/4] Dang khoi chay DocScan XLA tai $Url ..." -ForegroundColor Cyan
Write-Host "      Giu cua so nay mo khi su dung. Nhan Ctrl+C hoac dong cua so de tat." -ForegroundColor Gray
Write-Host ""

$BrowserJob = $null
if (-not $SkipBrowser) {
    $BrowserJob = Start-Job -ScriptBlock {
        param($TargetUrl, $PollUrl)
        for ($i = 0; $i -lt 30; $i++) {
            Start-Sleep -Milliseconds 500
            try {
                $r = Invoke-WebRequest -Uri $PollUrl -UseBasicParsing -TimeoutSec 2
                if ($r.StatusCode -eq 200) {
                    Start-Process $TargetUrl
                    break
                }
            } catch {}
        }
    } -ArgumentList $Url, $HealthUrl
}

try {
    $prevNoBrowser = $env:DOCSCAN_NO_BROWSER
    $env:DOCSCAN_NO_BROWSER = "1"
    & $VenvPython "run.py"
} finally {
    $env:DOCSCAN_NO_BROWSER = $prevNoBrowser
    if ($BrowserJob) {
        Stop-Job -Job $BrowserJob -ErrorAction SilentlyContinue | Out-Null
        Remove-Job -Job $BrowserJob -Force -ErrorAction SilentlyContinue | Out-Null
    }
}