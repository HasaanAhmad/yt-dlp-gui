"""Built-in format / sort presets."""

# Format strings (yt-dlp -f)
FORMAT_PRESETS = {
    "Default (best video+audio)": "bv*+ba/b",
    "Best merged (strict video+audio)": "bv+ba/b",
    "Best single file": "b",
    "Best video only": "bv",
    "Best audio only": "ba",
    "Worst (smallest combined)": "w",
}

# --format-sort (-S) strings: max quality + fps emphasis
SORT_PRESETS = {
    "Max quality (res, fps, codec)": "res,fps,codec,br",
    "Prefer FPS": "fps,res,codec,br",
    "Smallest size": "+size,+br",
    "1080p cap": "res:1080,fps,codec,br",
    "720p cap": "res:720,fps,codec,br",
    "HDR friendly (SDR first)": "res,fps,hdr:12,codec,br",
}
