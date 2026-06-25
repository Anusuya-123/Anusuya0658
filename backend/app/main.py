"""
FastAPI application entrypoint.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.database import ensure_indexes
from app.routers import auth_router, flashcards_router

load_dotenv()

app = FastAPI(title="Smart Flashcard Generator API", version="1.0.0")

origins = os.getenv("FRONTEND_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(flashcards_router.router)


@app.on_event("startup")
async def on_startup():
    await ensure_indexes()


@app.get("/")
async def root():
    return {"status": "ok", "service": "smart-flashcard-generator-api"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
