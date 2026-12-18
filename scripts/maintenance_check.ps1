param(
    [string]$AppUrl = "",
    [string]$UploadDir = $(if ($env:UPLOAD_DIRECTORY) { $env:UPLOAD_DIRECTORY } else { "uploads/resumes" }),
    [string]$LogDir = "logs",
    [string]$BackupDir = "backups"
)

$ErrorActionPreference = "Continue"
$expectedModelHash = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"

Write-Host "=== CareerAI Maintenance & Health Check ==="

# 1. Java & Maven check
$javaVer = (cmd /c "java -version 2>&1" | Out-String).Trim()
Write-Host "[Java] $javaVer"
$mvnCmd = Get-Command mvn -ErrorAction SilentlyContinue
Write-Host "[Maven] $(if ($mvnCmd) { $mvnCmd.Source } else { 'NOT INSTALLED' })"

# 2. SBERT model & vocab check
$modelPath = "models/all-MiniLM-L6-v2/model.onnx"
$vocabPath = "models/all-MiniLM-L6-v2/vocab.txt"
if ((Test-Path -LiteralPath $modelPath) -and (Test-Path -LiteralPath $vocabPath)) {
    $actualHash = (Get-FileHash -LiteralPath $modelPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $vocabSize = (Get-Item -LiteralPath $vocabPath).Length
    Write-Host "[SBERT] model.onnx present (hash match: $($actualHash -eq $expectedModelHash)), vocab.txt size: $vocabSize bytes"
} else {
    Write-Host "[SBERT] MISSING model.onnx or vocab.txt"
}

# 3. Upload storage check
if (Test-Path -LiteralPath $UploadDir) {
    $uploads = Get-ChildItem -LiteralPath $UploadDir -File | Where-Object { $_.Name -ne ".gitkeep" }
    $totalBytes = ($uploads | Measure-Object -Property Length -Sum).Sum
    if (-not $totalBytes) { $totalBytes = 0 }
    Write-Host "[Storage] $UploadDir : $($uploads.Count) files, $([math]::Round($totalBytes / 1MB, 2)) MB"
} else {
    Write-Host "[Storage] $UploadDir does not exist"
}

# 4. Backup freshness check
if (Test-Path -LiteralPath $BackupDir) {
    $latestSql = Get-ChildItem -LiteralPath $BackupDir -Filter "*.sql" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $latestSnap = Get-ChildItem -LiteralPath (Join-Path $BackupDir "resumes/snapshots") -Filter "snapshot_*.json" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    Write-Host "[Backups] Latest DB dump: $(if ($latestSql) { "$($latestSql.Name) ($($latestSql.LastWriteTime))" } else { 'none' })"
    Write-Host "[Backups] Latest Resume snapshot: $(if ($latestSnap) { "$($latestSnap.Name) ($($latestSnap.LastWriteTime))" } else { 'none' })"
} else {
    Write-Host "[Backups] No backups directory found"
}

# 5. Error log check
$errLog = Join-Path $LogDir "career-guidance-error.log"
if (Test-Path -LiteralPath $errLog) {
    $errLines = Get-Content -LiteralPath $errLog -Tail 20
    Write-Host "[Logs] $errLog tail lines: $($errLines.Count)"
} else {
    Write-Host "[Logs] No error log file at $errLog yet"
}

# 6. Live HTTP health probe (only if AppUrl is provided)
if ($AppUrl) {
    $healthUri = $AppUrl.TrimEnd('/') + "/health"
    try {
        $resp = Invoke-RestMethod -Uri $healthUri -TimeoutSec 5
        Write-Host "[Health] $healthUri -> status=$($resp.status), db=$($resp.database), sbert=$($resp.sbert_available)"
    } catch {
        Write-Host "[Health] FAILED to reach $healthUri : $($_.Exception.Message)"
    }
}
