"""Local model adapters. Never send text to public embedding or grammar APIs."""

import base64
import logging
import os
import sys
import threading
from functools import lru_cache
from pathlib import Path

import httpx

log = logging.getLogger("uvicorn.error")
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
_lock = threading.Lock()


@lru_cache(maxsize=1)
def encoder():
    if path := os.getenv("MINILM_PATH"):
        from .compact import CompactEncoder

        return CompactEncoder(path)
    # The optional local bundle uses the same pinned export as Render.
    bundle = Path(sys.prefix) / "rolevellum" / "minilm"
    if (bundle / "model_quint8_avx2.onnx").is_file() and (
        bundle / "tokenizer.json"
    ).is_file():
        from .compact import CompactEncoder

        try:
            return CompactEncoder(bundle)
        except Exception as exc:  # noqa: BLE001 - native runtime exceptions vary by platform
            log.warning(
                "Local ONNX load failed (%s), trying PyTorch", type(exc).__name__
            )
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(2)
    return SentenceTransformer(MODEL, device="cpu", local_files_only=True)


def encode(lines):
    if not lines or os.getenv("MINILM_ENABLED", "1") == "0":
        return None
    try:
        with _lock:
            return encoder().encode(
                lines, normalize_embeddings=True, batch_size=16, show_progress_bar=False
            )
    except (ImportError, OSError, RuntimeError, ValueError, TypeError) as err:
        log.warning("MiniLM unavailable: %s", type(err).__name__)
        return None


def index(data):
    texts = [b["section"] + " " + b["text"] for b in data["blocks"]]
    vectors = encode(texts + data["requirements"])
    if vectors is not None:
        data["dense"] = base64.b64encode(vectors.astype("<f4").tobytes()).decode(
            "ascii"
        )
        data["embedding_model"] = MODEL
    else:
        data.setdefault("warnings", []).append(
            "MiniLM unavailable. Used keyword retrieval only."
        )


def similarity(data):
    if not data.get("dense"):
        return None
    import numpy as np

    matrix = np.frombuffer(base64.b64decode(data["dense"]), dtype="<f4").reshape(
        -1, 384
    )
    n = len(data["blocks"])
    return matrix[n:] @ matrix[:n].T


def validate(pairs):
    """A similarity veto only. Python must independently verify every change."""
    if not pairs:
        return set()
    matrix = encode([line for pair in pairs.values() for line in pair])
    if matrix is None:
        return set()
    scores = (matrix[::2] * matrix[1::2]).sum(axis=1)
    return {key for key, score in zip(pairs, scores) if score >= 0.80}


def grammar(data):
    lines = [
        (b["idx"], b["current"])
        for b in data["blocks"]
        if b["kind"] in {"bullet", "paragraph"} and b["current"]
    ]
    url = os.getenv("LANGUAGETOOL_URL", "http://127.0.0.1:8081")
    if not url or not lines:
        return
    flags = []
    try:
        with httpx.Client(
            timeout=httpx.Timeout(8, connect=0.5), trust_env=False
        ) as client:
            # Split on paragraph boundaries and map Java UTF-16 offsets back to source IDs.
            chunks = []
            for idx, text in lines:
                if not chunks or len(chunks[-1][0]) + len(text) + 2 > 12000:
                    chunks.append(["", []])
                chunk = chunks[-1]
                if chunk[0]:
                    chunk[0] += "\n\n"
                chunk[1].append((len(chunk[0].encode("utf-16-le")) // 2, idx))
                chunk[0] += text
            for text, spans in chunks:
                res = client.post(
                    url.rstrip("/") + "/v2/check",
                    data={
                        "text": text,
                        "language": "en-US",
                        "disabledRules": "UPPERCASE_SENTENCE_START,WHITESPACE_RULE",
                    },
                )
                res.raise_for_status()
                raw = text.encode("utf-16-le")
                for match in res.json()["matches"]:
                    start = match["offset"]
                    idx = next(i for offset, i in reversed(spans) if offset <= start)
                    phrase = raw[start * 2 : (start + match["length"]) * 2].decode(
                        "utf-16-le"
                    )
                    if not phrase.strip() or len(phrase) > 100:
                        continue
                    flags.append(
                        {"id": idx, "phrase": phrase, "message": match["message"][:250]}
                    )
        data["language_flags"] = flags[:50]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, StopIteration):
        data.pop("language_flags", None)
        log.warning("LanguageTool unavailable, using local patterns")
