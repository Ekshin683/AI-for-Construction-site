from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def initialize_database(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                rule TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS zones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                polygon TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


@contextmanager
def connect(database_path: Path) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def record_incident(database_path: Path, source: str, payload: dict) -> None:
    with connect(database_path) as connection:
        connection.execute(
            "INSERT INTO incidents (timestamp, source, payload) VALUES (?, ?, ?)",
            (_utc_now(), source, json.dumps(payload)),
        )


def record_alerts(database_path: Path, alerts: list[dict], payload: dict) -> None:
    with connect(database_path) as connection:
        for alert in alerts:
            connection.execute(
                "INSERT INTO alerts (timestamp, rule, message, severity, payload) VALUES (?, ?, ?, ?, ?)",
                (_utc_now(), alert["rule"], alert["message"], alert["severity"], json.dumps(payload)),
            )


def add_zone(database_path: Path, name: str, polygon: list[dict]) -> None:
    with connect(database_path) as connection:
        connection.execute(
            "INSERT INTO zones (name, polygon, created_at) VALUES (?, ?, ?)",
            (name, json.dumps(polygon), _utc_now()),
        )


def fetch_alerts(database_path: Path, limit: int = 25) -> list[dict]:
    with connect(database_path) as connection:
        rows = connection.execute(
            "SELECT id, timestamp, rule, message, severity FROM alerts ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_incidents(database_path: Path, limit: int = 25) -> list[dict]:
    with connect(database_path) as connection:
        rows = connection.execute(
            "SELECT id, timestamp, source, payload FROM incidents ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_zones(database_path: Path) -> list[dict]:
    with connect(database_path) as connection:
        rows = connection.execute("SELECT id, name, polygon, created_at FROM zones ORDER BY id DESC").fetchall()
    zones = []
    for row in rows:
        zone = dict(row)
        zone["polygon"] = json.loads(zone["polygon"])
        zones.append(zone)
    return zones
