"""Classify WFST photometry with optional light-curve image input."""
from .schemas import Config, LightCurve, PACKAGE_VERSION as __version__
from .adapters import from_wfst_sources, from_wfst_csv
from .features import extract_features
from .selection import select_curve
from .prompt import build_messages, parse_response
from .pipeline import Pipeline

__all__ = [
    "Config", "LightCurve", "Pipeline", "from_wfst_sources", "from_wfst_csv",
    "select_curve", "extract_features", "build_messages", "parse_response", "__version__",
]
