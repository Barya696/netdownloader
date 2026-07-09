# netdownloader

A small Tkinter desktop app for downloading HLS video + separate audio tracks (French/English) via `yt-dlp`, muxing them together with `ffmpeg`, and optionally fetching matching subtitle files.

## Features

- Downloads video, French audio, and English audio streams **in parallel** (separate threads) from an HLS source.
- Auto-detects the video ID from the URL (expects a `/hls/<id>.m3u8` pattern).
- Merges video + selected audio tracks into a single `.mp4` with `ffmpeg`, tagging each audio track's language/title metadata and setting French as the default track when present.
- Optionally downloads `.fr.srt` / `.en.srt` subtitle files from a companion subtitle CDN.
- Live per-track progress bars (indeterminate) with status text, plus an overall progress indicator.
- Lets you browse a destination folder and see previously downloaded episodes in that folder (sorted by most recent).
- Cleans up temporary per-track files after a successful merge.
- On Windows, hides the console window on launch and suppresses subprocess console windows.

## Requirements

- Python 3.x with `tkinter` (bundled on most installs)
- [`yt-dlp`](https://pypi.org/project/yt-dlp/) installed in the same Python environment (`pip install yt-dlp`)
- `ffmpeg` available at the hardcoded path:
  ```
  C:\ffmpeg-8.1.1-essentials_build\bin\ffmpeg.exe
  ```
  (edit the `FFMPEG` constant at the top of the script if yours lives elsewhere)

## Usage

```bash
python netdownloader.py
```

1. Paste the HLS stream URL into **URL**.
2. Enter an **Episode name** (used as the output filename; illegal filename characters are stripped automatically).
3. Choose or confirm the **Save to** folder (defaults to `~\Videos`).
4. Toggle which audio tracks to include (**French**, **English**) and whether to fetch **Subtitles**.
5. Click **Download**. Progress for video, each audio track, and the overall job is shown live.
6. On completion, the merged file appears in the chosen folder and the **Episodes** list refreshes to show it.

## Output

For an episode named `Episode 1` saved to `D:\Shows`, a successful run produces:

```
D:\Shows\Episode 1.mp4
D:\Shows\Episode 1.fr.srt   (if found and subtitles enabled)
D:\Shows\Episode 1.en.srt   (if found and subtitles enabled)
```

Temporary intermediate files (`_v.mp4`, `_fr.mp4`, `_en.mp4`) are deleted automatically after a successful merge.

## Notes / Known Limitations

- The `FFMPEG` path and subtitle CDN URL (`subscdn.top`) are hardcoded — update these constants if your setup differs.
- If the video-track download fails, the whole job aborts (audio-only downloads won't proceed to a merge).
- Video ID extraction relies on a specific URL pattern (`/hls/<digits>.m3u8`); other URL shapes will be rejected as "Invalid URL".
- No retry/resume UI — retries are handled internally by `yt-dlp`'s `--retries`/`--fragment-retries` flags.
