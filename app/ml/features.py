"""Feature engineering for ML models"""

from typing import Dict, Optional
import math
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points


def compute_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute distance between two points in kilometers (Haversine formula)"""
    R = 6371  # Earth radius in km
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = (
        math.sin(dlat / 2) ** 2 +
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
        math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def compute_azimuth(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute azimuth (bearing) from point 1 to point 2 in degrees"""
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlon_rad = math.radians(lon2 - lon1)
    
    y = math.sin(dlon_rad) * math.cos(lat2_rad)
    x = (
        math.cos(lat1_rad) * math.sin(lat2_rad) -
        math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon_rad)
    )
    
    azimuth = math.atan2(y, x)
    return math.degrees(azimuth) % 360


def compute_features(
    latitude: float,
    longitude: float,
    altitude_m: Optional[float] = None,
    volcano_lat: Optional[float] = None,
    volcano_lon: Optional[float] = None,
    volcano_activity: Optional[float] = None,
    thermal_anomaly: Optional[float] = None,
    plume_area: Optional[float] = None,
    so2_density: Optional[float] = None,
    wind_speed: Optional[float] = None,
    wind_direction: Optional[float] = None,
    precipitation: Optional[float] = None,
    route_geometry: Optional[LineString] = None,
    time_since_event: Optional[float] = None,
) -> Dict[str, float]:
    """
    Compute feature vector for ML model
    
    Args:
        latitude: Asset latitude
        longitude: Asset longitude
        altitude_m: Asset altitude in meters
        volcano_lat: Nearest volcano latitude
        volcano_lon: Nearest volcano longitude
        volcano_activity: Volcano activity level (0-1)
        thermal_anomaly: Thermal anomaly intensity
        plume_area: Plume area in km²
        so2_density: SO₂ column density
        wind_speed: Wind speed in m/s
        wind_direction: Wind direction in degrees
        precipitation: Precipitation in mm
        route_geometry: Route geometry (LineString)
        time_since_event: Hours since last major event
        
    Returns:
        Dictionary of feature values
    """
    features = {}
    
    # Distance to volcano
    if volcano_lat is not None and volcano_lon is not None:
        distance_km = compute_distance_km(latitude, longitude, volcano_lat, volcano_lon)
        features['distance_to_volcano_km'] = distance_km
        
        # Azimuth relative to wind
        if wind_direction is not None:
            azimuth = compute_azimuth(latitude, longitude, volcano_lat, volcano_lon)
            wind_relative_azimuth = abs(azimuth - wind_direction)
            if wind_relative_azimuth > 180:
                wind_relative_azimuth = 360 - wind_relative_azimuth
            features['wind_relative_azimuth_deg'] = wind_relative_azimuth
    else:
        features['distance_to_volcano_km'] = 1000.0  # Default large distance
        features['wind_relative_azimuth_deg'] = 180.0
    
    # Volcano activity
    features['volcano_activity_level'] = volcano_activity or 0.0
    
    # Satellite features
    features['thermal_anomaly_intensity'] = thermal_anomaly or 0.0
    features['plume_area_km2'] = plume_area or 0.0
    features['so2_column_density'] = so2_density or 0.0
    
    # Meteorology
    features['wind_speed_ms'] = wind_speed or 0.0
    features['wind_direction_deg'] = wind_direction or 0.0
    features['precipitation_mm'] = precipitation or 0.0
    
    # Temporal features
    features['time_since_last_event_hours'] = time_since_event or 24.0
    
    # Route features
    if route_geometry:
        point = Point(longitude, latitude)
        nearest_point = nearest_points(route_geometry, point)[0]
        distance_to_route_km = compute_distance_km(
            latitude, longitude,
            nearest_point.y, nearest_point.x
        )
        features['distance_to_route_km'] = distance_to_route_km
    else:
        features['distance_to_route_km'] = 0.0
    
    features['route_elevation_m'] = altitude_m or 0.0
    
    return features



