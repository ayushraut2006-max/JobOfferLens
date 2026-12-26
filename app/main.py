"""JobOfferLens web service: serves the pages and the API from one address."""

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from app import analyzer
from app.schemas import AnalysisResult, PrivateModel

# Absolute path, so pages load no matter which folder the server starts in.
STATIC_DIR = Path(__file__).resolve().parent / "static"

# The page shows the same limit.
MAX_MESSAGE_LENGTH = 10_000

app = FastAPI(title="JobOfferLens")


class AnalyzeRequest(PrivateModel):
    # The pattern needs at least one character that is not a space.
    message: Annotated[str, Field(max_length=MAX_MESSAGE_LENGTH, pattern=r"\S")]


@app.exception_handler(RequestValidationError)
def explain_bad_input(request: Request, error: RequestValidationError) -> JSONResponse:
    """Say what is wrong without repeating the message, as FastAPI's own reply would."""
    problem = error.errors()[0]["type"]
    if problem == "string_too_long":
        text = f"This message is too long. Please shorten it to {MAX_MESSAGE_LENGTH:,} characters."
    elif problem == "string_pattern_mismatch":
        text = "Please paste a message first."
    else:
        text = 'Send JSON with one text field called "message".'
    return JSONResponse(status_code=422, content={"error": text})


@app.exception_handler(analyzer.ChecksNotReadyError)
def explain_not_ready(request: Request, error: analyzer.ChecksNotReadyError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"error": "Checking is not ready yet. We are still building it."},
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the service is running."""
    return {"status": "ok"}


@app.post("/api/analyze")
def analyze_message(body: AnalyzeRequest, response: Response) -> AnalysisResult:
    """Check one job message. The text is never stored or logged."""
    response.headers["Cache-Control"] = "no-store"
    return analyzer.analyze(body.message)


@app.get("/", include_in_schema=False)
def screener_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# Only this folder is public. Code, data and tests stay outside it.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
