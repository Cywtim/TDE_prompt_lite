"""Read WFST photometry into chronological arrays in µJy."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timezone
from numbers import Integral
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from .schemas import Config, LightCurve


def _number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _night(mjd, zone, boundary):
    # UTC MJD to a local observing date. Noon-to-noon semantics label by start date.
    utc = datetime.fromtimestamp((mjd - 40587) * 86400, tz=timezone.utc)
    offset = utc.astimezone(zone).utcoffset().total_seconds()
    return math.floor(mjd + (offset / 3600 - boundary) / 24)


def _sep(ra, dec, ra2, dec2):
    if None in (ra, dec, ra2, dec2) or abs(dec) > 90 or abs(dec2) > 90:
        return None
    dlon = math.radians(ra - ra2)
    a = math.sin(math.radians(dec - dec2) / 2)**2
    a += math.cos(math.radians(dec)) * math.cos(math.radians(dec2)) * math.sin(dlon / 2)**2
    return 7200 * math.degrees(math.asin(math.sqrt(min(1, max(0, a)))))


def _catalog(context, catalog, ra, dec):
    """Keep quantities only for uniquely identified or distance-ranked counterparts."""
    raw = context.get(catalog)
    status = context.get(catalog + "_status")
    allowed_status = ("not_queried", "lookup_failed", "no_match", "available")
    if raw is None:
        return {}, {"status": status if status in allowed_status else "not_queried"}
    if isinstance(raw, Mapping):
        raw = [raw]
    if not isinstance(raw, (list, tuple)):
        return {}, {"status": "lookup_failed"}
    if not raw:
        return {}, {"status": status if status in ("lookup_failed", "not_queried") else "no_match"}
    candidates = []
    for entry in raw:
        if isinstance(entry, Mapping):
            sep = _number(entry.get("sep_arcsec"))
            if sep is None and catalog == "gaia":
                angular_sep = _number(entry.get("angular_separation"))
                if angular_sep is not None and angular_sep >= 0:
                    sep = angular_sep
            if sep is None:
                sep = _sep(ra, dec, _number(entry.get("ra")), _number(entry.get("dec")))
            candidates.append((sep, entry))
    meta = {"status": "available", "match_count": len(raw)}
    if len(candidates) == 1 and len(raw) == 1:
        sep, entry = candidates[0]
    elif len(candidates) == len(raw) and all(v is not None for v, _ in candidates):
        sep, entry = min(candidates, key=lambda pair: pair[0])
        meta["match_choice"] = "nearest_in_supplied_coordinates"
    else:
        meta["status"] = "ambiguous"
        return {}, meta
    if sep is not None:
        meta["match_sep_arcsec"] = sep
    return entry, meta


def _context(value):
    """Allowlisted numerical metadata; identifiers, class labels and coordinates stay local."""
    value = value or {}
    if not isinstance(value, Mapping):
        raise ValueError("context must be a mapping")
    ref = value.get("reference", value)
    if not isinstance(ref, Mapping):
        ref = {}
    ra, dec = _number(value.get("ra")), _number(value.get("dec"))
    gaia, g = _catalog(ref, "gaia", ra, dec)
    for key in ("parallax", "parallax_error", "pmra", "pmra_error", "pmdec", "pmdec_error",
                "ruwe", "ref_epoch"):
        number = _number(gaia.get(key, ref.get("gaia_" + key, ref.get("gaia_" + key.replace("_error", "_err")))))
        if number is not None:
            g[key] = number
    sep = _number(ref.get("gaia_match_sep_arcsec", ref.get("gaia_sep")))
    if sep is not None and sep >= 0:
        g.setdefault("match_sep_arcsec", sep)
    if g["status"] == "not_queried" and any(k in g for k in ("match_sep_arcsec", "parallax", "pmra")):
        g["status"] = "available"
    wise, w = _catalog(ref, "unwise", ra, dec)
    for key in ("w1mag", "w2mag", "w1_w2"):
        number = _number(wise.get(key, ref.get(key)))
        if number is not None:
            w[key] = number
    if "w1mag" in w and "w2mag" in w:
        w.setdefault("w1_w2", w["w1mag"] - w["w2mag"])
    if w["status"] == "not_queried" and any(k in w for k in ("w1_w2", "w1mag", "w2mag")):
        w["status"] = "available"
    result = {"gaia": g, "wise": w}
    if ref.get("host_match_verified") is True:
        offset = _number(ref.get("host_nuclear_offset_arcsec"))
        if offset is not None and offset >= 0:
            result["host_nuclear_offset_arcsec"] = offset
            err = _number(ref.get("host_nuclear_offset_err_arcsec"))
            if err is not None and err > 0:
                result["host_nuclear_offset_err_arcsec"] = err
    return result


def _is_upper_limit(row):
    return any(str(row.get(k, "")).lower() in {"true", "1", "yes"}
               for k in ("is_upper_limit", "upper_limit_flag", "is_limit"))


def from_wfst_sources(object_id, sources, *, context=None, source_revision=None, config=None,
                      photometry_kind="unknown", flux_unit="mJy"):
    """Adapt a candidate's sources mapping or exposure rows. Flux and error share one unit."""
    if flux_unit not in ("mJy", "uJy", "µJy", "μJy"):
        raise ValueError("flux_unit must be mJy or uJy")
    scale = 1000.0 if flux_unit == "mJy" else 1.0
    if not isinstance(object_id, (Integral, str)) or isinstance(object_id, bool) or not str(object_id).strip():
        raise ValueError("object_id must be a nonempty exact string or integer")
    if photometry_kind not in {"difference", "total", "unknown"}:
        raise ValueError("photometry_kind must be total, difference or unknown")
    config = config or Config()
    zone = ZoneInfo(config.night_timezone)
    records = sources.items() if isinstance(sources, Mapping) else enumerate(sources)
    rows, conflicts = {}, set()
    excluded = Counter()
    sample_refs = {}
    input_points = 0

    def reject(reason, ref, count=1):
        excluded[reason] += count
        samples = sample_refs.setdefault(reason, [])
        if len(samples) < 3:
            samples.append(str(ref))

    for ref, row in records:
        input_points += 1
        if not isinstance(row, Mapping):
            reject("invalid_record", ref)
            continue
        mjd = _number(row.get("mjd"))
        flux = _number(row.get("psf_flux"))
        err = _number(row.get("psf_flux_err"))
        band = str(row.get("band", "")).strip().lower().removeprefix("wfst-")
        if _is_upper_limit(row):
            reject("upper_limit", ref)
            continue
        if mjd is None or flux is None or not math.isfinite(flux * scale):
            reject("invalid_mjd_or_flux", ref)
            continue
        if err is None or err <= 0 or not math.isfinite(err * scale):
            reject("invalid_error", ref)
            continue
        if band not in {"u", "g", "r"}:
            reject("unsupported_band", ref)
            continue
        raw_night = row.get("night_id")
        try:
            if raw_night is None or raw_night == "":
                night = _night(mjd, zone, config.night_boundary_hour)
            else:
                night = int(str(raw_night))
                if abs(night) > 10**8:
                    raise ValueError("night_id outside supported day numbering")
        except (TypeError, ValueError, OverflowError, OSError):
            reject("invalid_night", ref)
            continue
        datum = (mjd, band, flux * scale, err * scale, night)
        visit = row.get("visitID")
        detector = row.get("detectorID")
        if detector is None or detector == "":
            detector = row.get("ccdID")
        if visit is not None and visit != "" and detector is not None and detector != "":
            key = ("visit", str(visit), str(detector), band)
        else:
            # Exact rows only; never round time or group by a possibly reused alert name.
            key = datum
        if key in conflicts:
            reject("conflicting_exposure", ref)
        elif key in rows:
            if rows[key] == datum:
                reject("duplicate", ref)
            else:
                conflicts.add(key)
                del rows[key]
                reject("conflicting_exposure", ref, 2)
        else:
            rows[key] = datum

    ordered = sorted(rows.values())
    mjd, band, flux, error, night = zip(*ordered) if ordered else ((), (), (), (), ())
    arrays = [np.asarray(values, dtype=dtype) for values, dtype in
              zip((mjd, band, flux, error, night), ("<f8", "U1", "<f8", "<f8", "<i8"))]
    ctx = _context(context)
    quality = {"input_points": input_points, "valid_points": len(ordered), "excluded": dict(excluded)}
    digest = hashlib.sha256(json.dumps([ctx, quality, photometry_kind], sort_keys=True).encode())
    quality["excluded_record_examples"] = sample_refs
    for arr in arrays:
        digest.update(arr.tobytes())
        arr.flags.writeable = False
    return LightCurve(object_id=str(object_id), source_revision=None if source_revision is None else str(source_revision),
                      time_mjd=arrays[0], band=arrays[1], flux_ujy=arrays[2], flux_err_ujy=arrays[3],
                      night_id=arrays[4], context=ctx, quality=quality, input_hash=digest.hexdigest(),
                      photometry_kind=photometry_kind)


def from_wfst_csv(path, object_id=None, **kwargs):
    """Read the default or full WFSTFetch CSV; object IDs never enter the science prompt."""
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"mjd", "band", "psf_flux", "psf_flux_err"}.issubset(reader.fieldnames or ()):
            raise ValueError("WFST CSV requires mjd, band, psf_flux, psf_flux_err")
        return from_wfst_sources(path.stem if object_id is None else object_id, reader, **kwargs)
