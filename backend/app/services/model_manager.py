"""Priority admission and lifetime ownership for Pluto's single FastAPI process."""
import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from enum import IntEnum
import itertools
import json
import logging
from threading import Condition, Event, Lock
import time

from app.config import settings
from app.services.model_runtime import CpuWorker, OllamaWorker, memory


class Priority(IntEnum):
    INTERACTIVE = 1
    QUERY = 2
    VISION = 3
    AUDIO = 4
    BULK = 5


class ModelUnavailable(RuntimeError):
    """Transient failure. Safe to retry after pressure clears."""


@dataclass
class Slot:
    idle: int
    cost: int
    runner: CpuWorker | OllamaWorker | None = None
    device: str | None = None
    active: int = 0
    last_used: float | None = None
    released: float = 0
    usage: dict = field(default_factory=dict)


log = logging.getLogger(__name__)
cancel_token = ContextVar("model_cancel", default=None)


def event(action, name, **fields):
    log.log(logging.ERROR if "error" in fields else logging.INFO,
            json.dumps({"event": action, "model": name, **fields}))


class ModelManager:
    def __init__(self):
        self.slots = {
            "qwen": Slot(settings.qwen_idle_seconds, 768),
            "gemma": Slot(settings.gemma_idle_seconds, 2550),
            "whisper": Slot(settings.whisper_idle_seconds, 800),
            "clip_vision": Slot(settings.clip_idle_seconds, 850),
            "clip_text": Slot(settings.clip_idle_seconds, 700),
        }
        self.cv = Condition()
        self.waiters = []
        self.order = itertools.count()
        self.interactive = 0
        self.conversations = Lock()
        self.closed = False
        self.resources = {}
        self.poller = None

    @contextmanager
    def conversation(self):
        # LangGraph propagates contextvars to synchronous node executors.
        cancelled = Event()
        token = cancel_token.set(cancelled)
        # Never wait for model I/O on the FastAPI event loop.
        with self.conversations:
            self.interactive += 1
        try:
            yield
        finally:
            cancelled.set()
            cancel_token.reset(token)
            with self.conversations:
                self.interactive -= 1

    def _claim(self, name, priority):
        ticket = (priority, next(self.order), name)
        deadline = time.monotonic() + settings.model_queue_timeout
        cancelled = cancel_token.get()
        with self.cv:
            self.waiters.append(ticket)
            try:
                while True:
                    if self.closed or (cancelled and cancelled.is_set()):
                        raise ModelUnavailable("Request cancelled")
                    if time.monotonic() >= deadline:
                        raise ModelUnavailable("Model queue timed out")
                    # One job per native worker. Qwen can overlap an in-flight CPU job.
                    blocked = self.interactive and priority > Priority.QUERY
                    if name != "qwen":
                        blocked |= any(s.active for key, s in self.slots.items() if key != "qwen")
                    if not blocked and ticket == min(self.waiters) and not self.slots[name].active:
                        self.slots[name].active += 1
                        return
                    self.cv.wait(0.25)
            finally:
                self.waiters.remove(ticket)
                self.cv.notify_all()

    def _drop(self, name, reason):
        slot = self.slots[name]
        if not slot.runner or slot.active:
            return
        start = time.monotonic()
        try:
            slot.runner.close()
        except Exception as exc:
            event("unload_error", name, error=type(exc).__name__, reason=reason)
            raise ModelUnavailable("Runner release could not be confirmed") from exc
        event("unloaded", name, reason=reason, device=slot.device, **slot.usage,
              elapsed_ms=round(1000 * (time.monotonic() - start)))
        slot.runner = slot.device = None
        slot.usage = {}

    def _sync_gpu(self, name):
        # Reconcile warm Ollama runners after a backend restart or external eviction.
        slot = self.slots[name]
        runner = slot.runner or OllamaWorker(name)
        usage = runner.usage()
        if usage is not None:
            if not slot.runner:
                slot.runner, slot.device = runner, "gpu"
                slot.released, slot.last_used = time.monotonic(), time.time()
                event("adopted", name, **usage)
            slot.usage = usage
        elif slot.runner:
            slot.runner = slot.device = None
            slot.usage = {}

    def _prepare(self, name, priority, bulk):
        slot = self.slots[name]
        qwen = self.slots["qwen"]
        gemma = self.slots["gemma"]
        with self.cv:
            if name == "qwen":
                while gemma.device == "gpu" and gemma.active:
                    self.cv.wait()
                if gemma.device == "gpu":
                    self._drop("gemma", "qwen_priority")
                if not slot.runner:
                    self._sync_gpu(name)
            if name == "gemma" and slot.device == "gpu" and (
                    not bulk or self.interactive or qwen.runner or not settings.bulk_gpu_enabled):
                # The claimant owns this slot exclusively before starting inference.
                self._replace(name, "cpu_query")
            if slot.runner:
                return slot.runner
            self.resources = memory()
            gpu = self.resources["gpu_free_mib"]
            accelerate = (name == "gemma" and priority == Priority.BULK and bulk
                          and settings.bulk_gpu_enabled and not self.interactive
                          and not qwen.runner and not qwen.active and gpu is not None
                          and gpu >= 3000 + settings.vram_reserve_mib)
            if accelerate:
                self._sync_gpu("qwen")
                accelerate = not qwen.runner
            device = "gpu" if accelerate or name == "qwen" else "cpu"
            required = 512 if accelerate else slot.cost
            if name == "qwen" and gpu is not None and gpu < 2048 + settings.vram_reserve_mib:
                raise ModelUnavailable("Insufficient free GPU memory for Qwen")
            for victim in sorted(self.slots, key=lambda n: (n == "qwen", self.slots[n].released)):
                if self._fits(required, device):
                    break
                if victim == "qwen" and (self.interactive or self.resources["host_free_mib"] >= required + settings.ram_reserve_mib):
                    continue
                if victim != name and not self.slots[victim].active and self.slots[victim].runner:
                    self._drop(victim, "ram_pressure")
                    self.resources = memory()
            if not self._fits(required, device):
                raise ModelUnavailable("Insufficient free memory")
            slot.device = device
            event("loading", name, device=device, **self.resources)
        start = time.monotonic()
        runner = CpuWorker(name) if device == "cpu" else OllamaWorker(name)
        with self.cv:
            slot.runner = runner
        if device == "cpu":
            slot.usage = runner.usage()
            event("loaded", name, device=device, **slot.usage,
                  elapsed_ms=round(1000 * (time.monotonic() - start)))
        return runner

    def _fits(self, required, device):
        return (self.resources["host_free_mib"] >= required + settings.ram_reserve_mib and
                (device == "gpu" or self.resources["backend_free_mib"] >= required + 256))

    def _replace(self, name, reason):
        slot = self.slots[name]
        slot.active -= 1
        try:
            self._drop(name, reason)
        finally:
            slot.active += 1

    def run(self, name, priority, data=None, *, remote=None, bulk=False):
        try:
            self._claim(name, priority)
        except ModelUnavailable as exc:
            event("queue_error", name, error=str(exc), priority=priority.name)
            raise
        slot = self.slots[name]
        start = time.monotonic()
        failed = False
        try:
            runner = self._prepare(name, priority, bulk)
            if slot.device == "cpu":
                result = runner.run(data)
            else:
                # The first real Ollama request loads the runner. A finite grace
                # period also releases it if this backend is killed unexpectedly.
                try:
                    result = remote(f"{slot.idle + 60}s")
                except Exception as exc:
                    if name != "gemma":
                        raise
                    # A CUDA allocation can still fail between the probe and inference.
                    event("cpu_fallback", name, error=type(exc).__name__)
                    runner = self._prepare(name, priority, bulk=False)
                    result = runner.run(data)
            usage = runner.usage()
            if usage is not None:
                if not slot.usage and slot.device == "gpu":
                    event("loaded", name, device=slot.device, **usage)
                slot.usage = usage
            return result
        except Exception as exc:
            failed = True
            event("model_error", name, error=type(exc).__name__, device=slot.device,
                  **self.resources)
            raise ModelUnavailable(f"{name} temporarily unavailable") from exc
        finally:
            with self.cv:
                slot.last_used, slot.released = time.time(), time.monotonic()
                slot.active -= 1
                event("execution", name, priority=priority.name, device=slot.device,
                      elapsed_ms=round((slot.released - start) * 1000), **slot.usage)
                try:
                    if failed or self.closed:
                        self._drop(name, "failure" if failed else "shutdown")
                        if not slot.runner:
                            slot.device = None
                finally:
                    self.cv.notify_all()

    def sweep(self):
        resources = memory()
        with self.cv:
            self.resources = resources
            for name in sorted(self.slots, key=lambda n: (n == "qwen", self.slots[n].released)):
                slot = self.slots[name]
                if not slot.runner or slot.active or any(t[2] == name for t in self.waiters):
                    continue
                if name == "qwen" and self.interactive:
                    continue
                if slot.device == "gpu":
                    self._sync_gpu(name)
                    if not slot.runner:
                        continue
                low = ((slot.device == "cpu" and resources["backend_free_mib"] < 256) or
                       resources["host_free_mib"] < settings.ram_reserve_mib or
                       (slot.device == "gpu" and resources["gpu_free_mib"] is not None and
                        resources["gpu_free_mib"] < settings.vram_reserve_mib))
                if low or time.monotonic() - slot.released >= slot.idle:
                    self._drop(name, "pressure" if low else "idle")
                    if low:
                        break

    async def _monitor(self):
        while True:
            await asyncio.sleep(settings.model_poll_seconds)
            try:
                await asyncio.to_thread(self.sweep)
            except Exception as exc:
                event("monitor_error", "manager", error=type(exc).__name__)

    def _probe(self):
        with self.cv:
            self.resources = memory()
            for name in ("qwen", "gemma"):
                try:
                    self._sync_gpu(name)
                except Exception as exc:
                    event("probe_error", name, error=type(exc).__name__)

    async def start(self):
        self.closed = False
        await asyncio.to_thread(self._probe)
        self.poller = asyncio.create_task(self._monitor())

    async def stop(self):
        self.poller.cancel()
        await asyncio.gather(self.poller, return_exceptions=True)
        await asyncio.to_thread(self.shutdown)

    def shutdown(self):
        with self.cv:
            self.closed = True
            self.cv.notify_all()
            for name in self.slots:
                try:
                    self._drop(name, "shutdown")
                except Exception as exc:
                    event("unload_error", name, error=type(exc).__name__)

    def status(self):
        with self.cv:
            return {"memory": self.resources, "interactive": self.interactive, "models": {
                name: {"loaded": bool(s.runner), "device": s.device, "active": s.active,
                       "queued": sum(t[2] == name for t in self.waiters),
                       "last_used": s.last_used, "idle_seconds": s.idle, **s.usage}
                for name, s in self.slots.items()}}


manager = ModelManager()
