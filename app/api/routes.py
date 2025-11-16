"""API routes"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from uuid import UUID

from app.database import get_db
from app.database.models import Volcano, HazardEvent, Asset, Route, RerouteDecision, Alert
from app.ml.inference import MLInferenceService
from app.decision.engine import DecisionEngine

router = APIRouter()

# Pydantic models for API
class VolcanoResponse(BaseModel):
    id: UUID
    name: str
    latitude: float
    longitude: float
    status: Optional[str]
    
    class Config:
        from_attributes = True


class HazardEventResponse(BaseModel):
    id: UUID
    volcano_id: UUID
    event_type: str
    severity: Optional[str]
    start_time: datetime
    confidence: Optional[float]
    
    class Config:
        from_attributes = True


class AssetResponse(BaseModel):
    id: UUID
    asset_id: str
    asset_type: str
    status: str
    
    class Config:
        from_attributes = True


class RouteRequest(BaseModel):
    waypoints: List[List[float]]  # [[lat, lon], ...]
    route_type: str = "driving"


class HazardScoreRequest(BaseModel):
    asset_id: UUID
    latitude: float
    longitude: float
    altitude_m: Optional[float] = None
    route_id: Optional[UUID] = None


class HazardScoreResponse(BaseModel):
    hazard_score: float
    hazard_probability: float
    confidence: float
    recommendation: str  # continue, avoid, reroute
    reasons: List[str]


@router.get("/volcanoes", response_model=List[VolcanoResponse])
async def get_volcanoes(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get list of volcanoes"""
    volcanoes = db.query(Volcano).offset(skip).limit(limit).all()
    return volcanoes


@router.get("/volcanoes/{volcano_id}", response_model=VolcanoResponse)
async def get_volcano(
    volcano_id: UUID,
    db: Session = Depends(get_db)
):
    """Get volcano by ID"""
    volcano = db.query(Volcano).filter(Volcano.id == volcano_id).first()
    if not volcano:
        raise HTTPException(status_code=404, detail="Volcano not found")
    return volcano


@router.get("/hazards", response_model=List[HazardEventResponse])
async def get_hazards(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    """Get hazard events"""
    query = db.query(HazardEvent)
    if active_only:
        query = query.filter(HazardEvent.end_time.is_(None))
    hazards = query.offset(skip).limit(limit).all()
    return hazards


@router.get("/assets", response_model=List[AssetResponse])
async def get_assets(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get assets"""
    assets = db.query(Asset).offset(skip).limit(limit).all()
    return assets


@router.get("/assets/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: UUID,
    db: Session = Depends(get_db)
):
    """Get asset by ID"""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.post("/hazard/score", response_model=HazardScoreResponse)
async def score_hazard(
    request: HazardScoreRequest,
    db: Session = Depends(get_db)
):
    """Calculate hazard score for a location"""
    ml_service = MLInferenceService()
    decision_engine = DecisionEngine(db)
    
    # Get asset and route if provided
    asset = db.query(Asset).filter(Asset.id == request.asset_id).first()
    route = None
    if request.route_id:
        route = db.query(Route).filter(Route.id == request.route_id).first()
    
    # Compute features and get ML prediction
    features = decision_engine.compute_features(
        latitude=request.latitude,
        longitude=request.longitude,
        altitude_m=request.altitude_m,
        asset=asset,
        route=route
    )
    
    prob, conf = ml_service.predict(features)
    score = prob * conf  # Combined hazard score
    
    # Decision logic
    recommendation = "continue"
    reasons = []
    
    if prob >= 0.7 and conf >= 0.8:
        recommendation = "reroute"
        reasons.append(f"High hazard probability: {prob:.2f}")
    elif prob >= 0.5:
        recommendation = "avoid"
        reasons.append(f"Moderate hazard probability: {prob:.2f}")
    else:
        reasons.append("Low hazard risk")
    
    return HazardScoreResponse(
        hazard_score=score,
        hazard_probability=prob,
        confidence=conf,
        recommendation=recommendation,
        reasons=reasons
    )


@router.get("/reroutes", response_model=List[dict])
async def get_reroutes(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get reroute decisions"""
    reroutes = db.query(RerouteDecision).offset(skip).limit(limit).all()
    return [
        {
            "id": str(r.id),
            "asset_id": str(r.asset_id),
            "hazard_score": r.hazard_score,
            "status": r.status,
            "created_at": r.created_at.isoformat()
        }
        for r in reroutes
    ]


@router.get("/alerts", response_model=List[dict])
async def get_alerts(
    skip: int = 0,
    limit: int = 100,
    severity: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get alerts"""
    query = db.query(Alert)
    if severity:
        query = query.filter(Alert.severity == severity)
    alerts = query.offset(skip).limit(limit).all()
    return [
        {
            "id": str(a.id),
            "alert_type": a.alert_type,
            "severity": a.severity,
            "message": a.message,
            "sent_at": a.sent_at.isoformat()
        }
        for a in alerts
    ]


