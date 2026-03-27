# SkillMatch AI

SkillMatch AI is a full-stack career matching platform with a premium dark frontend and a FastAPI backend. It parses resumes, extracts skills, scores job fit, highlights skill gaps, recommends learning paths, and generates a short-term career roadmap.

## Project Structure

```text
skillmatch-ai/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── database.db
│   ├── data/
│   ├── models/
│   └── utils/
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
└── README.md
```

## Features

- Resume parsing for PDF, DOCX, and TXT files
- Skill extraction and normalization with spaCy
- Job matching with TF-IDF and cosine similarity
- Gap analysis with required, high-priority, and nice-to-have categories
- Course recommendations from a seeded learning dataset
- Career path prediction for `Now`, `+6 weeks`, and `+3 months`
- Swagger docs, CORS, error handling, and request logging

## Backend Setup

1. Open a terminal in the backend folder:

```bash
cd backend
```

2. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the API:

```bash
uvicorn main:app --reload
```

The backend will be available at [http://127.0.0.1:8000](http://127.0.0.1:8000).

Swagger docs are available at:

- [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

## Frontend Usage

Open a second terminal in the frontend folder:

```bash
cd frontend
python -m http.server 5500
```

Then open [http://127.0.0.1:5500](http://127.0.0.1:5500) in your browser.

The frontend is already configured to call:

```js
const API = "http://127.0.0.1:8000";
```

## API Endpoints

### `GET /api/stats`

Returns:

```json
{
  "total_jobs": 26,
  "total_analyses": 0
}
```

### `POST /api/analyze/resume`

Accepts a multipart upload with a `file` field. Supported types:

- PDF
- DOCX
- TXT

Returns:

```json
{
  "extracted_skills": [],
  "matches": [],
  "gaps": [],
  "career_path": []
}
```

### `POST /api/analyze/text`

Request body:

```json
{
  "skills": "Python, SQL, Machine Learning"
}
```

Returns:

```json
{
  "extracted_skills": [],
  "matches": [],
  "gaps": [],
  "career_path": []
}
```

## Data and Persistence

- `backend/data/jobs.json` contains 26 seeded job listings
- `backend/data/courses.json` contains course recommendation mappings
- `backend/database.db` stores jobs, courses, and analysis history in SQLite

The database is initialized and seeded automatically when the FastAPI app starts.

## Notes

- The frontend keeps all CSS in `styles.css` and all JavaScript in `script.js`
- The backend uses PyMuPDF for PDF parsing and `python-docx` for DOCX parsing
- Logging is written to `backend/logs/app.log` after the API starts
