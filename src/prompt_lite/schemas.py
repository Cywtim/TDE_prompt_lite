"""Public data contract and explicit, local configuration."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 on the WFST parser host
    import tomli as tomllib

PACKAGE_VERSION = "0.1.14"
SCIENCE_VERSION = "wfst-3"


@dataclass(frozen=True, slots=True)
class LightCurve:
    object_id: str
    time_mjd: np.ndarray
    band: np.ndarray
    flux_ujy: np.ndarray
    flux_err_ujy: np.ndarray
    night_id: np.ndarray
    context: dict
    source_revision: str | None
    photometry_kind: str
    quality: dict
    input_hash: str


@dataclass(frozen=True, slots=True)
class Config:
    """Create programmatically or load the named sections of an explicit TOML file."""

    selection_mode: str = "mad_active"
    max_missing_nights: int = 100
    night_timezone: str = "Asia/Shanghai"
    night_boundary_hour: int = 12
    color_gap_days: float = 1.0
    base_url: str = ""
    model: str = "qwen3.8-chat"
    api_key_env: str = "PROMPT_LITE_API_KEY"
    model_revision: str = ""
    temperature: float = 0.0
    enable_thinking: bool | None = None
    max_output_tokens: int = 12000
    concurrency: int = 25
    cpu_workers: int = 1
    timeout_seconds: float = 90.0
    max_attempts: int = 3
    rpm: int | None = None
    tpm: int | None = None
    state_path: str | None = None
    activity_sigma: float = 3.0
    max_event_span_days: float = 500.0
    cross_band_max_days: float = 14.0
    include_lightcurve_image: bool = False
    env_file: str | None = None
    per_key_concurrency: int = 5
    api_keys: tuple[str, ...] = field(default=(), repr=False)

    def __post_init__(self):
        if not isinstance(self.api_keys, (list, tuple)) or any(
            not isinstance(key, str) or not key.strip() or any(c.isspace() for c in key.strip())
            for key in self.api_keys
        ):
            raise ValueError("model.api_keys must be an array of nonempty API keys")
        object.__setattr__(self, "api_keys", tuple(dict.fromkeys(key.strip() for key in self.api_keys)))
        if self.selection_mode not in ("mad_active", "rising", "all_updated"):
            raise ValueError("selection_mode must be mad_active, rising or all_updated")
        if (type(self.activity_sigma) not in (float, int) or not isfinite(self.activity_sigma)
                or self.activity_sigma <= 0):
            raise ValueError("activity_sigma must be finite and positive")
        for key in ("concurrency", "per_key_concurrency", "cpu_workers", "max_attempts", "max_output_tokens", "rpm", "tpm"):
            v = getattr(self, key)
            if v is None and key in ("rpm", "tpm"):
                continue
            if type(v) is not int or v < 1:
                raise ValueError(f"{key} must be a positive integer")
        if type(self.max_missing_nights) is not int or self.max_missing_nights < 0:
            raise ValueError("max_missing_nights must be a nonnegative integer")
        if type(self.night_boundary_hour) is not int or not 0 <= self.night_boundary_hour < 24:
            raise ValueError("night_boundary_hour must be 0..23")
        try:
            ZoneInfo(self.night_timezone)
        except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
            raise ValueError("night_timezone must name an installed IANA time zone") from exc
        for key in ("max_event_span_days", "cross_band_max_days", "color_gap_days", "timeout_seconds", "temperature"):
            v = getattr(self, key)
            if type(v) not in (float, int) or not isfinite(v) or v < 0:
                raise ValueError(f"{key} must be a finite nonnegative number")
        if self.timeout_seconds == 0:
            raise ValueError("timeout_seconds must be positive")
        if self.enable_thinking is not None and type(self.enable_thinking) is not bool:
            raise ValueError("enable_thinking must be a boolean")
        if type(self.include_lightcurve_image) is not bool:
            raise ValueError("include_lightcurve_image must be a boolean")
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model name is required")
        if not isinstance(self.api_key_env, str) or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", self.api_key_env):
            raise ValueError("api_key_env must name an environment variable")
        if self.base_url:
            url = urlsplit(self.base_url)
            if url.scheme not in ("http", "https") or not url.hostname or url.username or url.password or url.query or url.fragment:
                raise ValueError("base_url must be an HTTP(S) API root without credentials, query or fragment")

    def science_signature(self) -> dict:
        return {key: getattr(self, key) for key in (
            "selection_mode", "max_event_span_days", "cross_band_max_days", "activity_sigma", "max_missing_nights", "night_timezone",
            "night_boundary_hour", "color_gap_days",
        )}

    @classmethod
    def from_toml(cls, path: str | Path) -> Config:
        path = Path(path)
        with path.open("rb") as reader:
            sections = tomllib.load(reader)
        keys = {
            "selection": {"mode", "max_event_span_days", "cross_band_max_days", "activity_sigma", "max_missing_nights", "night_timezone", "night_boundary_hour", "color_gap_days"},
            "model": {"base_url", "model", "api_keys", "api_key_env", "env_file", "model_revision", "temperature",
                      "enable_thinking", "max_output_tokens", "include_lightcurve_image"},
            "batch": {"concurrency", "per_key_concurrency", "cpu_workers", "timeout_seconds", "max_attempts", "rpm", "tpm", "state_path"},
        }
        unknown = set(sections) - (set(keys) | {"server"})
        if unknown:
            raise ValueError(f"unknown TOML sections: {sorted(unknown)}")
        options = {}
        for section, allowed in keys.items():
            values = sections.get(section, {})
            if not isinstance(values, dict) or set(values) - allowed:
                raise ValueError(f"invalid option in [{section}]; allowed: {sorted(allowed)}")
            options.update(values)
        if "mode" in options:
            options["selection_mode"] = options.pop("mode")
        if "env_file" in options:
            options["env_file"] = str((path.resolve().parent / options["env_file"]).resolve())
        state = options.get("state_path")
        if state and state != ":memory:":
            options["state_path"] = str((path.resolve().parent / state).resolve())
        return cls(**options)
