"""
Model Setup Script for PLUTO
Downloads models from Hugging Face into data/models/
- LLaMA 3.1 8B (Q4_K_M): unsloth/Meta-Llama-3.1-8B-Instruct-GGUF
- CLIP: openai/clip-vit-base-patch32
- Whisper: openai/whisper-base
"""
import os
from pathlib import Path
from huggingface_hub import hf_hub_download

MODEL_DIR = Path(__file__).parent.parent.parent / "data" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODELS = [
    {
        "name": "llama-3.1-8b-q4km",
        "repo_id": "bartowski/Meta-Llama-3.1-8B-Instruct-GGUF",
        "filename": "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf"
    },
    {
        "name": "clip-vit-base-patch32",
        "repo_id": "openai/clip-vit-base-patch32",
        "filename": "pytorch_model.bin"
    },
    {
        "name": "whisper-base",
        "repo_id": "openai/whisper-base",
        "filename": "pytorch_model.bin"
    }
]

def download_model(model):
    print(f"Downloading {model['name']} from {model['repo_id']}...")
    out_path = MODEL_DIR / model['name']
    out_path.mkdir(exist_ok=True)
    file_path = hf_hub_download(
        repo_id=model['repo_id'],
        filename=model['filename'],
        cache_dir=out_path
    )
    print(f"Downloaded to {file_path}")

def main():
    for model in MODELS:
        download_model(model)
    print("All models downloaded.")

if __name__ == "__main__":
    main()
