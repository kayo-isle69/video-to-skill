---
name: video-to-skill
description: >-
  Turn a YouTube, Instagram, or Facebook video URL (or local video file) into a
  reusable skill folder containing a timestamped transcript and sampled frames.
  Use whenever the user gives a YouTube, Instagram, or Facebook video link and
  wants it transcribed, summarized, learned from, turned into a skill, or
  captured as reference material, even if they don't say "skill".
---

# Video to Skill

Downloads a video from **YouTube**, **Instagram**, or **Facebook** (or reads a local file), extracts sampled frames, transcribes audio locally with `faster-whisper`, cleans up temp files, and writes a reusable skill folder.

## Requirements

- Python 3.9+
- `ffmpeg`, `ffprobe`, and `yt-dlp` on PATH
- `faster-whisper` (`pip install faster-whisper`)

If any dependency is missing, tell the user what to install. Do not fake the output.

## Usage

```bash
python3 scripts/vid2skill.py "<youtube|instagram|facebook url or local path>" \
  --name <skill-name> \
  --out ~/.gemini/config/skills
```

### Supported URLs

- **YouTube**: `youtube.com/watch`, `youtu.be/...`, `youtube.com/shorts/...`
- **Instagram**: `instagram.com/reel/...`, `instagram.com/p/...`, `instagram.com/tv/...`
- **Facebook**: `facebook.com/watch`, `facebook.com/reel/...`, `fb.watch/...`, `facebook.com/.../videos/...`
- **Local files**: any local `.mp4`, `.mov`, `.mkv`, `.webm`, etc.

### Options

- `--name <slug>` — custom skill folder name (default: slugified video title/caption)
- `--every N` — frame every N seconds (default: `3` for short videos `<=90s` like Reels/Shorts, `10` for longer videos)
- `--max-frames N` — cap on frames kept (default: `40`)
- `--model tiny|base|small|medium` — Whisper model size (default: `base`; use `tiny` for faster/lower-RAM runs)
- `--out <dir>` — output skills directory (default: `~/.gemini/config/skills`)
- `--cookies <file>` — Netscape `cookies.txt` for login-gated Instagram/Facebook/YouTube videos (if omitted, `vid2skill.py` tries without cookies first and automatically retries with `~/.config/vid2skill/cookies.txt` if that file exists)
- `--cookies-from-browser <browser>` — extract cookies from a local browser (e.g., `chrome`, `firefox`)
- `--keep-video` — keep a copy of the downloaded video in the skill folder

## Output

```text
<out>/<skill-name>/
├── SKILL.md       (frontmatter + how to use + frame index)
├── transcript.md  (timestamped, with platform & source)
└── frames/        (sampled JPEGs)
```

## After running

1. Open the generated `SKILL.md` and refine its `description` so it accurately reflects the video's topic.
2. Tell the user where the skill folder was saved and note that the folder should be kept together as a unit.
