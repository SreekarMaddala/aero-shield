"""Satellite data ingestion"""

import logging
import httpx
from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from geoalchemy2 import functions as geo_func

from app.database.models import HazardEvent, HazardPolygon, Volcano
from app.config import settings

logger = logging.getLogger(__name__)


class SatelliteIngestion:
    """Ingest satellite data (thermal, ash, gas)"""
    
    def __init__(self, db: Session):
        self.db = db
        self.api_url = settings.satellite_api_url
    
    async def ingest_thermal_anomalies(self) -> int:
        """Ingest thermal anomaly detections"""
        if not self.api_url:
            logger.warning("Satellite API URL not configured")
            return 0
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.api_url}/thermal", timeout=30.0)
                response.raise_for_status()
                data = response.json()
            
            count = 0
            for anomaly_data in data:
                event = await self._create_thermal_event(anomaly_data)
                if event:
                    count += 1
            
            self.db.commit()
            logger.info(f"Ingested {count} thermal anomalies")
            return count
            
        except Exception as e:
            logger.error(f"Error ingesting thermal anomalies: {e}")
            self.db.rollback()
            return 0
    
    async def ingest_ash_plumes(self) -> int:
        """Ingest ash plume detections"""
        if not self.api_url:
            logger.warning("Satellite API URL not configured")
            return 0
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.api_url}/ash", timeout=30.0)
                response.raise_for_status()
                data = response.json()
            
            count = 0
            for plume_data in data:
                event, polygon = await self._create_ash_plume_event(plume_data)
                if event:
                    count += 1
            
            self.db.commit()
            logger.info(f"Ingested {count} ash plumes")
            return count
            
        except Exception as e:
            logger.error(f"Error ingesting ash plumes: {e}")
            self.db.rollback()
            return 0
    
    async def _create_thermal_event(self, data: Dict) -> Optional[HazardEvent]:
        """Create thermal anomaly event"""
        try:
            # Find associated volcano
            volcano = self._find_nearest_volcano(
                data.get('latitude'),
                data.get('longitude')
            )
            
            if not volcano:
                return None
            
            start_time = datetime.fromisoformat(data.get('timestamp', datetime.utcnow().isoformat()))
            intensity = data.get('intensity', 0.0)
            severity = 'medium' if intensity > 0.5 else 'low'
            
            event = HazardEvent(
                volcano_id=volcano.id,
                event_type='thermal_anomaly',
                severity=severity,
                start_time=start_time,
                source='satellite',
                confidence=data.get('confidence', 0.7),
                metadata=data,
            )
            
            self.db.add(event)
            return event
            
        except Exception as e:
            logger.error(f"Error creating thermal event: {e}")
            return None
    
    async def _create_ash_plume_event(self, data: Dict) -> tuple[Optional[HazardEvent], Optional[HazardPolygon]]:
        """Create ash plume event with polygon"""
        try:
            # Find associated volcano
            volcano = self._find_nearest_volcano(
                data.get('latitude'),
                data.get('longitude')
            )
            
            if not volcano:
                return None, None
            
            start_time = datetime.fromisoformat(data.get('timestamp', datetime.utcnow().isoformat()))
            
            # Create event
            event = HazardEvent(
                volcano_id=volcano.id,
                event_type='ash_plume',
                severity='high',
                start_time=start_time,
                source='satellite',
                confidence=data.get('confidence', 0.8),
                metadata=data,
            )
            self.db.add(event)
            self.db.flush()  # Get event ID
            
            # Create polygon if geometry provided
            polygon = None
            if 'geometry' in data:
                geometry_wkt = data['geometry']
                polygon_geom = geo_func.ST_GeomFromText(geometry_wkt, 4326)
                
                polygon = HazardPolygon(
                    event_id=event.id,
                    polygon=polygon_geom,
                    altitude_min_m=data.get('altitude_min_m'),
                    altitude_max_m=data.get('altitude_max_m'),
                    hazard_type='ash_cloud',
                    intensity=data.get('intensity', 0.7),
                    valid_from=start_time,
                    valid_until=data.get('valid_until'),
                    ttl_hours=data.get('ttl_hours', 6),
                    metadata=data.get('metadata', {}),
                )
                self.db.add(polygon)
            
            return event, polygon
            
        except Exception as e:
            logger.error(f"Error creating ash plume event: {e}")
            return None, None
    
    def _find_nearest_volcano(self, latitude: float, longitude: float, max_distance_km: float = 100.0) -> Optional[Volcano]:
        """Find nearest volcano to a point"""
        if not latitude or not longitude:
            return None
        
        point = geo_func.ST_SetSRID(
            geo_func.ST_MakePoint(longitude, latitude),
            4326
        )
        
        # Find volcanoes within max distance
        volcanoes = self.db.query(Volcano).order_by(
            Volcano.location.distance_centroid(point)
        ).limit(1).all()
        
        if volcanoes:
            return volcanoes[0]
        return None



