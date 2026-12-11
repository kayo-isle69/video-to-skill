# Video to Skill — One of Mebo's Abilities

Turn any **YouTube**, **Instagram**, or **Facebook** video URL (or local video file) into a compact, reusable **AI Agent Skill** folder containing:
- a timestamped local audio transcript (`transcript.md`)
- the original post caption / description
- evenly sampled JPEG frames (`frames/`)
- an auto-generated `SKILL.md` with YAML-safe frontmatter and frame index

Everything — downloading, frame sampling, and speech-to-text transcription — runs **100% locally ($0 API cost)**. Your AI agent reads the transcript first and only opens the exact frames it needs, cutting LLM token usage by ~10x–20x compared to feeding raw video into a multimodal API.

---

## Supported Sources

- **YouTube** — `youtube.com/watch`, `youtu.be/...`, `youtube.com/shorts/...`
- **Instagram** — `instagram.com/reel/...`, `instagram.com/p/...`, `instagram.com/tv/...`
- **Facebook** — `facebook.com/watch`, `facebook.com/reel/...`, `fb.watch/...`, `facebook.com/.../videos/...`
- **Local video files** — `.mp4`, `.mov`, `.mkv`, `.webm`, etc.

---

## Requirements

- **Python 3.9+**
- **`ffmpeg` and `ffprobe`** on `PATH`
- **Python packages**: `yt-dlp` and `faster-whisper`

---

## Setup & Installation

### 1. Install system & Python dependencies

```bash
# Ubuntu / Debian / Termux-Ubuntu
sudo apt-get update && sudo apt-get install -y ffmpeg

# Install Python dependencies
pip install -r requirements.txt
```

*(On macOS: `brew install ffmpeg` then `pip install -r requirements.txt`.)*

### 2. Install as an Agent Skill

Clone the repo into your AI coding agent's global skills folder:

```bash
# Antigravity CLI
git clone https://github.com/kayo-isle69/video-to-skill.git ~/.gemini/config/skills/video-to-skill

# Claude Code
git clone https://github.com/kayo-isle69/video-to-skill.git ~/.claude/skills/video-to-skill
```

Once installed, simply paste a YouTube, Instagram, or Facebook link and ask your agent to transcribe, summarize, learn from, or turn it into a skill.

---

## Usage

```bash
python3 scripts/vid2skill.py "<youtube|instagram|facebook url or local path>" \
  --name my-skill \
  --out ./skills
```

### Options

| Flag | Default | Description |
|---|---|---|
| `--name <slug>` | Video title / caption | Output skill folder name |
| `--every <N>` | `3` (`<=90s`) / `10` (`>90s`) | Seconds between sampled frames |
| `--max-frames <N>` | `40` | Maximum frames kept (evenly thinned if exceeded) |
| `--model <size>` | `base` | Whisper model: `tiny`, `base`, `small`, `medium` |
| `--out <dir>` | `~/.gemini/config/skills` | Directory where the generated skill folder is saved |
| `--cookies <file>` | Auto-fallback | Path to a Netscape `cookies.txt` file |
| `--cookies-from-browser <name>` | None | Extract cookies from a local browser (`chrome`, `firefox`, etc.) |
| `--keep-video` | Off | Keep a copy of the downloaded video inside the skill folder |

### Handling Login-Gated Instagram / Facebook Videos (Optional)

By default, `vid2skill.py` always tries downloading **without cookies first** (keeping your session untouched on public videos).

If a video is login-gated or rate-limited:
1. Export a Netscape `cookies.txt` from a logged-in browser (e.g., using *Get cookies.txt LOCALLY*).
2. Save it to `~/.config/vid2skill/cookies.txt` and lock permissions:
   ```bash
   mkdir -p ~/.config/vid2skill && chmod 700 ~/.config/vid2skill
   chmod 600 ~/.config/vid2skill/cookies.txt
   ```
3. `vid2skill.py` will automatically retry with `~/.config/vid2skill/cookies.txt` whenever an anonymous download fails.

> **Security note:** Never commit `cookies.txt` to Git. Consider using a secondary account for exported cookies.

---

## Output Structure

```text
<out>/<skill-name>/
├── SKILL.md       # YAML frontmatter, usage instructions, and timestamped frame index
├── transcript.md  # Caption/description + timestamped Whisper transcript
└── frames/        # Sampled 960px-wide JPEG frames (frame_0001.jpg, ...)
```

---

## Running Self-Checks

```bash
python3 scripts/test_vid2skill.py
```

---

## License

MIT — see [LICENSE](./LICENSE).
