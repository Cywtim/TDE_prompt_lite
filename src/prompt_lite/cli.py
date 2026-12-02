"""Offline inspection, reproducible exports, and single-curve classification."""
from __future__ import annotations

import argparse
import asyncio
import gzip
from importlib.resources import files
import json
from pathlib import Path
import sys

from .adapters import from_wfst_csv
from .features import extract_features
from .pipeline import Pipeline
from .prompt import build_messages, PROMPT_VERSION, system_hash
from .schemas import Config
from .selection import select_curve


def _export(curve, night, record, md, png):
    if md:
        payload = json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False)
        md.write_text(f"# WFST light-curve review\n\n```json\n{payload}\n```\n", encoding="utf-8")
    if png:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
        for band, color in (("u", "tab:purple"), ("g", "tab:green"), ("r", "tab:red")):
            use = (curve.band == band) & (curve.night_id <= night)
            if use.any():
                ax.errorbar(curve.time_mjd[use], curve.flux_ujy[use], curve.flux_err_ujy[use],
                            fmt=".", color=color, alpha=.8, capsize=1, label=band)
        if ax.get_legend_handles_labels()[0]:
            ax.legend()
        ax.set(xlabel="MJD", ylabel="PSF flux (µJy)", title="Observed photometry through reference night")
        fig.savefig(png, dpi=160, format="png")
        plt.close(fig)


def _run(args):
    if args.command == "reference":
        archive = files("prompt_lite").joinpath("resources/reference_v2_md_C0626.json.gz")
        sys.stdout.buffer.write(gzip.decompress(archive.read_bytes()))
        return 0
    cfg = Config.from_toml(args.config) if args.config else Config()
    curve = from_wfst_csv(args.csv, object_id=args.object_id, config=cfg,
                          photometry_kind=args.photometry_kind)
    if args.as_of_night is None:
        if not len(curve.night_id):
            raise ValueError("no valid observations; supply --as-of-night to inspect the quality summary")
        night = int(curve.night_id.max())
    else:
        night = args.as_of_night
    if args.command == "classify":
        async def classify():
            async with Pipeline(cfg) as pipeline:
                return await pipeline.classify_one(curve, as_of_night=night)
        record = asyncio.run(classify())
    else:
        selection = select_curve(curve, night, cfg)
        record = {"object_id": curve.object_id, "as_of_night": night,
                  "quality": curve.quality, "selection": selection,
                  "status": "selected" if selection["selected_now"] else "not_selected"}
        if selection["selected_now"]:
            features = extract_features(curve, night, selection, cfg)
            messages = build_messages(features, selection, curve.context, object_id=curve.object_id)
            record.update(features=features, messages=messages, prompt_version=PROMPT_VERSION,
                          prompt_hash=system_hash(messages[0]["content"]))
        _export(curve, night, record, args.markdown, args.png)
    print(json.dumps(record, ensure_ascii=False, allow_nan=False))
    return 1 if record.get("status", "").endswith("_error") else 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="prompt-lite", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("inspect", "inspect a WFST CSV offline"),
                            ("classify", "classify a selected curve using the configured endpoint")):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("csv", type=Path)
        cmd.add_argument("--object-id", default="object", help="local source identifier")
        cmd.add_argument("--as-of-night", type=int, help="integer observing-night MJD; default: last valid night in CSV")
        cmd.add_argument("--config", type=Path)
        cmd.add_argument("--photometry-kind", choices=["unknown", "total", "difference"], default="unknown")
        if name == "inspect":
            cmd.add_argument("--markdown", type=Path, help="save a review record with the exact constructed prompt")
            cmd.add_argument("--png", type=Path, help="optional observed light-curve plot; requires the plots extra")
    sub.add_parser("reference", help="print the frozen v2 MD-only reference request for case C0626")
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"prompt-lite: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
