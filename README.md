# AskAbhi

AskAbhi answers English, Hindi and Hinglish questions about Abhishek Goyal from a local Markdown portfolio. FastAPI serves the API, Cloudflare Workers AI generates multilingual BGE-M3 embeddings, Qdrant Cloud stores vectors and Groq generates and checks answers. Python 3.12 is the tested interpreter.

## Chat interface

Open http://127.0.0.1:8000/ after starting the server. Press Enter to send and Shift+Enter for a new line. New chat clears the browser view and its one-turn memory. The previous answered exchange, including its hidden source references, stays in page memory and is submitted with the next question. Reloading clears it. The page shows only questions and answers. Each request is independent and the JSON API retains source metadata.

## Render

The render.yaml Blueprint uses one free Docker web service in Singapore. Connect this repository at https://dashboard.render.com/blueprint/new and supply the five provider settings marked sync false. Use a read-only Qdrant key for serving if available. Never add a Render management token to the service. The image contains the approved Markdown and serves both the UI and API. The collection must already be indexed. After editing the portfolio, synchronize the collection and push the updated source files. Free services can sleep after inactivity.

## Local setup in PowerShell

Run from the project directory. Skip virtual environment creation if using the existing installation.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
& $py -m askabhi.ingest --check
& $py -m pytest -q
```

The check and offline tests need no credentials or model downloads. The check reads the default knowledge_base folder or the shell's KB variable. Set that variable explicitly when previewing a custom path.

## Connect the providers

1. Edit the local `.env`. Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN using the [Workers AI token guide](https://developers.cloudflare.com/workers-ai/get-started/rest-api/). Set GROQ_API_KEY, QDRANT_URL (the cluster HTTPS endpoint) and QDRANT_API_KEY. Use a dedicated collection. Keep secrets out of Markdown, source control and Postman. The application ignores APIKey.txt and LLM.py.
2. Review the 12 portfolio documents, especially employer metrics and architecture, before cloud ingestion. Exclude anything you do not want visitors to see. The allowlist in askabhi/documents.py excludes README.md, OWNER_REVIEW.md, subdirectories and unlisted files. Removing an allowed file from the directory removes its indexed points on the next successful sync.
3. Run the following in the same shell. Cloudflare receives approved passages during indexing and the screened question during retrieval. Use COLLECTION=askabhi_bge_m3 for the new index. Leave the old E5 collection separate. The sync writes passage text and metadata to Qdrant. A chat sends the question and retrieved evidence to Groq.

```powershell
& $py -m askabhi.ingest
& $py -m uvicorn askabhi.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Use one ingestion process at a time. After edits, sync and restart the API to refresh its trusted local snapshot. Keep the Markdown available to both processes. If changing the embedding model, use a fresh COLLECTION, re-index and tune MIN_SCORE. The defaults in .env.example are starting values. See [Technical guide](TECHNICAL.md) for the settings and trade-offs.

## Try it

Import [AskAbhi.postman_collection.json](AskAbhi.postman_collection.json) into Postman, or run in a second PowerShell window. The collection has nine requests and checks expected responses. Interactive API docs are at http://127.0.0.1:8000/docs.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/chat -Method Post -ContentType 'application/json' -Body '{"question":"Abhishek ne kahan padhai ki?"}'
```

GET /health returns `{"status":"ok"}` after startup. This is a liveness check and makes no provider calls.

POST /api/v1/chat requires a question field, containing 1–500 characters after trimming. An optional previous object contains the last question and answer. An illustrative response to an English education question follows.

```json
{
  "status": "answered",
  "answer": "Abhishek studied at Delhi Technological University.",
  "sources": [
    {"file": "education.md", "heading": "Delhi Technological University (DTU)"}
  ]
}
```

| HTTP 200 status | Meaning |
| --- | --- |
| answered | Answer passed evidence checks and includes one or more sources |
| out_of_scope | Question falls outside the portfolio |
| insufficient_context | Evidence is missing or generation failed validation |
| restricted | Unsafe question or output |

All three fallback statuses return a localized answer and an empty sources list. HTTP errors use a separate detail field. Expect 422 for invalid input, 429 for excessive requests, 503 for overload or provider errors and 504 for recognized timeouts.

## Optional live test

After configuring and indexing the reviewed corpus, run the following. This starts the app in-process and makes real provider calls that may incur charges. The test expects the supplied education document.

```powershell
$env:ASKABHI_LIVE = "1"
try { & $py -m pytest tests/test_live.py -q } finally { Remove-Item Env:ASKABHI_LIVE }
```

If startup fails, check credentials, Workers AI permissions and the Markdown structure. For 503 responses check cluster connectivity, collection dimensions, provider quotas and model availability. For repeated insufficient_context responses check that the server and ingestion share the same files and model, then evaluate thresholds with the three live questions.

## Docker and Hugging Face Spaces

The image serves port 7860 by default and honors PORT. Embeddings run remotely. Set the same EMBED_MODEL and COLLECTION during indexing and serving. The default browser origins for the deployment script are localhost on ports 3000 and 5173. Set CORS_ORIGINS to a comma-separated list of exact frontend origins in Space Variables. CORS does not authenticate API clients.

For local Docker testing run `docker build -t askabhi .` and `docker run --rm --env-file .env -p 127.0.0.1:7860:7860 askabhi`.

New CPU Basic Docker Spaces require an eligible subscription. See the [Hugging Face eligibility guide](https://huggingface.co/docs/huggingface_hub/main/en/guides/manage-spaces). The following one-time publishing command creates a public repository containing the backend and all 12 portfolio files. It refuses to overwrite an existing Space. Use a collection-scoped read-only Qdrant key for serving when possible. Keep write access for ingestion locally.

```powershell
.\.venv\Scripts\python.exe -m pip install huggingface-hub
.\.venv\Scripts\hf.exe auth login
.\.venv\Scripts\python.exe deploy_space.py
# Only on an eligible account, after reviewing public content
.\.venv\Scripts\python.exe deploy_space.py --publish
```

The script uses Space Secrets for the Cloudflare account ID and token, Groq key, Qdrant key and cluster URL. SPACE.md becomes the remote README. After source changes, update the remote Markdown and sync Qdrant locally. The container never runs write ingestion at startup.
