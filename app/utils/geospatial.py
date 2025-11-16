"""Geospatial utility functions"""

import math
from typing import Tuple
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import nearest_points


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points using Haversine formula"""
    R = 6371  # Earth radius in kilometers
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = (
        math.sin(dlat / 2) ** 2 +
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
        math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def point_in_polygon(latitude: float, longitude: float, polygon: Polygon) -> bool:
    """Check if a point is inside a polygon"""
    point = Point(longitude, latitude)
    return polygon.contains(point)


def distance_to_line(latitude: float, longitude: float, line: LineString) -> float:
    """Calculate distance from a point to a line"""
    point = Point(longitude, latitude)
    nearest = nearest_points(line, point)[0]
    return haversine_distance(latitude, longitude, nearest.y, nearest.x)


def bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate bearing (azimuth) between two points"""
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlon_rad = math.radians(lon2 - lon1)
    
    y = math.sin(dlon_rad) * math.cos(lat2_rad)
    x = (
        math.cos(lat1_rad) * math.sin(lat2_rad) -
        math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon_rad)
    )
    
    bearing_rad = math.atan2(y, x)
    return math.degrees(bearing_rad) % 360



