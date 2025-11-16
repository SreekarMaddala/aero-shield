# Project AEROSHIELD

A real-time volcanic hazard monitoring and automated route rerouting system that protects vehicles, aircraft, and ships from volcanic hazards.

## Overview

AEROSHIELD ingests volcanic hazard signals (seismic activity, thermal anomalies, gas/SO₂ plumes, ash cloud detection), fuses them with weather/wind and route/vehicle location data, runs a hazard-scoring ML model, and triggers automated route avoidance recommendations when hazard exceeds thresholds.

## Architecture

```
Data Ingestion → Geospatial DB → Stream Processing & ML Inference → Routing Engine → Alerts/Dashboard
```

### Core Components

1. **Data Ingestion**: Volcanic data (satellite, seismic, gas), routes & assets, meteorology
2. **Storage**: PostgreSQL + PostGIS, TimescaleDB, S3-compatible storage
3. **Stream Pipeline**: Kafka/MQTT → Flink/Spark → ML Inference
4. **ML Service**: FastAPI-based inference service with hazard scoring models
5. **Routing Engine**: OSRM/GraphHopper integration for dynamic rerouting
6. **UI/Dashboard**: Real-time map visualization with alerts
7. **Monitoring**: Prometheus, Grafana, ELK stack

## Tech Stack

- **Language**: Python 3.10+
- **Database**: PostgreSQL 14+ with PostGIS, TimescaleDB
- **Stream Processing**: Kafka, Flink/Kafka Streams
- **ML**: scikit-learn, LightGBM, PyTorch, MLflow
- **API**: FastAPI
- **Routing**: OSRM/GraphHopper
- **Frontend**: React + Mapbox GL
- **Containerization**: Docker, Docker Compose
- **Orchestration**: Kubernetes (optional)

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.10+
- PostgreSQL 14+ with PostGIS extension
- Kafka (or use Docker Compose)

### Setup

1. Clone the repository
2. Copy `.env.example` to `.env` and configure
3. Start services: `docker-compose up -d`
4. Initialize database: `python scripts/init_db.py`
5. Start services:
   - API: `uvicorn app.api.main:app --reload`
   - Stream processor: `python app/streaming/processor.py`
   - Dashboard: `cd dashboard && npm start`

## Project Structure

```
aeroshield/
├── app/
│   ├── api/              # FastAPI application
│   ├── ml/               # ML models and inference
│   ├── streaming/        # Stream processing
│   ├── routing/          # Routing engine integration
│   ├── decision/         # Decision engine
│   ├── ingestion/        # Data ingestion modules
│   ├── database/         # Database models and migrations
│   └── utils/            # Utilities
├── dashboard/            # React frontend
├── scripts/              # Utility scripts
├── tests/                # Tests
├── docker-compose.yml    # Docker services
├── requirements.txt      # Python dependencies
└── README.md
```

## MVP Checklist

See [MVP_CHECKLIST.md](MVP_CHECKLIST.md) for detailed task breakdown.

## Documentation

- [Architecture](docs/architecture.md)
- [Data Schema](docs/data_schema.md)
- [API Documentation](docs/api.md)
- [ML Models](docs/ml_models.md)

## License

MIT



