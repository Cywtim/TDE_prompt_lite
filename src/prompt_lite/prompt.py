"""Versioned, reproducible messages and strict model-output validation."""
import hashlib
import json
from importlib.resources import files

PROMPT_VERSION = "lite_v4"
_RESOURCES = files(__package__).joinpath("resources")
_RULES = _RESOURCES.joinpath("system_lite_v1.txt").read_text(encoding="utf-8").strip()


def _wfst_id(source_id: str) -> str:
    return source_id.removeprefix("WFST_").removeprefix("WFST ").removesuffix("_test")


_EXAMPLES = {
    _wfst_id(row["source_id"]): f"### Example: {row['label']} ({row['source_id']})\n\n{row['report']}"
    for row in json.loads(_RESOURCES.joinpath("fewshot_wfst.json").read_text(encoding="utf-8"))
}


def _system_prompt(exclude: str = "") -> str:
    examples = "\n\n".join(report for sid, report in _EXAMPLES.items() if sid != exclude)
    return (
        f"{_RULES}\n\nLabeled WFST reference examples follow. The measurements and "
        "processing notes in each report refer only to that example. Classify the "
        f"WFST target supplied in the user message.\n\n{examples}"
    )


_SYSTEM = _system_prompt()


def system_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


PROMPT_HASH = system_hash(_SYSTEM)
_CLASSES = ("TDE", "SN", "AGN", "Others", "Unsure")


def _trigger_evidence(selection: dict) -> dict:
    """Share measurements when a source qualifies on multiple band combinations."""
    matches, bands = [], {}
    for trigger in selection.get("triggers", []):
        matches.append({key: trigger[key] for key in ("rule", "bands", "span_nights", "missing_nights")
                        if key in trigger})
        for band, values in trigger.get("evidence", {}).items():
            samples = values["samples"]
            if band not in bands or len(samples) > len(bands[band]["samples"]):
                bands[band] = values
    return {"matches": matches, "by_band": bands}


def _short_numbers(value):
    # Only round the transmitted copy; selection and scientific records keep float64.
    if isinstance(value, float):
        return float(format(value, ".9g"))
    if isinstance(value, dict):
        return {key: _short_numbers(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_short_numbers(item) for item in value]
    return value


def build_messages(features: dict, selection: dict, context: dict, *, object_id: str = "") -> list[dict]:
    """Accept the feature and normalized catalog records constructed by this package."""
    payload = _short_numbers({"light_curve": features, "brightening": _trigger_evidence(selection),
                              "catalog": context})
    target_id = _wfst_id(str(object_id))
    return [
        {"role": "system", "content": _system_prompt(target_id) if target_id in _EXAMPLES else _SYSTEM},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                                separators=(",", ":"), allow_nan=False)},
    ]


def parse_response(content: str) -> dict:
    """Normalize a strict JSON classification; protocol errors raise ValueError."""
    if not isinstance(content, str):
        raise ValueError("expected JSON text")
    result = json.loads(content)
    required = {"label", "unsure_preference", "reason_codes", "missing_evidence", "evidence_summary"}
    if not isinstance(result, dict) or required != set(result):
        raise ValueError("classification JSON must have exactly the five specified fields")
    label, leaning = result["label"], result["unsure_preference"]
    if label not in _CLASSES:
        raise ValueError("unknown label")
    if leaning is not None and (label != "Unsure" or leaning not in _CLASSES[:-1]):
        raise ValueError("invalid unsure_preference for this label")
    for key in ("reason_codes", "missing_evidence"):
        if not isinstance(result[key], list) or not all(isinstance(i, str) and i.strip() for i in result[key]):
            raise ValueError(f"{key} must contain nonempty strings")
    if not isinstance(result["evidence_summary"], str) or not result["evidence_summary"].strip():
        raise ValueError("evidence_summary must be a nonempty string")
    result["tde_candidate"] = label == "TDE" or (label == "Unsure" and leaning == "TDE")
    return result
