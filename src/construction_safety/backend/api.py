from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, render_template, request, send_file

from construction_safety.backend.storage import (
    add_zone,
    fetch_alerts,
    fetch_incidents,
    fetch_zones,
    initialize_database,
    record_alerts,
    record_incident,
)
from construction_safety.config import settings
from construction_safety.detection.demo import get_camera_profiles, get_camera_state, get_demo_snapshot, get_placeholder_frame, iter_demo_frames
from construction_safety.detection.rules import Detection, detect_violations


def create_app(database_path: Path | None = None) -> Flask:
    db_path = database_path or settings.database_path
    initialize_database(db_path)

    app = Flask(
        __name__,
        template_folder=str(settings.project_root / "src" / "construction_safety" / "web" / "templates"),
        static_folder=str(settings.project_root / "src" / "construction_safety" / "web" / "static"),
    )

    @app.get("/")
    def dashboard() -> str:
        return render_template("dashboard.html")

    @app.get("/api/health")
    def health() -> tuple[dict, int]:
        return {"status": "ok", "service": "construction-safety-monitoring"}, 200

    @app.get("/api/alerts")
    def alerts() -> tuple[list[dict], int]:
        return fetch_alerts(db_path), 200

    @app.get("/api/incidents")
    def incidents() -> tuple[list[dict], int]:
        return fetch_incidents(db_path), 200

    @app.get("/api/zones")
    def zones() -> tuple[list[dict], int]:
        return fetch_zones(db_path), 200

    @app.get("/api/cameras")
    def cameras() -> tuple[list[dict], int]:
        return [get_camera_state(profile["camera_id"]) for profile in get_camera_profiles()], 200

    @app.get("/api/cameras/<int:camera_id>/placeholder")
    def camera_placeholder(camera_id: int):
        frame = get_placeholder_frame(camera_id)
        return _image_response(frame)

    @app.post("/api/zones")
    def create_zone() -> tuple[dict, int]:
        payload = request.get_json(force=True)
        name = payload.get("name", "Restricted Area")
        polygon = payload.get("polygon", [])
        add_zone(db_path, name, polygon)
        return {"status": "saved", "name": name}, 201

    @app.post("/api/analyze")
    def analyze() -> tuple[dict, int]:
        payload = request.get_json(force=True)
        detections = [Detection(**item) for item in payload.get("detections", [])]
        alerts_payload = detect_violations(detections)
        record_incident(db_path, payload.get("source", "api"), payload)
        record_alerts(db_path, alerts_payload, payload)
        return {"alerts": alerts_payload}, 200

    @app.get("/api/demo")
    def demo_snapshot() -> tuple[dict, int]:
        snapshot = get_demo_snapshot(1)
        record_incident(db_path, "demo", snapshot)
        record_alerts(db_path, snapshot["alerts"], snapshot)
        return snapshot, 200

    @app.get("/video_feed/<int:camera_id>")
    def video_feed(camera_id: int) -> Response:
        return Response(iter_demo_frames(camera_id), mimetype="multipart/x-mixed-replace; boundary=frame")

    return app


def _image_response(image) -> Response:
    from io import BytesIO

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    buffer.seek(0)
    return send_file(buffer, mimetype="image/jpeg")


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
