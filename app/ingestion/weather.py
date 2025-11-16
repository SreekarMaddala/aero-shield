"""Weather data ingestion"""

import logging
import httpx
from typing import Dict, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.config import settings

logger = logging.getLogger(__name__)


class WeatherIngestion:
    """Ingest weather data for hazard assessment"""
    
    def __init__(self, db: Session):
        self.db = db
        self.api_url = settings.weather_api_url
        self.api_key = settings.weather_api_key
        self.cache: Dict[str, Dict] = {}
        self.cache_ttl = timedelta(hours=1)
    
    async def get_weather(
        self,
        latitude: float,
        longitude: float,
        altitude_m: Optional[float] = None,
    ) -> Optional[Dict]:
        """
        Get weather data for a location
        
        Returns:
            Dictionary with wind_speed, wind_direction, precipitation, etc.
        """
        if not self.api_url:
            logger.warning("Weather API URL not configured")
            return self._get_default_weather()
        
        # Check cache
        cache_key = f"{latitude:.2f},{longitude:.2f}"
        if cache_key in self.cache:
            cached_data, cached_time = self.cache[cache_key]
            if datetime.utcnow() - cached_time < self.cache_ttl:
                return cached_data
        
        try:
            params = {
                "lat": latitude,
                "lon": longitude,
                "appid": self.api_key,
            }
            if altitude_m:
                params["alt"] = int(altitude_m)
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.api_url,
                    params=params,
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
            
            # Extract relevant weather data
            weather = {
                "wind_speed_ms": data.get("wind", {}).get("speed", 0.0),
                "wind_direction_deg": data.get("wind", {}).get("deg", 0.0),
                "precipitation_mm": data.get("rain", {}).get("1h", 0.0) or data.get("rain", {}).get("3h", 0.0),
                "temperature_c": data.get("main", {}).get("temp", 0.0) - 273.15,
                "humidity": data.get("main", {}).get("humidity", 0.0),
                "visibility_km": data.get("visibility", 10000) / 1000 if data.get("visibility") else 10.0,
            }
            
            # Cache result
            self.cache[cache_key] = (weather, datetime.utcnow())
            
            return weather
            
        except Exception as e:
            logger.error(f"Error fetching weather: {e}")
            return self._get_default_weather()
    
    def _get_default_weather(self) -> Dict:
        """Return default weather values"""
        return {
            "wind_speed_ms": 0.0,
            "wind_direction_deg": 0.0,
            "precipitation_mm": 0.0,
            "temperature_c": 15.0,
            "humidity": 50.0,
            "visibility_km": 10.0,
        }



