"""JobHunter AI — точка входа FastAPI."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="JobHunter AI",
    description="ИИ-агент «Макс» для автоматизации поиска работы и фриланс-заказов (ТЗ v2.0)",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "service": "JobHunter AI",
        "agent": "Макс",
        "docs": "/docs",
        "endpoints": "/api/*",
    }
