"""Data ingestion modules"""

from app.ingestion.volcano import VolcanoIngestion
from app.ingestion.seismic import SeismicIngestion
from app.ingestion.satellite import SatelliteIngestion
from app.ingestion.weather import WeatherIngestion

__all__ = [
    "VolcanoIngestion",
    "SeismicIngestion",
    "SatelliteIngestion",
    "WeatherIngestion",
]



