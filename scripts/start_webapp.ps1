param(
    [string]$EnvFile = ".env.webapp",
    [string]$ComposeFile = "docker-compose.webapp.yml"
)

$ErrorActionPreference = "Stop"

function New-RandomHex {
    param([int]$ByteCount)
    $bytes = New-Object byte[] $ByteCount
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    }
    finally {
        $rng.Dispose()
    }
    return ([System.BitConverter]::ToString($bytes) -replace "-", "").ToLowerInvariant()
}

$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    if (-not (Test-Path $EnvFile)) {
        $pgPass = New-RandomHex -ByteCount 16
        $jwtSecret = New-RandomHex -ByteCount 32
        $adminPass = "Admin!" + (New-RandomHex -ByteCount 8)
        $content = @(
            "POSTGRES_DB=ai_lifecycle"
            "POSTGRES_USER=ai_lifecycle"
            "POSTGRES_PASSWORD=$pgPass"
            "AUTH_JWT_SECRET=$jwtSecret"
            "AUTH_COOKIE_SECURE=false"
            "WEB_PORT=8088"
            "ADMIN_USERNAME=admin"
            "ADMIN_EMAIL=admin@local.test"
            "ADMIN_DISPLAY_NAME=System Admin"
            "ADMIN_PASSWORD=$adminPass"
        ) -join "`n"
        [System.IO.File]::WriteAllText((Join-Path $repoRoot $EnvFile), "$content`n", [System.Text.UTF8Encoding]::new($false))
        Write-Host "Generated $EnvFile with random database, JWT, and initial admin secrets."
    }

    $envMap = @{}
    foreach ($line in Get-Content $EnvFile) {
        if ($line -match '^\s*([^#=]+?)\s*=\s*(.*)\s*$') {
            $envMap[$matches[1]] = $matches[2]
        }
    }

    docker compose --env-file $EnvFile -f $ComposeFile up -d --build
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose up failed with exit code $LASTEXITCODE"
    }

    $adminUser = if ($envMap.ContainsKey("ADMIN_USERNAME")) { $envMap["ADMIN_USERNAME"] } else { "admin" }
    $adminEmail = if ($envMap.ContainsKey("ADMIN_EMAIL")) { $envMap["ADMIN_EMAIL"] } else { "admin@local.test" }
    $adminDisplay = if ($envMap.ContainsKey("ADMIN_DISPLAY_NAME")) { $envMap["ADMIN_DISPLAY_NAME"] } else { "System Admin" }
    $adminPassVal = if ($envMap.ContainsKey("ADMIN_PASSWORD")) { $envMap["ADMIN_PASSWORD"] } else { "" }

    if ($adminPassVal) {
        docker compose --env-file $EnvFile -f $ComposeFile exec -T -e "ADMIN_PASSWORD=$adminPassVal" api `
            python -m ai_lifecycle.cli bootstrap-admin `
            --username $adminUser `
            --email $adminEmail `
            --display-name $adminDisplay `
            --if-missing
        if ($LASTEXITCODE -ne 0) {
            throw "bootstrap-admin failed with exit code $LASTEXITCODE"
        }
    }

    $webPort = if ($envMap.ContainsKey("WEB_PORT")) { $envMap["WEB_PORT"] } else { "8088" }
    Write-Host ""
    Write-Host "AI Lifecycle Web App is running at: http://127.0.0.1:$webPort"
    Write-Host "Initial admin username: $adminUser (password stored in $EnvFile under ADMIN_PASSWORD)"
}
finally {
    Pop-Location
}
