# AEROSHIELD - Running Status

## ✅ Server Status

The AEROSHIELD API server is **RUNNING**!

- **API Base URL:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs
- **Alternative Docs:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

## Available Endpoints

### Core Endpoints

- `GET /` - Root endpoint with API info
- `GET /health` - Health check with database status
- `GET /api/v1/volcanoes` - Get list of volcanoes
- `GET /api/v1/volcanoes/{id}` - Get volcano by ID
- `GET /api/v1/hazards` - Get hazard events
- `GET /api/v1/assets` - Get assets (vehicles, aircraft, ships)
- `GET /api/v1/assets/{id}` - Get asset by ID
- `POST /api/v1/hazard/score` - Calculate hazard score for a location
- `GET /api/v1/reroutes` - Get reroute decisions
- `GET /api/v1/alerts` - Get alerts

## Next Steps

### 1. Set Up Database (Required for full functionality)

**Option A: Using Docker (Recommended)**
```bash
docker compose up -d
python scripts/init_db.py
python scripts/sample_data.py
```

**Option B: Using Local PostgreSQL**
- Install PostgreSQL with PostGIS
- Create database: `CREATE DATABASE aeroshield;`
- Update `.env` file with database credentials
- Run: `python scripts/init_db.py`
- Run: `python scripts/sample_data.py`

### 2. Test the API

Open your browser and visit:
- http://localhost:8000/docs - Interactive API documentation
- http://localhost:8000/health - Check health status

Or use curl:
```bash
# Get volcanoes
curl http://localhost:8000/api/v1/volcanoes

# Get hazard score
curl -X POST http://localhost:8000/api/v1/hazard/score \
  -H "Content-Type: application/json" \
  -d '{
    "asset_id": "ASSET-001",
    "latitude": 37.7510,
    "longitude": 14.9934,
    "altitude_m": 10000
  }'
```

### 3. Start Additional Services (Optional)

**Stream Processor:**
```bash
python app/streaming/processor.py
```

**Monitoring (if using Docker):**
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin)

## Current Limitations

⚠️ **Without Database:**
- Most endpoints will return errors
- Sample data endpoints won't work
- Hazard scoring will use fallback logic only

✅ **With Database:**
- Full functionality available
- Real-time hazard assessment
- Route rerouting capabilities
- Historical data storage

## Configuration

Edit `.env` file to configure:
- Database connection
- Kafka settings
- ML model paths
- API keys for data sources
- Routing engine settings

## Documentation

- [README.md](README.md) - Project overview
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide
- [MVP_CHECKLIST.md](MVP_CHECKLIST.md) - Development checklist
- API Docs: http://localhost:8000/docs

## Support

If you encounter issues:
1. Check health endpoint: http://localhost:8000/health
2. Verify database connection in `.env`
3. Check logs for error messages
4. Ensure all dependencies are installed: `pip install -r requirements.txt`


