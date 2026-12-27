from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class AnalysisSession(Base):
    __tablename__ = "analysis_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_type: Mapped[str]
    input_name: Mapped[str]
    start_time: Mapped[datetime] = mapped_column(default=datetime.now)
    total_records: Mapped[int] = mapped_column(default=0)


class TrafficRecord(Base):
    tcp_flags: Mapped[str | None]
    __tablename__ = "traffic_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("analysis_sessions.id"))
    timestamp: Mapped[datetime]
    source_ip: Mapped[str]
    destination_ip: Mapped[str]
    protocol: Mapped[str]
    source_port: Mapped[int | None]
    destination_port: Mapped[int | None]
    packet_length: Mapped[int]

class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("analysis_sessions.id"))
    alert_type: Mapped[str]
    source_ip: Mapped[str]
    destination_ip: Mapped[str | None]
    severity: Mapped[str]
    reason: Mapped[str]
    event_time: Mapped[datetime]
    status: Mapped[str] = mapped_column(default="open")

class FlowPrediction(Base):
    __tablename__ = "flow_predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("analysis_sessions.id"))
    predicted: Mapped[str]
    actual: Mapped[str | None]

