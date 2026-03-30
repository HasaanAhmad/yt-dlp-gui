"""Prepare yt-dlp format lists for the UI table."""

from __future__ import annotations

from typing import Any


def _fmt_size(n: int | float | None) -> str:
    if n is None:
        return "—"
    try:
        n = float(n)
        for u in ("B", "KiB", "MiB", "GiB"):
            if n < 1024 or u == "GiB":
                return f"{n:.1f} {u}" if u != "B" else f"{int(n)} B"
            n /= 1024
    except (TypeError, ValueError):
        return "—"


def format_selector_for_entry(f: dict[str, Any]) -> str:
    fid = str(f.get("format_id", ""))
    v = (f.get("vcodec") or "none") != "none"
    a = (f.get("acodec") or "none") != "none"
    if v and a:
        return fid
    if v and not a:
        return f"{fid}+bestaudio/best"
    return fid


def build_video_format_rows(formats: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if not formats:
        return []
    rows: list[dict[str, Any]] = []
    for f in formats:
        vcodec = f.get("vcodec") or "none"
        if vcodec == "none":
            continue
        h = f.get("height")
        w = f.get("width")
        res = f"{w or '?'}×{h or '?'}" if w or h else "—"
        fps = f.get("fps")
        try:
            fps_s = f"{float(fps):g}" if fps is not None else "—"
        except (TypeError, ValueError):
            fps_s = "—"
        rows.append(
            {
                "format_id": str(f.get("format_id", "")),
                "ext": f.get("ext") or "—",
                "resolution": res,
                "height": h or 0,
                "fps": fps,
                "fps_s": fps_s,
                "vcodec": (f.get("vcodec") or "")[:14],
                "acodec": (f.get("acodec") or "")[:14],
                "size": _fmt_size(f.get("filesize") or f.get("filesize_approx")),
                "selector": format_selector_for_entry(f),
                "raw": f,
            }
        )
    rows.sort(key=lambda r: (r["height"], r.get("fps") or 0), reverse=True)
    return rows
