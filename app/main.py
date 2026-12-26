"""JobOfferLens web service: serves the pages and the API from one address."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Absolute path, so pages load no matter which folder the server starts in.
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="JobOfferLens")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the service is running."""
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def screener_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


# Only this folder is public. Code, data and tests stay outside it.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
