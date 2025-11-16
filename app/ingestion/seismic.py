"""Seismic data ingestion"""

import logging
import httpx
from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from app.database.models import HazardEvent, Volcano
from app.config import settings

logger = logging.getLogger(__name__)


class SeismicIngestion:
    """Ingest seismic data from external sources"""
    
    def __init__(self, db: Session):
        self.db = db
        self.api_url = settings.seismic_api_url
    
    async def ingest_seismic_events(self) -> int:
        """Ingest seismic events"""
        if not self.api_url:
            logger.warning("Seismic API URL not configured")
            return 0
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.api_url, timeout=30.0)
                response.raise_for_status()
                data = response.json()
            
            count = 0
            for event_data in data:
                event = await self._create_seismic_event(event_data)
                if event:
                    count += 1
            
            self.db.commit()
            logger.info(f"Ingested {count} seismic events")
            return count
            
        except Exception as e:
            logger.error(f"Error ingesting seismic events: {e}")
            self.db.rollback()
            return 0
    
    async def _create_seismic_event(self, data: Dict) -> Optional[HazardEvent]:
        """Create seismic event from data"""
        try:
            # Find associated volcano
            volcano = None
            if 'volcano_id' in data:
                volcano = self.db.query(Volcano).filter(
                    Volcano.id == data['volcano_id']
                ).first()
            elif 'volcano_name' in data:
                volcano = self.db.query(Volcano).filter(
                    Volcano.name == data['volcano_name']
                ).first()
            
            if not volcano:
                logger.warning(f"Volcano not found for seismic event: {data}")
                return None
            
            # Parse event data
            start_time = datetime.fromisoformat(data.get('timestamp', datetime.utcnow().isoformat()))
            magnitude = data.get('magnitude', 0.0)
            severity = self._determine_severity(magnitude)
            confidence = min(1.0, magnitude / 10.0)  # Simplified confidence
            
            event = HazardEvent(
                volcano_id=volcano.id,
                event_type='seismic',
                severity=severity,
                start_time=start_time,
                source='seismic',
                confidence=confidence,
                metadata=data,
            )
            
            self.db.add(event)
            return event
            
        except Exception as e:
            logger.error(f"Error creating seismic event: {e}")
            return None
    
    def _determine_severity(self, magnitude: float) -> str:
        """Determine severity from magnitude"""
        if magnitude >= 6.0:
            return 'critical'
        elif magnitude >= 4.5:
            return 'high'
        elif magnitude >= 3.0:
            return 'medium'
        else:
            return 'low'



