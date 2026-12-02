"""Local CPU, normalization, gating, mock-client and SQLite throughput smoke test."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
import tempfile
import time

import httpx

from prompt_lite import Config, Pipeline, from_wfst_sources


async def benchmark(args):
    # Reproducible nightly series. Each object is adapted independently.
    night = 61000
    rows = [{"mjd": night + i + .6, "night_id": night + i, "band": b,
             "psf_flux": 0.1, "psf_flux_err": .002}
            for i in range(-args.history_nights + 1, 1) for b in ("g", "r")]
    rising_rows = [dict(row, psf_flux=row["psf_flux"] + .015 * max(0, row["night_id"] - night + 3))
                   for row in rows]
    calls = 0
    async def model(request):
        nonlocal calls
        calls += 1
        if args.latency_ms:
            await asyncio.sleep(args.latency_ms / 1000)
        reply = {"label": "Unsure", "unsure_preference": None, "reason_codes": [],
                 "evidence_summary": "Synthetic throughput test.", "missing_evidence": ["decline"]}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})

    with tempfile.TemporaryDirectory() as tmp:
        cfg = Config(base_url="https://benchmark.invalid/v1", state_path=str(Path(tmp) / "state.db"),
                     cpu_workers=args.workers, concurrency=args.concurrency)
        def curves():
            for i in range(args.objects):
                data = rising_rows if i % args.select_every == 0 else rows
                yield from_wfst_sources(str(i), data, config=cfg)

        counts = Counter()
        start = time.perf_counter()
        async with Pipeline(cfg, transport=httpx.MockTransport(model)) as pipe:
            async for result in pipe.classify_many(curves(), as_of_night=night):
                counts[result["status"]] += 1
        elapsed = time.perf_counter() - start
        print(json.dumps({"objects": args.objects, "history_points_processed": args.objects * len(rows),
                          "new_points_at_reference_night": args.objects * 2, "elapsed_seconds": round(elapsed, 3),
                          "objects_per_second": round(args.objects / elapsed, 2), "mock_calls": calls,
                          "mock_latency_ms": args.latency_ms, "status": counts}, indent=2))
        expected = (args.objects + args.select_every - 1) // args.select_every
        return int(calls != expected or counts["classified"] != expected or sum(counts.values()) != args.objects)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objects", type=int, default=10000)
    parser.add_argument("--history-nights", type=int, default=50)
    parser.add_argument("--select-every", type=int, default=10)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--concurrency", type=int, default=16)
    parser.add_argument("--latency-ms", type=int, default=0)
    args = parser.parse_args()
    if args.objects < 1 or args.select_every < 1 or args.history_nights < 3 or args.latency_ms < 0:
        parser.error("objects and select-every must be positive, history-nights >= 3 and latency-ms >= 0")
    return asyncio.run(benchmark(args))


if __name__ == "__main__":
    raise SystemExit(main())
