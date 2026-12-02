import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from prompt_lite import Config, from_wfst_csv, from_wfst_sources, select_curve, extract_features


CFG = Config()


def row(night, f, b="g", e=1):
    return {"night_id": night, "mjd": 60000.4 + night, "band": b, "psf_flux": f / 1000,
            "psf_flux_err": e / 1000}


def gate(rows, day):
    return select_curve(from_wfst_sources("42", rows), day, CFG)


def analyze(rows, day):
    curve = from_wfst_sources("42", rows)
    selected = select_curve(curve, day, CFG)
    return extract_features(curve, day, selected, CFG)


class AdapterTests(unittest.TestCase):
    def test_wfst_csv_units_timezone_ids_and_quality(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, "example.csv")
            path.write_text("mjd,band,psf_flux,psf_flux_err\n61000.01,WFST-g,-0.05,0.001\n"
                            "61000.2,r,0.002,0.0001\n61000.2,r,0.003,0\n61001,i,0.003,0.001\n")
            oid = 2**62 + 42
            curve = from_wfst_csv(path, oid)
        self.assertEqual(curve.object_id, str(oid))
        self.assertEqual(curve.night_id.tolist(), [60999, 61000])
        self.assertEqual(curve.flux_ujy.tolist(), [-50, 2])
        self.assertEqual(curve.flux_err_ujy.tolist(), [1, 0.1])
        self.assertEqual(curve.quality["excluded"], {"invalid_error": 1, "unsupported_band": 1})

    def test_conflicting_exposures_and_catalog(self):
        rows = [dict(row(1, f), detectorID=0, visitID=5) for f in (3, 4)]
        context = {"ra": 10, "dec": 0, "reference": {"gaia": [
            {"ra": 11, "dec": 0, "source_id": "sensitive", "parallax": 100},
            {"ra": 10.0001, "dec": 0, "source_id": "sensitive", "parallax": 1}],
            "host_nuclear_offset_arcsec": .1, "unwise": [{"w1mag": 10, "w2mag": 9}]}}
        curve = from_wfst_sources("42", rows, context=context)
        self.assertEqual(curve.quality["excluded"], {"conflicting_exposure": 2})
        self.assertEqual(curve.context["gaia"]["parallax"], 1)
        self.assertAlmostEqual(curve.context["gaia"]["match_sep_arcsec"], .36)
        self.assertEqual(curve.context["wise"]["w1_w2"], 1)
        self.assertNotIn("sensitive", json.dumps(curve.context))
        self.assertNotIn("host_nuclear_offset_arcsec", curve.context)


class GateTests(unittest.TestCase):
    def test_night_weights_and_no_as_of_leak(self):
        rows = [row(1, 2), row(1, 4, e=2), row(2, 2.5), row(3, 5), row(4, -1)]
        self.assertFalse(gate(rows, 2)["selected_now"])
        selected = gate(rows, 3)["triggers"][0]["evidence"]["g"]
        self.assertAlmostEqual(selected["samples"][0]["flux_ujy"], 2.4)
        self.assertFalse(gate(rows, 4)["selected_now"])
        self.assertFalse(gate(rows, 5)["selected_now"])

    def test_gap_boundaries(self):
        for nights, expected in [([1, 42, 43], True), ([1, 7, 44], False)]:
            self.assertEqual(gate([row(n, f) for f,n in enumerate(nights)], nights[-1])["selected_now"], expected)
        for dates, expected in [((1, 7, 3, 9), True), ((1, 42, 1, 42), True),
                                ((1, 43, 1, 43), False), ((1, 7, 10, 44), False)]:
            n, n2, m, m2 = dates
            rows = [row(n, 8), row(n2, 12), row(m, 20, "r"), row(m2, 25, "r")]
            self.assertEqual(gate(rows, max(dates))["selected_now"], expected)

    def test_only_updated_band_can_trigger_on_D(self):
        rows = [row(1, 8), row(2, 10), row(3, 12), row(3, 20, "r")]
        curve = from_wfst_sources("x", rows)
        curve.quality["updated_bands"] = ["r"]
        self.assertFalse(select_curve(curve, 3, CFG)["selected_now"])
        self.assertTrue(select_curve(curve, 3, Config(selection_mode="all_updated"))["selected_now"])
        curve.quality["updated_bands"] = []
        self.assertFalse(select_curve(curve, 3, Config(selection_mode="all_updated"))["selected_now"])

    def test_cannot_skip_decline_or_mix_pairs(self):
        self.assertFalse(gate([row(1, 1),row(2, 3),row(3, 2),row(4, 4)],4)["selected_now"])
        self.assertFalse(gate([row(1, 1),row(2, 2, "r"),row(3, 3)],3)["selected_now"])


class FeatureTests(unittest.TestCase):
    def test_confirmed_recovery_preceding_weaker_flare(self):
        flux = [0, 0, 40, 50, 0, 0, 6, 10, 14, 2]
        rows = [row(i, f, e=.25) for i, f in enumerate(flux)]
        features = analyze(rows, 8)
        self.assertEqual(features["events_by_band"]["g"]["observed_max"]["flux_ujy"], 14)
        self.assertIsNone(features["events_by_band"]["g"]["time_to_peak_bounds_days"])
        history = features["history_by_band"]["g"]
        self.assertEqual(history["state"], "bounded_by_quiet_measurements")
        self.assertEqual(history["earlier_activity"]["returned_to_baseline"]["night"], 5)
        self.assertEqual(analyze(rows[:-1], 8), features)

    def test_missing_valley_means_rebrightening_uncertain(self):
        rows = [row(n, f, e=.25) for n, f in ((0,0),(1,0),(2,40),(3,50),(25,6),(26,10),(27,14))]
        f = analyze(rows, 27)
        self.assertEqual(f["history_by_band"]["g"]["state"], "possible_rebrightening_boundary_uncertain")
        self.assertIsNone(f["events_by_band"]["g"]["onset_bounds"])
        self.assertIsNone(f["events_by_band"]["g"]["amplitude_above_baseline_ujy"])

    def test_colors_do_not_extrapolate(self):
        rows = [row(1, 8),row(7, 12),row(3, 20,"r"),row(9, 25,"r")]
        self.assertEqual(analyze(rows,9)["event_colors"]["g-r"], {"pairs": 0})
        rows = [row(1, 8),row(7, 12),row(1, 12,"r"),row(7, 15,"r")]
        self.assertEqual(analyze(rows,7)["event_colors"]["g-r"]["pairs"], 2)
