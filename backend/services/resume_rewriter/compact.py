"""Single-threaded quantized MiniLM with attention-mask mean pooling."""

from pathlib import Path


class CompactEncoder:
    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(folder)
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        config = ort.SessionOptions()
        config.intra_op_num_threads = 1
        config.inter_op_num_threads = 1
        config.enable_cpu_mem_arena = False
        config.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(root / "model_quint8_avx2.onnx"),
            sess_options=config,
            providers=["CPUExecutionProvider"],
        )
        self.inputs = {i.name for i in self.session.get_inputs()}

    def encode(self, lines, **kwargs):
        import numpy as np

        output = np.empty((len(lines), 384), dtype=np.float32)
        for start in range(0, len(lines), 4):
            batch = self.tokenizer.encode_batch(lines[start : start + 4])
            arrays = {
                "input_ids": np.array([x.ids for x in batch], dtype=np.int64),
                "token_type_ids": np.array([x.type_ids for x in batch], dtype=np.int64),
                "attention_mask": np.array(
                    [x.attention_mask for x in batch], dtype=np.int64
                ),
            }
            hidden = self.session.run(
                None, {name: arrays[name] for name in self.inputs}
            )[0]
            mask = arrays["attention_mask"][:, :, None].astype(np.float32)
            summed = (hidden * mask).sum(axis=1)
            output[start : start + len(batch)] = summed / np.maximum(
                np.linalg.norm(summed, axis=1, keepdims=True), 1e-9
            )
        return output
