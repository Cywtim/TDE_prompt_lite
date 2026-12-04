import asyncio
import json
from collections import Counter
from contextlib import AsyncExitStack

import httpx
import pytest

from prompt_lite.client import ModelClient
from prompt_lite.schemas import Config


PAYLOAD = {"messages": [{"role": "user", "content": "mock"}], "max_tokens": 5}


@pytest.mark.parametrize("per_key", [1, 5])
def test_clients_share_per_key_slots(tmp_path, monkeypatch, per_key):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    config = tmp_path / "config.toml"
    keys = [f"mock-{i}" for i in range(5)]
    model = '[model]\napi_key_env="TEST_POOL"\nenv_file=".env"\nbase_url="https://mock.invalid/v1"\n'
    if per_key == 5:
        model += "api_keys = " + json.dumps(keys + keys[:1]) + "\n"
        (tmp_path / ".env").mkdir()  # Opening this as a file would fail.
        monkeypatch.setenv("TEST_POOL_LIST", "ignored-env-key")
    else:
        (tmp_path / ".env").write_text("TEST_POOL_LIST='" + ",".join(keys + keys[:1]) + "'\n")
    config.write_text(model + f'[batch]\nper_key_concurrency={per_key}\n')
    cfg = Config.from_toml(config)
    assert all(key not in repr(cfg) for key in keys)
    capacity = len(keys) * per_key
    active, seen = Counter(), Counter()

    async def run():
        full = asyncio.Event()
        release = asyncio.Event()
        async def service(request):
            key = request.headers["authorization"].removeprefix("Bearer ")
            active[key] += 1
            assert active[key] <= per_key
            seen[key] += 1
            if sum(active.values()) == capacity:
                full.set()
            try:
                await asyncio.wait_for(release.wait(), timeout=3)
                return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
            finally:
                active[key] -= 1
        async with AsyncExitStack() as stack:
            clients = [ModelClient(cfg, httpx.MockTransport(service)) for _ in range(2)]
            for client in clients:
                stack.push_async_callback(client.close)
            pending = asyncio.gather(*(clients[i % 2].complete(PAYLOAD) for i in range(capacity + 1)))
            try:
                await asyncio.wait_for(full.wait(), timeout=2)
                await asyncio.sleep(0.08)
                assert active == {key: per_key for key in keys}
                assert sum(seen.values()) == capacity
            finally:
                release.set()
                await pending
    asyncio.run(run())
    assert set(seen) == set(keys) and sum(seen.values()) == capacity + 1


def test_bad_and_throttled_keys_leave_other_keys_available(tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    monkeypatch.setenv("TEST_POOL_LIST", "bad, busy, good")
    cfg = Config(base_url="https://mock.invalid/v1", api_key_env="TEST_POOL")
    used = []
    def service(request):
        key = request.headers["authorization"].removeprefix("Bearer ")
        used.append(key)
        if key == "bad":
            return httpx.Response(401)
        if key == "busy":
            return httpx.Response(429, headers={"Retry-After": "300"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
    async def run():
        client = ModelClient(cfg, httpx.MockTransport(service))
        try:
            assert (await asyncio.wait_for(client.complete(PAYLOAD), 2))[1] == 3
            assert (await asyncio.wait_for(client.complete(PAYLOAD), 2))[1] == 1
        finally:
            await client.close()
    asyncio.run(run())
    assert used == ["bad", "busy", "good", "good"]


def test_cooldown_applies_to_all_slots_and_cannot_be_shortened(tmp_path, monkeypatch):
    from prompt_lite.credentials import CredentialPool

    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    monkeypatch.setenv("TEST_POOL_LIST", "first")
    cfg = Config(api_key_env="TEST_POOL")
    a, b = CredentialPool(cfg), CredentialPool(cfg)
    async def run():
        async with a.acquire() as (key_a, _), b.acquire() as (key_b, _):
            assert key_a == key_b
            a.cooldown(key_a, 300)
            b.cooldown(key_a, 5)
            assert b.ready_at[key_a] >= a.ready_at[key_a]
            monkeypatch.setenv("TEST_POOL_LIST", "first, second")
            observer = CredentialPool(cfg)
            async with observer.acquire() as (available, _):
                assert available != key_a
    asyncio.run(run())
