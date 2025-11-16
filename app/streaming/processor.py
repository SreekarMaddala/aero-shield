"""Stream processor for real-time hazard assessment"""

import asyncio
import json
import logging
from typing import Dict, Any
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError
from sqlalchemy.orm import Session

from app.config import settings
from app.database.connection import SessionLocal
from app.decision.engine import DecisionEngine

logger = logging.getLogger(__name__)


class StreamProcessor:
    """Stream processor for real-time telemetry and hazard assessment"""
    
    def __init__(self):
        self.consumer = KafkaConsumer(
            settings.kafka_topic_telemetry,
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            auto_offset_reset='latest',
            enable_auto_commit=True,
            group_id='aeroshield-processor',
        )
        
        self.producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        )
        
        self.running = False
    
    async def process_message(self, message: Dict[str, Any], db: Session):
        """Process a single telemetry message"""
        try:
            asset_id = message.get('asset_id')
            latitude = message.get('latitude')
            longitude = message.get('longitude')
            altitude_m = message.get('altitude_m')
            timestamp = message.get('timestamp')
            
            if not all([asset_id, latitude, longitude]):
                logger.warning(f"Invalid message: missing required fields")
                return
            
            # Create decision engine
            decision_engine = DecisionEngine(db)
            
            # Assess hazard
            prob, conf, recommendation = await decision_engine.assess_hazard(
                asset_id=asset_id,
                latitude=latitude,
                longitude=longitude,
                altitude_m=altitude_m,
            )
            
            # If reroute needed, trigger decision
            if recommendation == "reroute" and settings.enable_auto_reroute:
                decision = await decision_engine.decide_reroute(
                    asset_id=asset_id,
                    latitude=latitude,
                    longitude=longitude,
                    altitude_m=altitude_m,
                )
                
                if decision:
                    # Publish alert
                    alert_message = {
                        "type": "reroute_recommended",
                        "asset_id": asset_id,
                        "decision_id": str(decision.id),
                        "hazard_probability": prob,
                        "confidence": conf,
                        "timestamp": timestamp,
                    }
                    
                    self.producer.send(
                        settings.kafka_topic_alerts,
                        value=alert_message
                    )
                    logger.info(f"Reroute recommended for asset {asset_id}")
            
            # Publish hazard score
            score_message = {
                "asset_id": asset_id,
                "hazard_probability": prob,
                "confidence": conf,
                "recommendation": recommendation,
                "timestamp": timestamp,
            }
            
            self.producer.send(
                settings.kafka_topic_hazards,
                value=score_message
            )
            
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
    
    async def run(self):
        """Run the stream processor"""
        self.running = True
        logger.info("Starting stream processor")
        
        db = SessionLocal()
        
        try:
            while self.running:
                # Poll for messages (non-blocking)
                message_pack = self.consumer.poll(timeout_ms=1000)
                
                for topic_partition, messages in message_pack.items():
                    for message in messages:
                        await self.process_message(message.value, db)
                
                # Commit offsets
                self.consumer.commit()
                
                # Small sleep to prevent CPU spinning
                await asyncio.sleep(0.1)
                
        except KafkaError as e:
            logger.error(f"Kafka error: {e}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
        finally:
            db.close()
            self.consumer.close()
            self.producer.close()
            logger.info("Stream processor stopped")
    
    def stop(self):
        """Stop the stream processor"""
        self.running = False


async def main():
    """Main entry point for stream processor"""
    processor = StreamProcessor()
    try:
        await processor.run()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        processor.stop()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    asyncio.run(main())



