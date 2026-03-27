from __future__ import annotations

import re
from collections import Counter
from statistics import mean

SKILL_TAXONOMY = {
    "Python": ["python", "pandas", "numpy", "flask", "django", "fastapi"],
    "Machine Learning": ["machine learning", "ml", "scikit-learn", "xgboost", "model training"],
    "NLP": ["nlp", "natural language processing", "bert", "text classification", "semantic search"],
    "SQL": ["sql", "postgresql", "mysql", "sqlite"],
    "APIs": ["api", "apis", "rest", "graphql", "backend service"],
    "PyTorch": ["pytorch"],
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "MLOps": ["mlops", "model monitoring", "feature store"],
    "React": ["react", "react.js"],
    "TypeScript": ["typescript", "ts"],
    "Node.js": ["node.js", "nodejs", "express"],
    "Next.js": ["next.js", "nextjs"],
    "Docker": ["docker", "containerization", "containers"],
    "Testing": ["testing", "jest", "cypress", "unit tests", "integration tests"],
    "UI Design": ["ui design", "design systems", "responsive design", "figma"],
    "Excel": ["excel", "spreadsheets"],
    "Statistics": ["statistics", "hypothesis testing", "regression analysis"],
    "Data Visualization": ["data visualization", "dashboards", "storytelling", "reporting"],
    "Power BI": ["power bi"],
    "Tableau": ["tableau"],
    "ETL": ["etl", "data pipeline", "data pipelines", "data modeling"],
    "Experimentation": ["experimentation", "a/b testing", "ab testing"],
    "Kubernetes": ["kubernetes", "k8s"],
    "CI/CD": ["ci/cd", "cicd", "github actions", "jenkins", "deployment pipeline"],
    "Linux": ["linux", "bash", "shell scripting"],
    "Terraform": ["terraform", "infrastructure as code"],
    "Monitoring": ["monitoring", "grafana", "prometheus", "observability"],
    "Security": ["security", "iam", "secrets management", "vulnerability"],
    "Prompt Engineering": ["prompt engineering", "llm prompting", "prompt design"],
    "Stakeholder Management": ["stakeholder management", "cross-functional", "client communication"],
    "User Research": ["user research", "interviews", "surveys"],
}

CERTIFICATION_TAXONOMY = {
    "AWS Certified Machine Learning - Specialty": ["aws certified machine learning", "aws ml specialty"],
    "TensorFlow Developer Certificate": ["tensorflow developer"],
    "Microsoft Power BI Data Analyst": ["power bi data analyst"],
    "Google Data Analytics": ["google data analytics"],
    "Meta Front-End Developer": ["meta front-end developer"],
    "AWS Certified Developer - Associate": ["aws developer associate"],
    "AWS Certified Solutions Architect - Associate": ["aws solutions architect associate"],
    "Certified Kubernetes Administrator": ["certified kubernetes administrator", "cka"],
    "Google Advanced Data Analytics": ["google advanced data analytics"],
    "Prompt Engineering for Business": ["prompt engineering for business"],
}

ROLE_ALIASES = {
    "AI/ML Engineer": ["ai engineer", "ml engineer", "machine learning engineer", "nlp engineer"],
    "Data Analytics Specialist": ["data analyst", "analytics specialist", "business analyst"],
    "Full Stack Product Engineer": ["full stack engineer", "frontend engineer", "product engineer"],
    "Cloud DevOps Engineer": ["devops engineer", "cloud engineer", "platform engineer", "site reliability"],
    "Talent Intelligence Analyst": ["talent analyst", "hr analyst", "workforce analyst", "talent intelligence"],
}

LEARNING_PLAYBOOK = {
    "Machine Learning": {
        "action": "Train a production-style recommendation model and compare offline metrics across two approaches.",
        "timeframe": "2 weeks",
    },
    "NLP": {
        "action": "Build a resume-to-job similarity demo using embeddings or keyword enrichment and document failure cases.",
        "timeframe": "10 days",
    },
    "APIs": {
        "action": "Ship a REST API with pagination, validation, and a small dashboard consuming it.",
        "timeframe": "1 week",
    },
    "Docker": {
        "action": "Containerize a full project and add a production-ready run command with environment configuration.",
        "timeframe": "4 days",
    },
    "AWS": {
        "action": "Deploy a small service on AWS and capture architecture notes, cost estimates, and monitoring basics.",
        "timeframe": "1 week",
    },
    "SQL": {
        "action": "Model a hiring database and write query exercises for ranking, trends, and recruiter reports.",
        "timeframe": "5 days",
    },
    "Power BI": {
        "action": "Create an executive dashboard from open hiring data with filters, KPIs, and recruiter-friendly storytelling.",
        "timeframe": "6 days",
    },
    "Tableau": {
        "action": "Publish a portfolio dashboard that explains one recruiting or workforce dataset end to end.",
        "timeframe": "6 days",
    },
    "React": {
        "action": "Build an interactive dashboard with search, filtering, and asynchronous API states.",
        "timeframe": "1 week",
    },
    "TypeScript": {
        "action": "Refactor an existing JavaScript UI into typed components with API contracts and domain models.",
        "timeframe": "4 days",
    },
    "Node.js": {
        "action": "Implement a JSON API with routing, validation, and persistence for a recruiter workflow.",
        "timeframe": "5 days",
    },
    "Kubernetes": {
        "action": "Deploy a containerized app to Kubernetes and document scaling, rollout, and secret handling.",
        "timeframe": "1 week",
    },
    "CI/CD": {
        "action": "Automate test, build, and deploy stages for a demo application with clear release gates.",
        "timeframe": "4 days",
    },
    "Terraform": {
        "action": "Provision a minimal cloud stack with reusable modules and environment variables.",
        "timeframe": "5 days",
    },
    "Prompt Engineering": {
        "action": "Create a prompt evaluation sheet for recommendation quality, edge cases, and recruiter tone.",
        "timeframe": "3 days",
    },
    "Stakeholder Management": {
        "action": "Prepare a concise hiring-insight readout with metrics, tradeoffs, and next-step decisions.",
        "timeframe": "2 days",
    },
    "Data Visualization": {
        "action": "Turn a raw recruiting dataset into a crisp narrative dashboard with three business takeaways.",
        "timeframe": "4 days",
    },
}


def build_candidate_profile(payload: dict) -> dict:
    resume_text = str(payload.get("resume_text", "")).strip()
    explicit_skills = _coerce_list(payload.get("skills"))
    explicit_certifications = _coerce_list(payload.get("certifications"))
    explicit_projects = _coerce_list(payload.get("projects"))
    preferred_roles = _coerce_list(payload.get("preferred_roles"))

    skills = _dedupe(explicit_skills + extract_skills(resume_text))
    certifications = _dedupe(explicit_certifications + extract_certifications(resume_text))
    projects = _dedupe(explicit_projects + extract_projects(resume_text))
    years_experience = _coerce_float(payload.get("years_experience")) or estimate_experience(resume_text)
    years_experience = round(years_experience, 1)

    name = str(payload.get("name", "")).strip() or "Anonymous Candidate"
    headline = str(payload.get("headline", "")).strip() or infer_headline(skills, preferred_roles)
    location = str(payload.get("location", "")).strip() or "Open to remote opportunities"
    summary = str(payload.get("summary", "")).strip() or infer_summary(name, skills, years_experience, preferred_roles)

    return {
        "name": name,
        "headline": headline,
        "location": location,
        "years_experience": years_experience,
        "summary": summary,
        "resume_text": resume_text,
        "skills": skills,
        "certifications": certifications,
        "projects": projects,
        "preferred_roles": preferred_roles,
    }


def analyze_candidate(candidate: dict, jobs: list[dict]) -> dict:
    matches = rank_jobs(candidate, jobs)
    top_matches = matches[:4]
    average_score = round(mean(match["score"] for match in top_matches), 1) if top_matches else 0.0
    best_match = top_matches[0] if top_matches else None
    gap_analysis = build_gap_analysis(candidate, top_matches)

    return {
        "candidate": {
            **candidate,
            "readiness_band": readiness_label(best_match["score"] if best_match else 0),
        },
        "summary": {
            "average_score": average_score,
            "best_match_title": best_match["title"] if best_match else "No role identified yet",
            "best_match_company": best_match["company"] if best_match else "",
            "strongest_skills": candidate["skills"][:5],
            "focus_areas": gap_analysis["priority_skills"][:3],
        },
        "matches": top_matches,
        "gap_analysis": gap_analysis,
    }


def rank_jobs(candidate: dict, jobs: list[dict]) -> list[dict]:
    matches = [score_candidate_for_job(candidate, job) for job in jobs]
    return sorted(matches, key=lambda match: match["score"], reverse=True)


def rank_candidates(job: dict, candidates: list[dict]) -> list[dict]:
    rankings = []
    for candidate in candidates:
        scored = score_candidate_for_job(candidate, job)
        rankings.append(
            {
                "candidate_id": candidate.get("id"),
                "candidate_name": candidate["name"],
                "headline": candidate["headline"],
                "location": candidate["location"],
                "score": scored["score"],
                "readiness_label": scored["readiness_label"],
                "matched_skills": scored["matched_skills"],
                "missing_skills": scored["missing_skills"],
                "years_experience": candidate["years_experience"],
            }
        )
    return sorted(rankings, key=lambda item: item["score"], reverse=True)


def build_dashboard(jobs: list[dict], candidates: list[dict]) -> dict:
    job_cards = []
    candidate_highlights = []
    all_rankings = []
    best_scores = []

    demand_counter = Counter()
    supply_counter = Counter()

    for job in jobs:
        demand_counter.update(job["core_skills"])
        demand_counter.update(job["bonus_skills"])
        rankings = rank_candidates(job, candidates)
        all_rankings.extend(
            {
                "candidate_name": ranking["candidate_name"],
                "job_title": job["title"],
                "company": job["company"],
                "score": ranking["score"],
                "readiness_label": ranking["readiness_label"],
            }
            for ranking in rankings[:2]
        )

        average_score = round(mean(ranking["score"] for ranking in rankings), 1) if rankings else 0.0
        ready_now_count = len([ranking for ranking in rankings if ranking["score"] >= 78])
        missing_counter = Counter()
        for ranking in rankings[:5]:
            missing_counter.update(ranking["missing_skills"][:2])

        job_cards.append(
            {
                "id": job["id"],
                "title": job["title"],
                "company": job["company"],
                "location": job["location"],
                "work_mode": job["work_mode"],
                "experience_years": job["experience_years"],
                "salary_range": job["salary_range"],
                "summary": job["summary"],
                "average_score": average_score,
                "ready_now_count": ready_now_count,
                "urgent_skills": [skill for skill, _ in missing_counter.most_common(3)],
                "top_candidates": rankings[:3],
            }
        )

    for candidate in candidates:
        supply_counter.update(candidate["skills"])
        matches = rank_jobs(candidate, jobs)
        best_match = matches[0]
        best_scores.append(best_match["score"])
        candidate_highlights.append(
            {
                "id": candidate.get("id"),
                "name": candidate["name"],
                "headline": candidate["headline"],
                "location": candidate["location"],
                "best_match_title": best_match["title"],
                "best_match_company": best_match["company"],
                "best_match_score": best_match["score"],
                "skills": candidate["skills"][:5],
            }
        )

    featured_matches = sorted(all_rankings, key=lambda item: item["score"], reverse=True)[:5]
    top_demanded_skills = [skill for skill, _ in demand_counter.most_common(6)]
    top_available_skills = [skill for skill, _ in supply_counter.most_common(6)]

    summary = {
        "total_jobs": len(jobs),
        "total_candidates": len(candidates),
        "placement_readiness": round(mean(best_scores), 1) if best_scores else 0.0,
        "top_demanded_skills": top_demanded_skills,
        "top_available_skills": top_available_skills,
        "featured_matches": featured_matches,
        "market_note": market_note(top_demanded_skills, top_available_skills),
    }

    return {
        "summary": summary,
        "jobs": sorted(job_cards, key=lambda job: job["average_score"], reverse=True),
        "candidates": sorted(candidate_highlights, key=lambda item: item["best_match_score"], reverse=True),
    }


def score_candidate_for_job(candidate: dict, job: dict) -> dict:
    candidate_skills = set(candidate["skills"])
    core_skills = set(job["core_skills"])
    bonus_skills = set(job["bonus_skills"])

    matched_core = sorted(candidate_skills & core_skills)
    matched_bonus = sorted(candidate_skills & bonus_skills)
    missing_skills = sorted(core_skills - candidate_skills)
    matched_certifications = sorted(set(candidate["certifications"]) & set(job["certifications"]))

    core_coverage = len(matched_core) / max(len(core_skills), 1)
    bonus_coverage = len(matched_bonus) / max(len(bonus_skills), 1)
    skill_score = 100 * ((core_coverage * 0.82) + (bonus_coverage * 0.18))

    project_score = _project_alignment(candidate, job)
    certification_score = _certification_alignment(candidate, job, matched_certifications)
    experience_ratio = candidate["years_experience"] / max(job["experience_years"], 0.5)
    experience_score = max(0.0, min(experience_ratio, 1.15) * 100)
    role_score = _role_affinity(candidate, job)

    raw_score = (
        skill_score * 0.55
        + project_score * 0.15
        + certification_score * 0.10
        + experience_score * 0.15
        + role_score * 0.05
    )
    score = max(18, min(round(raw_score), 98))

    reasons = []
    if matched_core:
        reasons.append(f"Strong overlap on core skills: {', '.join(matched_core[:4])}.")
    if matched_bonus:
        reasons.append(f"Bonus alignment from adjacent strengths like {', '.join(matched_bonus[:3])}.")
    if matched_certifications:
        reasons.append(f"Relevant certification signal: {', '.join(matched_certifications[:2])}.")
    if candidate["years_experience"] >= job["experience_years"]:
        reasons.append(
            f"Experience level ({candidate['years_experience']} years) meets the {job['experience_years']}-year target."
        )
    elif missing_skills:
        reasons.append(f"Main gap to close: {', '.join(missing_skills[:3])}.")

    narrative = (
        f"{candidate['name']} is a {readiness_label(score).lower()} for {job['title']} at {job['company']}, "
        f"driven by {', '.join((matched_core + matched_bonus)[:3]) or 'emerging relevant signals'}."
    )

    return {
        "job_id": job["id"],
        "slug": job["slug"],
        "title": job["title"],
        "company": job["company"],
        "location": job["location"],
        "work_mode": job["work_mode"],
        "salary_range": job["salary_range"],
        "experience_years": job["experience_years"],
        "summary": job["summary"],
        "score": score,
        "readiness_label": readiness_label(score),
        "matched_skills": matched_core + matched_bonus,
        "missing_skills": missing_skills,
        "matched_certifications": matched_certifications,
        "reasons": reasons,
        "narrative": narrative,
    }


def build_gap_analysis(candidate: dict, matches: list[dict]) -> dict:
    missing_counter = Counter()
    for match in matches:
        missing_counter.update(match["missing_skills"][:3])

    priority_skills = [skill for skill, _ in missing_counter.most_common(4)]
    learning_path = []
    for skill in priority_skills[:3]:
        play = LEARNING_PLAYBOOK.get(
            skill,
            {
                "action": f"Create one focused portfolio artifact that proves {skill.lower()} in a hiring context.",
                "timeframe": "1 week",
            },
        )
        learning_path.append(
            {
                "skill": skill,
                "action": play["action"],
                "timeframe": play["timeframe"],
            }
        )

    career_tracks = [
        {
            "role": match["title"],
            "company": match["company"],
            "score": match["score"],
            "readiness_label": match["readiness_label"],
            "why": match["narrative"],
        }
        for match in matches[:3]
    ]

    coach_note = (
        f"{candidate['name']} already shows traction in {', '.join(candidate['skills'][:3]) or 'transferable foundations'}. "
        "Closing the top skill gaps below will improve both ranking quality and recruiter confidence."
    )

    return {
        "priority_skills": priority_skills,
        "learning_path": learning_path,
        "career_tracks": career_tracks,
        "coach_note": coach_note,
    }


def extract_skills(text: str) -> list[str]:
    normalized = normalize_text(text)
    discovered = []
    for skill, keywords in SKILL_TAXONOMY.items():
        if any(keyword in normalized for keyword in keywords):
            discovered.append(skill)
    return discovered


def extract_certifications(text: str) -> list[str]:
    normalized = normalize_text(text)
    found = []
    for certification, keywords in CERTIFICATION_TAXONOMY.items():
        if any(keyword in normalized for keyword in keywords):
            found.append(certification)
    return found


def extract_projects(text: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    project_markers = ("project", "built", "developed", "deployed", "created", "launched", "designed", "implemented")
    extracted = []
    for sentence in sentences:
        clean = sentence.strip(" -*")
        if len(clean.split()) < 5:
            continue
        if any(marker in clean.lower() for marker in project_markers):
            extracted.append(clean)
    return extracted[:4]


def estimate_experience(text: str) -> float:
    years_matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years|year|yrs|yr)", text.lower())
    if years_matches:
        return max(float(match) for match in years_matches)

    month_matches = re.findall(r"(\d+)\s*(?:months|month)", text.lower())
    if month_matches:
        return round(max(int(match) for match in month_matches) / 12, 1)

    return 1.0


def infer_headline(skills: list[str], preferred_roles: list[str]) -> str:
    if preferred_roles:
        return f"Aspiring {preferred_roles[0]}"
    if skills:
        return f"Skill-led candidate focused on {', '.join(skills[:2])}"
    return "Emerging candidate profile"


def infer_summary(name: str, skills: list[str], years_experience: float, preferred_roles: list[str]) -> str:
    preferred = preferred_roles[0] if preferred_roles else "best-fit roles"
    strengths = ", ".join(skills[:3]) if skills else "transferable foundations"
    return (
        f"{name} brings {years_experience} years of experience with {strengths} and is currently targeting "
        f"{preferred} opportunities."
    )


def readiness_label(score: int | float) -> str:
    if score >= 82:
        return "High fit"
    if score >= 66:
        return "Promising fit"
    if score >= 50:
        return "Upskill path"
    return "Stretch fit"


def market_note(top_demanded_skills: list[str], top_available_skills: list[str]) -> str:
    scarce = [skill for skill in top_demanded_skills if skill not in top_available_skills[:3]]
    if scarce:
        return f"Recruiter demand is outpacing current pipeline supply in {', '.join(scarce[:2])}."
    return "Current candidate supply is closely tracking the highest-demand skills."


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _coerce_float(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _coerce_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        items = value
    else:
        items = re.split(r"[,/\n]+", str(value))
    cleaned = []
    for item in items:
        text = str(item).strip()
        if text:
            cleaned.append(text)
    return cleaned


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def _project_alignment(candidate: dict, job: dict) -> float:
    project_skills = set(extract_skills(" ".join(candidate["projects"])))
    if not project_skills:
        project_skills = set(candidate["skills"])
    aligned = len(project_skills & set(job["core_skills"] + job["bonus_skills"]))
    possible = max(len(set(job["core_skills"])), 1)
    return min((aligned / possible) * 100, 100)


def _certification_alignment(candidate: dict, job: dict, matched_certifications: list[str]) -> float:
    if not job["certifications"]:
        return 60.0
    if matched_certifications:
        return min(100.0, (len(matched_certifications) / len(job["certifications"])) * 100 + 35)
    return 25.0 if candidate["certifications"] else 0.0


def _role_affinity(candidate: dict, job: dict) -> float:
    preferred_text = " ".join(candidate["preferred_roles"]).lower()
    if not preferred_text:
        return 50.0

    aliases = ROLE_ALIASES.get(job["title"], [])
    if any(alias in preferred_text for alias in aliases):
        return 100.0
    if job["title"].lower() in preferred_text:
        return 90.0
    if any(token in preferred_text for token in job["title"].lower().split()):
        return 60.0
    return 20.0

