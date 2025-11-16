"""Volcano data ingestion"""

import logging
import httpx
from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from geoalchemy2 import functions as geo_func

from app.database.models import Volcano, HazardEvent
from app.config import settings

logger = logging.getLogger(__name__)


class VolcanoIngestion:
    """Ingest volcano data from external sources"""
    
    def __init__(self, db: Session):
        self.db = db
        self.api_url = settings.volcano_api_url
    
    async def ingest_volcanoes(self) -> int:
        """Ingest volcano locations"""
        if not self.api_url:
            logger.warning("Volcano API URL not configured")
            return 0
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.api_url, timeout=30.0)
                response.raise_for_status()
                data = response.json()
            
            count = 0
            for volcano_data in data:
                volcano = await self._create_or_update_volcano(volcano_data)
                if volcano:
                    count += 1
            
            self.db.commit()
            logger.info(f"Ingested {count} volcanoes")
            return count
            
        except Exception as e:
            logger.error(f"Error ingesting volcanoes: {e}")
            self.db.rollback()
            return 0
    
    async def _create_or_update_volcano(self, data: Dict) -> Optional[Volcano]:
        """Create or update volcano from data"""
        try:
            # Try to find existing volcano
            volcano = self.db.query(Volcano).filter(
                Volcano.name == data.get('name')
            ).first()
            
            latitude = float(data.get('latitude', 0))
            longitude = float(data.get('longitude', 0))
            
            if not volcano:
                # Create new volcano
                location = geo_func.ST_SetSRID(
                    geo_func.ST_MakePoint(longitude, latitude),
                    4326
                )
                
                volcano = Volcano(
                    name=data.get('name'),
                    country=data.get('country'),
                    region=data.get('region'),
                    latitude=latitude,
                    longitude=longitude,
                    elevation_m=data.get('elevation_m'),
                    location=location,
                    volcano_type=data.get('type'),
                    status=data.get('status', 'active'),
                    observatory_code=data.get('observatory_code'),
                    metadata=data.get('metadata', {}),
                )
                self.db.add(volcano)
            else:
                # Update existing
                volcano.latitude = latitude
                volcano.longitude = longitude
                volcano.status = data.get('status', volcano.status)
                volcano.updated_at = datetime.utcnow()
            
            return volcano
            
        except Exception as e:
            logger.error(f"Error creating/updating volcano: {e}")
            return None
    
    async def ingest_observatory_alerts(self, volcano_id: str) -> int:
        """Ingest observatory alerts for a volcano"""
        # TODO: Implement observatory alert ingestion
        return 0



