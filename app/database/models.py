"""SQLAlchemy models for AEROSHIELD"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import json

try:
    from geoalchemy2 import Geometry
    HAS_GEOALCHEMY = True
except ImportError:
    HAS_GEOALCHEMY = False
    # Create a dummy Geometry type
    class Geometry:
        def __init__(self, *args, **kwargs):
            pass

from app.database.connection import Base


class Volcano(Base):
    """Volcano locations and metadata"""
    __tablename__ = "volcanoes"
    __table_args__ = {"schema": "hazards"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    country = Column(String(100))
    region = Column(String(100))
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation_m = Column(Float)
    location = Column(Geometry("POINT", srid=4326), nullable=False)
    volcano_type = Column(String(50))
    last_eruption = Column(DateTime)
    status = Column(String(50))  # active, dormant, extinct
    observatory_code = Column(String(50))
    metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    events = relationship("HazardEvent", back_populates="volcano")


class HazardEvent(Base):
    """Hazard events (eruptions, ash plumes, etc.)"""
    __tablename__ = "hazard_events"
    __table_args__ = {"schema": "hazards"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    volcano_id = Column(UUID(as_uuid=True), ForeignKey("hazards.volcanoes.id"), nullable=False)
    event_type = Column(String(50), nullable=False)  # eruption, ash_plume, gas_emission, seismic
    severity = Column(String(20))  # low, medium, high, critical
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    source = Column(String(100))  # satellite, seismic, observatory, sensor
    confidence = Column(Float)  # 0.0-1.0
    metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    volcano = relationship("Volcano", back_populates="events")
    polygons = relationship("HazardPolygon", back_populates="event")


class HazardPolygon(Base):
    """Spatial polygons representing hazard zones"""
    __tablename__ = "hazard_polygons"
    __table_args__ = {"schema": "hazards"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(UUID(as_uuid=True), ForeignKey("hazards.hazard_events.id"), nullable=False)
    polygon = Column(Geometry("POLYGON", srid=4326), nullable=False)
    altitude_min_m = Column(Float)  # For 3D hazards (ash at specific altitudes)
    altitude_max_m = Column(Float)
    hazard_type = Column(String(50))  # ash_cloud, gas_plume, lahar, pyroclastic_flow
    intensity = Column(Float)  # Hazard intensity score
    valid_from = Column(DateTime, nullable=False)
    valid_until = Column(DateTime)
    ttl_hours = Column(Integer)  # Time-to-live
    metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    event = relationship("HazardEvent", back_populates="polygons")


class Route(Base):
    """Route definitions"""
    __tablename__ = "routes"
    __table_args__ = {"schema": "routing"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255))
    route_type = Column(String(50), nullable=False)  # driving, flying, maritime
    geometry = Column(Geometry("LINESTRING", srid=4326), nullable=False)
    waypoints = Column(JSONB)  # Array of [lat, lon, altitude] tuples
    distance_km = Column(Float)
    estimated_duration_min = Column(Float)
    start_point = Column(Geometry("POINT", srid=4326))
    end_point = Column(Geometry("POINT", srid=4326))
    metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Asset(Base):
    """Moving assets (vehicles, aircraft, ships)"""
    __tablename__ = "assets"
    __table_args__ = {"schema": "assets"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(String(100), unique=True, nullable=False)
    asset_type = Column(String(50), nullable=False)  # vehicle, aircraft, ship
    name = Column(String(255))
    current_route_id = Column(UUID(as_uuid=True), ForeignKey("routing.routes.id"))
    status = Column(String(50), default="active")  # active, rerouting, stopped
    metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    telemetry = relationship("AssetTelemetry", back_populates="asset")
    reroute_decisions = relationship("RerouteDecision", back_populates="asset")


class AssetTelemetry(Base):
    """Time-series telemetry data for assets"""
    __tablename__ = "asset_telemetry"
    __table_args__ = (
        {"schema": "assets", "postgresql_partition_by": "RANGE (timestamp)"},
    )
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.assets.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude_m = Column(Float)
    speed_kmh = Column(Float)
    heading_deg = Column(Float)
    location = Column(Geometry("POINT", srid=4326), nullable=False)
    metadata = Column(JSONB)
    
    # Relationships
    asset = relationship("Asset", back_populates="telemetry")


class RerouteDecision(Base):
    """Reroute decisions made by the system"""
    __tablename__ = "reroute_decisions"
    __table_args__ = {"schema": "routing"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.assets.id"), nullable=False)
    original_route_id = Column(UUID(as_uuid=True), ForeignKey("routing.routes.id"))
    new_route_id = Column(UUID(as_uuid=True), ForeignKey("routing.routes.id"))
    hazard_score = Column(Float, nullable=False)
    hazard_probability = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    decision_reason = Column(Text)
    triggered_by = Column(String(100))  # ml_model, observatory_alert, manual
    status = Column(String(50), default="pending")  # pending, applied, rejected, expired
    applied_at = Column(DateTime)
    metadata = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    asset = relationship("Asset", back_populates="reroute_decisions")


class Alert(Base):
    """Alerts sent to operators"""
    __tablename__ = "alerts"
    __table_args__ = {"schema": "monitoring"}
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_type = Column(String(50), nullable=False)  # hazard_detected, reroute_recommended, reroute_applied
    severity = Column(String(20), nullable=False)  # info, warning, critical
    asset_id = Column(UUID(as_uuid=True), ForeignKey("assets.assets.id"))
    route_id = Column(UUID(as_uuid=True), ForeignKey("routing.routes.id"))
    hazard_event_id = Column(UUID(as_uuid=True), ForeignKey("hazards.hazard_events.id"))
    message = Column(Text, nullable=False)
    metadata = Column(JSONB)
    sent_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime)
    acknowledged_by = Column(String(100))


