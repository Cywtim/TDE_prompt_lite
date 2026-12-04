"""Bounded, reusable client for the chat completions endpoint."""
from __future__ import annotations

import asyncio
import json
import math
import random
import time
from collections import deque
from email.utils import parsedate_to_datetime

import httpx

from .credentials import CredentialPool, CredentialUnavailable
from .schemas import Config


class APIError(Exception):
    def __init__(self, message: str, attempts: int, request_id: str | None = None):
        super().__init__(message)
        self.attempts = attempts
        self.request_id = request_id


def response_text(body):
    """Use the v2 gateway fallback when message.content is empty."""
    message = body["choices"][0]["message"]
    if not isinstance(message, dict):
        raise TypeError("expected a chat message object")
    content = message.get("content") or message.get("reasoning_content") or ""
    if not isinstance(content, str):
        raise TypeError("expected chat response text")
    return content


class BadResponse(APIError):
    def __init__(self, attempts: int, request_id: str | None, raw: str):
        super().__init__("Invalid chat completions response", attempts, request_id)
        self.raw = raw


class RequestBudget:
    """One process-wide budget per client. Reserve a conservative token estimate."""
    def __init__(self, rpm: int | None, tpm: int | None):
        self.rpm, self.tpm = rpm, tpm
        self.starts = deque()
        self.tokens = 0
        self.cooldown_until = 0.0
        self.failures = 0

    async def reserve(self, cost: int):
        if self.tpm and cost > self.tpm:
            raise APIError("One request exceeds the configured TPM budget", 0)
        # Accesses between awaits run atomically on this client's event loop.
        while True:
            now = time.monotonic()
            while self.starts and self.starts[0][0] <= now - 60:
                _, expired = self.starts.popleft()
                self.tokens -= expired
            blocked = (self.rpm and len(self.starts) >= self.rpm) or (
                self.tpm and self.tokens + cost > self.tpm)
            deadline = self.cooldown_until
            if blocked:
                deadline = max(deadline, self.starts[0][0] + 60.0)
            if deadline <= now:
                if self.rpm or self.tpm:
                    self.starts.append((now, cost))
                    self.tokens += cost
                return
            await asyncio.sleep(deadline - now)

    def transient_failure(self, retry_after: float, attempt: int):
        self.failures += 1
        delay = max(_backoff(attempt), retry_after)
        if retry_after or self.failures >= 5:
            self.cooldown_until = max(self.cooldown_until, time.monotonic() + delay)
        return delay


def _backoff(attempt: int) -> float:
    return random.uniform(0.5, 1.0) * 2 ** min(attempt - 1, 5)


def _retry_after(value: str | None) -> float:
    if value:
        try:
            seconds = float(value)
        except ValueError:
            try:
                seconds = parsedate_to_datetime(value).timestamp() - time.time()
            except (TypeError, ValueError, OverflowError):
                return 0.0
        if math.isfinite(seconds):
            return max(0.0, seconds)
    return 0.0


class ModelClient:
    def __init__(self, config: Config, transport: httpx.AsyncBaseTransport | None):
        self.config = config
        self.mock = isinstance(transport, httpx.MockTransport)
        self.credentials = CredentialPool(config)
        self.budget = RequestBudget(config.rpm, config.tpm)
        self.slots = asyncio.Semaphore(config.concurrency)
        self.http = httpx.AsyncClient(
            base_url=config.base_url.rstrip("/") + "/",
            timeout=config.timeout_seconds, transport=transport,
            limits=httpx.Limits(max_connections=config.concurrency,
                                max_keepalive_connections=config.concurrency),
        )

    async def close(self):
        await self.http.aclose()

    async def _post(self, headers, payload, attempt_seconds):
        started = time.perf_counter()
        try:
            return await self.http.post("chat/completions", headers=headers, json=payload)
        finally:
            if attempt_seconds is not None:
                attempt_seconds.append(time.perf_counter() - started)

    async def complete(self, payload: dict, *, attempt_seconds: list[float] | None = None) -> tuple[dict, int, str | None]:
        if not self.config.base_url:
            raise APIError("Set model.base_url to a chat completions API root", 0)
        cost = 0
        if self.budget.tpm:
            # Reserve UTF-8 bytes as an upper estimate plus chat framing/output.
            for message in payload["messages"]:
                content = message["content"]
                # For multipart input, include the inline PNG in this conservative wire-size estimate.
                wire = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
                cost += len(wire.encode()) + 16
            cost += payload["max_tokens"] + 16
        request_id = None
        for attempt in range(1, self.config.max_attempts + 1):
            retry_after = 0.0
            try:
                async with self.slots, self.credentials.acquire(self.mock) as (key, pooled):
                    await self.budget.reserve(cost)
                    if key in self.credentials.denied:
                        raise CredentialUnavailable("Credential rejected by endpoint (HTTP 401)")
                    headers = {"Authorization": f"Bearer {key}"} if key else {}
                    try:
                        response = await self._post(headers, payload, attempt_seconds)
                    except httpx.TransportError as exc:
                        reason = type(exc).__name__
                    else:
                        request_id = response.headers.get("x-request-id")
                        if response.is_success:
                            try:
                                body = response.json()
                                # JSON storage is strict even if the endpoint's decoder
                                # accepts NaN, Infinity or an overflowing exponent.
                                json.dumps(body, allow_nan=False)
                                response_text(body)
                            except (ValueError, TypeError, IndexError, KeyError):
                                raise BadResponse(attempt, request_id, response.text) from None
                            self.budget.failures = 0
                            return body, attempt, request_id or body.get("id")
                        reason = f"HTTP {response.status_code}"
                        if response.status_code == 401 and key:
                            self.credentials.denied.add(key)
                            if pooled:
                                continue
                        if response.status_code not in {408, 409, 429} and response.status_code < 500:
                            raise APIError(reason, attempt, request_id)
                        retry_after = _retry_after(response.headers.get("retry-after"))
                        if pooled and response.status_code == 429:
                            self.credentials.cooldown(key, max(retry_after, _backoff(attempt)))
                            continue
            except CredentialUnavailable as exc:
                raise APIError(str(exc), attempt - 1, request_id) from None
            delay = self.budget.transient_failure(retry_after, attempt)
            if attempt < self.config.max_attempts:
                await asyncio.sleep(delay)
        raise APIError(reason, self.config.max_attempts, request_id)
