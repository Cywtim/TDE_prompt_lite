"""Streaming CPU preprocessing and asynchronous remote classification."""
from __future__ import annotations

import asyncio
import hashlib
import json
import multiprocessing
import time
from collections.abc import AsyncIterable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timezone
from functools import partial

from .client import APIError, BadResponse, ModelClient, response_text
from .features import extract_features
from .plotting import lightcurve_png
from .report_v2 import target_report
from .prompt import EXAMPLES_HASH, PROMPT_HASH, PROMPT_VERSION, build_messages, parse_response, reference_plots_hash, system_hash
from .schemas import Config, LightCurve, PACKAGE_VERSION, SCIENCE_VERSION
from .selection import select_curve
from .state import State


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _digest(data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def prepare_request(curve, night, config):
    selection = select_curve(curve, night, config)
    if not selection["selected_now"]:
        return selection, None, None, None
    features = extract_features(curve, night, selection, config)
    png = lightcurve_png(curve, night) if config.include_lightcurve_image else None
    messages = build_messages(target_report(curve, night), object_id=curve.object_id, image_png=png)
    return selection, features, messages, hashlib.sha256(png).hexdigest() if png is not None else None


def _cached(result):
    return {**result, "cache_hit": True, "api_elapsed_seconds": None,
            "status": "cached" if result["status"] == "classified" else result["status"]}


async def _records(records):
    if isinstance(records, AsyncIterable):
        async for record in records:
            yield record
    else:
        for record in records:
            yield record


class Pipeline:
    """Use one instance as an async context manager per scheduler process."""
    def __init__(self, config: Config | None = None, transport=None):
        self.config = config if config is not None else Config()
        self.transport = transport
        self._state = None
        self._running = {}
        self.versions = dict(package=PACKAGE_VERSION, science=SCIENCE_VERSION,
                             prompt=PROMPT_VERSION, system_sha256=PROMPT_HASH, fewshot_text_sha256=EXAMPLES_HASH)
        self.model_settings = {
            "model": self.config.model, "model_revision": self.config.model_revision,
            "base_url": self.config.base_url, "temperature": self.config.temperature,
            "max_tokens": self.config.max_output_tokens,
        }
        if self.config.enable_thinking is not None:
            self.model_settings["chat_template_kwargs"] = {"enable_thinking": self.config.enable_thinking}
        if self.config.include_lightcurve_image:
            self.model_settings["include_lightcurve_image"] = True
            self.versions["fewshot_plots_sha256"] = reference_plots_hash()
        self._profile_hash = _digest([self.versions, self.model_settings,
                                      self.config.science_signature()])

    async def __aenter__(self):
        if self._state is not None:
            raise RuntimeError("Pipeline is already open")
        self._client = ModelClient(self.config, self.transport)
        try:
            self._state = State(self.config.state_path)
            if self.config.cpu_workers == 1:
                self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="prompt-lite")
            else:
                self._pool = ProcessPoolExecutor(self.config.cpu_workers,
                                                  mp_context=multiprocessing.get_context("spawn"))
        except BaseException:
            if self._state is not None:
                self._state.close()
                self._state = None
            await self._client.close()
            raise
        return self

    async def __aexit__(self, exc_type, exc, tb):
        active = list(self._running.values())
        for task in active:
            task.cancel()
        try:
            await asyncio.gather(*active, return_exceptions=True)
            await self._client.close()
        finally:
            shutdown = partial(self._pool.shutdown, wait=True, cancel_futures=True)
            try:
                try:
                    pending = asyncio.get_running_loop().run_in_executor(None, shutdown)
                except RuntimeError:
                    # A synchronous host can finalize its pipeline after executor teardown.
                    shutdown()
                else:
                    await pending
            finally:
                self._state.close()
                self._state = None

    def _start(self, result, curve, night):
        previous_selected, previous = self._state.history(curve.object_id, night)
        result.update(
            source_revision=curve.source_revision, input_hash=curve.input_hash,
            quality=curve.quality, photometry_kind=curve.photometry_kind,
            started_utc=_now(), selected_now=False, ever_selected=previous_selected,
            previous_result=previous, selection=None, features=None, status="input_error",
            label=None, unsure_preference=None, tde_candidate=None, error=None,
            model_settings=self.model_settings.copy(), versions=self.versions.copy(),
            science_settings=self.config.science_signature(), cache_hit=False,
            user_prompt=None, raw_response=None, attempts=0, request_id=None, usage=None, api_elapsed_seconds=None,
        )

    async def _call(self, result, messages):
        system = messages[0]["content"]
        digest = system_hash(system)
        result["versions"]["system_sha256"] = digest
        self._state.archive_prompt(digest, system)
        content = messages[-1]["content"]
        result["user_prompt"] = content if isinstance(content, str) else content[-1]["text"]
        payload = {"model": self.config.model, "temperature": self.config.temperature,
                   "max_tokens": self.config.max_output_tokens, "messages": messages}
        if "chat_template_kwargs" in self.model_settings:
            payload["chat_template_kwargs"] = self.model_settings["chat_template_kwargs"]
        attempt_seconds = []
        try:
            body, result["attempts"], result["request_id"] = await self._client.complete(
                payload, attempt_seconds=attempt_seconds)
        except BadResponse as exc:
            result.update(status="parse_error", attempts=exc.attempts, raw_response=exc.raw,
                          request_id=exc.request_id, error=str(exc))
            return
        except APIError as exc:
            result.update(status="api_error", attempts=exc.attempts,
                          request_id=exc.request_id, error=str(exc))
            return
        finally:
            if attempt_seconds:
                result["api_elapsed_seconds"] = round(sum(attempt_seconds), 6)
        result.update(raw_response=body, usage=body.get("usage"))
        parsed = parse_response(response_text(body))
        classification = parsed.get("classification") if isinstance(parsed, dict) else None
        if not isinstance(classification, dict) or not isinstance(classification.get("label"), str) or "error" in parsed:
            error = parsed.get("error") if isinstance(parsed, dict) else None
            result.update(status="parse_error", error=error or "Missing v2 classification.label")
            return
        try:
            json.dumps(parsed, allow_nan=False)
        except ValueError as exc:
            result.update(status="parse_error", error=str(exc))
            return
        label = classification["label"]
        preference = classification.get("unsure_preference")
        result.update(status="classified", model_output=parsed, label=label, unsure_preference=preference,
                      tde_candidate=label == "TDE" or (label == "Unsure" and preference == "TDE"))
        reasoning = parsed.get("reasoning")
        if isinstance(reasoning, dict):
            result["evidence_summary"] = reasoning.get("primary_signal")

    async def _run(self, key, curve, night):
        start = time.monotonic()
        result = {"object_id": curve.object_id, "as_of_night": night, "job_key": key}
        self._start(result, curve, night)
        loop = asyncio.get_running_loop()
        try:
            selection, features, messages, image_sha = await loop.run_in_executor(
                self._pool, prepare_request, curve, night, self.config)
        except (ValueError, KeyError, IndexError, TypeError, ArithmeticError) as exc:
            result.update(status="input_error", error=f"{type(exc).__name__}: {exc}")
        else:
            selected = bool(selection["selected_now"])
            result.update(selection=selection, features=features, selected_now=selected,
                          ever_selected=result["ever_selected"] or selected)
            if selected:
                if image_sha is not None:
                    result["lightcurve_png_sha256"] = image_sha
                await self._call(result, messages)
            else:
                invalid = selection.get("reasons") == ["invalid_photometry"]
                result["status"] = "insufficient_data" if invalid else "not_selected"
        result.update(finished_utc=_now(), elapsed_seconds=round(time.monotonic() - start, 6))
        await self._state.save(result)
        return result

    async def classify_one(self, curve: LightCurve, *, as_of_night: int) -> dict:
        if self._state is None:
            raise RuntimeError("Use Pipeline in an async with block")
        if not isinstance(curve, LightCurve):
            raise TypeError("Expected an adapted LightCurve")
        if type(as_of_night) is not int:
            raise ValueError("as_of_night must be an integer observatory night")
        key = _digest([self._profile_hash, curve.object_id, curve.source_revision,
                       curve.input_hash, curve.context, as_of_night])
        other = self._running.get(key)
        if other is not None:
            result = await asyncio.shield(other)
            return (_cached(result) if result["status"] in {"classified", "not_selected", "insufficient_data"}
                    else {**result, "api_elapsed_seconds": None})
        cached = self._state.cached(key)
        if cached is not None:
            return _cached(cached)
        task = asyncio.create_task(self._run(key, curve, as_of_night))
        self._running[key] = task

        def finished(done):
            self._running.pop(key, None)
            if not done.cancelled():
                done.exception()  # retrieve errors even when a waiting caller was cancelled

        task.add_done_callback(finished)
        return await asyncio.shield(task)

    async def classify_many(self, records, *, as_of_night: int):
        """Yield in completion order. Bound total live curves even for slow sources."""
        limit = 2 * (self.config.concurrency + self.config.cpu_workers)
        stream = _records(records)
        pending = set()
        reader = None
        exhausted = False
        try:
            while pending or not exhausted:
                if reader is None and not exhausted and len(pending) < limit:
                    reader = asyncio.create_task(anext(stream))
                active = pending | ({reader} if reader is not None else set())
                done, _ = await asyncio.wait(active, return_when=asyncio.FIRST_COMPLETED)
                if reader is not None and reader in done:
                    done.remove(reader)
                    try:
                        curve = reader.result()
                    except StopAsyncIteration:
                        exhausted = True
                    else:
                        pending.add(asyncio.create_task(self.classify_one(curve, as_of_night=as_of_night)))
                    reader = None
                for task in done:
                    pending.remove(task)
                    yield task.result()
        finally:
            if reader is not None:
                pending.add(reader)
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            await stream.aclose()
