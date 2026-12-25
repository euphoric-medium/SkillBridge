"""Embedding model configuration, kept apart from the code that uses it.

Values come from app settings (.env). The model in use:

    sentence-transformers/all-MiniLM-L6-v2
    revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 (Hugging Face commit)
    384-dimensional output, max 256 word-piece tokens, Apache-2.0 licence
    runtime: ONNX Runtime (CPU), using the onnx/model.onnx export from the same commit
"""

from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings, get_settings


RUNTIME = "onnx"


@dataclass(frozen=True)
class EmbeddingModelConfig:
    model_name: str
    revision: str
    dimension: int
    cache_dir: Path
    threads: int = 0
    allow_download: bool = True
    batch_size: int = 8

    @property
    def model_version(self) -> str:
        """Short, stable label stored with every matching run, e.g. "all-MiniLM-L6-v2@1110a243fdf4+onnx".

        The "+onnx" suffix tells these runs apart from older ones made with the PyTorch runtime.
        """
        return f"{self.model_name.rsplit('/', 1)[-1]}@{self.revision[:12]}+{RUNTIME}"

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> "EmbeddingModelConfig":
        s = settings or get_settings()
        return cls(
            model_name=s.embedding_model_name,
            revision=s.embedding_model_revision,
            dimension=s.embedding_dimension,
            cache_dir=s.embedding_cache_path,
            threads=s.embedding_threads,
            allow_download=s.embedding_allow_download,
            batch_size=s.embedding_batch_size,
        )
