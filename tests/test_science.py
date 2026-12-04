import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from prompt_lite import Config, from_wfst_csv, from_wfst_sources, select_curve, extract_features


CFG = Config(selection_mode="rising")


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
        for nights, expected in [([1, 102, 103], True), ([1, 7, 104], False)]:
            self.assertEqual(gate([row(n, f) for f,n in enumerate(nights)], nights[-1])["selected_now"], expected)
        for dates, expected in [((1, 7, 3, 9), True), ((1, 102, 1, 102), True),
                                ((1, 103, 1, 103), False), ((1, 7, 10, 104), False)]:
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


class ActiveTailTests(unittest.TestCase):
    def select(self, values, *, error=1, cfg=None):
        rows = [row(i, f, e=error) for i, f in enumerate(values)]
        return select_curve(from_wfst_sources("x", rows), len(rows)-1, cfg or Config())

    def test_rise_plateau_and_post_peak(self):
        for tail in ([8, 16], [12, 12], [16, 8]):
            with self.subTest(tail=tail):
                gate = self.select([0, 0, 0, *tail])
                trigger, = gate["triggers"]
                self.assertEqual(trigger["rule"], "mad_two_elevated_nights")
                info = trigger["evidence"]["g"]
                self.assertEqual(info["baseline_ujy"], 0)
                self.assertEqual(info["excess_ujy"], tail)
        for values in ([0, 0, 0, 40], [0, 0, 40, 0], [0, 0, 1, 2], [0, 0, -8, -16]):
            self.assertFalse(self.select(values)["selected_now"])
        self.assertFalse(self.select([0, 0, 8, 16], error=6)["selected_now"])

    def test_mad_and_threshold(self):
        values = [-1, 0, 1, 0, -1, 1, 4, 5]
        self.assertFalse(self.select(values)["selected_now"])
        gate = self.select(values, cfg=Config(activity_sigma=2))
        info = gate["triggers"][0]["evidence"]["g"]
        self.assertAlmostEqual(info["baseline_scatter_ujy"], 1.4826)
        self.assertEqual(info["threshold_sigma"], 2)

    def test_sparse_history(self):
        gate = self.select([0, 16, 8])
        trigger, = gate["triggers"]
        self.assertEqual(trigger["rule"], "recent_two_nights_above_reference")
        self.assertNotIn("baseline_ujy", trigger["evidence"]["g"])
        for values in ([0, 16], [0, 1, 16], [12, 8, 1]):
            self.assertFalse(self.select(values)["selected_now"])

    def test_as_of_gap_and_updated_band(self):
        rows = [row(0, 0), row(1, 0), row(80, 12), row(581, 8), row(582, 0)]
        curve = from_wfst_sources("x", rows)
        self.assertEqual(select_curve(curve, 581, Config())["reasons"], ["event_span_exceeded"])
        self.assertTrue(select_curve(curve, 581, Config(max_event_span_days=501))["selected_now"])
        curve.quality["updated_bands"] = ["r"]
        self.assertFalse(select_curve(curve, 581, Config(max_event_span_days=501))["selected_now"])

    def test_default_allows_exactly_500_elapsed_days(self):
        curve = from_wfst_sources("x", [row(0, 0), row(1, 0), row(80, 12), row(580, 8)])
        trigger, = select_curve(curve, 580, Config())["triggers"]
        self.assertEqual(trigger["span_days"], 500)
        self.assertFalse(select_curve(curve, 580, Config(max_event_span_days=499.99))["selected_now"])

    def test_cross_band_uses_latest_per_band_within_14_days(self):
        rows = [row(1, 0), row(2, 0), row(3, 0), row(10, 12),
                row(5, 100, "r"), row(24, 115, "r")]
        gate = lambda data, day, cfg=Config(): select_curve(from_wfst_sources("x", data), day, cfg)
        trigger, = gate(rows, 24)["triggers"]
        self.assertEqual(trigger["current_bands"], ["r"])
        self.assertEqual(trigger["support_bands"], ["g"])
        self.assertEqual(trigger["cross_band_gap_days"], 14)
        self.assertIn("reference_sample", trigger["evidence"]["r"])
        self.assertIn("baseline_ujy", trigger["evidence"]["g"])
        self.assertFalse(gate(rows, 24, Config(cross_band_max_days=13.9))["selected_now"])
        self.assertFalse(gate(rows + [row(20, 0)], 24)["selected_now"])
        self.assertFalse(gate(rows + [row(20, 0)], 23)["selected_now"])
        self.assertFalse(gate(rows[2:], 24)["selected_now"])  # both sides only have single references

    def test_cross_band_joint_window_includes_single_night_reference(self):
        rows = [row(0, 100, "r"), row(495, 110, "r"), row(490, 0), row(491, 0),
                row(492, 0), row(500, 10)]
        def select(cfg):
            return select_curve(from_wfst_sources("x", rows), 500, cfg)
        trigger, = select(Config())["triggers"]
        self.assertEqual(trigger["span_days"], 500)
        self.assertFalse(select(Config(max_event_span_days=499))["selected_now"])

    def test_declining_tail_keeps_earlier_peak_in_features(self):
        curve = from_wfst_sources("x", [row(i, f) for i, f in enumerate([0, 0, 10, 20, 32, 22, 13, 9])])
        selection = select_curve(curve, 7, Config())
        self.assertTrue(selection["selected_now"])
        features = extract_features(curve, 7, selection, Config())
        event = features["events_by_band"]["g"]
        self.assertEqual(event["supported_peak"]["night"], 4)
        self.assertLess(event["decline_from_peak"]["rate_ujy_per_day"], 0)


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
