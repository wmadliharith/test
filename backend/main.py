from fastapi import FastAPI 
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from backend.db import Base, engine
from backend.routers.nutrition import router as nutrition_router
from backend.routers.workout import router as workout_router
from backend.routers.settings import router as settings_router
from backend.routers.dashboard import router as dashboard_router

app = FastAPI(openapi_prefix="/api")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

# Get the project root directory (parent of backend directory)
project_root = Path(__file__).parent.parent
frontend_dir = project_root / "frontend"

# Mount static files from frontend directory
app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

app.include_router(nutrition_router, prefix="/api/v1/nutrition")
app.include_router(workout_router, prefix="/api/v1/workout")
app.include_router(settings_router, prefix="/api/v1/settings")
app.include_router(dashboard_router, prefix="/api/v1/dashboard")

# Local development run
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", reload=True)

@app.get("/health")
def root_health():
    return {"Hello":"Health check positive"}

@app.get("/")
def homepage_quickreturn():
    """Serve init.html from the frontend directory"""
    init_html_path = frontend_dir / "init.html"
    if init_html_path.exists():
        return FileResponse(str(init_html_path))
    return {"error": "init.html not found"}

@app.get("/{filename}.html")
def serve_html(filename: str):
    """Serve HTML files from the frontend directory"""
    html_path = frontend_dir / f"{filename}.html"
    if html_path.exists():
        return FileResponse(str(html_path))
    return {"error": f"{filename}.html not found"}