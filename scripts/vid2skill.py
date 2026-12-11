#!/usr/bin/env python3
"""
vid2skill: YouTube, Instagram, Facebook URL or local file -> frames + transcript -> skill folder.

Usage:
  python3 vid2skill.py <url-or-file> [--name my-skill] [--every 10] [--model base]
                       [--max-frames 40] [--out ~/.gemini/config/skills]
                       [--cookies cookies.txt] [--cookies-from-browser chrome] [--keep-video]

Needs: yt-dlp, ffmpeg, ffprobe (on PATH), and `pip install faster-whisper`
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from urllib.parse import urlparse

PLATFORM_HOSTS = {
    "youtube": ("youtube.com", "youtu.be"),
    "instagram": ("instagram.com", "instagr.am"),
    "facebook": ("facebook.com", "fb.watch", "fb.com"),
}
DEFAULT_COOKIES = Path.home() / ".config/vid2skill/cookies.txt"


def run(cmd, capture=False):
    cmd = [str(c) for c in cmd]
    print("→", " ".join(cmd))
    return subprocess.run(cmd, check=True, text=True, capture_output=capture)


def detect_platform(url: str) -> str | None:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    host = parsed.hostname.lower().removeprefix("www.")
    for platform, domains in PLATFORM_HOSTS.items():
        if any(host == d or host.endswith("." + d) for d in domains):
            return platform
    return None


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60] or "video-skill"


def fmt_time(sec: float) -> str:
    sec = max(0, int(sec))
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def clean_line(text: str, limit: int = 120) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()[:limit]


def pick_title(info: dict, platform: str) -> str:
    # IG/FB Reels often have generic or empty titles; fall back to caption or uploader+id.
    generic = {"video", "reel", "instagram", "facebook", "watch"}
    raw_title = clean_line(info.get("title", ""))
    if raw_title and raw_title.lower() not in generic and not raw_title.lower().startswith("video by "):
        return raw_title
    desc_first = clean_line((info.get("description") or "").splitlines()[0] if info.get("description") else "", 80)
    if desc_first:
        return desc_first
    uploader = clean_line(info.get("uploader") or info.get("channel") or "", 40)
    vid_id = clean_line(str(info.get("id") or ""), 20)
    return raw_title or clean_line(f"{platform} {uploader} {vid_id}") or f"{platform}-video"


def choose_interval(every: int | None, duration: float | None) -> int:
    if every is not None:
        return max(1, every)
    # Reels/Shorts (<=90s) need denser sampling than long-form YouTube videos.
    return 3 if (duration is not None and duration <= 90) else 10


def probe_media(video: Path) -> tuple[float | None, bool]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
         "-of", "json", str(video)],
        text=True,
    )
    data = json.loads(out)
    dur_raw = (data.get("format") or {}).get("duration")
    duration = float(dur_raw) if dur_raw not in (None, "N/A") else None
    has_audio = any(s.get("codec_type") == "audio" for s in data.get("streams") or [])
    return duration, has_audio


def download_video(url: str, platform: str, tmp: Path, cookies: str | None, cookies_from_browser: str | None) -> tuple[Path, dict]:
    out_tpl = tmp / "video.%(ext)s"
    base_cmd = [
        "yt-dlp",
        "--no-playlist",
        "--write-info-json",
        "--no-clean-info-json",
        "-f", "bv*[height<=720]+ba/b[height<=720]/b",
        "--merge-output-format", "mp4",
        "-o", out_tpl,
    ]
    auth_args = []
    if cookies:
        auth_args += ["--cookies", cookies]
    if cookies_from_browser:
        auth_args += ["--cookies-from-browser", cookies_from_browser]

    try:
        run(base_cmd + auth_args + [url])
    except subprocess.CalledProcessError:
        if not auth_args and DEFAULT_COOKIES.is_file():
            print(f"→ Retrying {platform} download with fallback cookies: {DEFAULT_COOKIES}")
            try:
                run(base_cmd + ["--cookies", str(DEFAULT_COOKIES), url])
            except subprocess.CalledProcessError:
                sys.exit(f"yt-dlp failed on {platform} even with {DEFAULT_COOKIES}. Your cookies may be expired — re-export cookies.txt.")
        else:
            hint = ""
            if platform in ("instagram", "facebook") and not auth_args:
                hint = f"\nHint: Save exported cookies to {DEFAULT_COOKIES} (auto-used on retry) or pass --cookies cookies.txt."
            sys.exit(f"yt-dlp failed to download {platform} URL.{hint}")

    info_files = sorted(tmp.glob("*.info.json"))
    info = json.loads(info_files[0].read_text(encoding="utf-8")) if info_files else {}

    video = tmp / "video.mp4"
    if not video.is_file():
        candidates = [p for p in sorted(tmp.glob("video.*")) if not p.name.endswith(".json")]
        if not candidates:
            sys.exit("Download succeeded but no video file was produced.")
        video = candidates[0]
    return video, info


def main():
    p = argparse.ArgumentParser(description="Convert a YouTube/Instagram/Facebook video or local file into a skill folder.")
    p.add_argument("url", help="YouTube, Instagram, or Facebook video URL, or a local video path")
    p.add_argument("--name", help="skill name (default: from video title)")
    p.add_argument("--every", type=int, default=None, help="grab a frame every N seconds (default: 3 for <=90s, 10 otherwise)")
    p.add_argument("--max-frames", type=int, default=40)
    p.add_argument("--model", default="base", help="whisper model: tiny/base/small/medium")
    p.add_argument("--out", default=str(Path.home() / ".gemini/config/skills"))
    p.add_argument("--cookies", help="path to Netscape cookies.txt for login-gated Instagram/Facebook/YouTube videos")
    p.add_argument("--cookies-from-browser", help="browser name for yt-dlp cookie extraction (e.g. chrome, firefox)")
    p.add_argument("--keep-video", action="store_true")
    a = p.parse_args()

    local = Path(a.url).expanduser()
    is_file = local.is_file()
    platform = "local" if is_file else detect_platform(a.url)
    if not platform:
        sys.exit("Unsupported URL. Currently supported platforms: YouTube, Instagram, Facebook (or a local file path).")

    needed = ("ffmpeg", "ffprobe") if is_file else ("yt-dlp", "ffmpeg", "ffprobe")
    for tool in needed:
        if not shutil.which(tool):
            sys.exit(f"Missing dependency: {tool}")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("Missing dependency: pip install faster-whisper")

    tmp = Path(tempfile.mkdtemp(prefix="vid2skill_"))
    try:
        # 1. Acquire video + metadata in a single pass
        if is_file:
            video = tmp / f"video{local.suffix or '.mp4'}"
            shutil.copy(local, video)
            title = local.stem
            info = {}
            source_url = str(local.resolve())
        else:
            video, info = download_video(a.url, platform, tmp, a.cookies, a.cookies_from_browser)
            title = pick_title(info, platform)
            source_url = info.get("webpage_url") or a.url

        duration, has_audio = probe_media(video)
        every = choose_interval(a.every, duration or info.get("duration"))

        name = slugify(a.name or title)
        skill_dir = Path(a.out).expanduser() / name
        frames_dir = skill_dir / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        for old in frames_dir.glob("frame_*.jpg"):
            old.unlink()

        # 2. Extract and thin frames
        run(["ffmpeg", "-loglevel", "error", "-i", video,
             "-vf", f"fps=1/{every},scale=960:-2", "-q:v", "4",
             frames_dir / "frame_%04d.jpg"])
        frames = sorted(frames_dir.glob("frame_*.jpg"))
        if len(frames) > a.max_frames:
            step = len(frames) / a.max_frames
            keep = {frames[int(i * step)] for i in range(a.max_frames)}
            for f in frames:
                if f not in keep:
                    f.unlink()
            frames = sorted(frames_dir.glob("frame_*.jpg"))
        frame_times = {f.name: (int(f.stem.split("_")[1]) - 1) * every for f in frames}

        # 3. Audio + transcription (graceful on silent clips)
        lines = []
        language = "none"
        if has_audio:
            import numpy as np

            audio = tmp / "audio.wav"
            run(["ffmpeg", "-loglevel", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", audio])
            # Pass float32 PCM directly to bypass faster-whisper's PyAV decode_audio (broken on av>=19).
            with wave.open(str(audio), "rb") as wf:
                pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            model = WhisperModel(a.model, device="cpu", compute_type="int8")
            segments, winfo = model.transcribe(pcm, vad_filter=True)
            language = winfo.language or "unknown"
            lines = [f"[{fmt_time(s.start)}] {s.text.strip()}" for s in segments if s.text.strip()]

        caption = (info.get("description") or "").strip()
        caption_block = f"\n## Caption / Description\n\n{caption}\n" if caption else ""
        transcript_body = "\n".join(lines) if lines else "[No spoken audio detected]"
        (skill_dir / "transcript.md").write_text(
            f"# Transcript: {title}\n\nPlatform: {platform}\nSource: {source_url}\nLanguage: {language}\n{caption_block}\n## Audio Transcript\n\n{transcript_body}\n",
            encoding="utf-8",
        )

        # 4. Write SKILL.md with YAML-safe description
        desc = json.dumps(
            f'Knowledge extracted from the {platform} video "{title}". '
            "Use when the user asks about the topic, techniques, or steps covered in this video, "
            "or wants to follow, reproduce, or summarize it."
        )
        frame_list = "\n".join(
            f"- `frames/{n}` — {fmt_time(t)}" for n, t in sorted(frame_times.items())
        ) or "- (no frames extracted)"
        skill_md = f"""---
name: {name}
description: {desc}
---

# {title}

- Platform: {platform}
- Source: {source_url}

This skill was generated from a video. Two resources are bundled:

- `transcript.md` — timestamped transcript of the audio
- `frames/` — screenshots sampled every {every}s

## How to use

1. Read `transcript.md` first and answer from it.
2. When the transcript refers to something visual (code on screen, a UI, a diagram),
   open the frame closest to that timestamp.
3. Quote timestamps when citing so the user can jump to that point in the video.

## Frame index

{frame_list}
"""
        (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")

        if a.keep_video:
            shutil.copy(video, skill_dir / video.name)

        print(f"\n✓ Skill saved to {skill_dir}")
        print(f"  platform={platform}, {len(frames)} frames (every {every}s), {len(lines)} transcript segments")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
