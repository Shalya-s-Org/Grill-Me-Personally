"""FastAPI application — single POST /api/interview endpoint + static frontend serving."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .models import InterviewRequest, InterviewResponse
from . import context_engine, interview_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load curriculum and candidates data at startup."""
    context_engine.load_data()
    yield


app = FastAPI(
    title="Grill Me Personally",
    description="AI-Powered Technical Interview Agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- API ---

@app.post("/api/interview", response_model=InterviewResponse)
async def interview(req: InterviewRequest):
    """Single unified interview endpoint.

    - Send { sessionId, candidate } to start a new interview.
    - Send { sessionId, message } for subsequent conversation turns.
    """
    if req.candidate is not None:
        # Start interview
        return await interview_engine.start_interview(req.sessionId, req.candidate)
    elif req.message is not None:
        # Continue interview
        return await interview_engine.process_response(req.sessionId, req.message)
    else:
        raise HTTPException(status_code=400, detail="Request must include 'candidate' (start) or 'message' (continue)")


@app.get("/api/candidates")
async def list_candidates():
    """Return all candidate profiles for the frontend selection screen."""
    return context_engine.get_all_candidates()


# --- Static Frontend ---

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

# Serve index.html at root
@app.get("/")
async def serve_index():
    return FileResponse(FRONTEND_DIR / "index.html")


# Mount static files (css, js) — must be after explicit routes
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR)), name="frontend")
