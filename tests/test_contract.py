from collections import Counter
from importlib.resources import files
import json

import pytest

from prompt_lite import Config, build_messages, parse_response


def test_default_few_shot_contains_remote_wfst_reports_in_order():
    resource = files("prompt_lite").joinpath("resources/fewshot_wfst.json")
    rows = json.loads(resource.read_text(encoding="utf-8"))
    assert Counter(row["label"] for row in rows) == {"TDE": 2, "SN": 2, "AGN": 2, "Others": 6}
    system, target = build_messages({"night": 61000}, {}, {})
    assert [system["role"], target["role"]] == ["system", "user"]
    expected = [f"### Example: {row['label']} ({row['source_id']})\n\n{row['report']}" for row in rows]
    assert system["content"].endswith("\n\n".join(expected))
    assert json.loads(target["content"])["light_curve"] == {"night": 61000}


@pytest.mark.parametrize("target, omitted", [
    ("WFST_10644045650985559", "WFST_10644045650985559"),
    ("10644045650985559", "WFST_10644045650985559"),
    ("WFST J081300.60+210910.1", "WFST_J081300.60+210910.1_test"),
])
def test_target_is_excluded_from_its_own_examples(target, omitted):
    system, _ = build_messages({}, {}, {}, object_id=target)
    assert system["content"].count("### Example:") == 11
    assert omitted not in system["content"]


def test_config_uses_explicit_file_for_state_and_rejects_typo(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[batch]\nstate_path="local.sqlite"\n[selection]\nmax_missing_nights=6\n')
    cfg = Config.from_toml(path)
    assert cfg.state_path == str(tmp_path / "local.sqlite")
    assert cfg.max_missing_nights == 6
    path.write_text('[selection]\nmaximum_missing_nights=6\n')
    with pytest.raises(ValueError):
        Config.from_toml(path)


def test_unsure_leaning_requires_valid_json_contract():
    rec = {"label": "Unsure", "unsure_preference": "TDE", "reason_codes": ["BLUE"],
           "evidence_summary": "Blue rise with limited phase coverage.", "missing_evidence": ["decline"]}
    assert parse_response(json.dumps(rec))["tde_candidate"] is True
    rec["unsure_preference"] = None
    assert parse_response(json.dumps(rec))["tde_candidate"] is False
    rec.update(label="SN", unsure_preference="TDE")
    with pytest.raises(ValueError):
        parse_response(json.dumps(rec))
