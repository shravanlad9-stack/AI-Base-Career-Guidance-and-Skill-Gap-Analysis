param(
    [string]$SourceDir = $(if ($env:UPLOAD_DIRECTORY) { $env:UPLOAD_DIRECTORY } else { "uploads/resumes" }),
    [string]$BackupRoot = "backups/resumes"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $SourceDir)) {
    throw "Source resume directory not found: $SourceDir"
}

$filesStore = Join-Path $BackupRoot "files"
$snapshotsDir = Join-Path $BackupRoot "snapshots"
$manifestPath = Join-Path $BackupRoot "manifest.json"
New-Item -ItemType Directory -Path $filesStore -Force | Out-Null
New-Item -ItemType Directory -Path $snapshotsDir -Force | Out-Null

$existingManifest = @{}
if (Test-Path -LiteralPath $manifestPath) {
    $loaded = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($loaded) {
        foreach ($prop in $loaded.PSObject.Properties) {
            $existingManifest[$prop.Name] = $prop.Value
        }
    }
}

$sourceFiles = Get-ChildItem -LiteralPath $SourceDir -File | Where-Object {
    $_.Name -ne ".gitkeep" -and ($_.Extension -in @(".pdf", ".docx"))
}

$copiedCount = 0
$skippedCount = 0
$snapshotEntries = @()

foreach ($file in $sourceFiles) {
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    $destPath = Join-Path $filesStore $file.Name
    $prev = $existingManifest[$file.Name]

    $needsCopy = $true
    if ($prev -and $prev.sha256 -eq $hash -and (Test-Path -LiteralPath $destPath)) {
        $needsCopy = $false
    }

    if ($needsCopy) {
        Copy-Item -LiteralPath $file.FullName -Destination $destPath -Force
        $copiedCount++
    } else {
        $skippedCount++
    }

    $entry = [ordered]@{
        stored_filename = $file.Name
        size_bytes      = $file.Length
        sha256          = $hash
        last_write_utc  = $file.LastWriteTimeUtc.ToString("o")
    }
    $existingManifest[$file.Name] = [pscustomobject]$entry
    $snapshotEntries += [pscustomobject]$entry
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$snapshotPath = Join-Path $snapshotsDir "snapshot_${timestamp}.json"

$existingManifest | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
([ordered]@{
    created_utc = (Get-Date).ToUniversalTime().ToString("o")
    source_dir  = (Resolve-Path -LiteralPath $SourceDir).Path
    total_files = $snapshotEntries.Count
    files       = $snapshotEntries
}) | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $snapshotPath -Encoding UTF8

Write-Host "Resume backup complete: $($sourceFiles.Count) total files ($copiedCount copied, $skippedCount deduplicated). Snapshot: $snapshotPath"
