"""WFST MapFilter adaptation, classification, logging and vote shared by both callbacks."""
import asyncio
from collections.abc import Mapping
from dataclasses import replace
from functools import lru_cache
import json
from multiprocessing.util import Finalize
import os
from pathlib import Path

from .client import response_text
from .adapters import from_wfst_sources
from .pipeline import Pipeline
from .schemas import Config


@lru_cache(maxsize=None)
def _lite_worker(pid, config_path, test_state):
    """Create the loop and connections on first use in each WFST worker process."""
    config = Config.from_toml(config_path)
    if not config.base_url:
        raise ValueError(f"Set [model].base_url in {config_path}")
    state_path = config.state_path
    if test_state is not None:
        state_path = (Path(state_path).with_name(test_state.name)
                      if state_path and state_path != ":memory:" else test_state)
        state_path = str(state_path)
    pipeline = Pipeline(replace(config, cpu_workers=1, state_path=state_path))
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(pipeline.__aenter__())
    except BaseException:
        loop.close()
        raise

    def close():
        try:
            loop.run_until_complete(pipeline.__aexit__(None, None, None))
        finally:
            loop.close()

    Finalize(None, close, exitpriority=10)
    return loop, pipeline


def _photometry_rows(photometries):
    """Convert parallel per-band columns to lite exposure rows, preserving quality flags."""
    if not isinstance(photometries, Mapping):
        raise ValueError("photometries must map bands to columns")
    rows = []
    for band, columns in photometries.items():
        if str(band).strip().lower().removeprefix("wfst-") not in ("u", "g", "r"):
            continue
        if not isinstance(columns, Mapping):
            raise ValueError(f"photometries[{band}] must contain measurement columns")
        if "mjd" in columns and len(columns["mjd"]) == 0:
            continue
        names = {"mjd": "mjd", "psf_flux": "flux", "psf_flux_err": "flux_err"}
        for key in ("night_id", "visitID", "detectorID", "ccdID", "is_upper_limit", "upper_limit_flag", "is_limit"):
            if key in columns:
                names[key] = key
        data = {}
        for target, name in names.items():
            column = columns.get(name, columns.get(target))
            if isinstance(column, (str, bytes, Mapping)) or not hasattr(column, "__getitem__") or not hasattr(column, "__len__"):
                raise ValueError(f"photometries[{band}].{name} must be an array")
            data[target] = column
        count = len(data["mjd"])
        if any(len(column) != count for column in data.values()):
            raise ValueError(f"photometries[{band}] has unequal column lengths")
        for i in range(count):
            rows.append({"band": band, **{key: column[i] for key, column in data.items()}})
    return rows


def _measurements(candidate):
    raw = candidate.get("sources")
    grouped = candidate.get("photometries")
    if grouped is not None:
        try:
            rows = _photometry_rows(grouped)
        except (ValueError, TypeError):
            if not raw:
                raise
        else:
            if rows or not raw:
                return rows
    if raw is None:
        raise ValueError("candidate_source needs photometries or sources")
    return raw


def _classify_source(candidate_source, config_path, test_state):
    loop, pipeline = _lite_worker(os.getpid(), config_path, test_state)
    try:
        curve = from_wfst_sources(
            candidate_source["objectID"], _measurements(candidate_source),
            context=candidate_source, source_revision=candidate_source.get("revision"),
            config=pipeline.config, flux_unit=os.environ.get("PROMPT_LITE_FLUX_UNIT", "mJy"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        return {"status": "input_error", "error": str(exc)}
    if not curve.night_id.size:
        return {"status": "insufficient_data", "selected_now": False,
                "selection": {"reasons": ["invalid_photometry"]}}
    batch_night = os.environ.get("PROMPT_LITE_AS_OF_NIGHT")
    as_of_night = int(batch_night) if batch_night is not None else int(curve.night_id.max())
    return loop.run_until_complete(pipeline.classify_one(curve, as_of_night=as_of_night))


def process_candidate(candidate_source, logger, *, project_root, prefix, test_state=None):
    """Return the same logged decision for the production and limited test callbacks."""
    raw_id = candidate_source.get("objectID") if isinstance(candidate_source, Mapping) else None
    oid = str(raw_id) if raw_id is not None else None
    try:
        result = _classify_source(candidate_source, Path(project_root) / "config.toml", test_state)
    except Exception as exc:
        result = {"status": "processing_error", "error": f"{type(exc).__name__}: {exc}"}
    entry = {"objectID": oid, "status": result["status"], "as_of_night": result.get("as_of_night"),
             "api_elapsed_seconds": result.get("api_elapsed_seconds"),
             "selected_now": result.get("selected_now"), "label": result.get("label"),
             "tde_candidate": result.get("tde_candidate"), "vote": result.get("tde_candidate") is True}
    selection = result.get("selection") or {}
    if selection.get("reasons"):
        entry["selection_reasons"] = selection["reasons"]
    if selection.get("triggers"):
        entry["triggers"] = [{"rule": t["rule"], "bands": t["bands"]} for t in selection["triggers"]]
    if result["status"] == "parse_error":
        raw = result["raw_response"]
        # The client keeps the HTTP response text when the chat envelope itself is invalid.
        entry["llm_raw_response"] = response_text(raw) if isinstance(raw, dict) else raw
    for key in ("unsure_preference", "reason_codes", "evidence_summary", "missing_evidence", "error", "cache_hit",
                "attempts", "request_id", "lightcurve_png_sha256"):
        if result.get(key) is not None:
            entry[key] = result[key]
    logger(f"{prefix} result {json.dumps(entry, ensure_ascii=False)}")
    return entry
