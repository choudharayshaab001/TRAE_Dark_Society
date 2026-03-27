# SkillMatch AI

SkillMatch AI is a deployable skill-to-job matching platform built around the features from your presentation:

- AI resume analysis
- Resume upload support for `pdf`, `docx`, `txt`, and related text-friendly formats
- Skill-based candidate ranking
- Personalized job recommendations
- Recruiter dashboard with candidate insights
- Skill-gap analysis and career suggestions

## Stack

- Frontend: responsive vanilla HTML, CSS, and JavaScript
- Backend: Python 3 standard-library HTTP server
- Persistence: SQLite
- Deployment: `python3 server.py`, Docker, or Render

This project avoids external dependencies so it can run immediately in constrained environments while still shipping a real backend and dynamic UI.

## Run locally

```bash
python3 server.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Key API routes

- `GET /api/health`
- `GET /api/dashboard`
- `GET /api/jobs`
- `GET /api/candidates`
- `GET /api/candidates/:id/matches`
- `GET /api/jobs/:id/insights`
- `POST /api/analyze`

## Deploy

### Docker

```bash
docker build -t skillmatch-ai .
docker run -p 8000:8000 skillmatch-ai
```

### Render

`render.yaml` is included. Use `python3 server.py` as the start command.

## Product flow

1. Seeded job and candidate data powers the dashboard from the first run.
2. A recruiter can inspect top-ranked candidates per job, average fit, and recurring pipeline gaps.
3. A candidate can upload a resume file or paste text, extract skill signals, see ranked roles, and get a learning path for missing skills.

## Notes

- Submitted candidate analyses can be saved into SQLite and immediately appear in the recruiter dashboard.
- Data lives in `data/skillmatch.db` and is ignored by git.
