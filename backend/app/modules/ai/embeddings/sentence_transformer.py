"""sentence-transformers adapter: loads the model once and turns texts into vectors.

Loading:
- The model is loaded lazily, on the first encode, and then kept in memory.
  A lock makes sure two threads arriving together still load it only once.
- It is first loaded from the local cache only (no network at all).
- If it is not cached yet and downloads are allowed, the weights (~90 MB) are
  downloaded once into the cache folder and reused from then on.
- If downloads are not allowed, a clear error says how to fetch them.
"""

import logging
import os
import threading
from collections.abc import Callable
from typing import Any

import numpy as np

from app.modules.ai.embeddings.base import (
    EmbeddingModelUnavailableError,
    EmbeddingOutputError,
)
from app.modules.ai.embeddings.config import EmbeddingModelConfig

logger = logging.getLogger(__name__)

DOWNLOAD_COMMAND = "python -m app.modules.ai.embeddings.download"


def load_sentence_transformer(config: EmbeddingModelConfig, local_only: bool) -> Any:
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")  # no usage pings to Hugging Face
    from sentence_transformers import SentenceTransformer  # slow import (torch): only when needed

    config.cache_dir.mkdir(parents=True, exist_ok=True)
    return SentenceTransformer(
        config.model_name,
        revision=config.revision,
        cache_folder=str(config.cache_dir),
        device=config.device,
        local_files_only=local_only,
    )


class SentenceTransformerEmbedder:
    def __init__(self, config: EmbeddingModelConfig,
                 loader: Callable[[EmbeddingModelConfig, bool], Any] = load_sentence_transformer):
        self._config = config
        self._loader = loader  # replaceable in tests
        self._model: Any = None
        self._lock = threading.Lock()

    @property
    def model_version(self) -> str:
        return self._config.model_version

    @property
    def dimension(self) -> int:
        return self._config.dimension

    @property
    def max_tokens(self) -> int:
        return int(self._get_model().max_seq_length)

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _get_model(self) -> Any:
        if self._model is None:
            with self._lock:
                if self._model is None:  # another thread may have loaded it meanwhile
                    self._model = self._load()
        return self._model

    def _load(self) -> Any:
        c = self._config
        try:
            model = self._loader(c, True)
            logger.info("Embedding model %s loaded from %s", c.model_version, c.cache_dir)
        except Exception as cached_error:
            if not c.allow_download:
                raise EmbeddingModelUnavailableError(
                    f"Embedding model {c.model_version} is not in {c.cache_dir} and downloads are "
                    f"disabled (EMBEDDING_ALLOW_DOWNLOAD=false). Run: {DOWNLOAD_COMMAND}"
                ) from cached_error
            logger.warning("Embedding model %s not cached yet: downloading it once (~90 MB) into %s",
                           c.model_version, c.cache_dir)
            try:
                model = self._loader(c, False)
            except Exception as download_error:
                raise EmbeddingModelUnavailableError(
                    f"Could not download embedding model {c.model_version}: {download_error}"
                ) from download_error
            logger.info("Embedding model %s downloaded and loaded", c.model_version)

        actual = model.get_embedding_dimension()
        if actual != c.dimension:
            raise EmbeddingModelUnavailableError(
                f"{c.model_name} produces {actual}-dimensional vectors; "
                f"EMBEDDING_DIMENSION is {c.dimension}"
            )
        return model

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = self._get_model().encode(
            texts,
            batch_size=self._config.batch_size,
            normalize_embeddings=True,  # unit length: comparable across resumes and jobs
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.shape != (len(texts), self.dimension):
            raise EmbeddingOutputError(
                f"Expected shape {(len(texts), self.dimension)}, model returned {vectors.shape}"
            )
        if not np.isfinite(vectors).all():
            raise EmbeddingOutputError("Model returned NaN or infinite values")
        if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-3):
            raise EmbeddingOutputError("Model returned vectors that are not unit length")
        return vectors

    def count_tokens(self, text: str) -> int:
        return len(self._get_model().tokenizer(text, add_special_tokens=True)["input_ids"])
