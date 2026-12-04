import asyncio
import base64
from dataclasses import replace
import hashlib
import json
import sqlite3

import httpx
import pytest

from prompt_lite import Config, Pipeline, from_wfst_sources


def curve(name, values):
    return from_wfst_sources(name, [
        {"mjd": 60000.5 + i, "night_id": 60000 + i, "band": "g",
         "psf_flux": value, "psf_flux_err": 0.001}
        for i, value in enumerate(values)
    ])


def chat_result(label="Unsure", preference="TDE"):
    return {"id": "mock-id", "choices": [{"message": {"content": json.dumps({
        "classification": {"label": label, "unsure_preference": preference},
        "reasoning": {"primary_signal": "Only the rise is covered."}, "quality": {"flags": []},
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
            assert fresh["api_elapsed_seconds"] > 0
            assert all(row["api_elapsed_seconds"] is None for row in rows if row is not fresh)
            rejected = next(row for row in rows if row["status"] == "not_selected")
            assert rejected["label"] is rejected["tde_candidate"] is None
        async with Pipeline(cfg, transport=httpx.MockTransport(service)) as resumed:
            row = await resumed.classify_one(selected, as_of_night=60002)
            assert row["status"] == "cached" and len(requests) == 1
            assert row["api_elapsed_seconds"] is None
            older = await resumed.classify_one(selected, as_of_night=60001)
            assert older["previous_result"] is None and not older["ever_selected"]
            later = curve("SECRET_OBJECT", [0.03, 0.04, 0.06, 0.03])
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
            assert first["api_elapsed_seconds"] > 0 and skipped["api_elapsed_seconds"] is None
            assert skipped["attempts"] == 0 and skipped["status"] == "api_error" and len(calls) == 1
            monkeypatch.setenv("PROMPT_LITE_MOCK_KEY", "replacement-offline-test-value")
            ok = await pipe.classify_one(source, as_of_night=60002)
            assert ok["status"] == "classified" and len(calls) == 2
    asyncio.run(run())


def test_candidate_image_sent_only_after_selection_and_kept_out_of_journal(tmp_path, monkeypatch):
    pytest.importorskip("matplotlib")
    from prompt_lite.plotting import lightcurve_png

    candidate = {"objectID": "LOCAL_SOURCE", "sources": {}}
    for band in ("u", "g", "r"):
        for day, flux in enumerate((0, 20, 35, 90000)):
            candidate["sources"][f"{band}{day}"] = {
                "mjd": 60000.5 + day, "band": band, "psf_flux": flux, "psf_flux_err": 1}
    source = from_wfst_sources(candidate["objectID"], candidate["sources"], flux_unit="uJy")
    cutoff = 60002
    past = [row for row in candidate["sources"].values() if row["mjd"] < 60003]
    expected = lightcurve_png(from_wfst_sources("same", past, flux_unit="uJy"), cutoff)
    assert source.flux_ujy.max() == 90000 and source.flux_err_ujy.max() == 1
    db = tmp_path / "state.db"
    config_file = tmp_path / "config.toml"
    config_file.write_text('[model]\nbase_url="https://mock.invalid/v1"\ninclude_lightcurve_image=true\n'
                           '[batch]\nstate_path="state.db"\ntpm=2000000\n')
    config = Config.from_toml(config_file)
    calls = []
    rendered = []
    def render(curve, night):
        rendered.append((curve.object_id, night))
        return lightcurve_png(curve, night)
    monkeypatch.setattr("prompt_lite.pipeline.lightcurve_png", render)

    def service(request):
        parts = json.loads(request.content)["messages"][-1]["content"]
        calls.append(parts)
        if isinstance(parts, list):
            assert sum(part["type"] == "image_url" for part in parts) == 13
            url = parts[-2]["image_url"]["url"]
            assert url.startswith("data:image/png;base64,")
            png = base64.b64decode(url.split(",", 1)[1], validate=True)
            assert png.startswith(b"\x89PNG\r\n\x1a\n") and png == expected
        return httpx.Response(200, json=chat_result())

    async def run():
        transport = httpx.MockTransport(service)
        async with Pipeline(replace(config, include_lightcurve_image=False), transport) as pipe:
            assert (await pipe.classify_one(source, as_of_night=cutoff))["status"] == "classified"
        async with Pipeline(config, transport) as pipe:
            flat = curve("flat", [0.03, 0.03, 0.03])
            assert (await pipe.classify_one(flat, as_of_night=cutoff))["status"] == "not_selected"
            result = await pipe.classify_one(source, as_of_night=cutoff)
            assert result["status"] == "classified"
            assert result["lightcurve_png_sha256"] == hashlib.sha256(expected).hexdigest()
            assert calls[0].endswith(result["user_prompt"]) and result["user_prompt"] == calls[1][-1]["text"]
            assert "90000" not in result["user_prompt"]
            assert (await pipe.classify_one(source, as_of_night=cutoff))["status"] == "cached"
    asyncio.run(run())
    assert len(calls) == 2 and rendered == [("LOCAL_SOURCE", cutoff)]
    with sqlite3.connect(db) as conn:
        assert all("data:image" not in doc for doc, in conn.execute("SELECT document FROM results"))
    assert not list(tmp_path.rglob("*.png"))


def test_wfst_callback_v2_vote_and_parse_error_logging(tmp_path, monkeypatch):
    from prompt_lite import wfst_callback

    cfg = Config(base_url="https://mock.invalid/v1", api_keys=("mock",), include_lightcurve_image=True)
    candidate = {"objectID": "74167206543905", "reference": {"gaia": [{"angular_separation": .371}]},
                 "photometries": {"g": {"mjd": [60000.5, 60001.5, 60002.5],
                                        "psf_flux": [.03, .04, .06], "psf_flux_err": [.001]*3}}}
    answers = iter(['```json\n{"classification":{"label":"TDE","score":0.81}}\n```', "bad JSON"])
    def respond(request):
        payload = json.loads(request.content)
        assert payload["max_tokens"] == 12000
        report = payload["messages"][1]["content"][-1]["text"]
        assert "| Gaia Sep | 0.371 arcsec |" in report
        return httpx.Response(200, json={"choices": [{"message": {"content": None,
                                           "reasoning_content": next(answers)}}]})

    loop = asyncio.new_event_loop()
    try:
        pipe = Pipeline(cfg, httpx.MockTransport(respond))
        loop.run_until_complete(pipe.__aenter__())
        monkeypatch.setattr(wfst_callback, "_lite_worker", lambda *args: (loop, pipe))
        logs = []
        try:
            ok = wfst_callback.process_candidate(candidate, logs.append, project_root=tmp_path, prefix="test")
            candidate["objectID"] = "second"
            bad = wfst_callback.process_candidate(candidate, logs.append, project_root=tmp_path, prefix="test")
        finally:
            loop.run_until_complete(pipe.__aexit__(None, None, None))
    finally:
        loop.close()
    assert ok["status"] == "classified" and ok["vote"] and ok["api_elapsed_seconds"] is not None
    assert bad["status"] == "parse_error" and not bad["vote"] and bad["llm_raw_response"] == "bad JSON"
    assert [json.loads(log.split(" result ", 1)[1]) for log in logs] == [ok, bad]
