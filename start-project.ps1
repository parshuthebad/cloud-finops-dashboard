$ErrorActionPreference = "Stop"

$rootDir = $PSScriptRoot
$serverDir = Join-Path $rootDir "server"
$clientDir = Join-Path $rootDir "client"
$envFile = Join-Path $rootDir ".env"
$venvDir = Join-Path $serverDir ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$viteEntry = Join-Path $clientDir "node_modules\vite\bin\vite.js"

function Test-LocalTcpPort {
    param([int]$Port)

    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $connect = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        if (-not $connect.AsyncWaitHandle.WaitOne(750)) {
            return $false
        }

        $client.EndConnect($connect)
        return $client.Connected
    } catch {
        return $false
    } finally {
        if ($connect) {
            $connect.AsyncWaitHandle.Dispose()
        }
        $client.Dispose()
    }
}

function Test-RedisConnection {
    param([string]$PythonPath)

    Push-Location $serverDir
    try {
        $result = & $PythonPath -c "from redis import Redis; from app.core.config import settings; print(Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1).ping())" 2>$null
        return ($LASTEXITCODE -eq 0 -and ($result -join "").Trim() -eq "True")
    } finally {
        Pop-Location
    }
}

$curl = Get-Command curl.exe -ErrorAction SilentlyContinue
if (-not $curl) {
    throw "curl.exe is required to check local service readiness."
}

function Get-ApiHealth {
    param([string]$Url)

    $json = & $curl.Source --fail --silent --show-error --max-time 2 $Url 2>$null
    if ($LASTEXITCODE -ne 0) {
        return $null
    }

    try {
        return ($json -join "`n" | ConvertFrom-Json)
    } catch {
        return $null
    }
}

if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $rootDir ".env.example") $envFile
    Write-Host "Created .env from .env.example. Review its database settings before continuing."
}

if (-not (Test-Path $venvPython)) {
    & py -3.13 -m venv $venvDir
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the Python 3.13 environment. Install Python 3.13 and try again."
    }
}

$pythonVersion = & $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0 -or $pythonVersion.Trim() -ne "3.13") {
    throw "The server virtual environment must use Python 3.13. Remove server\.venv and rerun this script."
}

Write-Host "Installing/checking backend dependencies..."
& $venvPython -m pip install --quiet --disable-pip-version-check -r (Join-Path $serverDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Backend dependency installation failed."
}

if (-not (Test-Path $viteEntry)) {
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npm) {
        throw "npm was not found. Install Node.js 22 or later, then rerun this script."
    }

    Write-Host "Installing frontend dependencies..."
    & $npm.Source install --prefix $clientDir
    if ($LASTEXITCODE -ne 0) {
        throw "Frontend dependency installation failed."
    }
}

if (-not (Test-LocalTcpPort 5432)) {
    $stoppedPostgres = @(Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue | Where-Object Status -eq "Stopped")
    if ($stoppedPostgres.Count -eq 1) {
        Start-Service -Name $stoppedPostgres[0].Name
        Start-Sleep -Seconds 2
    }
    if (-not (Test-LocalTcpPort 5432)) {
        throw "PostgreSQL is not reachable on localhost:5432. Start PostgreSQL or Docker Compose, then rerun this script."
    }
}

if (-not (Test-RedisConnection $venvPython)) {
    $wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
    if (-not $wsl) {
        throw "Redis is unavailable and WSL was not found. Start Redis or install Ubuntu WSL with redis-server."
    }

    $redisBinary = & $wsl.Source -d Ubuntu -u root -- bash -lc "command -v redis-server" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $redisBinary) {
        throw "Redis is unavailable. Install it in Ubuntu WSL with: wsl -d Ubuntu -u root -- apt-get install -y redis-server"
    }

    $keepWslRedisRunning = 'systemctl start redis-server && exec sleep infinity'
    $wslArguments = "-d Ubuntu -u root -- bash -lc `"$keepWslRedisRunning`""
    Start-Process -FilePath $wsl.Source -ArgumentList $wslArguments -WindowStyle Hidden | Out-Null

    $redisReady = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 1
        if (Test-RedisConnection $venvPython) {
            $redisReady = $true
            break
        }
    }
    if (-not $redisReady) {
        throw "Redis did not become reachable at the REDIS_URL in .env."
    }
}

Push-Location $serverDir
try {
    & $venvPython -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Database migrations failed. Check the PostgreSQL settings in .env."
    }

    & $venvPython scripts\seed.py
    if ($LASTEXITCODE -ne 0) {
        throw "Database seeding failed."
    }
} finally {
    Pop-Location
}

$apiUrl = "http://127.0.0.1:8000"
$apiHealthUrl = "$apiUrl/api/health"
if (-not (Test-LocalTcpPort 8000)) {
    Start-Process -FilePath $venvPython -ArgumentList @(
        "-m", "uvicorn", "app.main:app", "--reload",
        "--host", "127.0.0.1", "--port", "8000"
    ) -WorkingDirectory $serverDir | Out-Null
}

$apiHealth = $null
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    $apiHealth = Get-ApiHealth $apiHealthUrl
    if ($apiHealth) {
        break
    }
    Start-Sleep -Seconds 1
}
if (-not $apiHealth -or $apiHealth.status -ne "healthy") {
    throw "The API did not become healthy. Check the API terminal and $apiHealthUrl."
}

$dashboardUrl = "http://127.0.0.1:5173"
if (-not (Test-LocalTcpPort 5173)) {
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $node) {
        throw "Node.js was not found. Install Node.js 22 or later, then rerun this script."
    }

    Start-Process -FilePath $node.Source `
        -ArgumentList "`"$viteEntry`" --host 127.0.0.1 --port 5173 --strictPort" `
        -WorkingDirectory $clientDir | Out-Null
}

$dashboardReady = $false
$dashboardPage = & $curl.Source --fail --silent --show-error --max-time 2 $dashboardUrl 2>$null
if ($LASTEXITCODE -eq 0 -and ($dashboardPage -join "`n").Contains("Cloud FinOps Dashboard")) {
    $dashboardReady = $true
} elseif (Test-LocalTcpPort 5173) {
    throw "Port 5173 is already serving a different application."
} else {
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $node) {
        throw "Node.js was not found. Install Node.js 22 or later, then rerun this script."
    }

    Start-Process -FilePath $node.Source `
        -ArgumentList "`"$viteEntry`" --host 127.0.0.1 --port 5173 --strictPort" `
        -WorkingDirectory $clientDir | Out-Null

    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 1
        $dashboardPage = & $curl.Source --fail --silent --show-error --max-time 2 $dashboardUrl 2>$null
        if ($LASTEXITCODE -eq 0 -and ($dashboardPage -join "`n").Contains("Cloud FinOps Dashboard")) {
            $dashboardReady = $true
            break
        }
    }
}
if (-not $dashboardReady) {
    throw "The dashboard did not become ready at $dashboardUrl."
}

Write-Host ""
Write-Host "Cloud FinOps Dashboard is running."
Write-Host "Dashboard: $dashboardUrl"
Write-Host "API docs:  $apiUrl/docs"
Write-Host "Health:    $apiHealthUrl"
Start-Process $dashboardUrl
