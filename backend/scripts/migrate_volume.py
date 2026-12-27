"""Offline, read-only import from the previous Pluto Compose layout."""
import hashlib
from pathlib import Path
import subprocess


def manifest(root):
    files = {}
    for path in root.rglob("*"):
        key = path.relative_to(root)
        if path.is_symlink():
            files[key] = ("link", path.readlink())
        elif path.is_dir():
            files[key] = ("dir",)
        elif path.is_file():
            with path.open("rb") as stream:
                files[key] = ("file", hashlib.file_digest(stream, "sha256").digest())
        else:
            raise RuntimeError(f"Unexpected file type at {path}")
    return files


def main():
    data = Path("/data")
    (data / "ollama/vision").mkdir(exist_ok=True)
    pairs = [
        (Path("/old/text"), data / "ollama/text"),
        (Path("/old/vision"), data / "ollama/vision"),
        (Path("/old/vectors"), data / "qdrant/storage"),
        (Path("/old/backend"), data / "backend"),
    ]
    archive = data / "archive/qdrant_storage"
    for source, target in pairs:
        if not source.is_dir() or not any(source.iterdir()):
            raise RuntimeError(f"Missing or empty source: {source}")
        if not target.is_dir() or any(target.iterdir()):
            raise RuntimeError(f"Expected an empty initialized directory: {target}")
    if archive.exists():
        raise RuntimeError(f"Archive already exists: {archive}")

    for source, target in pairs:
        # Preserve relative Hugging Face symlinks and sparse Qdrant files.
        subprocess.run(["cp", "-a", "--sparse=always", f"{source}/.", target], check=True)
        original = manifest(source)
        if manifest(target) != original:
            raise RuntimeError(f"Verification failed: {target}")
        print(f"Verified {len(original)} entries in {target}", flush=True)

    legacy = data / "backend/qdrant_storage"
    if legacy.is_dir():
        archive.parent.mkdir(exist_ok=True)
        legacy.rename(archive)


if __name__ == "__main__":
    main()
