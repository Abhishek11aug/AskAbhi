"""Cloudflare Workers AI embeddings and Qdrant synchronization."""
import re

import httpx
from pydantic import BaseModel, Field, FiniteFloat
from qdrant_client import QdrantClient, models

from .documents import Chunk
from .schema import Settings


def cloud(settings: Settings) -> QdrantClient:
    if settings.qdrant_url.scheme != "https" or settings.qdrant_url.username or settings.qdrant_url.password:
        raise ValueError("Qdrant Cloud requires HTTPS")
    return QdrantClient(url=str(settings.qdrant_url), port=443,
                        api_key=settings.qdrant_api_key.get_secret_value(),
                        timeout=settings.timeout, check_compatibility=False)


class Vector(BaseModel):
    index: int = Field(ge=0, strict=True)
    embedding: list[FiniteFloat] = Field(min_length=1)


class Embeddings(BaseModel):
    data: list[Vector]


class Encoder:
    """Use a shared, bounded HTTP pool for Cloudflare's embeddings endpoint."""

    def __init__(self, config: Settings, *, transport: httpx.BaseTransport | None = None):
        account = config.cloudflare_account_id.strip()
        token = config.cloudflare_api_token
        if not re.fullmatch("[0-9a-fA-F]{32}", account) or not token or not token.get_secret_value().strip():
            raise ValueError("Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN")
        self.model = config.embed_model
        self.url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/embeddings"
        self.client = httpx.Client(
            headers={"Authorization": "Bearer " + token.get_secret_value().strip()},
            timeout=config.timeout, limits=httpx.Limits(max_connections=8), transport=transport,
        )

    def close(self) -> None:
        self.client.close()

    def encode(self, texts: list[str]) -> list[list[float]]:
        """Use identical unprefixed inputs for BGE queries and documents."""
        vectors = []
        for start in range(0, len(texts), 8):
            batch = texts[start:start + 8]
            response = self.client.post(self.url, json={"model": self.model, "input": batch})
            if not response.is_success:
                raise RuntimeError(f"Cloudflare HTTP {response.status_code}")
            rows = Embeddings.model_validate_json(response.content).data
            # Align by index before binding vector IDs to their source documents.
            rows.sort(key=lambda row: row.index)
            if [row.index for row in rows] != list(range(len(batch))):
                raise ValueError("Incomplete embedding batch")
            for row in rows:
                if self.model == "@cf/baai/bge-m3" and len(row.embedding) != 1024:
                    raise ValueError("Unexpected BGE-M3 vector length")
                if not any(row.embedding):
                    raise ValueError("Zero embedding")
                vectors.append(row.embedding)
        return vectors


class Index:
    """Only points matching the local Markdown snapshot may enter a prompt."""

    def __init__(self, config: Settings, db: QdrantClient, encoder: Encoder, chunks: list[Chunk]):
        self.config, self.db, self.encoder = config, db, encoder
        self.name = config.collection
        self.chunks = {c.point_id: c for c in chunks}

    def sync(self) -> tuple[int, int]:
        """Reconcile a dedicated collection. Run with a single ingestion writer."""
        if not self.chunks:
            raise ValueError("Empty snapshot")
        existing = set()
        if self.db.collection_exists(self.name):
            offset = None
            while True:
                points, offset = self.db.scroll(self.name, offset=offset, limit=128,
                                                with_payload=["owner", "model"], with_vectors=False)
                for point in points:
                    payload = point.payload or {}
                    if payload.get("owner") == "askabhi":
                        if payload.get("model") != next(iter(self.chunks.values())).model:
                            raise ValueError("Use a separate collection for each embedding model")
                        existing.add(point.id)
                if offset is None:
                    break
        pending = sorted(self.chunks.keys() - existing)
        stale = list(existing - self.chunks.keys())
        for start in range(0, len(pending), 32):
            ids = pending[start:start + 32]
            vectors = self.encoder.encode([self.chunks[i].passage for i in ids])
            if start == 0 and not self.db.collection_exists(self.name):
                self.db.create_collection(self.name, vectors_config=models.VectorParams(
                    size=len(vectors[0]), distance=models.Distance.COSINE))
            points = [models.PointStruct(id=i, vector=v, payload={
                "owner": "askabhi", **self.chunks[i].model_dump(), "sha256": self.chunks[i].digest
            }) for i, v in zip(ids, vectors, strict=True)]
            self.db.upsert(self.name, points=points, wait=True)
        # A failed embed or upload must never cause deletion of the old version.
        if stale:
            self.db.delete(self.name, points_selector=models.PointIdsList(points=stale), wait=True)
        return len(pending), len(stale)

    def search(self, question: str) -> list[Chunk]:
        return self.search_many([question])

    def search_many(self, queries: list[str]) -> list[Chunk]:
        """Batch the embeddings and interleave ranked hits without exceeding top_k."""
        unique = list(dict.fromkeys(queries))[:self.config.top_k]
        vectors = self.encoder.encode(unique)
        requests = [models.QueryRequest(
            query=v, limit=self.config.top_k, score_threshold=self.config.min_score,
            with_payload=False,
        ) for v in vectors]
        results = self.db.query_batch_points(self.name, requests=requests)
        selected: dict[str, Chunk] = {}
        # Give each requested topic a chance before taking second-ranked hits.
        for rank in range(self.config.top_k):
            for result in results:
                if rank >= len(result.points):
                    continue
                key = result.points[rank].id
                if key in self.chunks:
                    selected[key] = self.chunks[key]
                if len(selected) == self.config.top_k:
                    return list(selected.values())
        return list(selected.values())
