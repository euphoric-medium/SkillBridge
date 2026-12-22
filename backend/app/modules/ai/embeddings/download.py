"""Download the embedding model weights into the local cache, once.

Run from backend/:   python -m app.modules.ai.embeddings.download

Safe to run again: if the pinned revision is already cached, nothing is
downloaded. Useful before going offline or with EMBEDDING_ALLOW_DOWNLOAD=false.
"""

import logging
import sys
from dataclasses import replace

from app.modules.ai.embeddings.base import EmbeddingModelUnavailableError
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.sentence_transformer import SentenceTransformerEmbedder


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for noisy in ("httpx", "httpx2", "huggingface_hub"):
        logging.getLogger(noisy).setLevel(logging.WARNING)  # one line per HTTP request otherwise
    config = replace(EmbeddingModelConfig.from_settings(), allow_download=True)  # explicit request
    embedder = SentenceTransformerEmbedder(config)
    try:
        dimension = embedder.encode(["Python developer with SQL experience"]).shape[1]
    except EmbeddingModelUnavailableError as error:
        print(f"Failed: {error}")
        return 1
    print(f"Ready: {config.model_version} ({dimension} dimensions), cached in {config.cache_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
