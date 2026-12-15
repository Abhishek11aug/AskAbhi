import json
from contextlib import closing

import httpx
import pytest
from qdrant_client import QdrantClient

from askabhi.documents import Chunk
from askabhi.index import Encoder, Index
from askabhi.schema import Settings


@pytest.fixture
def config():
    return Settings(_env_file=None, cloudflare_account_id="a" * 32, cloudflare_api_token="test",
                    qdrant_url="https://example.org", qdrant_api_key="test",
                    embed_model="@cf/baai/bge-m3", collection="test")


def test_embedding_and_search(config):
    calls = []

    def handler(request):
        assert request.url.path.endswith("/ai/v1/embeddings")
        assert request.headers["Authorization"] == "Bearer test"
        body = json.loads(request.content)
        assert body["model"] == "@cf/baai/bge-m3"
        calls.append(body["input"])
        return httpx.Response(200, json={"data": [
            {"index": i, "embedding": [float(i + 1)] + [0.] * 1023}
            for i in reversed(range(len(body["input"])))
        ]})

    with closing(Encoder(config, transport=httpx.MockTransport(handler))) as encoder:
        result = encoder.encode(["one", "two"] * 5)
        assert [v[0] for v in result] == list(range(1, 9)) + [1, 2]
        db = QdrantClient(":memory:")
        chunk = Chunk(file="education.md", title="Education", heading="University",
                      text="Studied at DTU.", model=config.embed_model, part=0)
        index = Index(config, db, encoder, [chunk])
        assert index.sync() == (1, 0)
        assert index.sync() == (0, 0)
        assert index.search("पढ़ाई कहाँ की?") == [chunk]
        assert calls[2:] == [[chunk.passage], ["पढ़ाई कहाँ की? education university"]]
        old = chunk.model_copy(update={"model": "old"})
        with pytest.raises(ValueError, match="separate collection"):
            Index(config, db, encoder, [old]).sync()
        assert db.count("test").count == 1
        db.close()


@pytest.mark.parametrize("status,data", [
    (403, []), (429, []), (200, []), (200, [{"index": 0, "embedding": [1.]}]),
    (200, [{"index": 1, "embedding": [1.] * 1024}]),
    (200, [{"index": 0, "embedding": [0.] * 1024}]),
])
def test_fail_closed(config, status, data):
    transport = httpx.MockTransport(lambda req: httpx.Response(status, json={"data": data}))
    with closing(Encoder(config, transport=transport)) as encoder:
        with pytest.raises((RuntimeError, ValueError)):
            encoder.encode(["question"])
