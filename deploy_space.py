"""Create a new public AskAbhi Docker Space with an explicit upload manifest."""
import argparse
import os
from pathlib import Path

from dotenv import dotenv_values
from huggingface_hub import CommitOperationAdd, HfApi

from askabhi.documents import FILES, read_corpus
from askabhi.guards import unsafe
from askabhi.schema import Settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Create a public Space")
    args = parser.parse_args()
    config = Settings()
    if not config.groq_api_key or not config.cloudflare_api_token or not config.cloudflare_account_id:
        raise ValueError("Check credentials")
    chunks = read_corpus(Path("knowledge_base"), config.embed_model)
    if any(unsafe(c.passage, document=True) for c in chunks):
        raise ValueError("Unsafe document")
    manifest = {name: name for name in ["Dockerfile", ".dockerignore", "requirements.txt"]}
    manifest["README.md"] = "SPACE.md"
    manifest["askabhi/index.html"] = "askabhi/index.html"
    for module in "__init__ api chat documents guards index ingest schema topics".split():
        name = f"askabhi/{module}.py"
        manifest[name] = name
    for file in sorted(FILES):
        path = "knowledge_base/" + file
        manifest[path] = path
    secrets = {"CLOUDFLARE_ACCOUNT_ID": config.cloudflare_account_id,
               "CLOUDFLARE_API_TOKEN": config.cloudflare_api_token.get_secret_value(),
               "GROQ_API_KEY": config.groq_api_key.get_secret_value(),
               "QDRANT_URL": str(config.qdrant_url),
               "QDRANT_API_KEY": config.qdrant_api_key.get_secret_value()}
    operations = []
    for target, local in manifest.items():
        path = Path(local)
        data = path.read_bytes()
        if path.is_symlink() or any(v.encode() in data for v in secrets.values()):
            raise ValueError("Unsafe file")
        operations.append(CommitOperationAdd(path_in_repo=target, path_or_fileobj=data))
    print(f"Validated {len(operations)} files for public upload", flush=True)
    if not args.publish:
        return

    api = HfApi()
    repo = api.whoami()["name"] + "/askabhi"
    origins = os.environ.get("CORS_ORIGINS") or dotenv_values(".env").get("CORS_ORIGINS")
    variables = {k.upper(): str(getattr(config, k)) for k in (
        "collection", "embed_model", "chat_model", "top_k", "min_score", "max_tokens", "timeout", "rpm")}
    variables["CORS_ORIGINS"] = origins or "http://localhost:3000,http://localhost:5173"
    # Never replace another repository or publish secrets in a commit.
    api.create_repo(repo, repo_type="space", space_sdk="docker", private=False,
                    space_secrets=[dict(key=k, value=v) for k, v in secrets.items()],
                    space_variables=[dict(key=k, value=v) for k, v in variables.items()])
    print("Created https://huggingface.co/spaces/" + repo, flush=True)
    api.create_commit(repo_id=repo, repo_type="space", operations=operations,
                      commit_message="Deploy AskAbhi portfolio API")
    print("Upload complete")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Deployment failed", type(exc).__name__, getattr(getattr(exc, "response", None), "status_code", ""))
        if getattr(getattr(exc, "response", None), "status_code", None) == 402:
            print("Check Docker Space subscription eligibility. No paid upgrade was requested.")
        raise SystemExit(1) from None
