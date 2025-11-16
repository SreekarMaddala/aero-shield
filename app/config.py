"""Configuration management for AEROSHIELD"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "aeroshield"
    postgres_user: str = "aeroshield"
    postgres_password: str = "changeme"
    postgres_sslmode: str = "prefer"
    
    # Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_topic_hazards: str = "hazards"
    kafka_topic_telemetry: str = "telemetry"
    kafka_topic_alerts: str = "alerts"
    
    # ML Service
    ml_service_host: str = "localhost"
    ml_service_port: int = 8000
    ml_model_path: str = "./models/hazard_model.pkl"
    ml_prob_threshold: float = 0.7
    ml_conf_threshold: float = 0.8
    
    # Routing
    osrm_host: str = "localhost"
    osrm_port: int = 5000
    routing_profile: str = "driving"
    routing_algorithm: str = "CH"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    api_workers: int = 4
    
    # Data Sources
    volcano_api_url: Optional[str] = None
    seismic_api_url: Optional[str] = None
    satellite_api_url: Optional[str] = None
    weather_api_url: Optional[str] = None
    weather_api_key: Optional[str] = None
    
    # S3 Storage
    s3_endpoint: Optional[str] = None
    s3_access_key: Optional[str] = None
    s3_secret_key: Optional[str] = None
    s3_bucket: str = "aeroshield-data"
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"
    
    # Feature flags
    enable_ml_inference: bool = True
    enable_auto_reroute: bool = True
    enable_alerts: bool = True
    
    @property
    def database_url(self) -> str:
        """Construct database URL"""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
    
    @property
    def osrm_url(self) -> str:
        """Construct OSRM URL"""
        return f"http://{self.osrm_host}:{self.osrm_port}"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()



