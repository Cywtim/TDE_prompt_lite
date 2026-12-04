"""Nightly activity and rise selection. All comparisons are within one band and use closed nights."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np


@dataclass(frozen=True)
class Nights:
    night: np.ndarray
    mjd: np.ndarray
    flux: np.ndarray
    error: np.ndarray
    count: np.ndarray
    scatter: np.ndarray

    def sample(self, index):
        return {
            "night": int(self.night[index]), "mjd": float(self.mjd[index]),
            "flux_ujy": float(self.flux[index]), "error_ujy": float(self.error[index]),
            "n": int(self.count[index]), "scatter_ujy": float(self.scatter[index]),
        }


def nightly_series(curve, as_of_night, *, latest=None):
    """Inverse-variance nightly means in each band, using no measurements after D."""
    bands = {}
    usable = curve.night_id <= as_of_night
    for band in ("u", "g", "r"):
        idx = np.flatnonzero(usable & (curve.band == band))
        if not len(idx):
            continue
        nights = curve.night_id[idx]
        if np.any(nights[1:] < nights[:-1]):
            order = np.argsort(nights, kind="stable")
            nights, idx = nights[order], idx[order]
        starts = np.concatenate(([0], np.flatnonzero(nights[1:] != nights[:-1]) + 1))
        if latest is not None and len(starts) > latest:
            begin = starts[-latest]
            idx, nights, starts = idx[begin:], nights[begin:], starts[-latest:] - begin
        count = np.diff(np.append(starts, len(idx)))
        errors = curve.flux_err_ujy[idx]
        reference_error = np.minimum.reduceat(errors, starts)
        weights = (np.repeat(reference_error, count) / errors) ** 2
        sum_weight = np.add.reduceat(weights, starts)
        normalized = weights / np.repeat(sum_weight, count)
        # Center at each group's first exposure. Equal fluxes stay exactly equal
        # across nights with different weighting and MJD averages retain precision.
        flux0 = curve.flux_ujy[idx[starts]]
        time0 = curve.time_mjd[idx[starts]]
        flux = flux0 + np.add.reduceat(normalized * (curve.flux_ujy[idx] - np.repeat(flux0, count)), starts)
        mjd = time0 + np.add.reduceat(normalized * (curve.time_mjd[idx] - np.repeat(time0, count)), starts)
        residual = curve.flux_ujy[idx] - np.repeat(flux, count)
        scatter = np.sqrt(np.add.reduceat(normalized * residual**2, starts))
        bands[band] = Nights(nights[starts], mjd, flux, reference_error / np.sqrt(sum_weight), count, scatter)
    return bands


def quiet_reference(s, stop):
    """Require at least two mutually consistent pre-trigger nights to propose a baseline."""
    f, e = s.flux[:stop], s.error[:stop]
    if len(f) < 2:
        return None
    stable = np.abs(np.diff(f)) <= 2 * np.hypot(e[:-1], e[1:])
    centres = ((f[:-1] + f[1:]) / 2)[stable]
    if not len(centres):
        return None
    # The lower supported flux level is a candidate quiescent level in the observed band.
    level = float(np.quantile(centres, .25, method="lower"))
    scale = float(np.median(e))
    mask = np.abs(f - level) <= 2 * np.hypot(e, scale)
    if np.count_nonzero(mask) < 2:
        return None
    level = float(np.median(f[mask]))
    scatter = float(1.4826 * np.median(np.abs(f[mask] - level)))
    level_error = float(max(scatter, np.median(e[mask])) / np.sqrt(np.count_nonzero(mask)))
    return level, scatter, level_error


def _activity_evidence(series, count, config):
    """Evaluate the latest one or two nights in the band's own flux system."""
    n = len(series.night)
    if n < count + 1:
        return None, "insufficient_nights"
    # Reserve the same two-night tail for both rules so a bright penultimate
    # night cannot raise the baseline used to evaluate the newest point.
    baseline = quiet_reference(series, n - 2)
    start = n - count
    if baseline is None:
        first = max(0, n - 3)
        level, scatter, level_error = float(series.flux[first]), 0.0, float(series.error[first])
        reference = {"reference_sample": series.sample(first)}
    else:
        first = start
        level, scatter, level_error = baseline
        reference = {"baseline_ujy": level, "baseline_scatter_ujy": scatter,
                     "baseline_error_ujy": level_error, "history_nights": n - 2}
    if series.mjd[-1] - series.mjd[first] > config.max_event_span_days:
        return None, "event_span_exceeded"
    noise = np.hypot(series.error[start:], np.hypot(scatter, level_error))
    excess = series.flux[start:] - level
    significance = excess / noise
    if not np.all(significance >= config.activity_sigma):
        return None, "tail_not_significantly_elevated"
    samples = [series.sample(i) for i in range(start, n)]
    if baseline is None:
        samples.insert(0, reference["reference_sample"])
    return {**reference, "samples": samples, "excess_ujy": excess.tolist(),
            "combined_error_ujy": noise.tolist(), "significance_sigma": significance.tolist(),
            "threshold_sigma": config.activity_sigma}, None


def _cross_band_triggers(bands, current, config):
    evidence = {}
    for band, series in bands.items():
        info, _ = _activity_evidence(series, 1, config)
        if info is not None:
            evidence[band] = info
    for pair in combinations(evidence, 2):
        active = [b for b in pair if b in current]
        if not active or all("reference_sample" in evidence[b] for b in pair):
            continue
        times = [evidence[b]["samples"][-1]["mjd"] for b in pair]
        separation = abs(times[1] - times[0])
        span = max(times) - min(evidence[b]["samples"][0]["mjd"] for b in pair)
        if separation <= config.cross_band_max_days and span <= config.max_event_span_days:
            yield {"rule": "mad_cross_band", "bands": list(pair), "current_bands": active,
                   "support_bands": [b for b in pair if b not in active],
                   "cross_band_gap_days": separation, "span_days": span,
                   "evidence": {b: evidence[b] for b in pair}}


def select_curve(curve, as_of_night: int, config):
    bands = nightly_series(curve, as_of_night, latest=None if config.selection_mode == "mad_active" else 3)
    result = {"selected_now": False, "as_of_night": int(as_of_night), "reasons": [], "triggers": []}
    updated = curve.quality.get("updated_bands", bands)
    current = {b for b, s in bands.items() if b in updated and s.night[-1] == as_of_night}
    if not current:
        result["reasons"] = ["no_new_trigger" if len(curve.night_id) else "invalid_photometry"]
        return result
    if config.selection_mode == "all_updated":
        result.update(selected_now=True, triggers=[{"rule": "all_updated", "bands": [], "evidence": {}}])
        return result

    if config.selection_mode == "mad_active":
        reasons = set()
        for band in sorted(current):
            info, reason = _activity_evidence(bands[band], 2, config)
            if info is None:
                reasons.add(reason)
                continue
            samples = info["samples"]
            span = samples[-1]["night"] - samples[0]["night"] + 1
            rule = "recent_two_nights_above_reference" if "reference_sample" in info else "mad_two_elevated_nights"
            result["triggers"].append({"rule": rule, "bands": [band], "evidence": {band: info},
                                       "span_days": samples[-1]["mjd"] - samples[0]["mjd"],
                                       "span_nights": span, "missing_nights": span - len(samples)})
        if len(bands) > 1:
            result["triggers"].extend(_cross_band_triggers(bands, current, config))
        result["selected_now"] = bool(result["triggers"])
        if not result["selected_now"]:
            result["reasons"] = sorted(reasons)
        return result

    candidates = [((b,), 3, "single_band_three_nights") for b in bands]
    candidates += [(pair, 2, "two_bands_two_nights_each") for pair in combinations(bands, 2)]
    reasons = set()
    for names, n, rule in candidates:
        if not current.intersection(names):
            continue
        if any(len(bands[b].night) < n for b in names):
            reasons.add("insufficient_nights")
            continue
        dates = {int(day) for b in names for day in bands[b].night[-n:]}
        span = max(dates) - min(dates) + 1
        missing = span - len(dates)
        if span > config.max_missing_nights + 3 or missing > config.max_missing_nights:
            reasons.add("gap_limit_exceeded")
            continue
        if not all(np.all(np.diff(bands[b].flux[-n:]) > 0) for b in names):
            reasons.add("non_increasing")
            continue
        evidence = {}
        for b in names:
            series = bands[b]
            evidence[b] = {
                "samples": [series.sample(i) for i in range(-n, 0)],
                "interval_days": np.diff(series.mjd[-n:]).tolist(),
                "delta_ujy": np.diff(series.flux[-n:]).tolist(),
                "delta_error_ujy": np.hypot(series.error[-n:-1], series.error[-n+1:]).tolist(),
            }
        result["triggers"].append({"rule": rule, "bands": list(names), "evidence": evidence,
                                   "span_nights": span, "missing_nights": missing})
    result["selected_now"] = bool(result["triggers"])
    if not result["selected_now"]:
        result["reasons"] = sorted(reasons)
    return result
