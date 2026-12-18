import logging
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import update

from . import migrate
from .config import settings
from .database import SessionLocal, engine
from .models import User
from .routers import analytics, auth, integrations, recommendations, skills, sync, users

log = logging.getLogger("skill_sentinel")


def _check_production_settings() -> None:
    if not settings.is_production:
        return
    problems = []
    if settings.secret_key == "dev-secret-change-me" or len(settings.secret_key) < 32:
        problems.append("SECRET_KEY must be a random string of at least 32 characters")
    if not settings.base_url.startswith("https://"):
        problems.append("BASE_URL must be the public https:// address")
    if problems:
        raise RuntimeError("Refusing to start in production: " + "; ".join(problems))
    if not settings.resend_api_key:
        log.warning("RESEND_API_KEY is not set: password reset and verification emails will only be logged.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _check_production_settings()
    migrate.upgrade(engine)
    with SessionLocal() as db:
        # A sync can't survive a restart, so don't leave anyone stuck on "running".
        db.execute(update(User).where(User.sync_status == "running").values(sync_status="idle"))
        db.commit()
    yield


app = FastAPI(title="Skill Sentinel", lifespan=lifespan, docs_url=None if settings.is_production else "/docs",
              redoc_url=None, openapi_url=None if settings.is_production else "/openapi.json")

if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
                       allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


def _origin(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


@app.middleware("http")
async def guard(request: Request, call_next):
    # Second line of defence behind SameSite cookies: refuse state-changing API calls from other sites.
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.url.path.startswith("/api/"):
        origin = request.headers.get("origin")
        allowed = {_origin(settings.base_url), *[o.strip() for o in settings.cors_origins.split(",") if o.strip()]}
        if origin and origin not in allowed and urlparse(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Cross-site request blocked"}, status_code=403)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if settings.secure_cookies:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


api = APIRouter(prefix="/api")
for module in (auth, users, integrations, sync, skills, recommendations, analytics):
    api.include_router(module.router)


@api.get("/health")
def health():
    return {"ok": True}


app.include_router(api)

# Serve the built frontend from the same origin (what the Docker image does). Skipped in dev, where Vite serves it.
_static = Path(settings.static_dir) if settings.static_dir else Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (_static / "index.html").is_file():
    if (_static / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_static / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        target = (_static / path).resolve()
        if path and target.is_file() and _static.resolve() in target.parents:
            return FileResponse(target)
        return FileResponse(_static / "index.html")
