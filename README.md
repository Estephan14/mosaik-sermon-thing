# YouTube SRT Downloader (CLI)

This is a small Python tool that takes a YouTube URL and saves an `.srt` subtitle file for that video (when subtitles are available).

## Requirements

- Python 3.9+ installed
- `ffmpeg` installed and available in your `PATH` (needed for converting subtitles to `.srt`)
- Dependencies from `requirements.txt`

## Setup

1. Open a terminal in this folder (`yt`).
2. (Optional but recommended) Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Install `ffmpeg` for Windows (if you don't already have it) and ensure `ffmpeg.exe` is on your `PATH`.

## Usage – single video

From this folder, run:

```bash
python main.py "<YOUTUBE_VIDEO_URL>"
```

Examples:

```bash
python main.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

If subtitles are available, an `.srt` file will be saved in the `subtitles` folder, with the video title in the filename. You can then open that folder and use or move the `.srt` file wherever you like.

## Usage – entire channel / playlist

To download `.srt` subtitles for all videos in a channel or playlist, run:

```bash
python main.py channel "<YOUTUBE_CHANNEL_OR_PLAYLIST_URL>" [max_videos]
```

- **`max_videos` (optional)**: limit how many videos to process in one run (helps avoid rate limiting and huge batches).

Examples:

```bash
python main.py channel "https://www.youtube.com/@somechannel"
python main.py channel "https://www.youtube.com/@somechannel" 50
python main.py channel "https://www.youtube.com/playlist?list=XXXXXXXX"
```

The script:
- Sleeps a bit between requests to be gentler on YouTube.
- Looks at existing `.srt` filenames in the `subtitles` folder (the title is the filename) and **skips any videos it already has subtitles for**.
- Saves all available English `.srt` files from that channel or playlist into the same `subtitles` folder. Big channels/playlists can still take a while.

