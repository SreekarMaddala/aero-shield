"""Decision engine for automated rerouting"""

import logging
from typing import Dict, Optional, List, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.config import settings
from app.database.models import (
    Asset, Route, HazardEvent, HazardPolygon, RerouteDecision, Alert
)
from app.ml.inference import MLInferenceService
from app.ml.features import compute_features
from app.routing.engine import RoutingEngine

logger = logging.getLogger(__name__)


class DecisionEngine:
    """Decision engine for hazard assessment and rerouting"""
    
    def __init__(self, db: Session):
        self.db = db
        self.ml_service = MLInferenceService()
        self.routing_engine = RoutingEngine()
    
    def compute_features(
        self,
        latitude: float,
        longitude: float,
        altitude_m: Optional[float] = None,
        asset: Optional[Asset] = None,
        route: Optional[Route] = None,
    ) -> Dict[str, float]:
        """
        Compute features for ML model
        
        Args:
            latitude: Asset latitude
            longitude: Asset longitude
            altitude_m: Asset altitude
            asset: Asset object
            route: Route object
            
        Returns:
            Dictionary of feature values
        """
        # Get nearest volcano and active hazards
        from app.database.models import Volcano
        from sqlalchemy import func, text
        from geoalchemy2 import functions as geo_func
        
        # Find nearest volcano using raw SQL for distance calculation
        try:
            point_wkt = f"POINT({longitude} {latitude})"
            volcanoes = self.db.query(Volcano).order_by(
                text(f"ST_Distance(location, ST_GeomFromText('{point_wkt}', 4326))")
            ).limit(1).all()
            volcano = volcanoes[0] if volcanoes else None
        except Exception as e:
            logger.warning(f"Error finding nearest volcano: {e}")
            volcano = None
        
        # Get active hazard events
        try:
            active_events = self.db.query(HazardEvent).filter(
                and_(
                    HazardEvent.end_time.is_(None),
                    HazardEvent.start_time >= datetime.utcnow() - timedelta(hours=24)
                )
            ).all()
        except Exception as e:
            logger.warning(f"Error querying hazard events: {e}")
            active_events = []
        
        # Aggregate hazard data
        volcano_activity = 0.0
        thermal_anomaly = 0.0
        plume_area = 0.0
        so2_density = 0.0
        
        if active_events and volcano:
            for event in active_events:
                if event.volcano_id == volcano.id:
                    volcano_activity = max(volcano_activity, event.confidence or 0.0)
                    if event.event_type == 'ash_plume':
                        # Get polygon area if available
                        try:
                            polygons = self.db.query(HazardPolygon).filter(
                                HazardPolygon.event_id == event.id
                            ).all()
                            if polygons:
                                for p in polygons:
                                    if p.metadata and isinstance(p.metadata, dict):
                                        plume_area += p.metadata.get('area_km2', 0)
                        except Exception as e:
                            logger.warning(f"Error getting polygons: {e}")
        
        # Get route geometry (simplified - would need proper conversion in production)
        route_geometry = None
        
        # Compute features
        features = compute_features(
            latitude=latitude,
            longitude=longitude,
            altitude_m=altitude_m,
            volcano_lat=volcano.latitude if volcano else None,
            volcano_lon=volcano.longitude if volcano else None,
            volcano_activity=volcano_activity,
            thermal_anomaly=thermal_anomaly,
            plume_area=plume_area,
            so2_density=so2_density,
            route_geometry=route_geometry,
        )
        
        return features
    
    async def assess_hazard(
        self,
        asset_id: str,
        latitude: float,
        longitude: float,
        altitude_m: Optional[float] = None,
    ) -> Tuple[float, float, str]:
        """
        Assess hazard for an asset
        
        Returns:
            Tuple of (probability, confidence, recommendation)
        """
        # Get asset and route
        asset = self.db.query(Asset).filter(Asset.asset_id == asset_id).first()
        if not asset:
            raise ValueError(f"Asset not found: {asset_id}")
        
        route = None
        if asset.current_route_id:
            route = self.db.query(Route).filter(Route.id == asset.current_route_id).first()
        
        # Check for observatory alerts (immediate avoid)
        # TODO: Implement observatory alert check
        
        # Compute features and predict
        features = self.compute_features(
            latitude=latitude,
            longitude=longitude,
            altitude_m=altitude_m,
            asset=asset,
            route=route,
        )
        
        prob, conf = self.ml_service.predict(features)
        
        # Decision logic
        recommendation = "continue"
        if prob >= settings.ml_prob_threshold and conf >= settings.ml_conf_threshold:
            recommendation = "reroute"
        elif prob >= 0.5:
            recommendation = "avoid"
        
        return prob, conf, recommendation
    
    async def decide_reroute(
        self,
        asset_id: str,
        latitude: float,
        longitude: float,
        altitude_m: Optional[float] = None,
    ) -> Optional[RerouteDecision]:
        """
        Make rerouting decision for an asset
        
        Returns:
            RerouteDecision if reroute is needed, None otherwise
        """
        prob, conf, recommendation = await self.assess_hazard(
            asset_id=asset_id,
            latitude=latitude,
            longitude=longitude,
            altitude_m=altitude_m,
        )
        
        if recommendation != "reroute":
            return None
        
        # Get asset and current route
        asset = self.db.query(Asset).filter(Asset.asset_id == asset_id).first()
        if not asset:
            return None
        
        route = None
        if asset.current_route_id:
            route = self.db.query(Route).filter(Route.id == asset.current_route_id).first()
        
        if not route:
            logger.warning(f"No route found for asset {asset_id}")
            return None
        
        # Get hazard polygons to avoid
        hazard_polygons = self._get_hazard_polygons(latitude, longitude, altitude_m)
        
        # Compute alternative route
        try:
            alt_route = await self.routing_engine.compute_alternative(
                route=route,
                avoid_polygons=hazard_polygons,
            )
        except Exception as e:
            logger.error(f"Error computing alternative route: {e}")
            return None
        
        # Create reroute decision
        decision = RerouteDecision(
            asset_id=asset.id,
            original_route_id=route.id,
            new_route_id=alt_route.id if alt_route else None,
            hazard_score=prob * conf,
            hazard_probability=prob,
            confidence=conf,
            decision_reason=f"Hazard probability {prob:.2f} exceeds threshold",
            triggered_by="ml_model",
            status="pending",
        )
        
        self.db.add(decision)
        self.db.commit()
        
        # Create alert
        alert = Alert(
            alert_type="reroute_recommended",
            severity="warning" if prob < 0.9 else "critical",
            asset_id=asset.id,
            route_id=route.id,
            message=f"Reroute recommended due to hazard (probability: {prob:.2f})",
        )
        self.db.add(alert)
        self.db.commit()
        
        return decision
    
    def _get_hazard_polygons(
        self,
        latitude: float,
        longitude: float,
        altitude_m: Optional[float] = None,
        time_window_hours: int = 3,
    ) -> List[HazardPolygon]:
        """Get relevant hazard polygons for avoidance"""
        now = datetime.utcnow()
        time_window = now + timedelta(hours=time_window_hours)
        
        query = self.db.query(HazardPolygon).join(HazardEvent).filter(
            and_(
                HazardEvent.end_time.is_(None),
                HazardPolygon.valid_until >= now,
            )
        )
        
        # Filter by altitude if provided
        if altitude_m is not None:
            query = query.filter(
                and_(
                    (HazardPolygon.altitude_min_m.is_(None) | (HazardPolygon.altitude_min_m <= altitude_m)),
                    (HazardPolygon.altitude_max_m.is_(None) | (HazardPolygon.altitude_max_m >= altitude_m)),
                )
            )
        
        return query.all()


