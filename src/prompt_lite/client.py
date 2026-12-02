"""Bounded, reusable client for the chat completions endpoint."""
from __future__ import annotations

import asyncio
import json
import math
import os
import random
import time
from collections import deque
from email.utils import parsedate_to_datetime

import httpx

from .schemas import Config


class APIError(Exception):
    def __init__(self, message: str, attempts: int, request_id: str | None = None):
        super().__init__(message)
        self.attempts = attempts
        self.request_id = request_id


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
        jitter = random.uniform(0.5, 1.0) * 2 ** min(attempt - 1, 5)
        delay = max(jitter, retry_after)
        if retry_after or self.failures >= 5:
            self.cooldown_until = max(self.cooldown_until, time.monotonic() + delay)
        return delay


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
        self._denied_key = None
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

    async def complete(self, payload: dict) -> tuple[dict, int, str | None]:
        if not self.config.base_url:
            raise APIError("Set model.base_url to a chat completions API root", 0)
        key = os.environ.get(self.config.api_key_env)
        if not key and not self.mock:
            raise APIError(f"Missing credential in {self.config.api_key_env}", 0)
        if key and key == self._denied_key:
            raise APIError("Credential rejected by endpoint (HTTP 401)", 0)
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        cost = 0
        if self.budget.tpm:
            # Reserve UTF-8 bytes as an upper estimate plus chat framing/output.
            cost = sum(len(m["content"].encode()) + 16 for m in payload["messages"])
            cost += payload["max_tokens"] + 16
        request_id = None
        for attempt in range(1, self.config.max_attempts + 1):
            retry_after = 0.0
            async with self.slots:
                await self.budget.reserve(cost)
                if key and key == self._denied_key:
                    raise APIError("Credential rejected by endpoint (HTTP 401)", 0)
                try:
                    response = await self.http.post("chat/completions", headers=headers, json=payload)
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
                            content = body["choices"][0]["message"]["content"]
                            if not isinstance(content, str):
                                raise TypeError
                        except (ValueError, TypeError, IndexError, KeyError):
                            raise BadResponse(attempt, request_id, response.text) from None
                        self.budget.failures = 0
                        return body, attempt, request_id or body.get("id")
                    reason = f"HTTP {response.status_code}"
                    if response.status_code == 401:
                        self._denied_key = key
                    if response.status_code not in {408, 409, 429} and response.status_code < 500:
                        raise APIError(reason, attempt, request_id)
                    retry_after = _retry_after(response.headers.get("retry-after"))
            delay = self.budget.transient_failure(retry_after, attempt)
            if attempt < self.config.max_attempts:
                await asyncio.sleep(delay)
        raise APIError(reason, self.config.max_attempts, request_id)
