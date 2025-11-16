"""Main FastAPI application"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings

app = FastAPI(
    title="AEROSHIELD API",
    description="Volcanic Hazard Monitoring and Route Rerouting System",
    version="0.1.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers (with error handling)
try:
    from app.api import routes
    app.include_router(routes.router, prefix="/api/v1", tags=["api"])
except Exception as e:
    print(f"Warning: Could not load API routes: {e}")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "AEROSHIELD",
        "version": "0.1.0",
        "status": "operational",
        "message": "API is running. Database connection may not be available."
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    db_status = "unknown"
    try:
        from app.database.connection import engine
        with engine.connect() as conn:
            db_status = "connected"
    except Exception as e:
        db_status = f"disconnected: {str(e)}"
    
    return {
        "status": "healthy",
        "database": db_status
    }


