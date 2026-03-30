"""Build yt-dlp argv from GUI state."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DownloadOptions:
    urls: list[str] = field(default_factory=list)
    output_template: str = "%(title)s [%(id)s].%(ext)s"
    output_dir: str = ""
    paths_temp: str = ""
    format_selector: str = "bv*+ba/b"
    format_sort: str = "res,fps,codec,br"
    merge_output_format: str = "mp4"
    remux_video: str = ""
    subtitles: bool = False
    sub_langs: str = "en.*"
    write_auto_subs: bool = False
    embed_subs: bool = False
    write_thumbnail: bool = False
    embed_thumbnail: bool = False
    embed_metadata: bool = False
    extract_audio: bool = False
    audio_format: str = "best"
    audio_quality: str = "5"
    cookies_file: str = ""
    cookies_from_browser: str = ""
    proxy: str = ""
    socket_timeout: str = ""
    limit_rate: str = ""
    retries: str = "10"
    concurrent_fragments: str = "1"
    playlist_items: str = ""
    download_archive: str = ""
    simulate: bool = False
    verbose: bool = False
    no_mtime: bool = True
    ffmpeg_location: str = ""
    custom_args: str = ""
    ignore_errors: bool = False
    abort_on_error: bool = False
    write_info_json: bool = False
    flat_playlist: bool = False
    no_playlist: bool = False
    yes_playlist: bool = False


def _split_custom_args(text: str) -> list[str]:
    import shlex

    text = text.strip()
    if not text:
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return []


def build_argv(opts: DownloadOptions) -> list[str]:
    """CLI argv for `python -m yt_dlp`."""
    cmd: list[str] = []
    if opts.output_dir:
        cmd.extend(["-P", f"home:{opts.output_dir}"])
    if opts.paths_temp:
        cmd.extend(["-P", f"temp:{opts.paths_temp}"])
    cmd.extend(["-o", opts.output_template])
    cmd.extend(["-f", opts.format_selector])
    if opts.format_sort.strip():
        cmd.extend(["-S", opts.format_sort.strip()])
    if opts.merge_output_format.strip():
        cmd.extend(["--merge-output-format", opts.merge_output_format.strip()])
    if opts.remux_video.strip():
        cmd.extend(["--remux-video", opts.remux_video.strip()])
    if opts.subtitles:
        cmd.append("--write-subs")
        if opts.sub_langs.strip():
            cmd.extend(["--sub-langs", opts.sub_langs.strip()])
    if opts.write_auto_subs:
        cmd.append("--write-auto-subs")
    if opts.embed_subs:
        cmd.append("--embed-subs")
    if opts.write_thumbnail:
        cmd.append("--write-thumbnail")
    if opts.embed_thumbnail:
        cmd.append("--embed-thumbnail")
    if opts.embed_metadata:
        cmd.append("--embed-metadata")
    if opts.extract_audio:
        cmd.append("-x")
        cmd.extend(["--audio-format", opts.audio_format])
        cmd.extend(["--audio-quality", opts.audio_quality])
    if opts.cookies_file.strip():
        cmd.extend(["--cookies", opts.cookies_file.strip()])
    if opts.cookies_from_browser.strip():
        cmd.extend(["--cookies-from-browser", opts.cookies_from_browser.strip()])
    if opts.proxy.strip():
        cmd.extend(["--proxy", opts.proxy.strip()])
    if opts.socket_timeout.strip():
        cmd.extend(["--socket-timeout", opts.socket_timeout.strip()])
    if opts.limit_rate.strip():
        cmd.extend(["-r", opts.limit_rate.strip()])
    if opts.retries.strip():
        cmd.extend(["-R", opts.retries.strip()])
    if opts.concurrent_fragments.strip():
        cmd.extend(["-N", opts.concurrent_fragments.strip()])
    if opts.playlist_items.strip():
        cmd.extend(["-I", opts.playlist_items.strip()])
    if opts.download_archive.strip():
        cmd.extend(["--download-archive", opts.download_archive.strip()])
    if opts.simulate:
        cmd.append("-s")
    if opts.verbose:
        cmd.append("-v")
    if opts.no_mtime:
        cmd.append("--no-mtime")
    else:
        cmd.append("--mtime")
    if opts.ffmpeg_location.strip():
        cmd.extend(["--ffmpeg-location", opts.ffmpeg_location.strip()])
    if opts.ignore_errors:
        cmd.append("-i")
    if opts.abort_on_error:
        cmd.append("--abort-on-error")
    if opts.write_info_json:
        cmd.append("--write-info-json")
    if opts.flat_playlist:
        cmd.append("--flat-playlist")
    if opts.no_playlist:
        cmd.append("--no-playlist")
    if opts.yes_playlist:
        cmd.append("--yes-playlist")
    cmd.extend(_split_custom_args(opts.custom_args))
    cmd.append("--newline")
    cmd.extend(
        [
            "--progress-template",
            "download:%(progress.status)s %(progress._percent_str)s %(progress._speed_str)s %(progress._eta_str)s",
        ]
    )
    for u in opts.urls:
        u = u.strip()
        if u:
            cmd.append(u)
    return cmd


def ydl_opts_for_extract(ffmpeg_location: str | None) -> dict[str, Any]:
    o: dict[str, Any] = {"quiet": True, "no_warnings": True, "noprogress": True}
    if ffmpeg_location:
        o["ffmpeg_location"] = ffmpeg_location
    return o
