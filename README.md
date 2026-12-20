# Cloud Cost Optimization (FinOps) Dashboard

A production-ready, multi-cloud FinOps platform that unifies **AWS** and **Azure** billing & utilization data into a single PostgreSQL 16 schema, automatically detects idle compute/storage waste, forecasts end-of-month spend against budgets, and provides an executive React dashboard with one-click/bulk savings approvals and immutable audit logging.


## Start the entire project with one command (Windows)

From the outer `cloud-finops-dashboard-v2` folder, run:




```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\cloud-finops-dashboard\start-project.ps1
```


If the terminal is already in the inner `cloud-finops-dashboard` project folder, run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start-project.ps1
```

The script preserves an existing `.env`, checks/installs backend dependencies, starts Redis in Ubuntu WSL if needed, runs database migrations and seeding, starts the API and frontend when they are not already running, and opens the dashboard. PostgreSQL must be installed locally; the script attempts to start its Windows service if it is stopped. Install Redis in Ubuntu WSL once using the commands in the dependency section below.

## Manual startup

### Prerequisites

- Python 3.11–3.13 (Python 3.13 is recommended; the pinned backend dependencies are not tested with Python 3.14)
- Node.js 22 or later and npm
- PostgreSQL 16 or later
- Redis 7 or later
- Docker Desktop with Docker Compose (recommended for PostgreSQL and Redis)

Open the **inner** `cloud-finops-dashboard` folder in VS Code. It is the folder containing this README and the `server` and `client` folders. If your terminal is at `...\cloud-finops-dashboard-v2>`, enter the project folder first:

```powershell
Set-Location .\cloud-finops-dashboard
```



Run the commands below from this project root.

### 1. Configure the environment

In PowerShell, create `.env` from the sample only if it does not already exist. This preserves any database credentials you have already configured:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env } else { Write-Host ".env already exists; keeping it." }
```

Edit `.env` if your database credentials or ports differ from the sample. Keep this file local; it is ignored by Git and should not be committed. If a password contains URL-reserved characters, set `POSTGRES_PASSWORD` to the raw password and `POSTGRES_PASSWORD_URLENCODED` to its percent-encoded form for the connection URLs.

### 2. Start PostgreSQL and Redis

With Docker Desktop running:

```powershell
docker compose up -d postgres redis
```

Check that they are running:

```powershell
docker compose ps
```

If PostgreSQL and Redis are already installed and running locally, you can skip Docker. Ensure their addresses and credentials match the connection settings in `.env`.

If Docker Desktop is unavailable but Ubuntu on WSL is installed, you can run Redis there. Install it once:

```powershell
wsl -d Ubuntu -u root -- apt-get update
wsl -d Ubuntu -u root -- apt-get install -y redis-server
```

Start Redis and keep the WSL distro alive in a separate terminal while using the app:

```powershell
wsl -d Ubuntu -u root -- bash -lc "systemctl start redis-server && exec sleep infinity"
```

The backend connects to Redis at `localhost:6379`. Without Redis, the API can start but its health endpoint reports `degraded`.

### 3. Start the backend

Open a PowerShell terminal in the project root and run:

```powershell
Set-Location .\server
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python scripts\seed.py
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Keep this terminal open. The API is at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`, and the health check is at `http://localhost:8000/api/health`.

If PowerShell prevents virtual environment activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate it again.

If you created `.venv` with Python 3.14 or see `No module named pydantic_core._pydantic_core`, remove that broken environment from the `server` folder (`Remove-Item -Recurse -Force .venv`) and repeat the backend setup using Python 3.13.

### 4. Start the frontend

Open a **second** PowerShell terminal in the project root:

```powershell
Set-Location .\client
npm install
npm run dev -- --host 127.0.0.1
```

Keep this terminal open and open the dashboard at `http://localhost:5173`. If Vite reports that port 5173 is occupied, another frontend instance is already running; use the URL Vite prints (often port 5174), or stop the other instance before starting another.

### macOS/Linux

Use `cp .env.example .env` only when `.env` does not already exist. For the backend, use `cd server`, `python3.13 -m venv .venv`, and `source .venv/bin/activate`; then run the same dependency, migration, seed, and Uvicorn commands above. Run the same frontend commands from a separate terminal after `cd client`.

### Stop the services

- Press `Ctrl+C` in each terminal running the backend and frontend.
- If you started the dependencies with Docker, run `docker compose down` from the project root. This stops the containers but preserves their data volumes.

## Demo Credentials

Password: `Password123!`

| Role | Email | Permissions |
| --- | --- | --- |
| `FINOPS_ADMIN` | `admin@finops.dev` | Full access: budgets, accounts, sync, apply/dismiss savings |
| `ENGINEER` | `engineer@finops.dev` | Connect accounts, sync, apply/dismiss savings |
| `VIEWER` | `viewer@finops.dev` | Read-only executive dashboard, audit logs & CSV exports |

complete comand to run 

$root = "C:\Users\paras\Downloads\zero-trust-auth-platform-updated\zero-trust-auth-platform"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\server'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\client'; npm run dev"
Start-Sleep -Seconds 3
Start-Process "http://localhost:5173"





powershell -NoProfile -ExecutionPolicy Bypass -File .\cloud-finops-dashboard\start-project.ps1# cloud-finops-dashboard
# cloud-finops-dashboard
