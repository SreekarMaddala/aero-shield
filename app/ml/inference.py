"""ML inference service"""

import numpy as np
import pickle
import logging
from typing import Dict, Tuple, Optional
from pathlib import Path
import lightgbm as lgb
from app.config import settings

logger = logging.getLogger(__name__)


class MLInferenceService:
    """ML model inference service"""
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or settings.ml_model_path
        self.model = None
        self.load_model()
    
    def load_model(self):
        """Load ML model from file"""
        try:
            model_file = Path(self.model_path)
            if model_file.exists():
                with open(model_file, 'rb') as f:
                    self.model = pickle.load(f)
                logger.info(f"Loaded model from {self.model_path}")
            else:
                logger.warning(f"Model file not found at {self.model_path}, using dummy model")
                self.model = self._create_dummy_model()
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self.model = self._create_dummy_model()
    
    def _create_dummy_model(self):
        """Create a dummy model for testing"""
        # Simple rule-based model that returns distance-based hazard
        return None
    
    def predict(self, features: Dict[str, float]) -> Tuple[float, float]:
        """
        Predict hazard probability and confidence
        
        Args:
            features: Dictionary of feature values
            
        Returns:
            Tuple of (probability, confidence)
        """
        if self.model is None:
            # Fallback to rule-based scoring
            return self._rule_based_predict(features)
        
        try:
            # Convert features to array in correct order
            feature_names = [
                'distance_to_volcano_km',
                'volcano_activity_level',
                'thermal_anomaly_intensity',
                'plume_area_km2',
                'so2_column_density',
                'wind_speed_ms',
                'wind_direction_deg',
                'precipitation_mm',
                'time_since_last_event_hours',
                'route_elevation_m',
            ]
            
            feature_vector = np.array([
                features.get(name, 0.0) for name in feature_names
            ]).reshape(1, -1)
            
            # Predict probability
            if hasattr(self.model, 'predict_proba'):
                proba = self.model.predict_proba(feature_vector)[0][1]
            else:
                proba = self.model.predict(feature_vector)[0]
            
            # Confidence based on feature completeness
            feature_completeness = sum(
                1 for name in feature_names if name in features and features[name] is not None
            ) / len(feature_names)
            
            confidence = min(1.0, feature_completeness * 1.2)  # Slight boost
            
            return float(proba), float(confidence)
            
        except Exception as e:
            logger.error(f"Error in prediction: {e}")
            return self._rule_based_predict(features)
    
    def _rule_based_predict(self, features: Dict[str, float]) -> Tuple[float, float]:
        """Rule-based fallback prediction"""
        distance_km = features.get('distance_to_volcano_km', 100.0)
        activity_level = features.get('volcano_activity_level', 0.0)
        thermal_intensity = features.get('thermal_anomaly_intensity', 0.0)
        
        # Simple distance-based hazard
        if distance_km < 10:
            prob = 0.9
        elif distance_km < 50:
            prob = 0.6 - (distance_km - 10) / 40 * 0.4
        else:
            prob = 0.2 - min(0.15, (distance_km - 50) / 1000 * 0.15)
        
        # Adjust based on activity
        prob = min(1.0, prob + activity_level * 0.2)
        prob = min(1.0, prob + thermal_intensity * 0.1)
        
        # Confidence based on available data
        confidence = 0.7 if distance_km < 100 else 0.5
        
        return float(prob), float(confidence)
    
    def explain(self, features: Dict[str, float]) -> Dict[str, float]:
        """
        Explain model prediction using SHAP values
        
        Args:
            features: Dictionary of feature values
            
        Returns:
            Dictionary of feature importances
        """
        # TODO: Implement SHAP explanation
        # For now, return simple feature importance based on values
        importance = {}
        for key, value in features.items():
            importance[key] = abs(value) / (1.0 + abs(value))
        
        return importance



