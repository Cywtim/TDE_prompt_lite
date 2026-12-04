"""Standalone v2 system prompt, curated examples, multipart assembly and parser."""
import base64
import hashlib
import json
import re
from functools import lru_cache
from importlib.resources import files

PROMPT_VERSION = "v2"
_RESOURCES = files(__package__).joinpath("resources")
_FEWSHOT = _RESOURCES.joinpath("fewshot")
_CLASSES = ("TDE", "SN", "AGN", "Others", "Unsure")


def system_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


def _wfst_id(source_id: str) -> str:
    return source_id.removeprefix("WFST_").removeprefix("WFST ").removesuffix("_test")


def _report_text(md: str) -> str:
    parts = md.split("## Section 3:")
    if len(parts) == 1:
        return md
    section4 = parts[1].find("## Section 4:")
    return parts[0] + (parts[1][section4:] if section4 >= 0 else "")


def _system_prompt():
    text = _RESOURCES.joinpath("system_v2.txt").read_text(encoding="utf-8")
    text = text.replace("{__CLASS_LIST__}", ", ".join(_CLASSES))
    text = text.replace("{__CLASSES_STR__}", "|".join(_CLASSES))
    text = text.replace("{__REAL_STR__}", "|".join(_CLASSES[:-1]))
    # WFST supplies a target light curve with no target cutout.
    start, end = text.find("### 5. Host Galaxy"), text.find("### 6. Gaia Separation")
    if 0 <= start < end:
        text = text[:start] + text[end:]
    return text.replace("{__COT_SECTION__}", "\n## Response Format\n"
                        "Output ONLY a JSON object (no markdown, no thinking process):\n")


def _load_examples():
    manifest = json.loads(_RESOURCES.joinpath("fewshot.json").read_text(encoding="utf-8"))
    examples = []
    for label in _CLASSES:
        for sid in manifest.get(label, []):
            md = _FEWSHOT.joinpath(sid, "analysis.md").read_text(encoding="utf-8")
            examples.append((sid, label, _report_text(md)))
    return examples


_SYSTEM = _system_prompt()
PROMPT_HASH = system_hash(_SYSTEM)
_EXAMPLES = _load_examples()
EXAMPLES_HASH = system_hash(json.dumps(_EXAMPLES, ensure_ascii=False))


def _png_url(png: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


@lru_cache(maxsize=None)
def _reference_plot(sid):
    png = _FEWSHOT.joinpath(sid, "lightcurve.png").read_bytes()
    return _png_url(png), hashlib.sha256(png).hexdigest()


@lru_cache(maxsize=1)
def reference_plots_hash() -> str:
    return system_hash("\n".join(f"{sid} {_reference_plot(sid)[1]}" for sid, _, _ in _EXAMPLES))


def build_messages(target_md: str, *, object_id: str = "", image_png: bytes | None = None) -> list[dict]:
    """Build the v2 request from a target analysis.md and optional in-memory plot."""
    target_id = _wfst_id(str(object_id))
    parts = [{"type": "text", "text": "## Few-Shot Examples\n"
              "Study these labeled examples using the physical rules above.\n"}]
    for sid, label, report in _EXAMPLES:
        if _wfst_id(sid) == target_id:
            continue
        parts.append({"type": "text", "text": f"### Example: {label} ({sid})\n"})
        if image_png is not None:
            url, _ = _reference_plot(sid)
            parts.append({"type": "image_url", "image_url": {"url": url}})
        parts.append({"type": "text", "text": report + "\n"})

    header = "\n---\n\n"
    match = re.search(r"Peak flux \| ([\d.]+) uJy", target_md)
    peak = float(match[1]) if match else None
    if peak and (peak > 500 or peak < 100):
        steep = max(round(peak * 0.005), 1)
        slow = max(round(peak * 0.0005), 0.1)
        header += (f"**Scale Note:** this source has peak={peak:.0f} uJy. "
                   "Color thresholds are in MAG (scale-independent, see system prompt). "
                   f"For decline rate: steep > {steep} uJy/d, slow < {slow} uJy/d.\n\n")
    parts.append({"type": "text", "text": header + "## Target: Classify This Source\n\n"})
    if image_png is not None:
        parts.append({"type": "text", "text": "[Image: lightcurve]\n"})
        parts.append({"type": "image_url", "image_url": {"url": _png_url(image_png)}})
    parts.append({"type": "text", "text": _report_text(target_md)})
    content = "\n".join(part["text"] for part in parts) if image_png is None else parts
    return [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": content}]


def parse_response(raw_text):
    """Extract JSON from LLM response. Handles markdown code blocks."""
    text = raw_text.strip()
    # Try to extract from ```json ... ``` block
    if "```json" in text:
        start = text.index("```json") + 7
        try:
            end = text.index("```", start)
            text = text[start:end].strip()
        except ValueError:
            text = text[start:].strip()  # truncated block, try as-is
    elif "```" in text:
        start = text.index("```") + 3
        try:
            end = text.index("```", start)
            text = text[start:end].strip()
        except ValueError:
            # Single ``` → check if it's a trailing closer
            # If text before ``` is valid JSON, use that
            before = text[:text.index("```")].strip()
            if before.endswith("}") or before.endswith("]"):
                text = before
            else:
                text = text[start:].strip()
    # Strip trailing ``` if present (LLM sometimes adds closing backticks without opening)
    if text.endswith("```"):
        text = text[:-3].strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try to find first { and last }
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        return json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        pass
    return {"error": "json_parse_failed", "raw": raw_text}
