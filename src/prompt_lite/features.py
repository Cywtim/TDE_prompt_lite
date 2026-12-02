"""As-of-night event summaries. Observed rises, peaks and onset bounds are distinct."""
from __future__ import annotations

import math

import numpy as np

from .selection import nightly_series


def _quiet_reference(s, anchor):
    """Require at least two mutually consistent pre-trigger nights to propose a baseline."""
    stop = anchor + 1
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
    level_error = float(max(scatter, np.median(e[mask])) / math.sqrt(np.count_nonzero(mask)))
    return level, scatter, level_error


def _rate(s, first, last):
    if last <= first:
        return None
    dt = float(s.mjd[last] - s.mjd[first])
    if dt <= 0:
        return None
    return {"interval_days": dt, "delta_ujy": float(s.flux[last] - s.flux[first]),
            "rate_ujy_per_day": float((s.flux[last] - s.flux[first]) / dt),
            "rate_error_ujy_per_day": float(np.hypot(s.error[first], s.error[last]) / dt)}


def _last_rise_start(s, anchor):
    """Observed increasing run extending backward from the trigger's earliest night."""
    while anchor > 0 and s.flux[anchor - 1] < s.flux[anchor]:
        anchor -= 1
    return anchor


def _supported_high(s, end, begin=0):
    """Brightest two-night-supported level in the specified history (or None)."""
    if end - begin < 2:
        return None
    # Select the highest floor reached by *two* adjacent measured nights.
    pair = begin + int(np.argmax(np.minimum(s.flux[begin:end-1], s.flux[begin+1:end])))
    return pair if s.flux[pair] <= s.flux[pair + 1] else pair + 1


def _band_features(s, anchor):
    f, e = s.flux, s.error
    end = len(f) - 1
    start = _last_rise_start(s, anchor)
    baseline = _quiet_reference(s, anchor)
    state = "onset_unconstrained"
    onset = previous = None
    boundary = None
    # A return needs independent faint measurements precise enough to distinguish
    # them from the current bright state. A single low point or a gap cannot split events.
    if baseline is not None:
        level, scatter, level_error = baseline
        bright_amp = float(np.max(f[anchor:]) - level)
        noise = np.hypot(np.hypot(e, scatter), level_error)
        quiet = (np.abs(f - level) <= 2 * noise) & (bright_amp >= 3 * noise)
        bright = f > level + 3 * noise
        adjacent = np.flatnonzero(quiet[:-1] & quiet[1:]) + 1
        quiet_ends = adjacent[adjacent <= anchor]
        if len(quiet_ends):
            boundary = int(quiet_ends[-1])
            active = np.flatnonzero(bright & (np.arange(len(f)) > boundary))
            # More than one supported bright night is needed to bind a new event.
            if len(active) >= 2:
                first_active = int(active[0])
                start = first_active
                onset = {"last_quiet": s.sample(boundary), "first_elevated": s.sample(first_active)}
                state = "bounded_by_quiet_measurements"
                old = _supported_high(s, boundary)
                if old is not None and bright[old]:
                    previous = {"supported_high": s.sample(old), "amplitude_ujy": float(f[old] - level),
                                "returned_to_baseline": s.sample(boundary)}
            else:
                boundary = None

    # A bright earlier episode separated from the last rise by a deep but unconfirmed dip
    # can still belong to the same event. Restrict rates to observed local changes.
    local = _last_rise_start(s, anchor)
    high = _supported_high(s, local, 0 if boundary is None else boundary + 1)
    if high is not None:
        high_to_low = f[high] - f[local]
        if high_to_low > 3 * np.hypot(e[high], e[local]) and end > local:
            state, onset, start = "possible_rebrightening_boundary_uncertain", None, local
            previous = {"earlier_supported_high": s.sample(high), "later_low": s.sample(local),
                        "return_to_baseline_confirmed": False}
    history = {
        "state": state,
        "pre_window_nights": int(start),
        "pre_window_span_days": float(s.mjd[start - 1] - s.mjd[0]) if start >= 2 else None,
        "baseline_ujy": baseline[0] if baseline else None,
        "baseline_scatter_ujy": baseline[1] if baseline else None,
        "baseline_error_ujy": baseline[2] if baseline else None,
        "earlier_activity": previous,
    }
    ix = start + int(np.argmax(f[start:]))
    peak = None
    # A single outstanding measurement cannot measure a peak: require a bracketed
    # maximum, elevated neighboring nights and a significant later drop.
    if start < ix < end and baseline and onset:
        level, scatter, _ = baseline
        excursion = f[ix] - level
        support = max(3 * scatter, .3 * excursion)
        both = (f[ix - 1] - level > max(support, 3 * e[ix-1])
                and f[ix + 1] - level > max(support, 3 * e[ix+1]))
        if both and (f[ix] - f[end]) > 3 * np.hypot(e[ix], e[end]):
            peak = s.sample(ix)
    rise_bounds = None
    if peak is not None and onset is not None:
        rise_bounds = [float(s.mjd[ix] - onset["first_elevated"]["mjd"]),
                       float(s.mjd[ix] - onset["last_quiet"]["mjd"])]
    event = {
        "window_start_mjd": float(s.mjd[start]), "window_end_mjd": float(s.mjd[-1]),
        "window_nights": int(end - start + 1), "onset_bounds": onset,
        "observed_max": s.sample(ix), "supported_peak": peak,
        "observed_change": _rate(s, start, end),
        "latest_step": _rate(s, end - 1, end) if end else None,
        "decline_from_peak": _rate(s, ix, end) if peak else None,
        "time_to_peak_bounds_days": rise_bounds,
        "amplitude_above_baseline_ujy": float(f[ix] - baseline[0]) if onset and baseline else None,
    }
    return event, history, start


def _color(left, right, left_start, right_start, tolerance):
    """One-to-one nearest nightly measurements, using only significant positive flux."""
    a = np.arange(left_start, len(left.flux))
    b = np.arange(right_start, len(right.flux))
    a = a[left.flux[a] >= 3 * left.error[a]]
    b = b[right.flux[b] >= 3 * right.error[b]]
    if not len(a) or not len(b):
        return {"pairs": 0}
    order = np.searchsorted(right.mjd[b], left.mjd[a])
    before = b[np.clip(order - 1, 0, len(b) - 1)]
    after = b[np.minimum(order, len(b) - 1)]
    candidate = np.where(np.abs(right.mjd[before] - left.mjd[a]) <= np.abs(right.mjd[after] - left.mjd[a]),
                         before, after)
    gaps = np.abs(left.mjd[a] - right.mjd[candidate])
    eligible = np.flatnonzero(gaps <= tolerance)
    used, pairs = set(), []
    for i in eligible[np.argsort(gaps[eligible], kind="stable")]:
        j = int(candidate[i])
        if j not in used:
            pairs.append((a[i], j))
            used.add(j)
    if not pairs:
        return {"pairs": 0}
    pairs.sort()
    i, j = np.asarray(pairs).T
    colour = -2.5 * np.log10(left.flux[i] / right.flux[j])
    error = 2.5 / math.log(10) * np.hypot(left.error[i] / left.flux[i], right.error[j] / right.flux[j])
    dt = float((left.mjd[i[-1]] + right.mjd[j[-1]] - left.mjd[i[0]] - right.mjd[j[0]]) / 2)
    return {"pairs": len(i), "median_mag": float(np.median(colour)),
            "latest_mag": float(colour[-1]), "latest_error_mag": float(error[-1]),
            "trend_mag_per_day": float((colour[-1] - colour[0]) / dt) if dt > 0 else None,
            "trend_error_mag_per_day": float(np.hypot(error[0],error[-1])/dt) if dt > 0 else None,
            "max_pair_gap_days": float(np.max(np.abs(left.mjd[i] - right.mjd[j])))}


def extract_features(curve, as_of_night, selection, config):
    """Pure, deterministic as-of extraction from the full history available at D."""
    series = nightly_series(curve, as_of_night)
    anchors = {}
    for trigger in selection.get("triggers", []):
        for band, evidence in trigger.get("evidence", {}).items():
            night = evidence["samples"][0]["night"]
            anchors[band] = min(anchors.get(band, night), night)
    first_trigger = min(anchors.values()) if anchors else None
    events, histories, coverage, starts = {}, {}, {}, {}
    for band, s in series.items():
        gap = np.diff(s.mjd)
        coverage[band] = {
            "measurements": int(s.count.sum()), "observed_nights": len(s.night),
            "span_days": float(s.mjd[-1] - s.mjd[0]),
            "median_gap_days": float(np.median(gap)) if len(gap) else None,
            "max_gap_days": float(np.max(gap)) if len(gap) else None,
        }
        if first_trigger is not None and s.night[-1] < first_trigger:
            histories[band] = {"state": "only_historical_coverage"}
            continue
        if first_trigger is None:
            anchor = max(len(s.night) - 3, 0)
        else:
            anchor = int(np.searchsorted(s.night, anchors.get(band, first_trigger)))
        events[band], histories[band], starts[band] = _band_features(s, anchor)
    colors = {}
    for a, b in (("g", "r"), ("u", "g")):
        if a in starts and b in starts:
            colors[a+"-"+b] = _color(series[a], series[b], starts[a], starts[b], config.color_gap_days)
    if "u" in starts and "r" in starts and not all(
            colors.get(key, {}).get("pairs") for key in ("u-g", "g-r")):
        colors["u-r"] = _color(series["u"], series["r"], starts["u"], starts["r"], config.color_gap_days)
    return {"as_of_night": int(as_of_night), "photometry_kind": curve.photometry_kind,
            "coverage": coverage, "events_by_band": events, "history_by_band": histories,
            "event_colors": colors}
