#!/usr/bin/env python3
"""Daily WFST object classification. Run with an installed prompt-lite package."""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from dataclasses import replace
import fcntl
import gzip
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import uuid

from prompt_lite import Config, Pipeline, extract_features, from_wfst_sources, select_curve
from prompt_lite import __version__


def object_key(value):
    if type(value) not in (str, int) or not str(value).strip():
        raise ValueError("objectID must be an exact nonempty string or integer")
    return str(value)


def lines(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as handle:
        for line_no, line in enumerate(handle, 1):
            if line.strip():
                yield line_no, line.strip()


def records(path):
    for number, line in lines(path):
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("expected a JSON object")
            yield row
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{path}:{number}: invalid JSON object") from exc


def unique_documents(db, path):
    # Freeze the input before issuing requests. Repeated identical snapshots coalesce.
    db.execute("CREATE TABLE docs(id TEXT PRIMARY KEY, body TEXT NOT NULL) WITHOUT ROWID")
    for doc in records(path):
        key = object_key(doc["objectID"])
        if any(k in doc for k in ("_input_error", "_historical_update", "_curve")):
            raise ValueError(f"reserved driver field in input object {key}")
        doc["objectID"] = key
        text = json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        if not db.execute("INSERT OR IGNORE INTO docs VALUES (?,?)", (key, text)).rowcount:
            old, = db.execute("SELECT body FROM docs WHERE id=?", (key,)).fetchone()
            if old != text:
                raise ValueError(f"conflicting snapshots for {key}; provide one merged object snapshot")
    db.commit()
    for body, in db.execute("SELECT body FROM docs"):
        yield json.loads(body)


def mongo_objects(db, client, args):
    db.execute("CREATE TABLE ids(id TEXT PRIMARY KEY) WITHOUT ROWID")
    for number, line in lines(args.ids):
        if args.id_type == "int":
            try:
                value = int(line)
                if not -(2**63) <= value < 2**63:
                    raise ValueError("outside int64")
                line = str(value)
            except ValueError as exc:
                raise ValueError(f"{args.ids}:{number}: invalid int64 objectID") from exc
        db.execute("INSERT OR IGNORE INTO ids VALUES (?)", (line,))
    db.commit()
    keys = db.execute("SELECT id FROM ids")
    catalog = client[args.map_db][args.map_collection]
    projection = {"_id": 0, "objectID": 1, "ipix": 1, "reference": 1, "ra": 1, "dec": 1}
    while group := list(islice(keys, args.batch_size)):
        ids = [int(key) if args.id_type == "int" else key for key, in group]
        mapped = {}
        tracts = defaultdict(list)
        for doc in catalog.find({"objectID": {"$in": ids}}, projection).batch_size(args.batch_size):
            oid = doc["objectID"]
            if oid in mapped:
                raise ValueError(f"ambiguous catalog entry for {oid}")
            if doc.get("ipix") is not None:
                tract = f"N{args.nside}T{int(doc['ipix']):05d}"
                tracts[tract].append(oid)
                mapped[oid] = doc
        found = set()
        for tract, partition_ids in tracts.items():
            query = {"objectID": {"$in": partition_ids}}
            fields = {"_id": 0, "objectID": 1, "sources": 1, "reference": 1,
                      "revision": 1, "ra": 1, "dec": 1}
            for doc in client[args.tract_db][tract].find(query, fields).batch_size(args.batch_size):
                oid = doc["objectID"]
                if oid in found:
                    raise ValueError(f"duplicate tract document for {oid}")
                found.add(oid)
                for key in ("reference", "ra", "dec"):
                    if key not in doc and key in mapped[oid]:
                        doc[key] = mapped[oid][key]
                yield doc
        for oid in ids:
            if oid not in found:
                reason = "missing_tract_document" if oid in mapped else "missing_catalog_mapping"
                yield {"objectID": oid, "_input_error": reason}


def tag_updates(curve, bands):
    if not isinstance(bands, (list, tuple, set)):
        raise ValueError("updated_bands must be a list")
    values = sorted({str(b).strip().lower().removeprefix("wfst-") for b in bands})
    digest = hashlib.sha256(json.dumps([curve.input_hash, values]).encode()).hexdigest()
    return replace(curve, quality={**curve.quality, "updated_bands": values}, input_hash=digest)


def change_documents(cache, args, config):
    """Atomically apply an ordered, sealed changes file, keyed by stable exposure ID."""
    cache.executescript("""
        CREATE TABLE IF NOT EXISTS observations (
            oid TEXT, obs TEXT, night INTEGER NOT NULL, body TEXT NOT NULL,
            PRIMARY KEY(oid,obs)) WITHOUT ROWID;
        CREATE INDEX IF NOT EXISTS by_night ON observations(oid,night);
        CREATE TABLE IF NOT EXISTS header (
            slot INTEGER PRIMARY KEY CHECK(slot=1), day INTEGER, digest TEXT, policy TEXT);
        CREATE TABLE IF NOT EXISTS contexts (oid TEXT PRIMARY KEY, body TEXT) WITHOUT ROWID;
        CREATE TEMP TABLE touched (oid TEXT PRIMARY KEY, current INTEGER) WITHOUT ROWID;
        CREATE TEMP TABLE changed_today (oid TEXT, obs TEXT, PRIMARY KEY(oid,obs)) WITHOUT ROWID;
    """)
    policy = json.dumps([config.night_timezone, config.night_boundary_hour])
    h = hashlib.sha256()
    cache.execute("BEGIN IMMEDIATE")
    head = cache.execute("SELECT day,digest,policy FROM header").fetchone()
    if head and (args.as_of_night < head[0] or policy != head[2]):
        raise ValueError("cache night precedes its watermark or uses another night definition")
    if head is None and not args.seed_only:
        raise ValueError("initialize the point cache from complete history with --seed-only")
    if head and args.seed_only:
        raise ValueError("seed requires a new point cache")
    if head and args.as_of_night > head[0] + 1 and args.since_night != head[0]:
        raise ValueError("for a gap supply a complete changes feed with --since-night equal to the cache watermark")
    for number, line in lines(args.changes):
        h.update(line.encode())
        h.update(b"\n")
        try:
            doc = json.loads(line)
            oid = object_key(doc["objectID"])
            obs = object_key(doc["observation_id"])
            night = doc["night_id"]
            if type(night) is not int or night > args.as_of_night:
                raise ValueError("invalid or future night_id")
            op = doc.get("op", "upsert")
            if op == "delete":
                cache.execute("DELETE FROM observations WHERE oid=? AND obs=?", (oid, obs))
            elif op == "upsert":
                record = dict(doc["measurement"])
                record["night_id"] = night
                cache.execute("INSERT OR REPLACE INTO observations VALUES (?,?,?,?)",
                              (oid, obs, night, json.dumps(record, ensure_ascii=False)))
            else:
                raise ValueError("unknown op")
            if night == args.as_of_night:
                cache.execute("INSERT OR IGNORE INTO changed_today VALUES (?,?)", (oid, obs))
            if "context" in doc:
                cache.execute("INSERT OR REPLACE INTO contexts VALUES (?,?)",
                              (oid, json.dumps(doc["context"], ensure_ascii=False)))
            cache.execute("INSERT INTO touched VALUES (?,?) ON CONFLICT(oid) DO UPDATE SET "
                          "current=max(current,excluded.current)", (oid, int(night == args.as_of_night)))
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"{args.changes}:{number}: invalid change ({exc})") from exc
    digest = h.hexdigest()
    if head and head[0] == args.as_of_night and head[1] != digest:
        raise ValueError("same-night replay requires the identical sealed changes file")
    cache.execute("INSERT OR REPLACE INTO header VALUES (1,?,?,?)", (args.as_of_night, digest, policy))
    cache.commit()
    if args.seed_only:
        return

    def points(oid, start=None):
        query = "SELECT body FROM observations WHERE oid=? AND night<=?"
        params = (oid, args.as_of_night)
        if start is not None:
            query += " AND night>=?"
            params += (start,)
        return (json.loads(body) for body, in cache.execute(query, params))

    for oid, current in cache.execute("SELECT oid,current FROM touched"):
        if not current:
            yield {"objectID": oid, "_historical_update": True}
            continue
        ref = cache.execute("SELECT body FROM contexts WHERE oid=?", (oid,)).fetchone()
        context = json.loads(ref[0]) if ref else {}
        after = args.as_of_night - config.max_missing_nights - 2
        if config.selection_mode == "mad_active":
            after = None  # The quiet reference can precede the recent-night window.
        recent = from_wfst_sources(oid, points(oid, after), config=config, context=context,
                                   photometry_kind=args.photometry_kind)
        changed_rows = cache.execute(
            "SELECT o.body FROM changed_today c JOIN observations o USING(oid,obs) "
            "WHERE c.oid=? AND o.night=?", (oid, args.as_of_night))
        fresh = from_wfst_sources(oid, (json.loads(body) for body, in changed_rows), config=config)
        # A fresh exposure can conflict with an older duplicate and be dropped by QA.
        # Only surviving, changed measurements can trigger a fresh model call.
        def data_tuples(curve):
            return zip(curve.time_mjd, curve.band, curve.flux_ujy, curve.flux_err_ujy, curve.night_id)
        changed_points = set(data_tuples(fresh))
        bands = sorted({point[1] for point in data_tuples(recent) if point in changed_points})
        recent = tag_updates(recent, bands)
        if after is not None and select_curve(recent, args.as_of_night, config)["selected_now"]:
            yield {"objectID": oid, "sources": points(oid), "context": context, "updated_bands": bands}
        else:
            yield {"objectID": oid, "_curve": recent}


class Shards:
    """Atomically publish one manifest; readers consume only its named generation."""
    def __init__(self, root, limit):
        self.root = root
        self.directory = root / uuid.uuid4().hex
        self.directory.mkdir(parents=True)
        self.limit = limit
        self.files = []
        self.stream = None
        self.counts = Counter()
        self.count = 0

    def add(self, result):
        if self.count % self.limit == 0:
            self.close()
            filename = self.directory / f"part-{len(self.files):06d}.jsonl.gz"
            self.stream = gzip.open(filename, "wt", encoding="utf-8", compresslevel=3)
            self.files.append(str(filename.relative_to(self.root)))
        self.stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
        self.counts[result["status"]] += 1
        self.count += 1

    def close(self):
        if self.stream:
            self.stream.close()
            self.stream = None

    def publish(self, args, config):
        self.close()
        report = {"night": args.as_of_night, "dry_run": args.dry_run, "package_version": __version__,
                  "science": config.science_signature(), "objects": self.count,
                  "statuses": dict(self.counts), "files": self.files}
        tmp = self.directory / "manifest.tmp"
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, self.root / "manifest.json")
        return report


async def run(args):
    config = Config.from_toml(args.config)
    if (args.seed_only and not args.changes) or (args.changes and not args.point_cache):
        raise ValueError("--seed-only requires --changes; --changes requires --point-cache")
    if not args.seed_only and not args.out:
        raise ValueError("supply --out for daily results")
    temp_parent = args.out.parent if args.out else args.point_cache.parent
    temp_parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        def lock(path):
            path.parent.mkdir(parents=True, exist_ok=True)
            handle = stack.enter_context(path.open("a"))
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError(f"another driver owns {path}") from exc

        if not args.seed_only:
            lock(args.out / ".writer.lock")
            manifest = args.out / "manifest.json"
            if manifest.exists():
                published = json.loads(manifest.read_text())
                if (published["night"], published["dry_run"]) != (args.as_of_night, args.dry_run):
                    raise ValueError("existing output is for a different observing night or mode")
        if args.changes:
            lock(Path(str(args.point_cache) + ".lock"))
            args.point_cache.parent.mkdir(parents=True, exist_ok=True)
            cache = stack.enter_context(closing(sqlite3.connect(args.point_cache, check_same_thread=False)))
            documents = change_documents(cache, args, config)
        else:
            temp = stack.enter_context(tempfile.TemporaryDirectory(dir=temp_parent))
            db = stack.enter_context(closing(sqlite3.connect(Path(temp) / "jobs.sqlite", check_same_thread=False)))
            if args.documents:
                documents = unique_documents(db, args.documents)
            else:
                from pymongo import MongoClient
                uri = os.environ.get(args.mongo_uri_env)
                if not uri:
                    raise ValueError(f"missing MongoDB URI in {args.mongo_uri_env}")
                client = stack.enter_context(MongoClient(uri, serverSelectionTimeoutMS=15000))
                documents = mongo_objects(db, client, args)
        if args.seed_only:
            next(documents, None)
            return {"seeded_through": args.as_of_night}
        output = Shards(args.out, args.shard_size)
        stack.callback(output.close)

        def entries():
            for doc in documents:
                oid = object_key(doc["objectID"])
                if doc.get("_input_error") or doc.get("_historical_update"):
                    status = "input_error" if doc.get("_input_error") else "historical_update"
                    yield {"object_id": oid, "as_of_night": args.as_of_night, "status": status,
                           "error": doc.get("_input_error"), "label": None, "tde_candidate": None}
                    continue
                try:
                    if "_curve" in doc:
                        curve = doc["_curve"]
                    else:
                        ctx = doc.get("context", {k: doc[k] for k in ("ra", "dec", "reference") if k in doc})
                        curve = from_wfst_sources(oid, doc["sources"], config=config, context=ctx,
                                                  source_revision=doc.get("revision"),
                                                  photometry_kind=args.photometry_kind)
                        if "updated_bands" in doc:
                            curve = tag_updates(curve, doc["updated_bands"])
                except (KeyError, TypeError, ValueError) as exc:
                    yield {"object_id": oid, "as_of_night": args.as_of_night, "status": "input_error",
                           "error": str(exc), "label": None, "tde_candidate": None}
                    continue
                yield curve

        reader = stack.enter_context(ThreadPoolExecutor(1, thread_name_prefix="wfst-input"))
        source = entries()

        async def curves():
            size = min(args.batch_size, config.concurrency, 16)
            def next_batch():
                return list(islice(source, size))
            while batch := await asyncio.get_running_loop().run_in_executor(reader, next_batch):
                for item in batch:
                    if isinstance(item, dict):
                        output.add(item)
                    else:
                        yield item

        if args.dry_run:
            async for curve in curves():
                gate = select_curve(curve, args.as_of_night, config)
                row = {"object_id": curve.object_id, "as_of_night": args.as_of_night, "selection": gate,
                       "status": "selected" if gate["selected_now"] else "not_selected",
                       "input_hash": curve.input_hash, "label": None, "tde_candidate": None}
                if gate["selected_now"]:
                    row["features"] = extract_features(curve, args.as_of_night, gate, config)
                output.add(row)
        else:
            async with Pipeline(config) as pipeline:
                async for row in pipeline.classify_many(curves(), as_of_night=args.as_of_night):
                    output.add(row)
        return output.publish(args, config)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--as-of-night", type=int, required=True, help="integer MJD of the closed observing night")
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--documents", type=Path, help="WFST object documents as JSONL[.gz]")
    source.add_argument("--ids", type=Path, help="complete daily updated-ID list, one ID per line")
    source.add_argument("--changes", type=Path, help="sealed daily changes as JSONL[.gz]")
    ap.add_argument("--point-cache", type=Path)
    ap.add_argument("--since-night", type=int, help="changes feed covers every edit since this cache watermark")
    ap.add_argument("--seed-only", action="store_true", help="initialize point cache from a historical snapshot")
    ap.add_argument("--out", type=Path, help="output directory dedicated to this run/night")
    ap.add_argument("--dry-run", action="store_true", help="produce selections and features offline")
    ap.add_argument("--photometry-kind", choices=("total", "difference", "unknown"), default="unknown")
    ap.add_argument("--map-db", default="Amap")
    ap.add_argument("--map-collection", default="Skymap")
    ap.add_argument("--tract-db", default="Tract")
    ap.add_argument("--nside", type=int, default=64)
    ap.add_argument("--mongo-uri-env", default="WFST_MONGO_URI")
    ap.add_argument("--id-type", choices=("int", "str"), default="int")
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--shard-size", type=int, default=20000)
    args = ap.parse_args(argv)
    if min(args.batch_size, args.shard_size, args.nside) < 1:
        ap.error("batch size, shard size and nside must be positive")
    return args


if __name__ == "__main__":
    report = asyncio.run(run(parse_args()))
    print(json.dumps({k: v for k, v in report.items() if k != "files"}, ensure_ascii=False))
    sys.exit(int(any(s.endswith("_error") and n for s, n in report.get("statuses", {}).items())))
