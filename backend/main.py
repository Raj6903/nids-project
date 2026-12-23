from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

import models
from database import Base, engine, get_db

Base.metadata.create_all(engine)  # creates any missing tables

app = FastAPI(title="NIDS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "message": "Backend is running"}


@app.get("/api/sessions")
def list_sessions(db: Session = Depends(get_db)):
    query = select(models.AnalysisSession).order_by(models.AnalysisSession.id.desc())
    return db.scalars(query).all()