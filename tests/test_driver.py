import asyncio
import gzip
import importlib.util
import json
from pathlib import Path
import sqlite3

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "run_wfst_daily.py"
spec = importlib.util.spec_from_file_location("wfst_driver", SCRIPT)
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def measurement(night, flux, band="g"):
    return {"mjd": night + 0.7, "night_id": night, "band": band,
            "psf_flux": flux, "psf_flux_err": 0.001}


def write_rows(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def results(root):
    manifest = json.loads((root / "manifest.json").read_text())
    rows = []
    for part in manifest["files"]:
        with gzip.open(root / part, "rt") as handle:
            rows.extend(map(json.loads, handle))
    return manifest, rows


def invoke(tmp_path, *flags, night=61002, out="out"):
    cfg = tmp_path / "config.toml"
    cfg.touch()
    args = driver.parse_args(["--config", str(cfg), "--as-of-night", str(night), "--dry-run",
                              "--out", str(tmp_path / out), *map(str, flags)])
    return asyncio.run(driver.run(args))


def test_documents_publish_one_row_per_id_and_preserve_previous_manifest(tmp_path):
    path = tmp_path / "docs.jsonl"
    doc = {"objectID": 9007199254740993,
           "sources": [measurement(61000, 1), measurement(61001, 2), measurement(61002, 3)]}
    write_rows(path, [doc, doc, {"objectID": "flat", "sources": [measurement(61002, 1)]}])
    for _run in range(2):
        invoke(tmp_path, "--documents", path, "--shard-size", 1)
        manifest, rows = results(tmp_path / "out")
        assert manifest["objects"] == len(rows) == 2
        assert manifest["statuses"] == {"selected": 1, "not_selected": 1}
        assert [row["object_id"] for row in rows if row["status"] == "selected"] == [str(doc["objectID"])]
    assert len(manifest["files"]) == 2
    write_rows(path, [doc, dict(doc, sources=[])])
    with pytest.raises(ValueError, match="conflicting"):
        invoke(tmp_path, "--documents", path)
    assert results(tmp_path / "out")[0] == manifest
    with pytest.raises(ValueError, match="different observing night"):
        invoke(tmp_path, "--documents", path, night=61003)


def change(n, flux, *, key=None, band="g"):
    return {"objectID": "star", "observation_id": key or str(n), "night_id": n,
            "measurement": measurement(n, flux, band)}


def test_incremental_matches_full_history_and_can_replay(tmp_path):
    seed = tmp_path / "seed"
    delta = tmp_path / "updates"
    cache = tmp_path / "point-cache"
    old = [change(60900, 0.001), change(61000, 0.001), change(61001, 0.005)]
    write_rows(seed, old)
    invoke(tmp_path, "--changes", seed, "--seed-only", "--point-cache", cache, night=61001)
    fresh = change(61002, 0.009)
    write_rows(delta, [fresh, fresh])
    for _run in range(2):
        invoke(tmp_path, "--changes", delta, "--point-cache", cache)
        _, rows = results(tmp_path / "out")
        assert len(rows) == 1 and rows[0]["status"] == "selected"
    snapshot = tmp_path / "snapshot"
    write_rows(snapshot, [{"objectID": "star", "sources": [c["measurement"] for c in old+[fresh]],
                           "updated_bands": ["g"]}])
    invoke(tmp_path, "--documents", snapshot, out="full")
    assert rows == results(tmp_path / "full")[1]
    write_rows(delta, [change(61002, 0.004)])
    with pytest.raises(ValueError, match="identical sealed"):
        invoke(tmp_path, "--changes", delta, "--point-cache", cache)
    with sqlite3.connect(cache) as db:
        assert db.execute("SELECT COUNT(*) FROM observations").fetchone()[0] == 4
        body, = db.execute("SELECT body FROM observations WHERE obs='61002'").fetchone()
        assert json.loads(body)["psf_flux"] == 0.009


def test_changed_band_and_historical_updates(tmp_path):
    path = tmp_path / "docs"
    write_rows(path, [{"objectID": "a", "sources": [measurement(61000, 1), measurement(61001, 2),
                          measurement(61002, 3), measurement(61002, 1, "r")], "updated_bands": ["r"]}])
    invoke(tmp_path, "--documents", path)
    assert results(tmp_path / "out")[0]["statuses"] == {"not_selected": 1}
    cache = tmp_path / "points"
    write_rows(path, [change(61000, 0.003)])
    invoke(tmp_path, "--changes", path, "--point-cache", cache, "--seed-only", night=61000)
    write_rows(path, [change(61000, 0.01)])
    invoke(tmp_path, "--changes", path, "--point-cache", cache, "--since-night", 61000)
    assert results(tmp_path / "out")[0]["statuses"] == {"historical_update": 1}


class FakeCollection:
    def __init__(self, docs):
        self.docs = docs
        self.queries = []

    def find(self, query, projection):
        self.queries.append(query["objectID"]["$in"])
        docs = [d for d in self.docs if d["objectID"] in self.queries[-1]]
        class Cursor:
            def batch_size(self, n):
                return docs
        return Cursor()


def test_mongo_groups_by_padded_tract_and_reports_missing_ids(tmp_path):
    ids = tmp_path / "ids"
    ids.write_text("1\n2\n1\n3\n4\n")
    args = driver.parse_args(["--config", "config.toml", "--as-of-night", "1", "--ids", str(ids)])
    catalog = FakeCollection([{"objectID": n, "ipix": 23} for n in (1, 2, 3)])
    tract = FakeCollection([{"objectID": n, "sources": {}} for n in (1, 2)])
    with sqlite3.connect(":memory:") as db:
        docs = list(driver.mongo_objects(db, {"Amap": {"Skymap": catalog}, "Tract": {"N64T00023": tract}}, args))
    assert len(docs) == 4
    assert catalog.queries == [[1, 2, 3, 4]]
    assert tract.queries == [[1, 2, 3]]
    assert {d["objectID"]: d["_input_error"] for d in docs if "_input_error" in d} == {
        3: "missing_tract_document", 4: "missing_catalog_mapping"}


def test_online_driver_publishes_cached_candidate_on_replay(tmp_path, monkeypatch):
    import httpx
    from prompt_lite import Pipeline

    config = tmp_path / "live.toml"
    config.write_text('[model]\nbase_url="https://test.invalid/v1"\n[batch]\nstate_path="cache.db"\n')
    path = tmp_path / "docs"
    write_rows(path, [{"objectID": "wf", "sources": [measurement(61000, 1), measurement(61001, 2),
                                                       measurement(61002, 3)]}])
    calls = []
    def respond(request):
        calls.append(request.url)
        answer = {"label": "Unsure", "unsure_preference": "TDE", "reason_codes": ["RISING"],
                  "evidence_summary": "Rise observed.", "missing_evidence": ["decline"]}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(answer)}}]})
    monkeypatch.setattr(driver, "Pipeline", lambda cfg: Pipeline(cfg, transport=httpx.MockTransport(respond)))
    args = driver.parse_args(["--config", str(config), "--as-of-night", "61002", "--out",
                              str(tmp_path / "live"), "--documents", str(path)])
    for expected in ("classified", "cached"):
        asyncio.run(driver.run(args))
        _, rows = results(tmp_path / "live")
        assert len(rows) == 1 and rows[0]["status"] == expected and rows[0]["tde_candidate"]
    assert len(calls) == 1
