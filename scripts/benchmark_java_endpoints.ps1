param(
    [string]$BaseUrl = "http://localhost:8080",
    [string]$Email = "",
    [string]$Password = "",
    [long]$CareerId = 1
)

$ErrorActionPreference = "Stop"

function Measure-Request {
    param([string]$Label, [scriptblock]$Action)
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $result = & $Action
    $sw.Stop()
    Write-Host ("{0,-38} : {1,8:N2} ms" -f $Label, $sw.Elapsed.TotalMilliseconds)
    return $result
}

Write-Host "=== CareerAI Java Endpoint Benchmark ($BaseUrl) ==="
$health = Measure-Request "GET /health" { Invoke-RestMethod -Uri "$BaseUrl/health" -TimeoutSec 10 }
Write-Host "  -> status=$($health.status), db=$($health.database), sbert=$($health.sbert_available)"

Measure-Request "GET /careers (public)" { Invoke-WebRequest -Uri "$BaseUrl/careers" -UseBasicParsing -TimeoutSec 10 | Out-Null }

if ($Email -and $Password) {
    $session = New-Object Microsoft.PowerShell.Commands.WebRequestSession
    $loginPage = Invoke-WebRequest -Uri "$BaseUrl/login" -WebSession $session -UseBasicParsing -TimeoutSec 10
    $csrf = ""
    if ($loginPage.Content -match 'name="_csrf"\s+value="([^"]+)"') {
        $csrf = $matches[1]
    }

    Measure-Request "POST /login" {
        Invoke-WebRequest -Uri "$BaseUrl/login" -Method POST -WebSession $session -UseBasicParsing -Body @{
            email    = $Email
            password = $Password
            _csrf    = $csrf
        } -TimeoutSec 10 | Out-Null
    }

    Measure-Request "GET /dashboard" { Invoke-WebRequest -Uri "$BaseUrl/dashboard" -WebSession $session -UseBasicParsing -TimeoutSec 15 | Out-Null }
    Measure-Request "GET /recommendations (SBERT+Rule)" { Invoke-WebRequest -Uri "$BaseUrl/recommendations" -WebSession $session -UseBasicParsing -TimeoutSec 30 | Out-Null }
    Measure-Request "GET /skill-gap/$CareerId" { Invoke-WebRequest -Uri "$BaseUrl/skill-gap/$CareerId" -WebSession $session -UseBasicParsing -TimeoutSec 15 | Out-Null }
    Measure-Request "GET /roadmap/$CareerId" { Invoke-WebRequest -Uri "$BaseUrl/roadmap/$CareerId" -WebSession $session -UseBasicParsing -TimeoutSec 15 | Out-Null }
} else {
    Write-Host "Pass -Email and -Password to benchmark authenticated login, dashboard, recommendations, skill-gap, and roadmap routes."
}
