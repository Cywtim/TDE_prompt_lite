import asyncio
from dataclasses import replace
import json

import httpx

from prompt_lite import Config, Pipeline, from_wfst_sources


def curve(name, values):
    return from_wfst_sources(name, [
        {"mjd": 60000.5 + i, "night_id": 60000 + i, "band": "g",
         "psf_flux": value, "psf_flux_err": 0.001}
        for i, value in enumerate(values)
    ])


def chat_result(label="Unsure", preference="TDE"):
    return {"id": "mock-id", "choices": [{"message": {"content": json.dumps({
        "label": label, "unsure_preference": preference, "reason_codes": ["RISING"],
        "missing_evidence": ["decline"], "evidence_summary": "Only the rise is covered.",
    })}}], "usage": {"total_tokens": 123}}


def test_gate_cache_concurrency_and_resume(tmp_path):
    requests = []
    async def service(request):
        payload = json.loads(request.content)
        assert "SECRET_OBJECT" not in request.content.decode()
        requests.append(payload)
        await asyncio.sleep(0.005)
        return httpx.Response(200, json=chat_result(), headers={"x-request-id": "req-1"})

    cfg = Config(state_path=str(tmp_path / "state.db"), base_url="https://mock.invalid/v1")
    selected = curve("SECRET_OBJECT", [0.03, 0.04, 0.06])
    stable = curve("flat", [0.03, 0.03, 0.03])

    async def run():
        async with Pipeline(cfg, transport=httpx.MockTransport(service)) as api:
            rows = [row async for row in api.classify_many([selected, stable, selected], as_of_night=60002)]
            assert sorted(row["status"] for row in rows) == ["cached", "classified", "not_selected"]
            fresh = next(row for row in rows if row["status"] == "classified")
            assert fresh["tde_candidate"] is True and fresh["unsure_preference"] == "TDE"
            assert fresh["request_id"] == "req-1" and fresh["usage"]["total_tokens"] == 123
            assert fresh["user_prompt"] == requests[0]["messages"][-1]["content"]
            assert fresh["raw_response"] == chat_result()
            rejected = next(row for row in rows if row["status"] == "not_selected")
            assert rejected["label"] is rejected["tde_candidate"] is None
        async with Pipeline(cfg, transport=httpx.MockTransport(service)) as resumed:
            row = await resumed.classify_one(selected, as_of_night=60002)
            assert row["status"] == "cached" and len(requests) == 1
            older = await resumed.classify_one(selected, as_of_night=60001)
            assert older["previous_result"] is None and not older["ever_selected"]
            later = curve("SECRET_OBJECT", [0.03, 0.04, 0.06, 0.045])
            row = await resumed.classify_one(later, as_of_night=60003)
            assert row["status"] == "not_selected" and row["ever_selected"]
            assert row["previous_result"]["label"] == "Unsure" and row["label"] is None
        async with Pipeline(replace(cfg, model_revision="2"), transport=httpx.MockTransport(service)) as changed:
            row = await changed.classify_one(selected, as_of_night=60002)
            assert row["status"] == "classified" and len(requests) == 2
    asyncio.run(run())


def test_parse_and_provider_failures_are_recoverable(tmp_path):
    calls = 0
    def service(request):
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(200, json={"choices": [{"message": {"content": "oops"}}]})
        if calls == 2:
            return httpx.Response(429, headers={"retry-after": "0"})
        return httpx.Response(200, json=chat_result("AGN", None))
    cfg = Config(base_url="https://mock.invalid/v1", max_attempts=2, state_path=str(tmp_path / "db"))
    c = curve("x", [0.01, 0.02, 0.03])
    async def run():
        async with Pipeline(cfg, transport=httpx.MockTransport(service)) as pipe:
            error = await pipe.classify_one(c, as_of_night=60002)
            assert error["status"] == "parse_error" and error["label"] is None
            assert error["raw_response"]["choices"][0]["message"]["content"] == "oops"
            ok = await pipe.classify_one(c, as_of_night=60002)
            assert ok["status"] == "classified" and not ok["tde_candidate"] and ok["attempts"] == 2
            assert calls == 3
    asyncio.run(run())


def test_no_credentials_or_network_for_rejected_objects():
    async def run():
        def unexpected(request):
            raise AssertionError("unexpected HTTP request")
        async with Pipeline(Config(), transport=httpx.MockTransport(unexpected)) as pipe:
            rejected = await pipe.classify_one(curve("x", [0.05, 0.03, 0.02]), as_of_night=60002)
            assert rejected["status"] == "not_selected" and rejected["attempts"] == 0
            error = await pipe.classify_one(curve("y", [0.01, 0.02, 0.03]), as_of_night=60002)
            assert error["status"] == "api_error" and error["attempts"] == 0
    asyncio.run(run())


def test_unauthorized_key_stops_repeated_provider_calls(monkeypatch):
    calls = []
    monkeypatch.setenv("PROMPT_LITE_MOCK_KEY", "temporary-offline-test-value")
    cfg = Config(base_url="https://mock.invalid/v1", api_key_env="PROMPT_LITE_MOCK_KEY")
    def service(request):
        calls.append(request.url.path)
        return httpx.Response(401) if len(calls) == 1 else httpx.Response(200, json=chat_result())
    async def run():
        async with Pipeline(cfg, transport=httpx.MockTransport(service)) as pipe:
            source = curve("x", [0.01, 0.02, 0.03])
            first = await pipe.classify_one(source, as_of_night=60002)
            skipped = await pipe.classify_one(source, as_of_night=60002)
            assert first["attempts"] == 1 and first["status"] == "api_error"
            assert skipped["attempts"] == 0 and skipped["status"] == "api_error" and len(calls) == 1
            monkeypatch.setenv("PROMPT_LITE_MOCK_KEY", "replacement-offline-test-value")
            ok = await pipe.classify_one(source, as_of_night=60002)
            assert ok["status"] == "classified" and len(calls) == 2
    asyncio.run(run())
