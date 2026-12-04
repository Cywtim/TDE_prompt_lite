import base64
from importlib.resources import files
import json

import pytest

from prompt_lite import Config, build_messages, parse_response


def test_default_few_shot_contains_remote_wfst_reports_in_order():
    resources = files("prompt_lite").joinpath("resources")
    manifest = json.loads(resources.joinpath("fewshot.json").read_text())
    classes = ("TDE", "SN", "AGN", "Others")
    assert [len(manifest[label]) for label in classes] == [2, 2, 2, 6]
    system, user = build_messages("Target report")
    assert [system["role"], user["role"]] == ["system", "user"]
    assert "### Example:" not in system["content"]
    assert "### 5. Host Galaxy" not in system["content"]
    assert "{__" not in system["content"]
    assert '"classification":{"label":"TDE|SN|AGN|Others|Unsure"' in system["content"]
    headings = [line for line in user["content"].splitlines() if line.startswith("### Example:")]
    assert headings == [f"### Example: {label} ({sid})" for label in classes for sid in manifest[label]]
    assert user["content"].endswith("Target report")
    assert Config().max_output_tokens == 12000


@pytest.mark.parametrize("target, omitted", [
    ("new_source", None),
    ("WFST_10644045650985559", "WFST_10644045650985559"),
    ("10644045650985559", "WFST_10644045650985559"),
    ("WFST J081300.60+210910.1", "WFST_J081300.60+210910.1_test"),
])
def test_multimodal_examples_match_bundled_reports_and_original_pngs(target, omitted):
    resources = files("prompt_lite").joinpath("resources")
    manifest = json.loads(resources.joinpath("fewshot.json").read_text())
    examples = [(sid, label) for label in ("TDE", "SN", "AGN", "Others")
                for sid in manifest[label] if sid != omitted]
    target_md = "| Peak flux | 900 uJy |\n## Section 3: raw\n## Section 4: protocol"
    plot = b"target image"
    _, user = build_messages(target_md, object_id=target, image_png=plot)
    intro, *parts = user["content"]
    assert intro["text"].startswith("## Few-Shot Examples")
    for i, (sid, label) in enumerate(examples):
        title, image, text = parts[3*i:3*i+3]
        assert title["text"] == f"### Example: {label} ({sid})\n"
        folder = resources.joinpath("fewshot", sid)
        assert image["image_url"]["url"] == "data:image/png;base64," + base64.b64encode(
            folder.joinpath("lightcurve.png").read_bytes()).decode()
        md = folder.joinpath("analysis.md").read_text()
        before, raw = md.split("## Section 3:")
        assert text["text"] == before + "## Section 4:" + raw.split("## Section 4:")[1] + "\n"
    header, marker, image, report = parts[3*len(examples):]
    assert "peak=900 uJy" in header["text"]
    assert marker["text"] == "[Image: lightcurve]\n"
    assert base64.b64decode(image["image_url"]["url"].split(",")[1]) == plot
    assert report["text"] == "| Peak flux | 900 uJy |\n## Section 4: protocol"


def test_config_uses_explicit_file_for_state_and_rejects_typo(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[batch]\nstate_path="local.sqlite"\n[selection]\nmax_missing_nights=6\n')
    cfg = Config.from_toml(path)
    assert cfg.state_path == str(tmp_path / "local.sqlite")
    assert cfg.max_missing_nights == 6
    path.write_text('[selection]\nmaximum_missing_nights=6\n')
    with pytest.raises(ValueError):
        Config.from_toml(path)


@pytest.mark.parametrize("wrap", ["{}", "prefix {} suffix", "```json\n{}\n```", "```\n{}\n```",
                                  "```json\n{}", "{}\n```"])
def test_v2_parser_preserves_nested_output(wrap):
    result = {"classification": {"label": "Unsure", "confidence": "low", "score": .4,
                                 "unsure_preference": "TDE"},
              "reasoning": {"primary_signal": "rise", "indicators": []},
              "host_galaxy": {"available": False}, "quality": {"flags": []}}
    assert parse_response(wrap.format(json.dumps(result))) == result
    raw = '```json\n{"classification":'
    assert parse_response(raw) == {"error": "json_parse_failed", "raw": raw}
