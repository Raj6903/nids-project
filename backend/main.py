from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

import models
from parser import parse_pcap
from detector import detect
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

MAX_BYTES = 20 * 1024 * 1024  # 20 MB


@app.post("/api/upload/pcap")
def upload_pcap(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith((".pcap", ".pcapng")):
        raise HTTPException(400, "Please upload a .pcap or .pcapng file")
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 20 MB")
    try:
        rows = parse_pcap(data)
    except Exception:
        raise HTTPException(400, "This is not a readable capture file")
    if not rows:
        raise HTTPException(400, "No IP packets found in this file")

    session = models.AnalysisSession(
        source_type="pcap", input_name=file.filename, total_records=len(rows)
    )
    db.add(session)
    db.flush()  # gives the session its id
    db.add_all(models.TrafficRecord(session_id=session.id, **r) for r in rows)
    alerts = detect(rows)
    db.add_all(models.Alert(session_id=session.id, **a) for a in alerts)
    db.commit()
    return {"session_id": session.id, "total_records": len(rows),
            "total_alerts": len(alerts)}


@app.get("/api/sessions/{session_id}/records")
def list_records(session_id: int, db: Session = Depends(get_db)):
    if db.get(models.AnalysisSession, session_id) is None:
        raise HTTPException(404, "Session not found")
    query = (
        select(models.TrafficRecord)
        .where(models.TrafficRecord.session_id == session_id)
        .limit(100)
    )
    return db.scalars(query).all()
@app.get("/api/alerts")
def list_alerts(db: Session = Depends(get_db)):
    return db.scalars(select(models.Alert).order_by(models.Alert.id.desc())).all()