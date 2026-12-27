from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from detector import detect
from main import app

SAMPLE = Path(__file__).parent.parent / "data" / "sample.pcap"


@pytest.fixture
def client(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}",
                           connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    def test_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = test_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


def send(client, kind, name, data):
    return client.post(f"/api/upload/{kind}", files={"file": (name, data)})


def test_health(client):
    assert client.get("/api/health").status_code == 200


def test_pcap_raises_two_alerts(client):
    res = send(client, "pcap", "sample.pcap", SAMPLE.read_bytes())
    assert res.json()["total_alerts"] == 2


@pytest.mark.parametrize("kind,name,data", [
    ("pcap", "notes.txt", b"hello"),
    ("pcap", "broken.pcap", b"not a capture"),
    ("csv", "wrong.csv", b"a,b\n1,2"),
])
def test_bad_files_are_rejected(client, kind, name, data):
    assert send(client, kind, name, data).status_code == 400


def test_alert_status_validation(client):
    assert client.patch("/api/alerts/1", json={"status": "deleted"}).status_code == 422
    assert client.patch("/api/alerts/999", json={"status": "open"}).status_code == 404


def packets(count, protocol, flags):
    start = datetime(2026, 1, 1)
    return [{"timestamp": start + timedelta(milliseconds=10 * i),
             "source_ip": "10.0.0.1", "destination_ip": "10.0.0.2",
             "protocol": protocol, "destination_port": 80,
             "tcp_flags": flags} for i in range(count)]


@pytest.mark.parametrize("count,protocol,flags,expected", [
    (10, "TCP", "PA", []),
    (100, "TCP", "PA", ["Unusual traffic volume"]),
    (50, "UDP", None, ["Unusual UDP/ICMP activity"]),
])
def test_volume_rules(count, protocol, flags, expected):
    found = [a["alert_type"] for a in detect(packets(count, protocol, flags))]
    assert found == expected