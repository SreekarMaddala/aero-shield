#!/bin/bash

# Start AEROSHIELD services

echo "Starting AEROSHIELD services..."

# Start Docker services
echo "Starting Docker services..."
docker-compose up -d

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
sleep 10

# Initialize database
echo "Initializing database..."
python scripts/init_db.py

# Create sample data
echo "Creating sample data..."
python scripts/sample_data.py

echo "Services started!"
echo "API will be available at http://localhost:8000"
echo "API docs at http://localhost:8000/docs"


