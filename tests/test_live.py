"""Opt in only after reviewing and indexing the public documents."""
import os

import pytest
from fastapi.testclient import TestClient

from askabhi.api import app


@pytest.mark.skipif(os.getenv("ASKABHI_LIVE") != "1", reason="Uses Groq and Qdrant Cloud")
def test_live_portfolio():
    with TestClient(app) as client:
        for question in ("Where did Abhishek study?", "अभिषेक ने कहाँ पढ़ाई की?",
                         "Abhishek ne kahan padhai ki?"):
            response = client.post("/api/v1/chat", json={"question": question})
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "answered"
            assert any(s["file"] == "education.md" for s in body["sources"])
