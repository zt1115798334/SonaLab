from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.audio_file import AudioFile
from app.models.project import Project


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


client = TestClient(app)


def setup_function():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestingSessionLocal() as db:
        project = Project(name="Annotation test project")
        db.add(project)
        db.flush()
        db.add(
            AudioFile(
                project_id=project.id,
                original_filename="sample.wav",
                storage_key="test-sample.wav",
                file_format="wav",
                mime_type="audio/wav",
                size_bytes=1024,
                duration_seconds=30.0,
                sample_rate=16000,
                channels=1,
                bitrate=None,
                sha256="a" * 64,
            )
        )
        db.commit()


def test_overlapping_events_can_be_created_and_listed():
    first = client.post(
        "/api/v1/audio-files/1/annotations",
        json={
            "label": "婴儿哭声",
            "start_seconds": 2.0,
            "end_seconds": 8.0,
            "status": "confirmed",
        },
    )
    second = client.post(
        "/api/v1/audio-files/1/annotations",
        json={
            "label": "成人说话",
            "start_seconds": 2.0,
            "end_seconds": 8.0,
            "description": "与哭声同时发生",
        },
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] != second.json()["id"]

    listed = client.get("/api/v1/audio-files/1/annotations")
    assert listed.status_code == 200
    assert len(listed.json()) == 2
    assert {item["label"] for item in listed.json()} == {"婴儿哭声", "成人说话"}


def test_create_rejects_invalid_or_out_of_audio_interval():
    reversed_interval = client.post(
        "/api/v1/audio-files/1/annotations",
        json={"label": "invalid", "start_seconds": 9, "end_seconds": 9},
    )
    beyond_duration = client.post(
        "/api/v1/audio-files/1/annotations",
        json={"label": "too long", "start_seconds": 28, "end_seconds": 31},
    )

    assert reversed_interval.status_code == 422
    assert beyond_duration.status_code == 422


def test_update_and_delete_annotation():
    created = client.post(
        "/api/v1/audio-files/1/annotations",
        json={"label": "环境声", "start_seconds": 1, "end_seconds": 3},
    )
    annotation_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/annotations/{annotation_id}",
        json={"end_seconds": 4, "confidence": 0.9},
    )
    assert updated.status_code == 200
    assert updated.json()["end_seconds"] == 4
    assert updated.json()["confidence"] == 0.9

    deleted = client.delete(f"/api/v1/annotations/{annotation_id}")
    assert deleted.status_code == 204
    assert client.get("/api/v1/audio-files/1/annotations").json() == []


def teardown_function():
    app.dependency_overrides.pop(get_db, None)
