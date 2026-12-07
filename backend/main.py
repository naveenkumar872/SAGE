from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from database import engine, Base, ensure_schema
from routes import auth_routes, question_routes, validation_routes, dashboard_routes, voice_routes, class_routes
# Import all models so create_all picks up every table
import models  # noqa: F401

# Create all tables
Base.metadata.create_all(bind=engine)
ensure_schema()

app = FastAPI(
    title="SAGE — Symbolic AI for Guided Education",
    description="A step-by-step mathematics platform with hybrid symbolic + AI validation for engineering mathematics.",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_routes.router)
app.include_router(question_routes.router)
app.include_router(validation_routes.router)
app.include_router(dashboard_routes.router)
app.include_router(voice_routes.router)
app.include_router(class_routes.router)


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}


# Serve the built React frontend — SPA fallback for React Router
_static_dir = Path(__file__).parent.parent / "frontend" / "dist"
if _static_dir.exists():
    # Serve /assets/* (JS, CSS, images) as true static files
    _assets_dir = _static_dir / "assets"
    if _assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    # Catch-all: any path not matched by an API route returns index.html
    # so that React Router handles client-side navigation correctly.
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        return FileResponse(str(_static_dir / "index.html"))
