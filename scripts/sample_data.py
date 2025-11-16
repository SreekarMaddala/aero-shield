"""Generate sample data for testing"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
import uuid

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database.connection import SessionLocal
from app.database.models import Volcano, Asset, Route
from geoalchemy2 import functions as geo_func
from sqlalchemy import text

def create_sample_data():
    """Create sample volcanoes, assets, and routes"""
    db = SessionLocal()
    
    try:
        # Create sample volcanoes
        volcanoes_data = [
            {
                "name": "Mount Etna",
                "country": "Italy",
                "region": "Sicily",
                "latitude": 37.7510,
                "longitude": 14.9934,
                "elevation_m": 3329,
                "status": "active",
            },
            {
                "name": "Kilauea",
                "country": "USA",
                "region": "Hawaii",
                "latitude": 19.4069,
                "longitude": -155.2834,
                "elevation_m": 1247,
                "status": "active",
            },
            {
                "name": "Mount Fuji",
                "country": "Japan",
                "region": "Honshu",
                "latitude": 35.3606,
                "longitude": 138.7274,
                "elevation_m": 3776,
                "status": "dormant",
            },
        ]
        
        for volc_data in volcanoes_data:
            # Check if volcano exists
            existing = db.query(Volcano).filter(Volcano.name == volc_data["name"]).first()
            if existing:
                print(f"Volcano {volc_data['name']} already exists")
                continue
            
            location = geo_func.ST_SetSRID(
                geo_func.ST_MakePoint(volc_data["longitude"], volc_data["latitude"]),
                4326
            )
            
            volcano = Volcano(
                id=uuid.uuid4(),
                name=volc_data["name"],
                country=volc_data["country"],
                region=volc_data["region"],
                latitude=volc_data["latitude"],
                longitude=volc_data["longitude"],
                elevation_m=volc_data["elevation_m"],
                location=location,
                status=volc_data["status"],
                volcano_type="stratovolcano",
            )
            db.add(volcano)
            print(f"Created volcano: {volc_data['name']}")
        
        # Create sample assets
        assets_data = [
            {
                "asset_id": "ASSET-001",
                "asset_type": "aircraft",
                "name": "Flight Alpha-123",
            },
            {
                "asset_id": "ASSET-002",
                "asset_type": "vehicle",
                "name": "Truck Beta-456",
            },
            {
                "asset_id": "ASSET-003",
                "asset_type": "ship",
                "name": "Vessel Gamma-789",
            },
        ]
        
        for asset_data in assets_data:
            existing = db.query(Asset).filter(Asset.asset_id == asset_data["asset_id"]).first()
            if existing:
                print(f"Asset {asset_data['asset_id']} already exists")
                continue
            
            asset = Asset(
                id=uuid.uuid4(),
                asset_id=asset_data["asset_id"],
                asset_type=asset_data["asset_type"],
                name=asset_data["name"],
                status="active",
            )
            db.add(asset)
            print(f"Created asset: {asset_data['asset_id']}")
        
        db.commit()
        print("Sample data created successfully!")
        
    except Exception as e:
        print(f"Error creating sample data: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_sample_data()



