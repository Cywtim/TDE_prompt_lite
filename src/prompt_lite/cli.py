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
from .pipeline import Pipeline, prepare_request
from .plotting import lightcurve_png
from .prompt import PROMPT_VERSION, system_hash
from .schemas import Config


def _export(curve, night, record, md, png):
    if md:
        payload = json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False)
        md.write_text(f"# WFST light-curve review\n\n```json\n{payload}\n```\n", encoding="utf-8")
    if png:
        png.write_bytes(lightcurve_png(curve, night))


def _run(args):
    if args.command == "reference":
        archive = files(__package__).joinpath("resources/reference_v2_md_C0626.json.gz")
        sys.stdout.buffer.write(gzip.decompress(archive.read_bytes()))
        return 0
    cfg = Config.from_toml(args.config) if args.config else Config()
    curve = from_wfst_csv(args.csv, object_id=args.object_id, config=cfg,
                          photometry_kind=args.photometry_kind, flux_unit=args.flux_unit)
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
        selection, features, messages, image_sha = prepare_request(curve, night, cfg)
        record = {"object_id": curve.object_id, "as_of_night": night,
                  "quality": curve.quality, "selection": selection,
                  "status": "selected" if selection["selected_now"] else "not_selected"}
        if selection["selected_now"]:
            if image_sha is not None:
                record["lightcurve_png_sha256"] = image_sha
                messages[-1]["content"] = [part for part in messages[-1]["content"] if part["type"] == "text"]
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
        cmd.add_argument("--flux-unit", choices=["mJy", "uJy"], default="mJy",
                         help="unit shared by psf_flux and psf_flux_err (default: mJy)")
        if name == "inspect":
            cmd.add_argument("--markdown", type=Path, help="save the prompt text and optional image digest")
            cmd.add_argument("--png", type=Path, help="optional observed light-curve plot; requires the plots extra")
    sub.add_parser("reference", help="print the frozen v2 MD-only reference request for case C0626")
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(2, f"prompt-lite: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
