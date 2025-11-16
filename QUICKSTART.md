# AEROSHIELD Quick Start Guide

## Prerequisites

1. **Python 3.10+** installed
2. **Docker Desktop** (for database and services) - Optional
3. **PostgreSQL 14+ with PostGIS** (if not using Docker)

## Installation

### Option 1: With Docker (Recommended)

1. **Install Docker Desktop** from https://www.docker.com/products/docker-desktop

2. **Start services:**
   ```bash
   docker compose up -d
   ```

3. **Wait for services to start** (about 10-15 seconds)

4. **Initialize database:**
   ```bash
   python scripts/init_db.py
   ```

5. **Create sample data:**
   ```bash
   python scripts/sample_data.py
   ```

### Option 2: Without Docker

1. **Install PostgreSQL with PostGIS:**
   - Install PostgreSQL 14+
   - Enable PostGIS extension: `CREATE EXTENSION postgis;`

2. **Create database:**
   ```sql
   CREATE DATABASE aeroshield;
   ```

3. **Update `.env` file** with your database credentials

4. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Initialize database:**
   ```bash
   python scripts/init_db.py
   ```

6. **Create sample data:**
   ```bash
   python scripts/sample_data.py
   ```

## Running the Application

### Start API Server

```bash
python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
```

Or on Windows:
```powershell
uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start Stream Processor (Optional)

```bash
python app/streaming/processor.py
```

## Accessing the API

- **API Base URL:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs
- **Alternative docs:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

## Testing the API

### Get all volcanoes:
```bash
curl http://localhost:8000/api/v1/volcanoes
```

### Get hazard score:
```bash
curl -X POST http://localhost:8000/api/v1/hazard/score \
  -H "Content-Type: application/json" \
  -d '{
    "asset_id": "ASSET-001",
    "latitude": 37.7510,
    "longitude": 14.9934,
    "altitude_m": 10000
  }'
```

### Get assets:
```bash
curl http://localhost:8000/api/v1/assets
```

## Project Structure

```
aeroshield/
├── app/
│   ├── api/              # FastAPI routes
│   ├── ml/               # ML models and inference
│   ├── streaming/        # Stream processing
│   ├── routing/          # Routing engine
│   ├── decision/         # Decision engine
│   ├── ingestion/        # Data ingestion
│   ├── database/         # Database models
│   └── utils/            # Utilities
├── scripts/              # Utility scripts
├── monitoring/           # Monitoring configs
├── docker-compose.yml    # Docker services
└── requirements.txt      # Python dependencies
```

## Next Steps

1. **Configure data sources** in `.env` file
2. **Train ML model** with historical data
3. **Set up OSRM routing service** (see docs)
4. **Configure alerts** (SMS, email, webhooks)
5. **Build dashboard** (React frontend)

## Troubleshooting

### Database Connection Issues

- Check PostgreSQL is running: `pg_isready`
- Verify credentials in `.env` file
- Ensure PostGIS extension is enabled

### Missing Dependencies

```bash
pip install -r requirements.txt
```

### Port Already in Use

Change port in `.env` or use:
```bash
uvicorn app.api.main:app --port 8001
```

## Support

See [README.md](README.md) and [MVP_CHECKLIST.md](MVP_CHECKLIST.md) for more details.


