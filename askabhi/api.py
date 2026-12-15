"""HTTP boundary. Blocking SDK calls run in FastAPI's worker pool."""
import httpx
import logging
import time
from collections import deque
from contextlib import ExitStack, asynccontextmanager
from threading import BoundedSemaphore, Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pathlib import Path
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import dotenv_values
import os
from groq import APITimeoutError, Groq

from .chat import Chat, QuotaExceeded
from .documents import read_corpus
from .index import Encoder, Index, cloud
from .schema import Question, Response, Settings

log = logging.getLogger(__name__)


class Limiter:
    """Sliding minute window per peer, bounded to avoid unbounded key growth."""

    def __init__(self, rpm: int):
        self.rpm = rpm
        self.windows: dict[str, deque[float]] = {}
        self.lock = Lock()

    def allow(self, peer: str) -> bool:
        with self.lock:
            cutoff = (now := time.monotonic()) - 60
            if peer not in self.windows and len(self.windows) >= 10000:
                self.windows = {k: q for k, q in self.windows.items() if q[-1] > cutoff}
                if len(self.windows) >= 10000:
                    return False
            window = self.windows.setdefault(peer, deque())
            while window and window[0] <= cutoff:
                window.popleft()
            if len(window) >= self.rpm:
                return False
            window.append(now)
            return True


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize once per worker and close provider connection pools on shutdown."""
    stack = ExitStack()
    try:
        settings = Settings()
        if not settings.groq_api_key or not settings.groq_api_key.get_secret_value().strip():
            raise ValueError("Missing Groq key")
        chunks = read_corpus(settings.kb, settings.embed_model)
        db = cloud(settings)
        stack.callback(db.close)
        client = Groq(api_key=settings.groq_api_key.get_secret_value(),
                      timeout=settings.timeout, max_retries=0)
        stack.callback(client.close)
        encoder = Encoder(settings)
        stack.callback(encoder.close)
        app.state.chat = Chat(Index(settings, db, encoder, chunks), client)
        app.state.limiter = Limiter(settings.rpm)
    except Exception as exc:
        stack.close()
        raise RuntimeError(f"Check configuration, corpus and embedding model ({type(exc).__name__})") from None
    with stack:
        yield


app = FastAPI(title="AskAbhi", lifespan=lifespan)
# Explicit browser origins only. Same-origin Swagger works without configuration.
origins = os.getenv("CORS_ORIGINS", dotenv_values(".env").get("CORS_ORIGINS") or "")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip().rstrip("/") for origin in origins.split(",") if origin.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
slots = BoundedSemaphore(8)


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Avoid echoing sensitive submitted values in validation errors.
    return JSONResponse({"detail": "Invalid request"}, status_code=422)


@app.get("/", include_in_schema=False)
async def home() -> FileResponse:
    """Serve the chat page on the same origin as the API."""
    return FileResponse(Path(__file__).with_name("index.html"), media_type="text/html",
                        headers={"Cache-Control": "no-store"})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/chat", response_model=Response)
def chat(body: Question, request: Request) -> Response:
    state = request.app.state
    if not state.limiter.allow(request.client.host if request.client else "unknown"):
        raise HTTPException(429, "Rate limit exceeded")
    if not slots.acquire(blocking=False):
        raise HTTPException(503, "Busy, try again later")
    try:
        result = state.chat.answer(body.question, body.previous)
        log.info("Chat status=%s", result.status)
        return result
    except QuotaExceeded:
        raise HTTPException(429, "Generation quota temporarily exhausted") from None
    except (APITimeoutError, httpx.TimeoutException, TimeoutError):
        raise HTTPException(504, "Provider timeout") from None
    except Exception as exc:
        log.error("Chat failure type=%s", type(exc).__name__)
        raise HTTPException(503, "Service unavailable") from None
    finally:
        slots.release()
