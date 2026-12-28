import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal, ensure_schema_migrations
from backend.app.db.seed_data import seed_database
from backend.app.api.v1.router import api_router
from backend.app.services.groq_service import groq_service
from backend.app.services.ml_service import ml_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("krishi_mitra.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing database tables and schema migrations...")
    ensure_schema_migrations(engine)

    logger.info("Checking and seeding agricultural records & RAG knowledge base...")
    db = SessionLocal()
    try:
        seed_database(db)
    except Exception as e:
        logger.error("Error during database seed: %s", str(e))
    finally:
        db.close()

    logger.info("Loading pre-trained AI/ML models...")
    ml_status = ml_service.load_models()
    logger.info("ML Status: %s", ml_status)

    if groq_service.is_configured():
        logger.info("Groq API configured with model: %s", groq_service.model)
    else:
        logger.warning(
            "GROQ_API_KEY is not configured. Chat runs in verified RAG + ML mode. "
            "Configure GROQ_API_KEY in .env for live Groq LLM responses."
        )

    yield
    logger.info("Shutting down FarmBridge AI backend...")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.1.0",
    description="FarmBridge AI: Multilingual, Evidence-Grounded Agricultural Decision-Support Platform",
    lifespan=lifespan,
)

def build_cors_origins(
    app_env: str,
    cors_origins_raw: str | None,
    frontend_url: str,
) -> list[str]:
    is_prod = (app_env or "").strip().lower() == "production"
    candidates: list[str] = []
    if cors_origins_raw and cors_origins_raw.strip():
        candidates.extend(cors_origins_raw.split(","))
    else:
        candidates.append("https://agri-nexa-mu.vercel.app")
        if not is_prod:
            candidates.extend(["http://localhost:5173", "http://127.0.0.1:5173"])

    if frontend_url:
        cleaned_fe = frontend_url.strip().rstrip("/")
        if not (is_prod and ("localhost" in cleaned_fe or "127.0.0.1" in cleaned_fe)):
            candidates.append(cleaned_fe)

    origins: list[str] = []
    for origin in candidates:
        cleaned = origin.strip().rstrip("/")
        if cleaned and cleaned not in origins:
            origins.append(cleaned)
    return origins


app.add_middleware(
    CORSMiddleware,
    allow_origins=build_cors_origins(settings.APP_ENV, settings.CORS_ORIGINS, settings.FRONTEND_URL),
    allow_origin_regex=r"^https://(?:(?:agri-nexa|farmbridge-ai)[a-z0-9-]*|farmbridge-[a-z0-9]+-rajat-e502)\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


app.include_router(api_router, prefix="/api")


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "status": "online",
        "description": "FarmBridge AI: Multilingual, Evidence-Grounded Agricultural Decision-Support Platform",
        "api_docs": "/docs",
        "groq_configured": groq_service.is_configured(),
        "ml_models": ml_service.get_status(),
        "default_language": settings.DEFAULT_LANGUAGE,
    }
