from __future__ import annotations

import json
import os
import posixpath
from email.parser import BytesParser
from email.policy import default
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from backend.database import fetch_candidate, fetch_candidates, fetch_jobs, init_database, insert_candidate
from backend.matching import analyze_candidate, build_candidate_profile, build_dashboard, rank_jobs, rank_candidates
from backend.resume_parser import extract_resume_text
from backend.seed_data import seed_database

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
}


class SkillMatchHandler(BaseHTTPRequestHandler):
    server_version = "SkillMatchHTTP/1.0"

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_get(parsed.path)
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint"})
            return

        if parsed.path == "/api/analyze":
            payload = self._parse_request_payload()
            if payload is None:
                return
            jobs = fetch_jobs()
            candidate = build_candidate_profile(payload)
            save_profile = self._coerce_bool(payload.get("save_profile"), default=True)
            if save_profile:
                candidate["id"] = insert_candidate(candidate)
            analysis = analyze_candidate(candidate, jobs)
            analysis["candidate"]["source_note"] = payload.get("source_note", "Analyzed from pasted profile text.")
            if payload.get("uploaded_filename"):
                analysis["candidate"]["uploaded_filename"] = payload["uploaded_filename"]
            self._send_json(HTTPStatus.OK, analysis)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint"})

    def _handle_api_get(self, path: str) -> None:
        jobs = fetch_jobs()
        candidates = fetch_candidates()

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        if path == "/api/dashboard":
            self._send_json(HTTPStatus.OK, build_dashboard(jobs, candidates))
            return

        if path == "/api/jobs":
            self._send_json(HTTPStatus.OK, {"jobs": jobs})
            return

        if path == "/api/candidates":
            candidate_cards = []
            for candidate in candidates:
                best_match = rank_jobs(candidate, jobs)[0]
                candidate_cards.append(
                    {
                        "id": candidate["id"],
                        "name": candidate["name"],
                        "headline": candidate["headline"],
                        "location": candidate["location"],
                        "skills": candidate["skills"][:6],
                        "best_match": {
                            "title": best_match["title"],
                            "company": best_match["company"],
                            "score": best_match["score"],
                            "readiness_label": best_match["readiness_label"],
                        },
                    }
                )
            self._send_json(HTTPStatus.OK, {"candidates": candidate_cards})
            return

        if path.startswith("/api/candidates/") and path.endswith("/matches"):
            candidate_id = self._extract_numeric_segment(path, "/api/candidates/", "/matches")
            if candidate_id is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid candidate id"})
                return
            candidate = fetch_candidate(candidate_id)
            if candidate is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Candidate not found"})
                return
            self._send_json(HTTPStatus.OK, {"matches": rank_jobs(candidate, jobs)})
            return

        if path.startswith("/api/jobs/") and path.endswith("/insights"):
            job_id = self._extract_numeric_segment(path, "/api/jobs/", "/insights")
            if job_id is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid job id"})
                return
            job = next((item for item in jobs if item["id"] == job_id), None)
            if job is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Job not found"})
                return
            self._send_json(
                HTTPStatus.OK,
                {
                    "job": job,
                    "rankings": rank_candidates(job, candidates),
                },
            )
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint"})

    def _serve_static(self, path: str) -> None:
        clean_path = posixpath.normpath(path)
        if clean_path in (".", "/"):
            target = STATIC_DIR / "index.html"
        else:
            target = STATIC_DIR / clean_path.lstrip("/")
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                target = STATIC_DIR / "index.html"

        if not target.exists():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", CONTENT_TYPES.get(target.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _parse_json_body(self) -> dict | None:
        length_header = self.headers.get("Content-Length")
        try:
            length = int(length_header or "0")
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length"})
            return None

        payload = self.rfile.read(length)
        try:
            return json.loads(payload.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON body"})
            return None

    def _parse_request_payload(self) -> dict | None:
        content_type = self.headers.get("Content-Type", "")
        if content_type.startswith("application/json"):
            payload = self._parse_json_body()
            if payload is None:
                return None
            if not str(payload.get("resume_text", "")).strip():
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Provide resume text or upload a supported file."})
                return None
            return payload

        if content_type.startswith("multipart/form-data"):
            return self._parse_multipart_body()

        self._send_json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Unsupported request format"})
        return None

    def _parse_multipart_body(self) -> dict | None:
        length_header = self.headers.get("Content-Length")
        try:
            length = int(length_header or "0")
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length"})
            return None

        body = self.rfile.read(length)
        content_type = self.headers.get("Content-Type", "")
        raw_message = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
        message = BytesParser(policy=default).parsebytes(raw_message)

        payload = {
            "name": "",
            "headline": "",
            "location": "",
            "preferred_roles": "",
            "resume_text": "",
            "save_profile": "true",
        }
        uploaded_filename = ""
        uploaded_bytes = b""

        for part in message.iter_parts():
            if part.get_content_disposition() != "form-data":
                continue

            field_name = part.get_param("name", header="content-disposition")
            if not field_name:
                continue

            filename = part.get_filename()
            if filename:
                uploaded_filename = filename
                uploaded_bytes = part.get_payload(decode=True) or b""
                continue

            field_bytes = part.get_payload(decode=True) or b""
            charset = part.get_content_charset() or "utf-8"
            payload[field_name] = field_bytes.decode(charset, errors="ignore")

        if uploaded_filename:
            file_bytes = uploaded_bytes
            if len(file_bytes) > MAX_UPLOAD_BYTES:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Upload must be 5MB or smaller."})
                return None
            try:
                extracted = extract_resume_text(uploaded_filename, file_bytes)
            except ValueError as error:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                return None

            pasted_text = str(payload.get("resume_text", "")).strip()
            combined_text = "\n\n".join(part for part in [pasted_text, extracted["text"]] if part).strip()
            payload["resume_text"] = combined_text
            payload["uploaded_filename"] = uploaded_filename
            payload["source_note"] = (
                f"{extracted['note']} Combined with pasted context."
                if pasted_text
                else extracted["note"]
            )

        if not str(payload.get("resume_text", "")).strip():
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Provide resume text or upload a supported file."})
            return None

        return payload

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _extract_numeric_segment(self, path: str, prefix: str, suffix: str) -> int | None:
        text = path.removeprefix(prefix).removesuffix(suffix).strip("/")
        try:
            return int(text)
        except ValueError:
            return None

    def _coerce_bool(self, value: object, default: bool = False) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"1", "true", "yes", "on"}

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")


def main() -> None:
    init_database()
    seed_database()

    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), SkillMatchHandler)
    print(f"SkillMatch platform running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down SkillMatch platform.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
