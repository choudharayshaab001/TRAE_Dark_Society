from __future__ import annotations

import re
from collections import OrderedDict

import spacy
from spacy.matcher import PhraseMatcher


SKILL_ALIASES = OrderedDict(
    {
        "Python": ["python"],
        "SQL": ["sql", "postgresql", "mysql", "sqlite"],
        "Machine Learning": ["machine learning", "ml", "supervised learning", "model training"],
        "Deep Learning": ["deep learning", "neural networks"],
        "NLP": ["nlp", "natural language processing", "text classification"],
        "LLMs": ["llm", "llms", "large language models"],
        "Prompt Engineering": ["prompt engineering", "prompt design"],
        "RAG": ["rag", "retrieval augmented generation"],
        "FastAPI": ["fastapi"],
        "Django": ["django"],
        "Flask": ["flask"],
        "APIs": ["api", "apis", "rest api", "restful api", "microservices"],
        "JavaScript": ["javascript", "js"],
        "TypeScript": ["typescript", "ts"],
        "React": ["react", "react.js"],
        "Next.js": ["next.js", "nextjs"],
        "Node.js": ["node.js", "nodejs", "express"],
        "HTML/CSS": ["html", "css", "responsive design"],
        "Docker": ["docker", "containerization", "containers"],
        "Kubernetes": ["kubernetes", "k8s"],
        "AWS": ["aws", "amazon web services", "ec2", "lambda", "s3"],
        "Azure": ["azure", "microsoft azure"],
        "GCP": ["gcp", "google cloud", "google cloud platform"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "scikit-learn": ["scikit-learn", "sklearn"],
        "TensorFlow": ["tensorflow"],
        "PyTorch": ["pytorch"],
        "Data Analysis": ["data analysis", "analytics"],
        "Data Visualization": ["data visualization", "dashboards", "storytelling"],
        "Power BI": ["power bi"],
        "Tableau": ["tableau"],
        "Excel": ["excel", "spreadsheets"],
        "Statistics": ["statistics", "hypothesis testing", "regression"],
        "ETL": ["etl", "data pipelines", "pipeline orchestration"],
        "Git": ["git", "github", "version control"],
        "CI/CD": ["ci/cd", "cicd", "github actions", "jenkins"],
        "Linux": ["linux", "bash", "shell scripting"],
        "MLOps": ["mlops", "model monitoring", "model deployment"],
        "DevOps": ["devops", "infrastructure automation"],
        "Testing": ["testing", "pytest", "jest", "automation testing"],
        "Product Analytics": ["product analytics", "funnel analysis"],
        "Communication": ["communication", "stakeholder management"],
        "Figma": ["figma", "design systems"],
        "Cybersecurity": ["cybersecurity", "security operations", "siem"],
        "Computer Vision": ["computer vision", "opencv", "image processing"],
    }
)

TOKEN_SPLIT_PATTERN = re.compile(r"[,/\n|]+")
DIRECT_MATCHES = {
    "cicd": "CI/CD",
    "rest": "APIs",
    "microservice": "APIs",
    "microservices": "APIs",
    "genai": "LLMs",
    "llmops": "MLOps",
}

NLP = spacy.blank("en")
MATCHER = PhraseMatcher(NLP.vocab, attr="LOWER")
for canonical, aliases in SKILL_ALIASES.items():
    patterns = [NLP.make_doc(alias) for alias in {canonical, *aliases}]
    MATCHER.add(canonical, patterns)


def extract_skills(text: str) -> list[str]:
    if not text or not text.strip():
        return []

    normalized_text = " ".join(text.split())
    doc = NLP(normalized_text)
    discovered: list[str] = []

    for match_id, start, end in MATCHER(doc):
        canonical = NLP.vocab.strings[match_id]
        span_text = doc[start:end].text.strip()
        if span_text:
            discovered.append(canonical)

    discovered.extend(_extract_from_tokens(normalized_text))

    unique_skills: list[str] = []
    seen = set()
    for skill in discovered:
        if skill not in seen:
            unique_skills.append(skill)
            seen.add(skill)
    return unique_skills


def normalize_skill_input(text: str) -> list[str]:
    explicit = _extract_from_tokens(text)
    extracted = extract_skills(text)
    combined = explicit + extracted
    seen = set()
    ordered: list[str] = []
    for skill in combined:
        if skill not in seen:
            ordered.append(skill)
            seen.add(skill)
    return ordered


def _extract_from_tokens(text: str) -> list[str]:
    raw_tokens = [token.strip().lower() for token in TOKEN_SPLIT_PATTERN.split(text) if token.strip()]
    normalized_tokens: list[str] = []
    for token in raw_tokens:
        normalized_tokens.append(token)
        compact = re.sub(r"[^a-z0-9+.#-]+", "", token)
        if compact and compact != token:
            normalized_tokens.append(compact)

    hits: list[str] = []
    for token in normalized_tokens:
        if token in DIRECT_MATCHES:
            hits.append(DIRECT_MATCHES[token])
            continue
        for canonical, aliases in SKILL_ALIASES.items():
            alias_pool = {canonical.lower(), *[alias.lower() for alias in aliases]}
            if token in alias_pool:
                hits.append(canonical)
                break
    return hits
