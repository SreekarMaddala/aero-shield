# Start AEROSHIELD services (PowerShell)

Write-Host "Starting AEROSHIELD services..." -ForegroundColor Green

# Start Docker services
Write-Host "Starting Docker services..." -ForegroundColor Yellow
docker-compose up -d

# Wait for PostgreSQL to be ready
Write-Host "Waiting for PostgreSQL to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Initialize database
Write-Host "Initializing database..." -ForegroundColor Yellow
python scripts/init_db.py

# Create sample data
Write-Host "Creating sample data..." -ForegroundColor Yellow
python scripts/sample_data.py

Write-Host "Services started!" -ForegroundColor Green
Write-Host "API will be available at http://localhost:8000" -ForegroundColor Cyan
Write-Host "API docs at http://localhost:8000/docs" -ForegroundColor Cyan


