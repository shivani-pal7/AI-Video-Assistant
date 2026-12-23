import os
import shutil
import tempfile
import threading
import uuid
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarizer import summarize, generate_title
from core.extractor import (
    extract_action_items,
    extract_key_decisions,
    extract_questions,
)
from core.rag_engine import build_rag_chain, ask_question

load_dotenv()

app = FastAPI(title="AI Video Assistant")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

STEPS = [
    "Audio process ho raha hai",
    "Transcription ban rahi hai",
    "Title generate ho raha hai",
    "Summary likhi ja rahi hai",
    "Action items nikal rahe hain",
    "Key decisions nikal rahe hain",
    "Open questions dhoondh rahe hain",
    "Chat index (RAG) ban raha hai",
]

JOBS: dict = {}   # job_id -> status / result
RAGS: dict = {}   # job_id -> rag_chain
LOCK = threading.Lock()


def to_text(value) -> str:
    """Kuch bhi return ho (str / list / dict) usko readable text bana do."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return "\n".join(f"- {to_text(v)}" for v in value)
    return str(value)


def set_job(job_id: str, **kwargs):
    with LOCK:
        JOBS[job_id].update(kwargs)


def run_job(job_id: str, source: str, language: str, cleanup_path: Optional[str]):
    try:
        set_job(job_id, step=0)
        chunks = process_input(source)

        set_job(job_id, step=1)
        transcript = transcribe_all(chunks, language)

        set_job(job_id, step=2)
        title = generate_title(transcript)

        set_job(job_id, step=3)
        summary = summarize(transcript)

        set_job(job_id, step=4)
        action_items = extract_action_items(transcript)

        set_job(job_id, step=5)
        decisions = extract_key_decisions(transcript)

        set_job(job_id, step=6)
        questions = extract_questions(transcript)

        set_job(job_id, step=7)
        RAGS[job_id] = build_rag_chain(transcript)

        result = {
            "title": to_text(title).strip().strip('"'),
            "transcript": to_text(transcript),
            "summary": to_text(summary),
            "action_items": to_text(action_items),
            "key_decisions": to_text(decisions),
            "open_questions": to_text(questions),
            "language": language,
        }
        set_job(job_id, status="done", step=len(STEPS), result=result)
    except Exception as e:  # noqa: BLE001
        set_job(job_id, status="error", error=str(e))
    finally:
        if cleanup_path:
            shutil.rmtree(cleanup_path, ignore_errors=True)


# ------------------------------------------------------------------ #
# API
# ------------------------------------------------------------------ #
@app.post("/api/process")
def process(
    source: str = Form(""),
    language: str = Form("english"),
    file: Optional[UploadFile] = File(None),
):
    cleanup_path = None
    source = (source or "").strip()

    if file is not None and file.filename:
        cleanup_path = tempfile.mkdtemp()
        safe_name = os.path.basename(file.filename)
        dest = os.path.join(cleanup_path, safe_name)
        with open(dest, "wb") as f:
            shutil.copyfileobj(file.file, f)
        source = dest

    if not source:
        raise HTTPException(400, "YouTube URL ya file do.")

    job_id = uuid.uuid4().hex
    JOBS[job_id] = {
        "status": "running",
        "step": 0,
        "steps": STEPS,
        "result": None,
        "error": None,
    }
    threading.Thread(
        target=run_job, args=(job_id, source, language, cleanup_path), daemon=True
    ).start()
    return {"job_id": job_id, "steps": STEPS}


@app.get("/api/status/{job_id}")
def status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Job nahi mila.")
    return job


class ChatIn(BaseModel):
    job_id: str
    question: str


@app.post("/api/chat")
def chat(body: ChatIn):
    chain = RAGS.get(body.job_id)
    if chain is None:
        raise HTTPException(404, "Pehle video process karo.")
    try:
        answer = ask_question(chain, body.question)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, str(e))
    return {"answer": to_text(answer)}


@app.get("/api/report/{job_id}")
def report(job_id: str):
    job = JOBS.get(job_id)
    if not job or not job.get("result"):
        raise HTTPException(404, "Report available nahi hai.")
    r = job["result"]
    md = f"""# {r['title']}

_Generated on {datetime.now().strftime('%d %b %Y, %I:%M %p')}_

## Summary
{r['summary']}

## Action Items
{r['action_items']}

## Key Decisions
{r['key_decisions']}

## Open Questions
{r['open_questions']}

---

## Full Transcript
{r['transcript']}
"""
    return PlainTextResponse(
        md,
        media_type="text/markdown",
        headers={"Content-Disposition": 'attachment; filename="video_report.md"'},
    )


# ------------------------------------------------------------------ #
# Frontend
# ------------------------------------------------------------------ #
@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
