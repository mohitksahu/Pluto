"""Deterministic lifecycle and contention checks. No model or network access."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from threading import Event
import time
from unittest.mock import patch

from app.services import model_manager as mm
from app.services.model_manager import ModelManager, ModelUnavailable, Priority

resources = {"host_free_mib": 6800, "backend_free_mib": 4300, "gpu_free_mib": 5100}
order = []
gpu = set()


class Worker:
    def __init__(self, name):
        self.name = name
        self.closed = False

    def usage(self):
        return {"ram_mib": 800, "vram_mib": 0}

    def run(self, job):
        assert not self.closed
        return job()

    def close(self):
        assert not self.closed
        self.closed = True


class Remote(Worker):
    def usage(self):
        return {"ram_mib": 0, "vram_mib": 3000} if self.name in gpu else None

    def close(self):
        super().close()
        gpu.discard(self.name)


def load(name):
    def call(ttl):
        assert ttl.endswith("s")
        assert not gpu - {name}
        gpu.add(name)
        order.append(name)
    return call


def expect_unavailable(fn):
    try:
        fn()
    except ModelUnavailable:
        return
    raise AssertionError("expected ModelUnavailable")


def wait_for(test):
    end = time.monotonic() + 3
    while not test():
        assert time.monotonic() < end
        time.sleep(0.01)


def contention(manager):
    started, release = Event(), Event()

    def running():
        started.set()
        assert release.wait(5)

    with ThreadPoolExecutor(6) as pool:
        first = pool.submit(manager.run, "gemma", Priority.BULK, running)
        assert started.wait(2)
        slot = manager.slots["gemma"]
        worker = slot.runner
        manager.sweep()
        assert not worker.closed and slot.active == 1
        with manager.conversation():
            bulk = pool.submit(manager.run, "gemma", Priority.BULK, lambda: order.append("bulk"))
            audio = pool.submit(manager.run, "whisper", Priority.AUDIO, lambda: order.append("audio"))
            vision = pool.submit(manager.run, "qwen", Priority.VISION, remote=load("qwen"))
            query = pool.submit(manager.run, "gemma", Priority.QUERY, lambda: order.append("query"))
            wait_for(lambda: len(manager.waiters) == 4)
            manager.run("qwen", Priority.INTERACTIVE, remote=load("qwen"))
            release.set()
            first.result(2)
            query.result(2)
            assert not bulk.done() and not audio.done() and not vision.done()
            assert slot.runner is worker and not worker.closed
        for task in [bulk, audio, vision]:
            task.result(3)
    assert order == ["qwen", "query", "qwen", "audio", "bulk"], order
    slot.released -= slot.idle + 1
    manager.sweep()
    assert worker.closed and not slot.runner and "qwen" in gpu


async def cancellation(manager):
    started, release = Event(), Event()

    async def chat():
        with manager.conversation():
            await asyncio.to_thread(manager.run, "gemma", Priority.QUERY,
                                    lambda: (started.set(), release.wait(4)))

    task = asyncio.create_task(chat())
    assert await asyncio.to_thread(started.wait, 2)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    slot = manager.slots["gemma"]
    assert slot.active and not manager.interactive
    manager.sweep()
    assert not slot.runner.closed
    release.set()
    await asyncio.to_thread(wait_for, lambda: not slot.active)
    with manager.conversation():
        pending = copy_context()
    expect_unavailable(lambda: pending.run(manager.run, "gemma", Priority.QUERY, lambda: None))
    assert not manager.waiters


def run():
    with patch.object(mm, "CpuWorker", Worker), patch.object(mm, "OllamaWorker", Remote), \
            patch.object(mm, "memory", return_value=resources.copy()) as probe:
        manager = ModelManager()
        assert not any(s.runner for s in manager.slots.values())
        contention(manager)
        asyncio.run(cancellation(manager))
        manager.shutdown()
        assert not gpu

        manager = ModelManager()
        manager.run("gemma", Priority.BULK, remote=load("gemma"), bulk=True)
        assert gpu == {"gemma"}
        manager.run("qwen", Priority.INTERACTIVE, remote=load("qwen"))
        assert gpu == {"qwen"}
        manager.run("gemma", Priority.BULK, lambda: None, bulk=True)
        assert manager.slots["gemma"].device == "cpu"
        manager.shutdown()

        manager = ModelManager()
        def oom(ttl):
            raise MemoryError
        manager.run("gemma", Priority.BULK, lambda: None, bulk=True, remote=oom)
        assert manager.slots["gemma"].device == "cpu"
        manager.shutdown()
        manager = ModelManager()
        probe.return_value["gpu_free_mib"] = 800
        manager.run("gemma", Priority.BULK, lambda: None, bulk=True)
        assert manager.slots["gemma"].device == "cpu"
        probe.return_value["host_free_mib"] = 400
        manager.sweep()
        assert not manager.slots["gemma"].runner
        expect_unavailable(lambda: manager.run("gemma", Priority.QUERY, lambda: None))
        probe.return_value.update(resources)
        with patch.object(mm, "CpuWorker", side_effect=MemoryError):
            expect_unavailable(lambda: manager.run("gemma", Priority.QUERY))
        assert manager.slots["gemma"].active == 0
        manager.run("gemma", Priority.QUERY, lambda: None)
        manager.shutdown()
    print("PASS priority, cancellation, single load, active lease, idle, pressure, GPU and failure recovery")


if __name__ == "__main__":
    run()
