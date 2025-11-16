"""Initialize database schema"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database.connection import engine, Base
from app.config import settings

def init_db():
    """Create all database tables"""
    print(f"Connecting to database: {settings.database_url.split('@')[1] if '@' in settings.database_url else 'local'}")
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    print("Database tables created successfully!")

if __name__ == "__main__":
    init_db()



