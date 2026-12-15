"""HTTP boundary. Blocking SDK calls run in FastAPI's worker pool."""
import json
import httpx
import logging
import time
from collections import deque
from collections.abc import AsyncIterator
from contextlib import ExitStack, asynccontextmanager
from threading import BoundedSemaphore, Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pathlib import Path
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.concurrency import iterate_in_threadpool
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


def admit(request: Request) -> None:
    peer = request.client.host if request.client else "unknown"
    if not request.app.state.limiter.allow(peer):
        raise HTTPException(429, "Rate limit exceeded")
    if not slots.acquire(blocking=False):
        raise HTTPException(503, "Busy, try again later")


def failure(exc: Exception) -> HTTPException:
    log.error("Chat failure type=%s", type(exc).__name__)
    if isinstance(exc, QuotaExceeded):
        return HTTPException(429, "Generation quota temporarily exhausted")
    if isinstance(exc, (APITimeoutError, httpx.TimeoutException, TimeoutError)):
        return HTTPException(504, "Provider timeout")
    return HTTPException(503, "Service unavailable")


@app.post("/api/v1/chat", response_model=Response)
def chat(body: Question, request: Request) -> Response:
    admit(request)
    try:
        result = request.app.state.chat.answer(body.question, body.previous)
        log.info("Chat status=%s", result.status)
        return result
    except Exception as exc:
        raise failure(exc) from None
    finally:
        slots.release()


def frame(event: str, **data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/api/v1/chat/stream", response_class=StreamingResponse)
async def stream_chat(body: Question, request: Request) -> StreamingResponse:
    """Stream progress and verified text over SSE. Never expose draft JSON."""
    admit(request)

    async def events() -> AsyncIterator[str]:
        try:
            steps = request.app.state.chat.events(body.question, body.previous)
            async for event in iterate_in_threadpool(steps):
                if isinstance(event, str):
                    yield frame("progress", stage=event)
                    continue
                for start in range(0, len(event.answer), 32):
                    yield frame("delta", text=event.answer[start:start + 32])
                yield frame("done", status=event.status, sources=[
                    source.model_dump() for source in event.sources
                ])
                return
        except Exception as exc:
            error = failure(exc)
            yield frame("error", code=error.status_code, detail=error.detail)
        finally:
            slots.release()

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no",
    })
