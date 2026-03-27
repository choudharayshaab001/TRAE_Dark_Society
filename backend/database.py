from __future__ import annotations

import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "skillmatch.db"

JOB_JSON_FIELDS = {
    "core_skills",
    "bonus_skills",
    "certifications",
    "responsibilities",
}

CANDIDATE_JSON_FIELDS = {
    "skills",
    "certifications",
    "projects",
    "preferred_roles",
}


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_database() -> None:
    with get_connection() as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT NOT NULL,
                work_mode TEXT NOT NULL,
                summary TEXT NOT NULL,
                description TEXT NOT NULL,
                core_skills TEXT NOT NULL,
                bonus_skills TEXT NOT NULL,
                certifications TEXT NOT NULL,
                responsibilities TEXT NOT NULL,
                experience_years INTEGER NOT NULL,
                salary_range TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                headline TEXT NOT NULL,
                location TEXT NOT NULL,
                years_experience REAL NOT NULL,
                summary TEXT NOT NULL,
                resume_text TEXT NOT NULL,
                skills TEXT NOT NULL,
                certifications TEXT NOT NULL,
                projects TEXT NOT NULL,
                preferred_roles TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def count_rows(table_name: str) -> int:
    with get_connection() as connection:
        row = connection.execute(f"SELECT COUNT(*) AS total FROM {table_name}").fetchone()
    return int(row["total"])


def insert_job(job: dict) -> None:
    payload = _serialize_job(job)
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO jobs (
                slug,
                title,
                company,
                location,
                work_mode,
                summary,
                description,
                core_skills,
                bonus_skills,
                certifications,
                responsibilities,
                experience_years,
                salary_range
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["slug"],
                payload["title"],
                payload["company"],
                payload["location"],
                payload["work_mode"],
                payload["summary"],
                payload["description"],
                payload["core_skills"],
                payload["bonus_skills"],
                payload["certifications"],
                payload["responsibilities"],
                payload["experience_years"],
                payload["salary_range"],
            ),
        )


def insert_candidate(candidate: dict) -> int:
    payload = _serialize_candidate(candidate)
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO candidates (
                name,
                headline,
                location,
                years_experience,
                summary,
                resume_text,
                skills,
                certifications,
                projects,
                preferred_roles
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["name"],
                payload["headline"],
                payload["location"],
                payload["years_experience"],
                payload["summary"],
                payload["resume_text"],
                payload["skills"],
                payload["certifications"],
                payload["projects"],
                payload["preferred_roles"],
            ),
        )
        return int(cursor.lastrowid)


def fetch_jobs() -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM jobs ORDER BY title ASC").fetchall()
    return [_deserialize_row(row, JOB_JSON_FIELDS) for row in rows]


def fetch_candidates() -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM candidates ORDER BY datetime(created_at) DESC, id DESC"
        ).fetchall()
    return [_deserialize_row(row, CANDIDATE_JSON_FIELDS) for row in rows]


def fetch_candidate(candidate_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM candidates WHERE id = ?",
            (candidate_id,),
        ).fetchone()
    if row is None:
        return None
    return _deserialize_row(row, CANDIDATE_JSON_FIELDS)


def fetch_job(job_id: int) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()
    if row is None:
        return None
    return _deserialize_row(row, JOB_JSON_FIELDS)


def _serialize_job(job: dict) -> dict:
    payload = dict(job)
    for field in JOB_JSON_FIELDS:
        payload[field] = json.dumps(payload.get(field, []))
    return payload


def _serialize_candidate(candidate: dict) -> dict:
    payload = dict(candidate)
    for field in CANDIDATE_JSON_FIELDS:
        payload[field] = json.dumps(payload.get(field, []))
    return payload


def _deserialize_row(row: sqlite3.Row, json_fields: set[str]) -> dict:
    payload = dict(row)
    for field in json_fields:
        payload[field] = json.loads(payload[field] or "[]")
    return payload

