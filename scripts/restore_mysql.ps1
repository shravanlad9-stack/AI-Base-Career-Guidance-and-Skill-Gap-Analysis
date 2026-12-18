param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [string]$TargetDatabase,
    [string]$MysqlPath = "mysql",
    [switch]$ConfirmRestore
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $BackupFile)) {
    throw "Backup file not found: $BackupFile"
}
if (-not $ConfirmRestore) {
    throw "Refusing to restore without -ConfirmRestore. Verify TargetDatabase before running."
}

$dbHost = if ($env:DB_HOST) { $env:DB_HOST } else { "localhost" }
$dbPort = if ($env:DB_PORT) { $env:DB_PORT } else { "3306" }
$dbName = if ($TargetDatabase) { $TargetDatabase } elseif ($env:DB_NAME) { $env:DB_NAME } else { "career_guidance_db" }
$dbUser = $env:DB_USER
$dbPass = $env:DB_PASSWORD

if (-not $dbUser -or -not $dbPass) {
    throw "Set DB_USER and DB_PASSWORD environment variables before running restore."
}

$previousPwd = $env:MYSQL_PWD
$env:MYSQL_PWD = $dbPass
try {
    & $MysqlPath --host=$dbHost --port=$dbPort --user=$dbUser -e "CREATE DATABASE IF NOT EXISTS ``$dbName`` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create or verify target database '$dbName'."
    }
    Get-Content -LiteralPath $BackupFile -Raw -Encoding UTF8 | & $MysqlPath --host=$dbHost --port=$dbPort --user=$dbUser $dbName
    if ($LASTEXITCODE -ne 0) {
        throw "mysql restore failed with exit code $LASTEXITCODE."
    }
    Write-Host "Database '$dbName' restored from $BackupFile"
} finally {
    $env:MYSQL_PWD = $previousPwd
}
