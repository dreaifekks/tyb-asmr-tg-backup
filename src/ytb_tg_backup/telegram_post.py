"""How a delivered post looks in the channel, whichever transport sends it."""

from __future__ import annotations

from pathlib import Path
import re

from .telegram_types import TelegramUploadError


def render_caption(
    template: str,
    *,
    transport: str,
    title: str,
    url: str,
    feed_name: str,
    video_id: str,
) -> str:
    try:
        caption = template.format(
            title=title,
            url=url,
            feed_name=feed_name,
            video_id=video_id,
            tag=tag_from_feed_name(feed_name),
        )
    except (KeyError, ValueError) as exc:
        raise TelegramUploadError(
            f"invalid telegram.caption_template: {exc}",
            code="invalid_caption",
            transport=transport,
        ) from None
    return caption[:1024]


def tag_from_feed_name(feed_name: str) -> str:
    base = feed_name.split(" (", 1)[0].strip()
    if base.startswith("@"):
        base = base[1:]
    tag = "".join(char if char.isalnum() or char == "_" else "_" for char in base)
    tag = "_".join(part for part in tag.split("_") if part)
    return tag[:80]


def upload_filename(
    *,
    file_path: Path,
    title: str,
    video_id: str,
    published_at: str | None = None,
) -> str:
    date = (
        _date_from_published_at(published_at)
        or _date_from_path(file_path)
        or "unknown-date"
    )
    clean_title = _clean_filename(title) or _clean_filename(video_id) or "media"
    suffix = file_path.suffix.lower() or ".m4a"
    return f"{date}_{clean_title}{suffix}"


def part_upload_filename(
    *,
    file_path: Path,
    title: str,
    video_id: str,
    part_no: int,
    part_count: int,
    published_at: str | None = None,
) -> str:
    filename = Path(
        upload_filename(
            file_path=file_path,
            title=title,
            video_id=video_id,
            published_at=published_at,
        )
    )
    return (
        f"{filename.stem}.part-{part_no:02d}-of-{part_count:02d}"
        f"{filename.suffix}"
    )


def part_audio_title(title: str, *, part_no: int, part_count: int) -> str:
    suffix = f" (Part {part_no}/{part_count})"
    base = re.sub(r"\s+", " ", title).strip() or "Audio"
    available = max(0, 64 - len(suffix))
    trimmed = base[:available].rstrip()
    return f"{trimmed}{suffix}" if trimmed else suffix.strip()[:64]


def safe_upload_path(source: Path, safe_path: Path) -> Path:
    """Expose ``source`` under its display filename without copying it."""
    try:
        safe_path.hardlink_to(source)
    except OSError:
        try:
            safe_path.symlink_to(source.resolve())
        except OSError:
            return source
    return safe_path


def _date_from_published_at(published_at: str | None) -> str | None:
    if not published_at:
        return None
    match = re.match(r"(\d{4}-\d{2}-\d{2})(?:T|$)", published_at.strip())
    return match.group(1) if match else None


def _date_from_path(file_path: Path) -> str | None:
    match = re.match(r"(\d{4}-\d{2}-\d{2})_", file_path.name)
    return match.group(1) if match else None


def _clean_filename(value: str, limit: int = 120) -> str:
    cleaned = "".join(
        "_" if char in {'/', '\\', ':', '*', '?', '"', '<', '>', '|', ';', ','} else char
        for char in value
    )
    cleaned = "".join(" " if char.isspace() else char for char in cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return cleaned[:limit].rstrip(" .")
