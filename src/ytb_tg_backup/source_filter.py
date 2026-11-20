from __future__ import annotations

import re


DEFAULT_SOURCE_FILTER_PATTERN = "ASMR"
SOURCE_FILTER_STATE_KEY = "source_filter_pattern"


def compile_source_filter(pattern: str | None) -> re.Pattern[str] | None:
    if not pattern:
        return None
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise ValueError(f"invalid source regex: {exc}") from exc


def text_matches_source_filter(source_filter: re.Pattern[str] | None, *values: object) -> bool:
    if source_filter is None:
        return True
    return any(source_filter.search(str(value)) for value in values if value is not None)


def format_source_filter(pattern: str | None) -> str:
    return "off" if not pattern else f"/{pattern}/i"
