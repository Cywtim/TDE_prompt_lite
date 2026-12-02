from pathlib import Path

import pytest

from prompt_lite import Config, from_wfst_csv, select_curve


@pytest.mark.parametrize("source, night, rising, rule, band, tail_flux", [
    ("SN_2026fcn", 61122, True, "mad_two_elevated_nights", "g", (30.927, 41.434)),
    ("SN_2025jgq", 60884, False, "mad_two_elevated_nights", "r", (50.166, 40.505)),
    ("TDE_2025cyj", 61121, True, None, None, None),
    ("SN_2026abgb", 61321, False, "recent_two_nights_above_reference", "g", (607.716, 445.901)),
])
def test_wfst_last_observed_night(source, night, rising, rule, band, tail_flux):
    curve = from_wfst_csv(Path(__file__).with_name(f"{source}.csv"))
    assert curve.night_id.max() == night
    assert select_curve(curve, night, Config(selection_mode="rising"))["selected_now"] is rising

    result = select_curve(curve, night, Config())
    assert result["selected_now"] is (rule is not None)
    if rule is None:
        assert result["reasons"] == ["tail_not_significantly_elevated"]
        return

    trigger, = result["triggers"]
    assert (trigger["rule"], trigger["bands"]) == (rule, [band])
    evidence = trigger["evidence"][band]
    samples = evidence["samples"][-2:]
    assert samples[-1]["night"] == night
    assert [s["flux_ujy"] for s in samples] == pytest.approx(tail_flux, abs=0.001)
    assert all(delta >= 3 * sigma for delta, sigma in
               zip(evidence["excess_ujy"], evidence["combined_error_ujy"], strict=True))


@pytest.mark.parametrize("source, night, band, expected", [
    ("SN_2024jbb", 60485, "r", "mad_two_elevated_nights"),
    ("SN_2026cnu", 61167, "g", "mad_two_elevated_nights"),
    ("AT_2026pfl", 61208, "r", "mad_two_elevated_nights"),
    ("AT_2026oyi", 61197, "r", "recent_two_nights_above_reference"),
    ("AT_2025xpm", 60987, None, "tail_not_significantly_elevated"),
    ("SN_2026lfo", 61273, "r", "mad_two_elevated_nights"),
])
def test_default_selection_on_additional_sources(source, night, band, expected):
    config = Config()
    assert config.selection_mode == "mad_active"
    curve = from_wfst_csv(Path(__file__).with_name(f"{source}.csv"))
    assert curve.night_id.max() == night
    result = select_curve(curve, night, config)
    assert result["selected_now"] is (band is not None)
    if band is None:
        assert result["reasons"] == [expected]
    else:
        trigger, = result["triggers"]
        assert (trigger["rule"], trigger["bands"]) == (expected, [band])


@pytest.mark.parametrize("source, night, band, missing, expected, passes_40", [
    ("SN_2025cek", 61224, "g", 42, "mad_two_elevated_nights", False),
    ("AT_2023zyp", 61185, "u", 62, "recent_two_nights_above_reference", False),
    ("SN_2018muz", 61262, "g", 87, "recent_two_nights_above_reference", False),
    ("SN_2023yfh", 61076, "g", 97, "recent_two_nights_above_reference", False),
    ("AT_2024sgk", 61282, "g", 30, "mad_two_elevated_nights", True),
    ("TDE_2026dmt", 61114, "g", 35, "recent_two_nights_above_reference", True),
    ("SN_2023uwh", 61107, "g", 130, "gap_limit_exceeded", False),
    ("SN_2023tyz", 61286, "r", 320, "gap_limit_exceeded", False),
    ("SN_2024npp", 60497, "r", 8, "tail_not_significantly_elevated", False),
    ("TDE_2024aepd", 61270, "r", 12, "tail_not_significantly_elevated", False),
])
def test_100_night_limit_on_wfst_sources(source, night, band, missing, expected, passes_40):
    curve = from_wfst_csv(Path(__file__).with_name(f"{source}.csv"))
    assert curve.night_id.max() == night
    assert select_curve(curve, night, Config(max_missing_nights=40))["selected_now"] is passes_40
    result = select_curve(curve, night, Config())
    if expected in {"gap_limit_exceeded", "tail_not_significantly_elevated"}:
        assert not result["selected_now"]
        assert result["reasons"] == [expected]
    else:
        assert result["selected_now"]
        trigger, = result["triggers"]
        assert (trigger["rule"], trigger["bands"], trigger["missing_nights"]) == (expected, [band], missing)
