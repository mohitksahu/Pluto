"""One disposable process per CPU model. Only JSON protocol messages go to stdout."""
import base64
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback


def image(data):
    from PIL import Image
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")


def gemma():
    import torch
    from safetensors.torch import load_file
    from transformers import EmbeddingGemma2Config, EmbeddingGemma2Model, EmbeddingGemma2Processor

    root = Path(os.environ.get("GEMMA_MODEL_DIR", "~/.ollama")).expanduser() / "models"
    model, tag = os.environ.get("OLLAMA_EMBEDDING_MODEL", "embeddinggemma-2:740m-bf16").split(":")
    manifest = root / "manifests/registry.ollama.ai/library" / model / tag
    weights = {}
    with tempfile.TemporaryDirectory() as folder:
        for layer in json.loads(manifest.read_text())["layers"]:
            blob = root / "blobs" / layer["digest"].replace(":", "-")
            if layer["mediaType"].endswith(".tensor"):
                weights.update(load_file(blob))
            elif layer["mediaType"].endswith(".json"):
                name = Path(layer["name"]).name
                (Path(folder) / name).symlink_to(blob.resolve())
        config = EmbeddingGemma2Config.from_pretrained(folder, local_files_only=True)
        processor = EmbeddingGemma2Processor.from_pretrained(folder, local_files_only=True)
    if not weights or any(t.dtype != torch.bfloat16 for t in weights.values()):
        raise ValueError("Expected BF16 EmbeddingGemma 2 tensors")
    model, info = EmbeddingGemma2Model.from_pretrained(
        None, config=config, state_dict=weights, dtype=torch.bfloat16, output_loading_info=True)
    if any(info.get(k) for k in ("missing_keys", "unexpected_keys", "mismatched_keys")):
        raise ValueError(f"Incompatible Ollama tensors: {str(info)[:400]}")
    # AVX2 CPUs emulate BF16 matrix products very slowly. Keep the mapped BF16
    # weights and widen only the current linear operation, then round back.
    if not Path("/proc/cpuinfo").exists() or "avx512_bf16" not in Path("/proc/cpuinfo").read_text():
        class CpuLinear(torch.nn.Linear):
            def forward(self, x):
                bias = None if self.bias is None else self.bias.float()
                return torch.nn.functional.linear(x.float(), self.weight.float(), bias).to(x.dtype)

        for layer in list(model.modules()):
            for key, child in list(layer.named_children()):
                if type(child) is torch.nn.Linear:
                    with torch.device("meta"):
                        linear = CpuLinear(child.in_features, child.out_features, child.bias is not None)
                    linear.weight, linear.bias = child.weight, child.bias
                    setattr(layer, key, linear)
    model.eval()

    @torch.inference_mode()
    def encode(items):
        args = {}
        texts = items
        if isinstance(items[0], dict):
            item, = items
            if "image" in item:
                args["images"] = [image(item["image"])]
                texts = [item["text"] + processor.image_token]
            else:
                import wave
                import numpy as np
                with wave.open(io.BytesIO(base64.b64decode(item["audio"]))) as wav:
                    pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
                args["audio"] = [pcm.astype("float32") / 32768]
                texts = [item["text"] + processor.audio_token]
        batch = processor(text=texts, padding=True, return_tensors="pt", **args)
        output = model(**batch.to(dtype=torch.bfloat16))
        mask = batch.attention_mask.unsqueeze(-1)
        pooled = (output.last_hidden_state.float() * mask).sum(1) / mask.sum(1)
        return pooled.tolist()
    return encode


def whisper():
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=3)

    def transcribe(path):
        segments, info = model.transcribe(path, beam_size=5, vad_filter=True)
        return {"text": " ".join(x.text for x in segments).strip(), "duration": info.duration}
    return transcribe


def clip(kind):
    from fastembed import ImageEmbedding, TextEmbedding
    import numpy as np
    factory = ImageEmbedding if kind == "vision" else TextEmbedding
    model = factory(model_name="Qdrant/clip-ViT-B-32-" + kind, threads=2,
                    cache_dir=os.environ.get("HF_HUB_CACHE"), providers=["CPUExecutionProvider"])

    def encode(items):
        inputs = [image(x) for x in items] if kind == "vision" else items
        return np.stack(list(model.embed(inputs))).tolist()
    return encode


def reply(**kwargs):
    print(json.dumps(kwargs, allow_nan=False), file=sys.__stdout__, flush=True)


def main():
    sys.stdout = sys.stderr
    name = sys.argv[1]
    try:
        run = {"gemma": gemma, "whisper": whisper, "clip_vision": lambda: clip("vision"),
               "clip_text": lambda: clip("text")}[name]()
        reply(ready=True)
        for line in sys.stdin:
            reply(result=run(json.loads(line)))
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        reply(error=type(exc).__name__)


if __name__ == "__main__":
    main()
