from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from routers import generate

app = FastAPI(title="Documentation Generator Demo", version="0.1.0")

# Only let the configured origins call us from a browser. No cookies, so no
# credentials, and only the methods/headers the frontend uses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    # BYOK (Authorization) is an API/curl path that doesn't go through CORS; add
    # it here if a browser "use your own key" field is ever added.
    allow_headers=["Content-Type", "X-Access-Token"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(generate.router)


# Serve the demo frontend at the root. Mounted last so API routes take priority.
_repo_root = Path(__file__).resolve().parents[1]
_frontend = _repo_root / "frontend"
if _frontend.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend), html=True), name="demo-frontend")
