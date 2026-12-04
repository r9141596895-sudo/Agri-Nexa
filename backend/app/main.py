import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal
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
    logger.info("Initializing database tables...")
    Base.metadata.create_all(bind=engine)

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
    logger.info("Shutting down AgriNexa AI backend...")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.1.0",
    description="Multilingual Voice-First AI Agricultural Assistant with Trained ML Models & ICAR RAG",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "status": "online",
        "description": "Multilingual AI Agricultural Assistant powered by Trained ML + ICAR RAG + Groq",
        "api_docs": "/docs",
        "groq_configured": groq_service.is_configured(),
        "ml_models": ml_service.get_status(),
        "default_language": settings.DEFAULT_LANGUAGE,
    }
