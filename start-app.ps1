[CmdletBinding()]
param(
    [switch]$Build
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $ProjectRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI was not found. Install Docker Desktop and run .\start-app.ps1 again."
}

$dockerServerVersion = docker info --format '{{.ServerVersion}}' 2>$null
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($dockerServerVersion)) {
    throw "Docker Desktop is not running. Start Docker Desktop, wait until it is ready, and run .\start-app.ps1 again."
}

$composeArgs = @("compose", "up", "-d")
if ($Build) {
    $composeArgs += "--build"
}

Write-Host "Starting the fully local Meeting Assistant stack..."
& docker @composeArgs
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose failed with exit code $LASTEXITCODE."
}

Write-Host ""
Write-Host "Waiting for the local API to become healthy..."
$deadline = (Get-Date).AddMinutes(10)
do {
    Start-Sleep -Seconds 3
    $health = docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' saar-backend 2>$null
    if ($health -eq "unhealthy") {
        docker compose logs --tail 100 backend
        throw "The backend became unhealthy. The recent backend logs are shown above."
    }
} while ($health -ne "healthy" -and (Get-Date) -lt $deadline)

if ($health -ne "healthy") {
    docker compose logs --tail 100 backend ollama-init
    throw "The local stack did not become ready within 10 minutes. The recent logs are shown above."
}

Write-Host "Meeting Assistant is ready at http://localhost:3000" -ForegroundColor Green
Write-Host "Use 'docker compose logs -f' to follow logs and 'docker compose down' to stop it."
