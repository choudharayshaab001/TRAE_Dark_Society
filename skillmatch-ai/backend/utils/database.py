from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "database.db"
DATA_DIR = BASE_DIR / "data"

JOB_JSON_FIELDS = {"required_skills", "high_priority_skills", "nice_to_have_skills"}
COURSE_JSON_FIELDS = {"skills"}
ANALYSIS_JSON_FIELDS = {"extracted_skills"}


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_database() -> None:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT NOT NULL,
                summary TEXT NOT NULL,
                description TEXT NOT NULL,
                required_skills TEXT NOT NULL,
                high_priority_skills TEXT NOT NULL,
                nice_to_have_skills TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                provider TEXT NOT NULL,
                url TEXT NOT NULL,
                level TEXT NOT NULL,
                skills TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_type TEXT NOT NULL,
                source_name TEXT,
                raw_text TEXT NOT NULL,
                extracted_skills TEXT NOT NULL,
                top_match_title TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def seed_database() -> None:
    jobs = _read_json(DATA_DIR / "jobs.json")
    courses = _read_json(DATA_DIR / "courses.json")

    with get_connection() as connection:
        job_count = connection.execute("SELECT COUNT(*) AS total FROM jobs").fetchone()["total"]
        if not job_count:
            connection.executemany(
                """
                INSERT INTO jobs (
                    id, title, company, location, summary, description,
                    required_skills, high_priority_skills, nice_to_have_skills
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        job["id"],
                        job["title"],
                        job["company"],
                        job["location"],
                        job["summary"],
                        job["description"],
                        json.dumps(job["required_skills"]),
                        json.dumps(job["high_priority_skills"]),
                        json.dumps(job["nice_to_have_skills"]),
                    )
                    for job in jobs
                ],
            )

        course_count = connection.execute("SELECT COUNT(*) AS total FROM courses").fetchone()["total"]
        if not course_count:
            connection.executemany(
                """
                INSERT INTO courses (id, title, provider, url, level, skills)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        course["id"],
                        course["title"],
                        course["provider"],
                        course["url"],
                        course["level"],
                        json.dumps(course["skills"]),
                    )
                    for course in courses
                ],
            )


def fetch_jobs() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM jobs ORDER BY title ASC").fetchall()
    return [_deserialize_row(row, JOB_JSON_FIELDS) for row in rows]


def fetch_courses() -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM courses ORDER BY title ASC").fetchall()
    return [_deserialize_row(row, COURSE_JSON_FIELDS) for row in rows]


def record_analysis(
    source_type: str,
    raw_text: str,
    extracted_skills: list[str],
    top_match_title: str | None,
    source_name: str | None = None,
) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO analyses (source_type, source_name, raw_text, extracted_skills, top_match_title)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                source_type,
                source_name,
                raw_text,
                json.dumps(extracted_skills),
                top_match_title,
            ),
        )


def get_stats() -> dict[str, int]:
    with get_connection() as connection:
        jobs = connection.execute("SELECT COUNT(*) AS total FROM jobs").fetchone()["total"]
        analyses = connection.execute("SELECT COUNT(*) AS total FROM analyses").fetchone()["total"]
    return {
        "total_jobs": int(jobs),
        "total_analyses": int(analyses),
    }


def _deserialize_row(row: sqlite3.Row, json_fields: set[str]) -> dict[str, Any]:
    payload = dict(row)
    for field in json_fields:
        payload[field] = json.loads(payload[field] or "[]")
    return payload


def _read_json(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))
