from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from models.schemas import AnalysisResponse, AnalyzeTextRequest, StatsResponse
from utils.database import fetch_courses, fetch_jobs, get_stats, init_database, record_analysis, seed_database
from utils.logging_config import setup_logging
from utils.matcher import build_analysis
from utils.resume_parser import parse_resume_bytes
from utils.skill_extractor import normalize_skill_input


setup_logging()
logger = logging.getLogger("skillmatch-ai")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Initializing SkillMatch AI backend.")
    init_database()
    seed_database()
    logger.info("Database ready.")
    yield


app = FastAPI(
    title="SkillMatch AI API",
    description="AI-powered career matching with resume parsing, skill extraction, job matching, gap analysis, and career path planning.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def value_error_handler(_, exc: ValueError) -> JSONResponse:
    logger.warning("Validation error: %s", exc)
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def general_exception_handler(_, exc: Exception) -> JSONResponse:
    logger.exception("Unexpected server error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Unexpected server error."})


@app.get("/api/stats", response_model=StatsResponse)
async def stats() -> StatsResponse:
    logger.info("Stats requested.")
    return StatsResponse(**get_stats())


@app.post("/api/analyze/text", response_model=AnalysisResponse)
async def analyze_text(payload: AnalyzeTextRequest) -> AnalysisResponse:
    source_text = payload.skills.strip()
    if not source_text:
        raise HTTPException(status_code=400, detail="Please provide at least one skill or resume summary.")

    extracted_skills = normalize_skill_input(source_text)
    if not extracted_skills:
        raise HTTPException(status_code=400, detail="No recognizable skills were found in the provided text.")

    analysis = build_analysis(source_text, extracted_skills, fetch_jobs(), fetch_courses())
    record_analysis(
        source_type="text",
        source_name="direct_input",
        raw_text=source_text,
        extracted_skills=analysis["extracted_skills"],
        top_match_title=analysis["matches"][0]["title"] if analysis["matches"] else None,
    )
    logger.info("Text analysis completed with %s extracted skills.", len(extracted_skills))
    return AnalysisResponse(**analysis)


@app.post("/api/analyze/resume", response_model=AnalysisResponse)
async def analyze_resume(file: UploadFile = File(...)) -> AnalysisResponse:
    filename = file.filename or "resume"
    logger.info("Resume analysis requested for file: %s", filename)
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    source_text = parse_resume_bytes(filename, file_bytes)
    extracted_skills = normalize_skill_input(source_text)
    if not extracted_skills:
        raise HTTPException(status_code=400, detail="No recognizable skills were found in the uploaded resume.")

    analysis = build_analysis(source_text, extracted_skills, fetch_jobs(), fetch_courses())
    record_analysis(
        source_type="resume",
        source_name=filename,
        raw_text=source_text,
        extracted_skills=analysis["extracted_skills"],
        top_match_title=analysis["matches"][0]["title"] if analysis["matches"] else None,
    )
    logger.info("Resume analysis completed for %s with %s skills.", filename, len(extracted_skills))
    return AnalysisResponse(**analysis)
