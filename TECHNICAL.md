# AskAbhi technical guide

## Architecture and code walkthrough

The system has two entry points. The ingestion CLI owns writes. The FastAPI application queries the same collection and resolves matches against its own copy of the Markdown. Run both from the same directory with the same model and documents.

```text
knowledge_base/*.md
    | documents.read_corpus -> safety scan -> Encoder.encode
    | Index.sync -> Qdrant Cloud (cosine vectors, payload)
    |
    +-> API startup -> local map of point IDs to trusted passages
                           ^
POST -> validation -> rate limit -> input rules -> query embedding -> Qdrant IDs
                           |                                         |
                           +----------- local passage lookup <-------+
                                                |
                            Groq draft -> exact evidence checks
                                                |
                            Groq fact check -> Response -> JSON
```

| Module | Responsibility |
| --- | --- |
| askabhi/schema.py | Settings loads environment variables and .env, Question validates input and Response enforces the citation invariant |
| askabhi/documents.py | Parses approved UTF-8 Markdown, splits sections and creates deterministic Chunk identities |
| askabhi/ingest.py | Runs local checks or reconciles the remote index |
| askabhi/index.py | Builds the HTTPS Qdrant client, pools HTTPS connections to Cloudflare and implements sync and search |
| askabhi/guards.py | Normalizes input, detects common attacks and private data, chooses fallback language |
| askabhi/chat.py | Builds prompts, validates strict Draft, Citation and Verdict objects and constructs public responses |
| askabhi/api.py | Manages client lifetime, per-peer quotas, concurrency, HTTP errors and liveness |

## Indexing and retrieval

Only top-level files in FILES are eligible. A new document needs an explicit entry and a review. Each file starts with one H1 followed by H2 headings. Empty sections and symlinked files stop ingestion. This small parser assumes the supplied format. Fenced code containing an H2 would need a Markdown parser.

The title and heading accompany every body in the embedding and prompt. Short sections remain intact to keep dates, caveats and metrics together. Bodies longer than 900 characters split at newlines or sentence boundaries, then spaces, then a hard limit. Unlike overlapping windows, this avoids spending retrieval slots on near duplicates. A long claim can still span chunks. Character limits approximate token counts and the encoder may truncate unusually dense passages.

A SHA-256 digest covers file, title, heading, part number, exact body and model name. A versioned UUID derived from that digest is the Qdrant ID. The payload also records the digest and an ownership marker. A repeat sync scrolls existing IDs in pages of 128, embeds only missing points and upserts batches of 32. It prunes obsolete AskAbhi points only after uploads complete. Other ownership markers are preserved. An empty snapshot fails before deletion. A partially missing directory looks like intentional removals, so check the file count before syncing.

The process is idempotent with one writer. It is not a transaction. Interrupted runs may leave extra points until a retry. A separate collection and alias swap could make releases atomic at the cost of more storage and lifecycle management. A running API holds the startup snapshot, so restart after changes. Stop serving before removing sensitive material and verify deletion separately.

Cloudflare Workers AI receives unprefixed BGE-M3 inputs at /ai/v1/embeddings. A small bilingual vocabulary adds English topic terms to selected Hindi and Hinglish retrieval queries. The original question goes to Groq unchanged. Each embedding request carries up to eight inputs. The client orders results by their index, validates all 1,024 coordinates and rejects missing or zero vectors. The trade-off for lower application RAM is an extra network dependency and sharing questions and indexed text with Cloudflare. Qdrant applies a cosine threshold and returns up to TOP_K neighbors. Only IDs found in the local map can supply text. This prevents modified remote payloads from introducing new instructions or forged filenames. The API still trusts the ranking. A stale collection can reduce recall. A reranker or hybrid search may improve matching for acronyms and transliterated Hindi, at the cost of extra tuning.

## Request and safety decisions

1. FastAPI validates the question. A rolling 60-second limit uses the peer address, with a bounded map and a lock. Eight slots bound simultaneous chat requests. A synchronous route runs blocking SDK work in the worker pool. A shared HTTPX client permits up to eight concurrent embedding connections.
2. Unicode normalization, case folding and removal of invisible formatting characters precede pattern checks. Common injection attempts, private requests and some clearly unrelated questions return local responses before retrieval. Other scope decisions use the draft model. With zero hits Groq receives an empty passage set so it can distinguish unrelated questions from missing portfolio facts. No answer can pass without evidence.
3. Retrieved passages are screened again. JSON data is separate from system instructions. Devanagari and common Romanized Hindi words guide the requested language. Evidence stays in its original language. The generator must preserve dates, historic status, reported outcomes and uncertainty.
4. Each citation must identify a retrieved passage and quote an exact substring. The server builds unique file and heading pairs from local metadata. It rejects ungrounded numeric tokens and profile URLs, markup, private output and model-generated citation markers. A second Groq call evaluates the question, answer and quoted text for relevance and entailment. Invalid JSON, missing evidence or a negative verdict produce insufficient_context. Failed validation never exposes the raw completion.
5. Application logs record outcomes and exception classes. Avoid debug logging of SDK requests and HTTP query strings. The health endpoint checks process liveness only. Provider calls have independent timeouts and Groq retries are disabled. Total latency can include a Qdrant call, two Groq calls and a Cloudflare call. SDK-wrapped failures can surface as 503.

An extractive-only system could avoid paraphrase errors but would leave English passages untranslated. The chosen verifier adds latency and cost. It uses a separate prompt on the same model, so correlated errors remain possible. Exact quotes establish provenance but cannot prove that a paraphrase follows logically. Pattern matching also misses novel attacks and can reject benign questions. Only put public facts in the approved files. Review remains necessary even when local checks pass.

## Configuration and evaluation

| Setting | Default | Effect |
| --- | --- | --- |
| KB / COLLECTION | knowledge_base / askabhi_bge_m3 | Local root and dedicated remote collection |
| EMBED_MODEL | @cf/baai/bge-m3 | Workers AI model used at both write and query time |
| CHAT_MODEL | openai/gpt-oss-120b | Groq model supporting JSON object responses |
| MIN_SCORE / TOP_K | 0.45 / 5 | Minimum cosine similarity and maximum passages, up to 12 |
| MAX_TOKENS | 1536 | Output budget per generation including quotes |
| TIMEOUT | 30 | Provider timeout in seconds per operation |
| RPM | 20 | Requests per peer per process in a rolling minute |

Use single-worker execution for a shared local quota. Multiple workers duplicate connection pools and quotas. A shared limiter would be needed for a global limit. Proxy address handling must reflect trusted forwarding infrastructure.

Offline tests cover parsing, local Qdrant reconciliation, failed uploads, stale IDs, threshold behavior, API validation, quota concurrency, malformed model output, invented references and adversarial prompts. Synthetic vectors and mock completions isolate logic from provider variability. The opt-in live test checks education retrieval in all three languages. For tuning, label a set of real questions with expected headings and include unknown facts, e.g. favorite planet. Measure how often the expected section appears in the retrieved set and how often unsupported answers escape. Lower the threshold or raise TOP_K when relevant sections are missing. Increase the threshold when unrelated passages dominate. Check the impact separately for each language before adopting a change.

## Overview questions

Broad introduction, project, education, skill and experience requests use screened sections from the matching local Markdown file. This avoids relying on cross-language similarity to list an entire topic. The usual evidence and verification checks apply. If generation fails or returns insufficient context, a known overview can show complete English source sentences with a localized introduction. Specific questions continue through vector retrieval.

## One-turn context

The browser holds a single answered question and reply in memory, cleared on reset or reload. The API screens prior content before resolving follow-ups. The next request can send this context to Groq and include a bounded excerpt in the Cloudflare search query. Prior replies cannot serve as evidence. For repeated follow-ups, references can select matching local sections. Unknown references are ignored. The server keeps no shared conversation history.

## Provider limits

When Groq throttles a model, the worker observes its Retry-After delay and can use FALLBACK_MODEL (openai/gpt-oss-20b) for generation or verification. If both models are throttled, matched local overviews and named heading lookups can return screened original text. Other requests receive HTTP 429. Quotas and cooldowns depend on provider availability and account limits.
