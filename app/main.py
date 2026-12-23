import json
import logging
import os
import re
import uuid
from pathlib import Path

import pymupdf
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from openai import OpenAI
from starlette.concurrency import run_in_threadpool

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Resume Analyzer")

PROMPT = Path("prompts/analyzer_v2.txt").read_text(encoding="utf-8")
MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_RESUME_TOKENS = 12000
COST_PER_MILLION_INPUT = float(os.getenv("INPUT_COST_PER_MILLION")) if os.getenv("INPUT_COST_PER_MILLION") else None
COST_PER_MILLION_OUTPUT = float(os.getenv("OUTPUT_COST_PER_MILLION")) if os.getenv("OUTPUT_COST_PER_MILLION") else None


def get_client():
    key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")
    if not key or not model:
        raise HTTPException(503, "LLM service is not configured.")
    return OpenAI(
        api_key=key,
        base_url="https://api.groq.com/openai/v1",
        timeout=20
    ), model


def extract_text(filename, content):
    if filename.lower().endswith(".pdf"):
        doc = pymupdf.open(stream=content, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return text
    return content.decode("utf-8", errors="replace")


def call_llm(resume, job):
    client, model = get_client()
    prompt = PROMPT + "\n\nResume:\n" + resume + "\n\nJob description:\n" + job

    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0
            )
            data = json.loads(response.choices[0].message.content)
            required = ["candidate_name", "score", "matched_skills",
                        "missing_skills", "reasoning"]
            if not all(field in data for field in required):
                raise ValueError("Required response fields are missing.")

            score = float(data["score"])
            if not 0 <= score <= 100:
                raise ValueError("Score must be between 0 and 100.")

            usage = response.usage
            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0
            cost = None if COST_PER_MILLION_INPUT is None or COST_PER_MILLION_OUTPUT is None else (
                input_tokens * COST_PER_MILLION_INPUT
                + output_tokens * COST_PER_MILLION_OUTPUT
            ) / 1_000_000

            data["score"] = round(score, 2)
            data["token_usage"] = {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens
            }
            data["estimated_cost_usd"] = round(cost, 8) if cost is not None else None
            return data

        except Exception as error:
            logger.warning("LLM attempt %s failed: %s", attempt + 1, type(error).__name__)
            if attempt == 1:
                raise

    raise ValueError("Analysis failed.")


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/analyze")
async def analyze(
    resume: UploadFile = File(...),
    job_description: str = Form(...)
):
    request_id = str(uuid.uuid4())
    logger.info("Request started: %s", request_id)

    filename = resume.filename or ""
    if Path(filename).suffix.lower() not in [".pdf", ".txt"]:
        raise HTTPException(415, "Only PDF and TXT resumes are supported.")

    content = await resume.read(MAX_FILE_SIZE + 1)
    if not content:
        raise HTTPException(400, "Resume file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "Resume file exceeds the 5 MB limit.")

    text = extract_text(filename, content).strip()
    if not text:
        raise HTTPException(400, "No readable text found in the resume.")

    if len(text.split()) > MAX_RESUME_TOKENS:
        raise HTTPException(413, "Resume exceeds the allowed text length.")

    if not job_description.strip():
        raise HTTPException(400, "Job description cannot be empty.")

    try:
        result = await run_in_threadpool(call_llm, text, job_description)
        result["request_id"] = request_id
        return result
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Request %s failed: %s", request_id, type(error).__name__)
        raise HTTPException(502, "Resume analysis failed. Please try again.")


@app.post("/analyze-batch")
async def analyze_batch(
    resumes: list[UploadFile] = File(...),
    job_description: str = Form(...)
):
    if len(resumes) > 3:
        raise HTTPException(400, "Maximum 3 resumes per batch.")

    results = []
    for resume in resumes:
        try:
            results.append(await analyze(resume, job_description))
        except HTTPException as error:
            results.append({
                "filename": resume.filename,
                "status": error.status_code,
                "message": error.detail
            })
    return {"results": results}



