param(
    [string]$BackupRoot = "backups/resumes",
    [string]$TargetDir = $(if ($env:UPLOAD_DIRECTORY) { $env:UPLOAD_DIRECTORY } else { "uploads/resumes" }),
    [string]$SnapshotFile,
    [switch]$Overwrite
)

$ErrorActionPreference = "Stop"

$filesStore = Join-Path $BackupRoot "files"
if (-not (Test-Path -LiteralPath $filesStore)) {
    throw "Backup file store not found: $filesStore"
}
New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null

$manifestToRestore = $null
if ($SnapshotFile) {
    if (-not (Test-Path -LiteralPath $SnapshotFile)) {
        throw "Snapshot file not found: $SnapshotFile"
    }
    $snapshot = Get-Content -LiteralPath $SnapshotFile -Raw -Encoding UTF8 | ConvertFrom-Json
    $manifestToRestore = $snapshot.files
} else {
    $snapshotsDir = Join-Path $BackupRoot "snapshots"
    $latest = Get-ChildItem -LiteralPath $snapshotsDir -Filter "snapshot_*.json" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
    if ($latest) {
        $snapshot = Get-Content -LiteralPath $latest.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
        $manifestToRestore = $snapshot.files
    }
}

$restored = 0
$verified = 0
$missingInStore = 0

$items = if ($manifestToRestore) {
    $manifestToRestore
} else {
    Get-ChildItem -LiteralPath $filesStore -File | ForEach-Object {
        [pscustomobject]@{ stored_filename = $_.Name; sha256 = $null }
    }
}

foreach ($item in $items) {
    $name = $item.stored_filename
    $src = Join-Path $filesStore $name
    $dst = Join-Path $TargetDir $name
    if (-not (Test-Path -LiteralPath $src)) {
        $missingInStore++
        continue
    }
    if (-not (Test-Path -LiteralPath $dst) -or $Overwrite) {
        Copy-Item -LiteralPath $src -Destination $dst -Force
        $restored++
    } else {
        $verified++
    }
}

Write-Host "Resume recovery complete: $restored restored, $verified already present, $missingInStore missing in backup store."
