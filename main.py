from pathlib import Path
from yt_dlp import YoutubeDL

# jonathan rocks

MOSAikBLN_CHANNEL_URL = "https://www.youtube.com/@mosaikbln/videos"


def download_srts_for_channel(
    url: str, output_dir: Path, limit: int | None = None
) -> list[Path]:
    """
    Download subtitles as .srt for all videos from a channel / playlist URL.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitlesformat": "srt",
        "convertsubtitles": "srt",
        "keep_subtitles": False,
        "subtitleslangs": ["en"],
        "outtmpl": str(output_dir / "%(upload_date)s-%(id)s-%(title)s.%(ext)s"),
        "quiet": False,
        "ignoreerrors": True,
        "noplaylist": False,
    }

    if limit is not None:
        ydl_opts["playlistend"] = limit

    before = set(output_dir.glob("*.srt"))

    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    after = set(output_dir.glob("*.srt"))
    created = sorted(after - before, key=lambda p: p.name.lower())
    return created


def main() -> None:
    output_dir = Path("subtitles")
    # change 50 to whatever max you want, or None for all
    limit = None

    print("Downloading MosaikBLN subtitles into 'subtitles' folder...")
    created = download_srts_for_channel(MOSAikBLN_CHANNEL_URL, output_dir, limit=limit)
    print(f"Created {len(created)} files in {output_dir.resolve()}")


if __name__ == "__main__":
    main()