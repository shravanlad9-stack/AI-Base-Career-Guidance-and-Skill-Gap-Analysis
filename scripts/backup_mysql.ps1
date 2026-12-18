param(
    [string]$BackupDir = "backups",
    [string]$MysqldumpPath = "mysqldump"
)

$ErrorActionPreference = "Stop"

$dbHost = if ($env:DB_HOST) { $env:DB_HOST } else { "localhost" }
$dbPort = if ($env:DB_PORT) { $env:DB_PORT } else { "3306" }
$dbName = if ($env:DB_NAME) { $env:DB_NAME } else { "career_guidance_db" }
$dbUser = $env:DB_USER
$dbPass = $env:DB_PASSWORD

if (-not $dbUser -or -not $dbPass) {
    throw "Set DB_USER and DB_PASSWORD environment variables before running backups."
}

New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$outFile = Join-Path $BackupDir "${dbName}_${timestamp}.sql"

# Pass password via MYSQL_PWD to avoid exposing it in command-line process arguments
$previousPwd = $env:MYSQL_PWD
$env:MYSQL_PWD = $dbPass
try {
    & $MysqldumpPath `
        --host=$dbHost `
        --port=$dbPort `
        --user=$dbUser `
        --single-transaction `
        --routines `
        --triggers `
        --events `
        --set-gtid-purged=OFF `
        $dbName | Out-File -FilePath $outFile -Encoding utf8
    if ($LASTEXITCODE -ne 0) {
        throw "mysqldump exited with code $LASTEXITCODE."
    }
    Write-Host "Database backup created at $outFile"
} finally {
    $env:MYSQL_PWD = $previousPwd
}
