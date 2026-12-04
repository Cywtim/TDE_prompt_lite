"""WFST v2 analysis.md sections used by the classifier.

Numerical routines and report tables from promt.py at 9e886f1.
The caller supplies adapted, chronologically sorted photometry in microjanskys.
"""
import numpy as np

BAND_STR = {1: "g", 2: "r", 3: "u"}

# ── Baseline detection params ──────────────────────
BASELINE_FRAC = 0.10          # |flux| < FRAC × per-band peak_flux = quiet
BASELINE_ABS_FLOOR = 30.0     # absolute floor (μJy)
BASELINE_MIN_CONSEC = 3       # minimum consecutive quiet points
BASELINE_MIN_SPAN = 5.0       # minimum MJD span for quiet block (days)
BASELINE_TAIL_FRAC = 0.20     # fraction of post-peak points for tail check
BASELINE_TAIL_MED_THRESH = 0.15  # tail median < THRESH × peak → quiet


def _interp_flux(target_mjd, ref_mjd, ref_flux):
    """Linearly interpolate ref flux to target_mjd using two nearest ref points.
    Falls back to nearest-neighbor if only 1 ref point or ref points at same MJD.
    Returns interpolated flux, or None if ref array is empty.
    """
    n_ref = len(ref_mjd)
    if n_ref == 0:
        return None
    if n_ref == 1:
        return float(ref_flux[0])

    # ref_mjd is sorted; find where target_mjd would be inserted
    ir = np.searchsorted(ref_mjd, target_mjd)

    if ir == 0:
        j0, j1 = 0, 1          # extrapolate forward from first two
    elif ir >= n_ref:
        j0, j1 = n_ref - 2, n_ref - 1  # extrapolate backward from last two
    else:
        j0, j1 = ir - 1, ir    # interpolate between bracketing points

    dt = ref_mjd[j1] - ref_mjd[j0]
    if dt < 1e-9:
        return float(ref_flux[j0])

    frac = (target_mjd - ref_mjd[j0]) / dt
    return float(ref_flux[j0] + frac * (ref_flux[j1] - ref_flux[j0]))


def _compute_pair_color(n, band, flux, mjd, idx_a, idx_b, b_a, b_b):
    """Compute mag-based and flux-based color for band pair (b_a - b_b).
    Uses linear interpolation to estimate the other band's flux at exactly
    the same MJD, then computes color at that moment.
    Returns (color_mag, color_flux) arrays of length n.
    """
    color_mag = np.full(n, np.nan)
    color_flux = np.zeros(n)
    if len(idx_a) == 0 or len(idx_b) == 0:
        return color_mag, color_flux

    # Pre-extract sorted MJD/flux arrays for each band (idx_a, idx_b are in MJD order)
    mjd_a, flux_a = mjd[idx_a], flux[idx_a]
    mjd_b, flux_b = mjd[idx_b], flux[idx_b]

    for i in range(n):
        if band[i] == b_a:
            # Point is in band A → interpolate band B flux to this MJD
            interp = _interp_flux(mjd[i], mjd_b, flux_b)
            if interp is None:
                continue
            color_flux[i] = flux[i] - interp
            if flux[i] > 0 and interp > 0:
                color_mag[i] = -2.5 * np.log10(flux[i] / interp)
        elif band[i] == b_b:
            # Point is in band B → interpolate band A flux to this MJD
            interp = _interp_flux(mjd[i], mjd_a, flux_a)
            if interp is None:
                continue
            color_flux[i] = interp - flux[i]
            if interp > 0 and flux[i] > 0:
                color_mag[i] = -2.5 * np.log10(interp / flux[i])
    return color_mag, color_flux


# ═══════════════════════════════════════════════════
# Per-band baseline detection
# ═══════════════════════════════════════════════════

def detect_baseline_per_band(arr):
    """Detect quiet baseline periods per-band independently.

    Each band has its own peak flux → own threshold. Quiet blocks are found
    independently per band (pre-peak and post-peak), then reported per band.

    Returns dict with per-band results, usable directly in analysis.md §2.5.
    """
    mjd = arr[:, 0]
    band = arr[:, 1].astype(int)
    flux = arr[:, 2]
    bands_present = sorted(np.unique(band))

    result = {
        "bands": {},
        "warnings": [],
    }

    for b_int in bands_present:
        b_mask = band == b_int
        b_mjd = mjd[b_mask]
        b_flux = flux[b_mask]
        b_idx = np.where(b_mask)[0]  # indices in original arr

        if len(b_flux) < BASELINE_MIN_CONSEC + 2:
            result["bands"][b_int] = {
                "pre_detected": False, "pre_mjd_start": None, "pre_mjd_end": None,
                "pre_n_pts": 0, "pre_mean_flux": 0,
                "post_detected": False, "post_mjd_start": None, "post_mjd_end": None,
                "post_n_pts": 0, "post_mean_flux": 0,
                "peak_flux": float(b_flux.max()), "peak_mjd": float(b_mjd[np.argmax(b_flux)]),
                "threshold": 0, "n_pts": len(b_flux),
                "warnings": [f"Too few points ({len(b_flux)}) for baseline detection"],
            }
            continue

        peak_idx = int(np.argmax(b_flux))
        peak_flux_b = float(b_flux[peak_idx])
        peak_mjd_b = float(b_mjd[peak_idx])

        threshold = max(BASELINE_FRAC * peak_flux_b, BASELINE_ABS_FLOOR)
        quiet = np.abs(b_flux) < threshold

        band_result = {
            "pre_detected": False, "pre_mjd_start": None, "pre_mjd_end": None,
            "pre_n_pts": 0, "pre_mean_flux": 0,
            "post_detected": False, "post_mjd_start": None, "post_mjd_end": None,
            "post_n_pts": 0, "post_mean_flux": 0,
            "peak_flux": peak_flux_b, "peak_mjd": peak_mjd_b,
            "threshold": threshold, "n_pts": len(b_flux),
            "warnings": [],
        }

        # ── Pre-peak ──
        pre_mask = b_mjd < peak_mjd_b
        if pre_mask.sum() >= BASELINE_MIN_CONSEC:
            pre_indices = b_idx[pre_mask]
            blocks = _find_quiet_blocks(pre_indices, quiet[pre_mask])
            if blocks:
                last_block = blocks[-1]
                block_mjd_vals = mjd[last_block]
                if (len(last_block) >= BASELINE_MIN_CONSEC and
                        (block_mjd_vals.max() - block_mjd_vals.min()) >= BASELINE_MIN_SPAN):
                    band_result["pre_detected"] = True
                    band_result["pre_mjd_start"] = float(block_mjd_vals.min())
                    band_result["pre_mjd_end"] = float(block_mjd_vals.max())
                    band_result["pre_n_pts"] = len(last_block)
                    band_result["pre_mean_flux"] = float(np.mean(flux[last_block]))
                elif len(last_block) >= BASELINE_MIN_CONSEC:
                    band_result["warnings"].append(
                        f"Pre-peak quiet block ({len(last_block)} pts, "
                        f"{block_mjd_vals.max() - block_mjd_vals.min():.0f}d) too short"
                    )
        else:
            band_result["warnings"].append("Insufficient pre-peak data")

        # ── Post-peak ──
        post_mask = b_mjd > peak_mjd_b
        if post_mask.sum() >= BASELINE_MIN_CONSEC:
            post_indices = b_idx[post_mask]
            blocks = _find_quiet_blocks(post_indices, quiet[post_mask])
            if blocks:
                last_block = blocks[-1]
                block_mjd_vals = mjd[last_block]
                if (len(last_block) >= BASELINE_MIN_CONSEC and
                        (block_mjd_vals.max() - block_mjd_vals.min()) >= BASELINE_MIN_SPAN):
                    band_result["post_detected"] = True
                    band_result["post_mjd_start"] = float(block_mjd_vals.min())
                    band_result["post_mjd_end"] = float(block_mjd_vals.max())
                    band_result["post_n_pts"] = len(last_block)
                    band_result["post_mean_flux"] = float(np.mean(flux[last_block]))
            if not band_result["post_detected"]:
                post_flux_vals = np.abs(b_flux[post_mask])
                tail_n = max(BASELINE_MIN_CONSEC, int(len(post_flux_vals) * BASELINE_TAIL_FRAC))
                if tail_n > 0 and len(post_flux_vals) >= 10:
                    tail_flux = post_flux_vals[-tail_n:]
                    tail_median = np.median(tail_flux)
                    if tail_median < BASELINE_TAIL_MED_THRESH * peak_flux_b:
                        band_result["post_detected"] = True
                        post_mjd_vals = b_mjd[post_mask]
                        tail_mjd = post_mjd_vals[-tail_n:]
                        band_result["post_mjd_start"] = float(tail_mjd.min())
                        band_result["post_mjd_end"] = float(tail_mjd.max())
                        band_result["post_n_pts"] = tail_n
                        band_result["post_mean_flux"] = float(tail_median)
        else:
            band_result["warnings"].append("Insufficient post-peak data")

        # ── Pre-peak activity check ──
        if band_result["pre_detected"] and pre_mask.sum() > band_result["pre_n_pts"]:
            pre_flux_outside = b_flux[pre_mask][~quiet[pre_mask]]
            if len(pre_flux_outside) > 0 and np.max(pre_flux_outside) > 0.3 * peak_flux_b:
                band_result["warnings"].append(
                    f"Pre-peak activity: max outside baseline = "
                    f"{np.max(pre_flux_outside):.0f} μJy ({np.max(pre_flux_outside) / peak_flux_b * 100:.0f}% of peak)"
                )

        result["bands"][b_int] = band_result

    return result


def _find_quiet_blocks(indices, quiet_flags):
    """Find consecutive blocks of quiet indices."""
    blocks = []
    current = []
    for i, q in zip(indices, quiet_flags):
        if q:
            current.append(i)
        else:
            if len(current) >= BASELINE_MIN_CONSEC:
                blocks.append(np.array(current))
            current = []
    if len(current) >= BASELINE_MIN_CONSEC:
        blocks.append(np.array(current))
    return blocks


def compute_features(arr):
    arr = arr.copy()
    t0 = arr[:, 0].min()
    arr[:, 0] -= t0
    mjd, band, flux, fluxerr = arr.T
    n = len(arr)
    slope = np.zeros(n)
    for b in np.unique(band):
        idx = np.where(band == b)[0]
        if len(idx) < 2:
            continue
        sm, sf = mjd[idx], flux[idx]
        o = np.argsort(sm)
        sm, sf = sm[o], sf[o]
        dt = np.maximum(np.diff(sm), 1e-3)
        ss = np.diff(sf) / dt
        ss = np.concatenate([[ss[0]], ss])
        slope[idx[o]] = ss
    smean = np.abs(slope).mean() + 1e-6
    phase = np.tanh(-slope / smean)

    gi = np.where(band == 1)[0]
    ri = np.where(band == 2)[0]
    ui = np.where(band == 3)[0]

    # g-r
    gr_mag, gr_flux = _compute_pair_color(n, band, flux, mjd, gi, ri, 1, 2)
    # u-g
    ug_mag, ug_flux = _compute_pair_color(n, band, flux, mjd, ui, gi, 3, 1)
    # u-r
    ur_mag, ur_flux = _compute_pair_color(n, band, flux, mjd, ui, ri, 3, 2)

    return arr, {
        "phase": phase,
        "color_gr_mag": gr_mag,
        "color_gr_flux": gr_flux,
        "color_ug_mag": ug_mag,
        "color_ug_flux": ug_flux,
        "color_ur_mag": ur_mag,
        "color_ur_flux": ur_flux,
        "t0": t0,
    }


def phase_trend(p):
    m = np.mean(p)
    if m < -0.2:
        return "rise"
    elif m > 0.2:
        return "fall"
    return "plat"


def ctrend(c):
    if len(c) == 0:
        return "---"
    return "Red" if np.nanmean(c) > 0 else "Blue"


def clevel(n):
    if n >= 8:
        return "HIGH"
    elif n >= 4:
        return "MEDIUM"
    return "LOW"


def _mag_or_dash(val):
    """Format mag value or '--' if NaN."""
    if np.isnan(val):
        return "--"
    return f"{val:+.3f}"


def _color_subtable(label, band_pair, color_mag, color_flux, arr, span):
    """Generate a color sub-table for one band pair (e.g. g-r, u-g, u-r).
    Returns list of markdown lines, or empty list if no valid color data.
    """
    color_arr = color_mag
    ec = color_arr[arr[:, 0] <= span * 0.3]
    mc = color_arr[(arr[:, 0] > span * 0.3) & (arr[:, 0] < span * 0.7)]
    lc = color_arr[arr[:, 0] >= span * 0.7]
    ec_valid = ec[~np.isnan(ec)]
    mc_valid = mc[~np.isnan(mc)]
    lc_valid = lc[~np.isnan(lc)]

    if len(ec_valid) + len(mc_valid) + len(lc_valid) == 0:
        return []

    lines = []
    lines.append(f"#### {label}\n")
    lines.append(f"| Phase | N pairs | {band_pair} (mag) | sigma | {band_pair} (uJy) | Trend |")
    lines.append("|-------|:-------:|:---------:|:-----:|:---------:|:-----:|")

    for clabel, c_arr in [("Early (0-30 pct)", ec), ("Mid (30-70 pct)", mc), ("Late (70-100 pct)", lc)]:
        valid = c_arr[~np.isnan(c_arr)]
        if len(valid) == 0:
            lines.append(f"| {clabel} | 0 | -- | -- | -- | -- |")
        else:
            if clabel.startswith("Early"):
                farr = color_flux[arr[:, 0] <= span * 0.3]
            elif clabel.startswith("Mid"):
                farr = color_flux[(arr[:, 0] > span * 0.3) & (arr[:, 0] < span * 0.7)]
            else:
                farr = color_flux[arr[:, 0] >= span * 0.7]
            lines.append(
                f"| {clabel} | {len(valid)} | {np.nanmean(c_arr):+.3f} | "
                f"{np.nanstd(c_arr):.3f} | {np.mean(farr):+.1f} | {ctrend(valid)} |"
            )

    if len(ec_valid) and len(lc_valid):
        dc = np.nanmean(lc) - np.nanmean(ec)
        if abs(dc) < 0.05:
            evo = "Flat (no clear evolution)"
        elif np.nanmean(ec) > np.nanmean(lc):
            evo = "Red to Blue (TDE-like)"
        else:
            evo = "Blue to Red (SN-like)"
        lines.append(
            f"| **Evolution** | -- | delta = {dc:+.3f} mag | -- | -- | **{evo}** |"
        )
    lines.append("")
    return lines


def _phase_color_std(values):
    if len(values) < 2:
        return 0
    return np.nanstd(values) if np.isfinite(values).any() else np.nan


def generate_md(source_id, arr, f, label="unknown", baseline=None):
    n = len(arr)
    span = arr[:, 0].max()
    t0 = f["t0"]
    gn = int((arr[:, 1] == 1).sum())
    rn = int((arr[:, 1] == 2).sum())
    un = int((arr[:, 1] == 3).sum())
    pi = int(np.argmax(arr[:, 2]))
    pk_day = arr[pi, 0]
    pk_flux = arr[pi, 2]
    pk_band = BAND_STR[int(arr[pi, 1])]
    rise_t = pk_day
    post = arr[arr[:, 0] >= pk_day]
    drate = (post[-1, 2] - post[0, 2]) / (post[-1, 0] - post[0, 0] + 1e-6) if len(post) >= 2 else 0.0
    rise_rate = (arr[pi, 2] - arr[0, 2]) / max(rise_t, 1)

    # Count valid color pairs for each band combination
    gr_valid = (~np.isnan(f["color_gr_mag"])).sum()
    ug_valid = (~np.isnan(f["color_ug_mag"])).sum()
    ur_valid = (~np.isnan(f["color_ur_mag"])).sum()

    L = []
    L.append(f"# {source_id} -- Light Curve Analysis\n")
    L.append("## Section 1: Source Metadata\n")
    L.append("| Property | Value |")
    L.append("|----------|-------|")
    L.append(f"| Source ID | {source_id} |")
    L.append(f"| Label | {label} |")
    L.append(f"| MJD range | {t0:.1f} to {t0 + span:.1f} (span = {span:.0f} d) |")
    L.append(f"| Total points | {n} (g: {gn}, r: {rn}, u: {un}) |")
    L.append(f"| Peak flux | {pk_flux:.1f} uJy ({pk_band}-band, day {pk_day:.1f}) |")
    L.append(f"| Rise time | {rise_t:.0f} d |")
    L.append(f"| Decline rate | {drate:+.3f} uJy/d |")
    L.append(f"| Cadence | ~{span / max(n, 1):.1f} d mean |")
    L.append("")

    L.append("## Section 2: Derived Features\n")
    L.append("### 2.1 Global Morphology\n")
    L.append("| Indicator | Value | Hint |")
    L.append("|-----------|-------|------|")
    rise_hint = "fast" if rise_t < 30 else ("moderate" if rise_t < 60 else "slow")
    L.append(f"| Rise rate | +{rise_rate:.2f} uJy/d | {rise_hint} |")
    dec_hint = "power-law" if drate > -0.15 else "steep"
    L.append(f"| Decline | {drate:+.3f} uJy/d | {dec_hint} |")
    L.append("")

    L.append("### 2.2 Color Evolution (mag)\n")
    L.append("> TDE color zones: g−r ∈ (−0.6, +0.1), u−g ∈ (−0.5, +0.4), u−r ∈ (−0.9, +0.2)\n")
    L.append("> Range-first: if values stay within TDE zone → TDE-like regardless of delta direction.\n")
    L.append("> Evolution (secondary): Red→Blue (Δ<−0.15) = TDE; Blue→Red (Δ>+0.15) outside zone = SN.\n")
    L.append("")

    # g-r subtable
    gr_lines = _color_subtable("g − r", "g-r", f["color_gr_mag"], f["color_gr_flux"], arr, span)
    if gr_lines:
        L.extend(gr_lines)

    # u-g subtable
    ug_lines = _color_subtable("u − g", "u-g", f["color_ug_mag"], f["color_ug_flux"], arr, span)
    if ug_lines:
        L.extend(ug_lines)

    # u-r subtable
    ur_lines = _color_subtable("u − r", "u-r", f["color_ur_mag"], f["color_ur_flux"], arr, span)
    if ur_lines:
        L.extend(ur_lines)

    if not (gr_lines or ug_lines or ur_lines):
        L.append("*No color data available (single-band source).*\n")

    L.append("### 2.3 Per-Phase Summary\n")
    # Build header dynamically based on available colors
    color_cols = "g-r (mag)"
    if ug_valid > 0:
        color_cols += " | u-g (mag)"
    if ur_valid > 0:
        color_cols += " | u-r (mag)"
    L.append(f"| Cutoff | N pts | Bands (g/r/u) | Phase | {color_cols} | Trend |")
    L.append(f"|--------|:-----:|:-------------:|:-----:|{':---------:|' * max(1, (ug_valid > 0) + (ur_valid > 0) + 1)}:-----:|")
    for pct in [0.10, 0.20, 0.30, 0.40, 0.50, 0.70, 1.0]:
        mask = arr[:, 0] <= span * pct
        n_mask = int(mask.sum())
        if n_mask < 2:
            continue
        p = f["phase"][mask]
        b = arr[mask, 1]
        tn = min(5, n_mask)
        pm = np.mean(p[-tn:])
        bg = int((b == 1).sum())
        br = int((b == 2).sum())
        bu = int((b == 3).sum())

        # g-r
        c_gr = f["color_gr_mag"][mask]
        cm_gr = np.nanmean(c_gr[-tn:]) if np.isfinite(c_gr[-tn:]).any() else np.nan
        cs_gr = _phase_color_std(c_gr[-tn:])
        gr_str = f"{_mag_or_dash(cm_gr)} +/- {cs_gr:.3f}"

        row = f"| {int(pct * 100)}% | {n_mask} | {bg}/{br}/{bu} | {pm:+.3f} | {gr_str}"

        if ug_valid > 0:
            c_ug = f["color_ug_mag"][mask]
            cm_ug = np.nanmean(c_ug[-tn:]) if np.isfinite(c_ug[-tn:]).any() else np.nan
            cs_ug = _phase_color_std(c_ug[-tn:])
            row += f" | {_mag_or_dash(cm_ug)} +/- {cs_ug:.3f}"

        if ur_valid > 0:
            c_ur = f["color_ur_mag"][mask]
            cm_ur = np.nanmean(c_ur[-tn:]) if np.isfinite(c_ur[-tn:]).any() else np.nan
            cs_ur = _phase_color_std(c_ur[-tn:])
            row += f" | {_mag_or_dash(cm_ur)} +/- {cs_ur:.3f}"

        row += f" | {phase_trend(p[-tn:])} |"
        L.append(row)
    L.append("")

    L.append("### 2.4 Data Quality Flags\n")
    L.append("| Feature | Confidence | Reason |")
    L.append("|---------|:----------:|--------|")
    early_n = int((arr[:, 0] <= span * 0.1).sum()) if span > 0 else 0
    L.append(f"| Rise phase | {clevel(early_n)} | {early_n} pts in 10% window |")
    gr_ec = f["color_gr_mag"][arr[:, 0] <= span * 0.3]
    gr_ec_n = (~np.isnan(gr_ec)).sum()
    gr_lc = f["color_gr_mag"][arr[:, 0] >= span * 0.7]
    gr_lc_n = (~np.isnan(gr_lc)).sum()
    color_detail = f"{gr_ec_n} g-r pairs" if gr_valid > 0 else ""
    if ug_valid and ur_valid:
        color_detail += f", {ug_valid} u-g, {ur_valid} u-r"
    elif ur_valid:
        color_detail += f", {ur_valid} u-r"
    L.append(f"| Color coverage | {clevel(max(gr_ec_n, gr_lc_n))} | {color_detail} |")
    L.append(f"| Decline | {clevel(len(post))} | {len(post)} post-peak pts |")
    L.append("")

    # ── 2.5 Baseline Detection ──
    if baseline is not None:
        L.append("### 2.5 Baseline Detection\n")
        L.append(f"> Quiet = |flux| < max({BASELINE_FRAC} × peak_flux_band, {BASELINE_ABS_FLOOR} μJy). Per-band independent.\n")
        L.append(f"> **Interpretation:** Pre-peak baseline → transient rises from quiescence (TDE/SN). Post-peak return → event may have ended (favors SN Ni-decay tail). No return → still declining (TDE-like).\n")
        L.append("")
        L.append("| Zone | Band | Detected | N pts | Mean Flux | MJD Range | Peak Flux | Threshold |")
        L.append("|------|------|:--------:|:-----:|:---------:|-----------|:---------:|:---------:|")
        for b_int in sorted(baseline["bands"].keys()):
            br = baseline["bands"][b_int]
            b_name = BAND_STR.get(b_int, str(b_int))
            # Pre-peak row
            if br["pre_detected"]:
                L.append(f"| Pre-peak | {b_name} | ✅ YES | {br['pre_n_pts']} | {br['pre_mean_flux']:.1f} μJy | {br['pre_mjd_start']:.1f} – {br['pre_mjd_end']:.1f} | {br['peak_flux']:.1f} | {br['threshold']:.1f} |")
            else:
                L.append(f"| Pre-peak | {b_name} | ❌ NO | — | — | — | {br['peak_flux']:.1f} | {br['threshold']:.1f} |")
            # Post-peak row
            if br["post_detected"]:
                L.append(f"| Post-peak | {b_name} | ✅ YES | {br['post_n_pts']} | {br['post_mean_flux']:.1f} μJy | {br['post_mjd_start']:.1f} – {br['post_mjd_end']:.1f} | — | — |")
            else:
                L.append(f"| Post-peak | {b_name} | ❌ NO | — | — | — | — | — |")
        L.append("")
        # Per-band warnings
        all_warnings = []
        for b_int in sorted(baseline["bands"].keys()):
            for w in baseline["bands"][b_int].get("warnings", []):
                b_name = BAND_STR.get(b_int, str(b_int))
                all_warnings.append(f"- [{b_name}] {w}")
        if all_warnings:
            L.append("**⚠️ Warnings:**")
            for w in all_warnings:
                L.append(w)
            L.append("")


    L.append("## Section 4: Classification Protocol\n")
    L.append("### System Instruction")
    L.append("Classify this transient light curve as **TDE / SN / AGN / Others**.\n")
    L.append("### Knowledge Base")
    L.append("- **TDE:** fast rise (t^-5/3), g−r ∈ (−0.6, +0.1) mag, red-to-blue color evolution, power-law decay, no late plateau. Pre-peak baseline → quiescent host (E+A galaxy). No post-peak baseline → still declining.")
    L.append("- **SN:** diverse rise times, diverse colors, Ni-56 decay tail. SLSNe: long plateaus. SN IIn: fast rise. Post-peak return to baseline favors SN.")
    L.append("- **AGN:** stochastic variability, pre-transient activity (no clean baseline), red WISE colors (W1−W2 > 0.8). Cannot have clean pre-peak quiescent baseline.")
    L.append("- **Key discriminators:** color range within TDE zone (range-first), color evolution direction (Δg−r < −0.15 = Red→Blue = TDE), plateau presence, decline rate, baseline recovery.\n")
    L.append("### Evidence Weighting")
    L.append("1. Form hypothesis from Derived Features (Sections 2-3)")
    L.append("2. Verify against Raw Data (Section 4)")
    L.append("3. Agreement = HIGH confidence; conflict = explain and downgrade\n")
    L.append("### Output Format")
    L.append("Return ONLY valid JSON:")
    L.append("```")
    L.append('{"classification":{"label":"TDE","confidence":"medium","score":0.6},')
    L.append('"reasoning":{"summary":"...","feature_based":"...","raw_audit":"...",')
    L.append('"indicators":[{"name":"...","value":"...","weight":0.3,"direction":"TDE","note":"..."}]},')
    L.append('"quality":{"overall":"medium","flags":[]}}')
    L.append("```")

    return "\n".join(L)


def target_report(curve, as_of_night):
    """Render the upstream report in memory for the observations available that night."""
    mask = curve.night_id <= as_of_night
    band_codes = {"g": 1, "r": 2, "u": 3}
    arr = np.column_stack((curve.time_mjd[mask], [band_codes[b] for b in curve.band[mask]],
                           curve.flux_ujy[mask], curve.flux_err_ujy[mask]))
    relative, features = compute_features(arr)
    # WFST keeps target identifiers local. Exemplar exclusion uses the actual ID.
    report = generate_md("target", relative, features, baseline=detect_baseline_per_band(arr))
    catalog = []
    gaia_sep = curve.context.get("gaia", {}).get("match_sep_arcsec")
    if gaia_sep is not None:
        catalog.append(f"| Gaia Sep | {gaia_sep:.3f} arcsec |")
    wise = curve.context.get("wise", {})
    keys = ("w1mag", "w2mag", "w1_w2")
    if any(key in wise for key in keys):
        values = " / ".join(f"{wise[key]:.3f}" if key in wise else "-" for key in keys)
        catalog.append(f"| WISE W1/W2/W1-W2 | {values} |")
    if catalog:
        report = report.replace("| Label |", "\n".join(catalog) + "\n| Label |", 1)
    return report
