"""ONNX Runtime adapter: loads the model once and turns texts into vectors.

It runs the ONNX export that the model's authors publish next to the PyTorch
weights (onnx/model.onnx, same pinned commit), and repeats what
sentence-transformers does around it: tokenize, run the model, average the
token vectors (ignoring padding), and scale each result to unit length.
Without PyTorch the process needs far less memory and starts much faster.

Loading:
- The model is loaded lazily, on the first encode, and then kept in memory.
  A lock makes sure two threads arriving together still load it only once.
- It is first loaded from the local cache only (no network at all).
- If it is not cached yet and downloads are allowed, the files (~90 MB) are
  downloaded once into the cache folder and reused from then on.
- If downloads are not allowed, a clear error says how to fetch them.
"""

import json
import logging
import os
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from app.modules.ai.embeddings.base import (
    EmbeddingModelUnavailableError,
    EmbeddingOutputError,
)
from app.modules.ai.embeddings.config import EmbeddingModelConfig

logger = logging.getLogger(__name__)

DOWNLOAD_COMMAND = "python -m app.modules.ai.embeddings.download"

MODEL_FILE = "onnx/model.onnx"
TOKENIZER_FILE = "tokenizer.json"
LENGTH_FILE = "sentence_bert_config.json"   # max_seq_length: how many tokens the model reads
POOLING_FILE = "1_Pooling/config.json"      # how token vectors become one vector
MODEL_FILES = (MODEL_FILE, TOKENIZER_FILE, LENGTH_FILE, POOLING_FILE)


class LoadedModel(Protocol):
    """What the embedder needs from a loaded model (tests use a fake)."""

    dimension: int
    max_tokens: int

    def embed(self, texts: list[str]) -> np.ndarray: ...

    def count_tokens(self, text: str) -> int: ...


class OnnxModel:
    def __init__(self, session: Any, tokenizer: Any, counter: Any, max_tokens: int):
        self._session = session
        self._tokenizer = tokenizer   # truncates and pads, for the model
        self._counter = counter       # neither, so long texts can be measured
        self._inputs = {i.name for i in session.get_inputs()}
        self.max_tokens = max_tokens
        self.dimension = int(session.get_outputs()[0].shape[-1])

    def embed(self, texts: list[str]) -> np.ndarray:
        encodings = self._tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in encodings], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask,
                "token_type_ids": np.array([e.type_ids for e in encodings], dtype=np.int64)}
        tokens = self._session.run(None, {k: v for k, v in feed.items() if k in self._inputs})[0]
        weights = mask[:, :, None].astype(np.float32)
        mean = (tokens * weights).sum(axis=1) / np.clip(weights.sum(axis=1), 1e-9, None)
        return mean / np.clip(np.linalg.norm(mean, axis=1, keepdims=True), 1e-12, None)

    def count_tokens(self, text: str) -> int:
        return len(self._counter.encode(text, add_special_tokens=True).ids)


def _model_files(config: EmbeddingModelConfig, local_only: bool) -> dict[str, Path]:
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")  # no usage pings to Hugging Face
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")  # Windows without symlinks: copies are fine
    from huggingface_hub import hf_hub_download

    config.cache_dir.mkdir(parents=True, exist_ok=True)
    return {name: Path(hf_hub_download(config.model_name, name, revision=config.revision,
                                       cache_dir=str(config.cache_dir), local_files_only=local_only))
            for name in MODEL_FILES}


def load_onnx_model(config: EmbeddingModelConfig, local_only: bool) -> OnnxModel:
    import onnxruntime as ort
    from tokenizers import Tokenizer

    files = _model_files(config, local_only)
    pooling = json.loads(files[POOLING_FILE].read_text(encoding="utf-8"))
    if not pooling.get("pooling_mode_mean_tokens"):
        raise EmbeddingModelUnavailableError(f"{config.model_name} does not use mean pooling")
    max_tokens = int(json.loads(files[LENGTH_FILE].read_text(encoding="utf-8"))["max_seq_length"])

    tokenizer = Tokenizer.from_file(str(files[TOKENIZER_FILE]))
    tokenizer.enable_truncation(max_length=max_tokens)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("[PAD]") or 0, pad_token="[PAD]")
    counter = Tokenizer.from_file(str(files[TOKENIZER_FILE]))
    counter.no_truncation()
    counter.no_padding()

    options = ort.SessionOptions()
    options.intra_op_num_threads = config.threads  # 0: let ONNX Runtime choose
    options.inter_op_num_threads = 1
    options.enable_cpu_mem_arena = False  # give memory back after each batch instead of keeping it
    options.log_severity_level = 3        # warnings and below are noise here
    session = ort.InferenceSession(str(files[MODEL_FILE]), sess_options=options,
                                   providers=["CPUExecutionProvider"])
    return OnnxModel(session, tokenizer, counter, max_tokens)


class OnnxEmbedder:
    def __init__(self, config: EmbeddingModelConfig,
                 loader: Callable[[EmbeddingModelConfig, bool], LoadedModel] = load_onnx_model):
        self._config = config
        self._loader = loader  # replaceable in tests
        self._model: LoadedModel | None = None
        self._lock = threading.Lock()

    @property
    def model_version(self) -> str:
        return self._config.model_version

    @property
    def dimension(self) -> int:
        return self._config.dimension

    @property
    def max_tokens(self) -> int:
        return self._get_model().max_tokens

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _get_model(self) -> LoadedModel:
        if self._model is None:
            with self._lock:
                if self._model is None:  # another thread may have loaded it meanwhile
                    self._model = self._load()
        return self._model

    def _load(self) -> LoadedModel:
        c = self._config
        try:
            model = self._loader(c, True)
            logger.info("Embedding model %s loaded from %s", c.model_version, c.cache_dir)
        except EmbeddingModelUnavailableError:
            raise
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

        if model.dimension != c.dimension:
            raise EmbeddingModelUnavailableError(
                f"{c.model_name} produces {model.dimension}-dimensional vectors; "
                f"EMBEDDING_DIMENSION is {c.dimension}"
            )
        return model

    def encode(self, texts: list[str]) -> np.ndarray:
        model = self._get_model()
        size = self._config.batch_size
        batches = [model.embed(texts[start:start + size]) for start in range(0, len(texts), size)]
        vectors = np.asarray(np.concatenate(batches), dtype=np.float32)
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
        return self._get_model().count_tokens(text)
