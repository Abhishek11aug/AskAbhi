"""Synchronize the local portfolio with a dedicated cloud collection."""
import argparse
import logging
import os
from contextlib import closing
from pathlib import Path

from .documents import read_corpus
from .guards import unsafe


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate locally without credentials")
    args = parser.parse_args()
    if args.check:
        chunks = read_corpus(Path(os.getenv("KB", "knowledge_base")), "preview")
    else:
        from .index import Encoder, Index, cloud
        from .schema import Settings
        config = Settings()
        chunks = read_corpus(config.kb, config.embed_model)
    if any(unsafe(c.passage, document=True) for c in chunks):
        raise ValueError("Unsafe source")
    logging.info("Validated %d files and %d chunks", len({c.file for c in chunks}), len(chunks))
    if not args.check:
        with closing(cloud(config)) as db, closing(Encoder(config)) as encoder:
            index = Index(config, db, encoder, chunks)
            logging.info("Upserted %d, removed %d", *index.sync())


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        main()
    except Exception as exc:
        logging.error("Ingestion failed (%s). Check Markdown, settings and provider access.",
                      type(exc).__name__)
        raise SystemExit(1) from None
