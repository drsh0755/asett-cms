from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.v1 import api_router
from app.core.config import settings
from app.db.session import engine


# Project layout:
#   <project_root>/backend/app/main.py   <-- this file
#   <project_root>/frontend/dist/        <-- Vite build output
# So three .parent hops to reach project root.
FRONTEND_DIST = (
    Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ping the database so we fail fast if it's misconfigured.
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    yield
    # Shutdown: close the pool.
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS_LIST,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}


# API routes MUST be included before the frontend mount/catch-all,
# so /api/v1/* keeps taking precedence over the SPA.
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# --- Frontend serving ---------------------------------------------------------
# Only mount if the build exists. Lets the backend run standalone for API-only
# work (e.g. curl testing) without needing `npm run build` first.
if FRONTEND_DIST.exists():
    # Serve hashed asset files (JS, CSS, fonts) under /assets/*.
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="frontend-assets",
    )

    # SPA catch-all: any non-API GET that doesn't match a real file under
    # dist/ returns index.html, so React Router can handle the route on
    # the client. This is what makes /file-a-complaint and /admin work
    # when the user types them directly or refreshes the page.
    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str, request: Request):
        # Try to serve the literal file if it exists (e.g. /favicon.ico,
        # /robots.txt at the dist root). Otherwise hand back index.html.
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")