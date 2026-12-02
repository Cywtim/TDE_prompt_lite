"""Lightweight observed rises. All comparisons are within one band and use closed nights."""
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


def select_curve(curve, as_of_night: int, config):
    bands = nightly_series(curve, as_of_night, latest=3)
    result = {"selected_now": False, "as_of_night": int(as_of_night), "reasons": [], "triggers": []}
    updated = curve.quality.get("updated_bands", bands)
    current = {b for b, s in bands.items() if b in updated and s.night[-1] == as_of_night}
    if not current:
        result["reasons"] = ["no_new_trigger" if len(curve.night_id) else "invalid_photometry"]
        return result
    if config.selection_mode == "all_updated":
        result.update(selected_now=True, triggers=[{"rule": "all_updated", "bands": [], "evidence": {}}])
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
