"""Runtime probes and disposable model workers. No ML framework imports in FastAPI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Timer
import time

import psutil
import requests

from app.config import settings

MIB = 1024 * 1024


def memory():
    host = psutil.virtual_memory().available // MIB
    available = host
    # Docker Desktop reports the VM's memory through /proc, not our container limit.
    root = Path("/sys/fs/cgroup")
    try:
        limit = int((root / "memory.max").read_text())
        current = int((root / "memory.current").read_text())
        stats = dict(line.split() for line in (root / "memory.stat").read_text().splitlines())
        available = min(host, max(0, (limit - current + int(stats.get("inactive_file", 0))) // MIB))
    except (OSError, ValueError):
        pass
    try:
        free = int(subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits", "-i", "0"],
            stderr=subprocess.DEVNULL, timeout=3, text=True).strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        free = None
    return {"host_free_mib": host, "backend_free_mib": available, "gpu_free_mib": free}


class CpuWorker:
    def __init__(self, name):
        python = os.environ.get("GEMMA_PYTHON", sys.executable) if name == "gemma" else sys.executable
        self.child = subprocess.Popen(
            [python, "-u", str(Path(__file__).with_name("cpu_worker.py")), name],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
            env={**os.environ, "CUDA_VISIBLE_DEVICES": "-1", "HF_HUB_DISABLE_PROGRESS_BARS": "1"})
        try:
            if not self._exchange(None).get("ready"):
                raise RuntimeError("Worker failed to initialize")
        except BaseException:
            self.close()
            raise

    def _exchange(self, data):
        # A hung native call must not strand the model queue indefinitely.
        timer = Timer(settings.model_call_timeout, self.child.kill)
        timer.daemon = True
        timer.start()
        try:
            if data is not None:
                self.child.stdin.write(json.dumps(data) + "\n")
                self.child.stdin.flush()
            line = self.child.stdout.readline()
            if not line:
                raise RuntimeError("Model worker exited unexpectedly")
            reply = json.loads(line)
            if "error" in reply:
                raise RuntimeError("Model worker failed: " + reply["error"])
            return reply
        finally:
            timer.cancel()

    def run(self, data):
        return self._exchange(data)["result"]

    def usage(self):
        return {"ram_mib": psutil.Process(self.child.pid).memory_info().rss // MIB, "vram_mib": 0}

    def close(self):
        try:
            self.child.stdin.close()
        except BrokenPipeError:
            pass
        try:
            self.child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.child.kill()
            self.child.wait()
        self.child.stdout.close()


class OllamaWorker:
    def __init__(self, name):
        self.host = settings.ollama_host
        self.model = settings.ollama_model
        self.route = "generate"
        if name == "gemma":
            self.host = settings.ollama_embed_host or self.host
            self.model = settings.ollama_embedding_model
            self.route = "embed"

    def usage(self):
        response = requests.get(self.host + "/api/ps", timeout=(2, 4))
        response.raise_for_status()
        for model in response.json()["models"]:
            if model["name"] == self.model:
                gpu = model.get("size_vram", 0)
                return {"ram_mib": max(0, model["size"] - gpu) // MIB, "vram_mib": gpu // MIB}
        return None

    def close(self):
        if self.usage() is None:
            return
        payload = {"model": self.model, "keep_alive": 0}
        if self.route == "embed":
            payload["input"] = []
        response = requests.post(self.host + "/api/" + self.route, json=payload, timeout=(3, 15))
        response.raise_for_status()
        for _ in range(20):
            if self.usage() is None:
                return
            time.sleep(0.25)
        raise RuntimeError("Ollama has not released its runner")

