from __future__ import annotations

from collections import defaultdict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


CATEGORY_WEIGHTS = {
    "required": 3,
    "high": 2,
    "nice": 1,
}


def build_analysis(
    source_text: str,
    extracted_skills: list[str],
    jobs: list[dict],
    courses: list[dict],
) -> dict:
    matches = match_jobs(source_text, extracted_skills, jobs)
    gaps = build_gap_analysis(extracted_skills, matches, courses)
    career_path = build_career_path(extracted_skills, matches, gaps)
    return {
        "extracted_skills": extracted_skills,
        "matches": matches,
        "gaps": gaps,
        "career_path": career_path,
    }


def match_jobs(source_text: str, extracted_skills: list[str], jobs: list[dict], limit: int = 6) -> list[dict]:
    if not jobs:
        return []

    candidate_text = " ".join(extracted_skills) or source_text
    candidate_text = f"{candidate_text}. {source_text}".strip()
    job_documents = [_job_document(job) for job in jobs]

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([candidate_text, *job_documents])
    semantic_scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()

    ranked: list[dict] = []
    candidate_skill_set = set(extracted_skills)
    for index, job in enumerate(jobs):
        required = set(job["required_skills"])
        high_priority = set(job["high_priority_skills"])
        nice_to_have = set(job["nice_to_have_skills"])

        matched_required = sorted(candidate_skill_set & required)
        matched_high = sorted(candidate_skill_set & high_priority)
        matched_nice = sorted(candidate_skill_set & nice_to_have)
        missing_required = sorted(required - candidate_skill_set)
        missing_high = sorted(high_priority - candidate_skill_set)
        missing_nice = sorted(nice_to_have - candidate_skill_set)

        weighted_overlap = _weighted_overlap(
            required=required,
            high_priority=high_priority,
            nice_to_have=nice_to_have,
            matched_required=matched_required,
            matched_high=matched_high,
            matched_nice=matched_nice,
        )
        semantic_score = float(semantic_scores[index])
        final_score = round(min(99.0, (semantic_score * 0.55 + weighted_overlap * 0.45) * 100), 1)

        ranked.append(
            {
                "title": job["title"],
                "company": job["company"],
                "location": job["location"],
                "summary": job["summary"],
                "match_percentage": final_score,
                "matched_skills": matched_required + matched_high + matched_nice,
                "missing_skills": missing_required + missing_high + missing_nice,
                "required_skills": job["required_skills"],
                "high_priority_skills": job["high_priority_skills"],
                "nice_to_have_skills": job["nice_to_have_skills"],
            }
        )

    ranked.sort(key=lambda item: item["match_percentage"], reverse=True)
    return ranked[:limit]


def build_gap_analysis(extracted_skills: list[str], matches: list[dict], courses: list[dict]) -> list[dict]:
    if not matches:
        return []

    skill_set = set(extracted_skills)
    aggregated: dict[str, dict] = defaultdict(
        lambda: {"category": "nice", "count": 0, "reason": ""}
    )

    for match in matches[:3]:
        for skill in match["required_skills"]:
            if skill not in skill_set:
                _merge_gap(aggregated, skill, "required", f"Critical for {match['title']}.")
        for skill in match["high_priority_skills"]:
            if skill not in skill_set:
                _merge_gap(aggregated, skill, "high", f"Strong differentiator for {match['title']}.")
        for skill in match["nice_to_have_skills"]:
            if skill not in skill_set:
                _merge_gap(aggregated, skill, "nice", f"Nice upgrade for {match['title']}.")

    gaps = []
    for skill, payload in aggregated.items():
        gaps.append(
            {
                "skill": skill,
                "category": payload["category"],
                "reason": payload["reason"],
                "course": _recommend_course(skill, courses),
                "priority": payload["count"] * CATEGORY_WEIGHTS[payload["category"]],
            }
        )

    gaps.sort(key=lambda item: item["priority"], reverse=True)
    return [
        {
            "skill": item["skill"],
            "category": item["category"],
            "reason": item["reason"],
            "course": item["course"],
        }
        for item in gaps[:8]
    ]


def build_career_path(extracted_skills: list[str], matches: list[dict], gaps: list[dict]) -> list[dict]:
    if not matches:
        return []

    top_match = matches[0]
    focus_gaps = [gap["skill"] for gap in gaps[:4]]
    matched = top_match["matched_skills"][:4] or extracted_skills[:4]
    immediate_focus = ", ".join(matched) if matched else "portfolio positioning"
    medium_focus = ", ".join(focus_gaps[:2]) if focus_gaps else "shipping role-aligned projects"
    long_focus = ", ".join(focus_gaps[2:4]) if len(focus_gaps) > 2 else "interview-ready depth"

    return [
        {
            "stage": "Now",
            "title": f"Package yourself for {top_match['title']}",
            "focus": f"Lead with {immediate_focus}.",
            "milestones": [
                "Refresh your resume headline around the top matching role.",
                "Reorder projects so the strongest skill evidence appears first.",
                "Quantify outcomes on at least two impact-heavy bullets.",
            ],
            "outcome": "Sharper positioning for current-fit applications.",
        },
        {
            "stage": "+6 weeks",
            "title": "Close the highest-signal gaps",
            "focus": f"Build visible depth in {medium_focus}.",
            "milestones": [
                "Finish one guided course tied to a required gap.",
                "Ship a public mini-project or case study using the missing skills.",
                "Add one job-specific version of your resume for target roles.",
            ],
            "outcome": "Improved readiness for shortlist-worthy applications.",
        },
        {
            "stage": "+3 months",
            "title": f"Move toward {top_match['title']} readiness",
            "focus": f"Convert new skills into proof around {long_focus}.",
            "milestones": [
                "Publish a portfolio project with documentation and metrics.",
                "Practice interviews around system, product, and role-specific questions.",
                "Apply to roles with a tailored narrative and proof-backed portfolio.",
            ],
            "outcome": "A stronger transition path into the next role tier.",
        },
    ]


def _job_document(job: dict) -> str:
    return " ".join(
        [
            job["title"],
            job["company"],
            job["summary"],
            job["description"],
            " ".join(job["required_skills"]),
            " ".join(job["high_priority_skills"]),
            " ".join(job["nice_to_have_skills"]),
        ]
    )


def _weighted_overlap(
    required: set[str],
    high_priority: set[str],
    nice_to_have: set[str],
    matched_required: list[str],
    matched_high: list[str],
    matched_nice: list[str],
) -> float:
    required_score = len(matched_required) / max(len(required), 1)
    high_score = len(matched_high) / max(len(high_priority), 1)
    nice_score = len(matched_nice) / max(len(nice_to_have), 1)
    return required_score * 0.55 + high_score * 0.3 + nice_score * 0.15


def _merge_gap(store: dict[str, dict], skill: str, category: str, reason: str) -> None:
    existing = store[skill]
    if CATEGORY_WEIGHTS[category] > CATEGORY_WEIGHTS[existing["category"]]:
        existing["category"] = category
        existing["reason"] = reason
    existing["count"] += 1


def _recommend_course(skill: str, courses: list[dict]) -> dict | None:
    for course in courses:
        if skill in course["skills"]:
            return {
                "title": course["title"],
                "provider": course["provider"],
                "url": course["url"],
                "level": course["level"],
            }
    return None
