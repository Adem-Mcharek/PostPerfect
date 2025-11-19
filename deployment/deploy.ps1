# LinkedIn Post Generator Deployment Script (PowerShell)
# This script handles the complete deployment process on Windows

param(
    [Parameter(Position=0)]
    [ValidateSet("deploy", "verify", "init", "migrate", "health")]
    [string]$Action = "deploy"
)

# Configuration
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
$EnvFile = Join-Path $ProjectDir ".env"

# Functions
function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Write-Warn {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

function Test-Prerequisites {
    Write-Info "Checking prerequisites..."
    
    # Check Docker
    try {
        docker --version | Out-Null
    } catch {
        Write-Error "Docker is not installed or not in PATH"
        exit 1
    }
    
    # Check Docker Compose
    try {
        docker-compose --version | Out-Null
    } catch {
        Write-Error "Docker Compose is not installed or not in PATH"
        exit 1
    }
    
    # Check environment file
    if (-not (Test-Path $EnvFile)) {
        Write-Warn "Environment file not found. Creating from template..."
        $TemplateFile = Join-Path $ScriptDir ".env.template"
        Copy-Item $TemplateFile $EnvFile
        Write-Warn "Please edit $EnvFile with your configuration before continuing"
        exit 1
    }
    
    Write-Info "Prerequisites check passed"
}

function Initialize-Database {
    Write-Info "Initializing database..."
    Set-Location $ProjectDir
    
    $InitScript = Join-Path $ScriptDir "init_database.py"
    python $InitScript
    
    if ($LASTEXITCODE -eq 0) {
        Write-Info "Database initialization completed"
    } else {
        Write-Error "Database initialization failed"
        exit 1
    }
}

function Invoke-Migrations {
    Write-Info "Running database migrations..."
    Set-Location $ProjectDir
    
    $MigrateScript = Join-Path $ScriptDir "migrate_database.py"
    python $MigrateScript
    
    if ($LASTEXITCODE -eq 0) {
        Write-Info "Database migrations completed"
    } else {
        Write-Error "Database migrations failed"
        exit 1
    }
}

function Start-Services {
    Write-Info "Building and starting services..."
    Set-Location $ProjectDir
    
    # Build the application
    docker-compose build
    
    # Start services
    docker-compose up -d
    
    Write-Info "Services started"
}

function Test-Deployment {
    Write-Info "Verifying deployment..."
    Set-Location $ProjectDir
    
    # Wait a bit for services to start
    Start-Sleep -Seconds 10
    
    # Run verification script
    $VerifyScript = Join-Path $ScriptDir "verify_deployment.py"
    python $VerifyScript
    
    if ($LASTEXITCODE -eq 0) {
        Write-Info "Deployment verification passed"
    } else {
        Write-Error "Deployment verification failed"
        Write-Info "Checking service logs..."
        docker-compose logs --tail=50
        exit 1
    }
}

function Show-Status {
    Write-Info "Deployment Status:"
    Write-Host "===================="
    docker-compose ps
    Write-Host ""
    Write-Info "Application URL: http://localhost:5000"
    Write-Info "Health Check: http://localhost:5000/health"
    Write-Host ""
    Write-Info "To view logs: docker-compose logs -f"
    Write-Info "To stop services: docker-compose down"
}

function Invoke-HealthCheck {
    $HealthScript = Join-Path $ScriptDir "health_check.py"
    python $HealthScript
}

# Main deployment process
function Invoke-FullDeployment {
    Write-Info "Starting LinkedIn Post Generator deployment..."
    
    Test-Prerequisites
    Initialize-Database
    Invoke-Migrations
    Start-Services
    Test-Deployment
    Show-Status
    
    Write-Info "🎉 Deployment completed successfully!"
}

# Handle actions
switch ($Action) {
    "deploy" {
        Invoke-FullDeployment
    }
    "verify" {
        Test-Deployment
    }
    "init" {
        Initialize-Database
    }
    "migrate" {
        Invoke-Migrations
    }
    "health" {
        Invoke-HealthCheck
    }
    default {
        Write-Host "Usage: .\deploy.ps1 [deploy|verify|init|migrate|health]"
        Write-Host "  deploy  - Full deployment (default)"
        Write-Host "  verify  - Verify existing deployment"
        Write-Host "  init    - Initialize database only"
        Write-Host "  migrate - Run migrations only"
        Write-Host "  health  - Run health check"
        exit 1
    }
}