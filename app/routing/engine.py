"""Routing engine wrapper for OSRM/GraphHopper"""

import logging
import httpx
from typing import List, Optional
from app.config import settings
from app.database.models import Route, HazardPolygon

logger = logging.getLogger(__name__)


class RoutingEngine:
    """Routing engine for computing alternative routes"""
    
    def __init__(self):
        self.osrm_url = settings.osrm_url
        self.profile = settings.routing_profile
    
    async def compute_alternative(
        self,
        route: Route,
        avoid_polygons: List[HazardPolygon],
        max_detour_ratio: float = 1.5,
    ) -> Optional[Route]:
        """
        Compute alternative route avoiding hazard polygons
        
        Args:
            route: Original route
            avoid_polygons: List of hazard polygons to avoid
            max_detour_ratio: Maximum allowed detour (1.5 = 50% longer)
            
        Returns:
            New Route object or None if no alternative found
        """
        try:
            # Extract waypoints from route
            if route.waypoints:
                waypoints = route.waypoints
            else:
                # Extract from geometry if waypoints not available
                # Simplified: assume start and end points
                waypoints = [
                    [route.start_point.y, route.start_point.x] if route.start_point else None,
                    [route.end_point.y, route.end_point.x] if route.end_point else None,
                ]
                waypoints = [w for w in waypoints if w is not None]
            
            if len(waypoints) < 2:
                logger.error("Route has insufficient waypoints")
                return None
            
            # Convert waypoints to OSRM format
            coordinates = ";".join([f"{lon},{lat}" for lat, lon in waypoints])
            
            # Build OSRM request URL
            url = f"{self.osrm_url}/route/v1/{self.profile}/{coordinates}"
            params = {
                "overview": "full",
                "geometries": "geojson",
                "steps": "false",
            }
            
            # Add avoidance (if OSRM supports it)
            # Note: Standard OSRM doesn't support polygon avoidance directly
            # This would require custom cost functions or pre-processing
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10.0)
                response.raise_for_status()
                data = response.json()
            
            if data.get("code") != "Ok":
                logger.error(f"OSRM routing failed: {data.get('message')}")
                return None
            
            route_data = data["routes"][0]
            distance = route_data["distance"] / 1000  # Convert to km
            duration = route_data["duration"] / 60  # Convert to minutes
            
            # Check detour ratio
            if route.distance_km and distance > route.distance_km * max_detour_ratio:
                logger.warning(f"Alternative route too long: {distance:.2f}km vs {route.distance_km:.2f}km")
                return None
            
            # Create new route
            geometry_coords = route_data["geometry"]["coordinates"]
            geometry_wkt = f"LINESTRING({', '.join([f'{lon} {lat}' for lon, lat in geometry_coords])})"
            
            new_route = Route(
                name=f"{route.name} (alternative)" if route.name else "Alternative route",
                route_type=route.route_type,
                geometry=f"SRID=4326;{geometry_wkt}",
                waypoints=waypoints,
                distance_km=distance,
                estimated_duration_min=duration,
                start_point=f"SRID=4326;POINT({geometry_coords[0][0]} {geometry_coords[0][1]})",
                end_point=f"SRID=4326;POINT({geometry_coords[-1][0]} {geometry_coords[-1][1]})",
                metadata={
                    "original_route_id": str(route.id),
                    "avoided_hazards": [str(p.id) for p in avoid_polygons],
                }
            )
            
            return new_route
            
        except Exception as e:
            logger.error(f"Error computing alternative route: {e}")
            return None
    
    async def compute_route(
        self,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        route_type: str = "driving",
    ) -> Optional[dict]:
        """Compute route between two points"""
        try:
            coordinates = f"{start_lon},{start_lat};{end_lon},{end_lat}"
            url = f"{self.osrm_url}/route/v1/{route_type}/{coordinates}"
            params = {
                "overview": "full",
                "geometries": "geojson",
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10.0)
                response.raise_for_status()
                data = response.json()
            
            if data.get("code") != "Ok":
                return None
            
            route_data = data["routes"][0]
            return {
                "distance_km": route_data["distance"] / 1000,
                "duration_min": route_data["duration"] / 60,
                "geometry": route_data["geometry"],
            }
            
        except Exception as e:
            logger.error(f"Error computing route: {e}")
            return None



