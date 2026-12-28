from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session


import models
from parser import parse_pcap
from detector import detect
from database import Base, engine, get_db
from collections import Counter
from ml_service import load_metrics, predict_csv
from typing import Literal
from pydantic import BaseModel
from capture import LiveCapture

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
def list_records(session_id: int, protocol: str = "", ip: str = "",
                 db: Session = Depends(get_db)):
    if db.get(models.AnalysisSession, session_id) is None:
        raise HTTPException(404, "Session not found")
    record = models.TrafficRecord
    query = select(record).where(record.session_id == session_id)
    if protocol:
        query = query.where(record.protocol == protocol)
    if ip:
        query = query.where(or_(record.source_ip.contains(ip),
                                record.destination_ip.contains(ip)))
    return db.scalars(query.limit(200)).all()
@app.get("/api/alerts")
def list_alerts(db: Session = Depends(get_db)):
    return db.scalars(select(models.Alert).order_by(models.Alert.id.desc())).all()

@app.post("/api/upload/csv")
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv file")
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 20 MB")
    try:
        rows = predict_csv(data)
    except ValueError as e:
        raise HTTPException(400, str(e))

    session = models.AnalysisSession(
        source_type="csv", input_name=file.filename, total_records=len(rows))
    db.add(session)
    db.flush()
    db.add_all(models.FlowPrediction(session_id=session.id, predicted=p, actual=a)
               for p, a in rows)
    db.commit()

    known = [(p, a) for p, a in rows if a is not None]
    accuracy = sum(p == a for p, a in known) / len(known) if known else None
    return {"session_id": session.id, "total_records": len(rows),
            "predictions": Counter(p for p, _ in rows), "accuracy": accuracy}


@app.get("/api/model/metrics")
def model_metrics():
    try:
        return load_metrics()
    except FileNotFoundError:
        raise HTTPException(404, "Train the model first")

class StatusUpdate(BaseModel):
    status: Literal["open", "acknowledged"]  # anything else is rejected


@app.patch("/api/alerts/{alert_id}")
def update_alert(alert_id: int, body: StatusUpdate, db: Session = Depends(get_db)):
    alert = db.get(models.Alert, alert_id)
    if alert is None:
        raise HTTPException(404, "Alert not found")
    alert.status = body.status
    db.commit()
    return {"id": alert.id, "status": alert.status}
live = LiveCapture()


def save_packets(db, source_type, name, rows):
    session = models.AnalysisSession(
        source_type=source_type, input_name=name, total_records=len(rows))
    db.add(session)
    db.flush()
    db.add_all(models.TrafficRecord(session_id=session.id, **r) for r in rows)
    alerts = detect(rows)
    db.add_all(models.Alert(session_id=session.id, **a) for a in alerts)
    db.commit()
    return {"session_id": session.id, "total_records": len(rows),
            "total_alerts": len(alerts)}


@app.post("/api/capture/start")
def start_capture():
    if live.sniffer:
        raise HTTPException(409, "A capture is already active")
    try:
        live.start()
    except Exception as e:
        raise HTTPException(500, f"Capture failed: {e!r}")
    return {"message": "Capture started"}


@app.get("/api/capture/status")
def capture_status():
    rows = list(live.rows)
    error = getattr(live.sniffer, "exception", None)
    return {
        "active": live.sniffer is not None,
        "packets": len(rows),
        "protocols": Counter(r["protocol"] for r in rows),
        "alerts": detect(rows),
        "recent": rows[-10:][::-1],
        "error": str(error) if error else None,
    }


@app.post("/api/capture/stop")
def stop_capture(db: Session = Depends(get_db)):
    if not live.sniffer:
        raise HTTPException(409, "No capture is active")
    rows = live.stop()
    if not rows:
        raise HTTPException(400, "No packets were captured")
    return save_packets(db, "live", "Live capture", rows)

@app.get("/api/stats")
def traffic_stats(db: Session = Depends(get_db)):
    record = models.TrafficRecord

    def top(column, limit):
        count = func.count()
        query = select(column, count).group_by(column).order_by(count.desc()).limit(limit)
        return [{"name": n, "packets": c} for n, c in db.execute(query)]

    return {"protocols": top(record.protocol, 4),
            "sources": top(record.source_ip, 5)}