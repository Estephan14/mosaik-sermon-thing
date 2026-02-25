#!/usr/bin/env python3
"""
Rename existing SRT files to include date and video ID.
Target format: {yyyymmdd}-{videoID}-{preacherName}-{topic}.srt

Does NOT re-download subtitles — only fetches lightweight metadata.
Metadata is cached to video_metadata.json so you can run this repeatedly.

Usage:
    python rename_srts.py           # dry run (shows what would change)
    python rename_srts.py --apply   # actually rename the files
"""

import json
import re
import sys
from pathlib import Path
from yt_dlp import YoutubeDL

CHANNEL_URL = "https://www.youtube.com/@mosaikbln/videos"
SUBTITLES_DIR = Path("subtitles")
METADATA_CACHE = Path("video_metadata.json")


# ---------------------------------------------------------------------------
# Metadata fetching
# ---------------------------------------------------------------------------

def load_or_fetch_metadata(channel_url: str, cache_path: Path) -> list[dict]:
    """Return [{id, title, upload_date}, ...] for every channel video."""
    if cache_path.exists():
        print(f"Loading cached metadata from {cache_path}")
        return json.loads(cache_path.read_text(encoding="utf-8"))

    print("Fetching channel metadata from YouTube (metadata only, no downloads)...")
    ydl_opts = {
        "skip_download": True,
        "quiet": False,
        "ignoreerrors": True,
        # extract_flat gives us IDs + titles fast without visiting each page.
        # YouTube's InnerTube API usually includes upload_date here too.
        "extract_flat": True,
    }

    videos: list[dict] = []
    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(channel_url, download=False)
        for entry in (info or {}).get("entries", []):
            if entry and entry.get("id"):
                videos.append({
                    "id": entry["id"],
                    "title": entry.get("title", ""),
                    "upload_date": entry.get("upload_date", ""),
                })

    # Fall back: individually fetch dates for any video still missing them.
    missing = [v for v in videos if not v["upload_date"]]
    if missing:
        print(f"\n{len(missing)} videos still missing upload_date — fetching individually...")
        solo_opts = {"skip_download": True, "quiet": True, "ignoreerrors": True}
        for i, video in enumerate(missing, 1):
            print(f"  [{i}/{len(missing)}] {video['title'][:70]}")
            url = f"https://www.youtube.com/watch?v={video['id']}"
            with YoutubeDL(solo_opts) as ydl:
                vinfo = ydl.extract_info(url, download=False)
                if vinfo:
                    video["upload_date"] = vinfo.get("upload_date", "")

    cache_path.write_text(
        json.dumps(videos, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nCached {len(videos)} video entries to {cache_path}")
    return videos


# ---------------------------------------------------------------------------
# Title → filename matching
# ---------------------------------------------------------------------------

def build_lookup(videos: list[dict]) -> dict[str, dict]:
    """
    Build {filename_stem: video_dict}.

    yt_dlp sanitizes video titles for filenames — most relevantly it replaces
    the ASCII pipe '|' with the full-width '｜' (U+FF5C) and '/' with '⧸'.
    We store both the raw title and the sanitized version so we can match
    whatever ended up on disk.
    """
    lookup: dict[str, dict] = {}
    for video in videos:
        title = video["title"]
        lookup[title] = video
        # yt_dlp sanitizes titles for Windows-safe filenames
        sanitized = (title
            .replace("|", "｜").replace("/", "⧸").replace("\\", "⧹")
            .replace("?", "？").replace("\"", "＂").replace("*", "＊")
            .replace("<", "＜").replace(">", "＞").replace(":", "："))
        lookup[sanitized] = video
    return lookup


def match_stem(stem: str, lookup: dict[str, dict]) -> dict | None:
    """Try to find the video entry that produced this filename stem."""
    return lookup.get(stem)


# ---------------------------------------------------------------------------
# Filename helpers
# ---------------------------------------------------------------------------

def parse_preacher_topic(title: str) -> tuple[str, str]:
    """
    Split a video title into (preacher, topic).

    Handled patterns:
      "Topic ｜ Preacher"   (full-width pipe — yt_dlp's sanitized form)
      "Topic | Preacher"    (regular pipe)
      "Topic (Preacher)"    (trailing parentheses)
    """
    for sep in ("｜", "|"):
        if sep in title:
            topic, _, preacher = title.partition(sep)
            return preacher.strip(), topic.strip()

    m = re.match(r"^(.*?)\s*\(([^)]+)\)\s*$", title)
    if m:
        return m.group(2).strip(), m.group(1).strip()

    return "Unknown", title.strip()


def safe(text: str) -> str:
    """Make a string safe for use as a filename component."""
    text = text.strip()
    # Drop characters invalid in filenames (including both pipe forms)
    text = re.sub(r'[<>:"/\\|?*｜⧸]', "", text)
    # Collapse whitespace → underscores
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"_+", "_", text)
    return text.strip("_")


# ---------------------------------------------------------------------------
# Main rename logic
# ---------------------------------------------------------------------------

# Matches files already named "20240101-VIDEOID-Title.en.srt" by main.py
PREFIXED_RE = re.compile(r"^(\d{8})-([A-Za-z0-9_\-]+)-(.+)$")


def rename_srts(dry_run: bool = True) -> None:
    videos = load_or_fetch_metadata(CHANNEL_URL, METADATA_CACHE)
    lookup = build_lookup(videos)

    srt_files = sorted(SUBTITLES_DIR.glob("*.en.srt"))
    print(f"\nFound {len(srt_files)} .en.srt files\n")

    renamed, unmatched = 0, []

    for srt_path in srt_files:
        name = srt_path.name
        stem = name.removesuffix(".en.srt")

        # New-format files already have "date-id-title" embedded in the filename.
        m = PREFIXED_RE.match(stem)
        if m:
            date_str, video_id, raw_title = m.group(1), m.group(2), m.group(3)
            # Un-sanitize full-width chars to get the real title for parsing
            title = (raw_title
                .replace("｜", "|").replace("⧸", "/").replace("⧹", "\\")
                .replace("？", "?").replace("＂", "\"").replace("＊", "*")
                .replace("＜", "<").replace("＞", ">").replace("：", ":"))
        else:
            # Old-format: title-only stem — look up metadata
            video = match_stem(stem, lookup)
            if video is None:
                unmatched.append(name)
                continue
            title = video["title"]
            date_str = video["upload_date"] or "00000000"
            video_id = video["id"]

        preacher, topic = parse_preacher_topic(title)

        new_name = f"{date_str}-{video_id}-{safe(preacher)}-{safe(topic)}.srt"
        new_path = srt_path.parent / new_name

        if dry_run:
            print(f"  {name}\n    → {new_name}\n")
        else:
            srt_path.rename(new_path)
            print(f"  Renamed → {new_name}")

        renamed += 1

    # Summary
    action = "Would rename" if dry_run else "Renamed"
    print(f"\n{action}: {renamed} files")
    if unmatched:
        print(f"Unmatched (skipped): {len(unmatched)}")
        for f in unmatched:
            print(f"  ! {f}")
    else:
        print("All files matched successfully.")


if __name__ == "__main__":
    dry_run = "--apply" not in sys.argv
    if dry_run:
        print("DRY RUN — pass --apply to actually rename files.\n")
    rename_srts(dry_run=dry_run)
