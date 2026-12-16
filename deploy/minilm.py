"""Fetch a pinned, checksum-verified MiniLM ONNX export during image build."""
import hashlib
import time
from pathlib import Path

import httpx

BASE = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
FILES = {
    "onnx/model_quint8_avx2.onnx": "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}


def download():
    folder=Path("minilm")
    folder.mkdir(exist_ok=True)
    for filename, checksum in FILES.items():
        for attempt in range(3):
            try:
                response=httpx.get(BASE+filename,follow_redirects=True,timeout=90)
                response.raise_for_status()
                if hashlib.sha256(response.content).hexdigest()!=checksum:
                    raise ValueError("Model file checksum mismatch")
                (folder / Path(filename).name).write_bytes(response.content)
                break
            except httpx.HTTPError:
                if attempt==2:
                    raise
                time.sleep(2)


if __name__=="__main__":
    download()
