param(
    [switch]$SkipBuild,
    [switch]$SkipModelCheck
)

$ErrorActionPreference = "Stop"

# 1. Verify required DB credentials in environment
if (-not $env:DB_USER -or -not $env:DB_PASSWORD) {
    throw "DB_USER and DB_PASSWORD environment variables must be set before starting production."
}

# 2. Verify Java runtime version (requires Java 25 for pom.xml target, minimum 17 for Spring Boot 3)
$javaCmd = Get-Command java -ErrorAction SilentlyContinue
if (-not $javaCmd) {
    throw "Java executable not found in PATH. Install JDK 25 and configure JAVA_HOME/PATH."
}
$javaVersionOutput = (& java -version 2>&1 | Out-String)
if ($javaVersionOutput -match 'version "1\.8' -or $javaVersionOutput -match 'version "11\.') {
    throw "Unsupported Java runtime detected:`n$javaVersionOutput`nInstall JDK 25 before building or running the JAR."
}

# 3. Ensure SBERT ONNX artifacts exist when SBERT is enabled
$sbertEnabled = if ($env:SBERT_ENABLED) { $env:SBERT_ENABLED } else { "true" }
if (-not $SkipModelCheck -and $sbertEnabled -eq "true") {
    $modelPath = if ($env:SBERT_MODEL_PATH) { $env:SBERT_MODEL_PATH } else { "models/all-MiniLM-L6-v2/model.onnx" }
    $vocabPath = if ($env:SBERT_VOCAB_PATH) { $env:SBERT_VOCAB_PATH } else { "models/all-MiniLM-L6-v2/vocab.txt" }
    if (-not (Test-Path $modelPath) -or -not (Test-Path $vocabPath)) {
        Write-Host "SBERT artifacts missing; running download_sbert_model.ps1..."
        & powershell -ExecutionPolicy Bypass -File scripts/download_sbert_model.ps1
    }
}

# 4. Build executable JAR with Maven unless -SkipBuild is specified
$jarPath = "target/career-guidance-system-1.0.0.jar"
if (-not $SkipBuild) {
    $mvnCmd = Get-Command mvn -ErrorAction SilentlyContinue
    if (-not $mvnCmd) {
        throw "Maven (mvn) not found in PATH. Install Maven 3.9+ or run with -SkipBuild if the JAR is already built."
    }
    & mvn clean package
    if ($LASTEXITCODE -ne 0) {
        throw "Maven build failed with exit code $LASTEXITCODE."
    }
}

if (-not (Test-Path $jarPath)) {
    throw "Executable JAR not found at $jarPath."
}

# 5. Start Spring Boot under the production profile
if (-not $env:SPRING_PROFILES_ACTIVE) {
    $env:SPRING_PROFILES_ACTIVE = "prod"
}
if (-not $env:UPLOAD_DIRECTORY) {
    $env:UPLOAD_DIRECTORY = Join-Path (Get-Location) "uploads/resumes"
}

Write-Host "Starting CareerAI on profile '$($env:SPRING_PROFILES_ACTIVE)'..."
& java -jar $jarPath
