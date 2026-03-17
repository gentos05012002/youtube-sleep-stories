# YouTube Sleep Story Generator

Automated long-form sleep story video generation pipeline. Generates original 60-minute sleep stories, converts them to TTS audio via Google Gemini, creates calm background visuals, assembles everything into an MP4, and optionally uploads to YouTube.

## Features

- **Story Generation** — AI-generated original sleep stories using Google Gemini
- **Text-to-Speech** — Natural narration via Gemini TTS with automatic chunking
- **Image Generation** — AI-generated calm background images (with gradient fallbacks)
- **Video Assembly** — Automated MP4 creation with ffmpeg
- **YouTube Upload** — Optional upload via YouTube Data API v3
- **CLI** — Full command-line interface for individual steps or full pipeline
- **Web UI** — Simple Flask interface for browser-based control
- **GitHub Actions** — Scheduled and manual workflow for automated runs
- **Public-Domain Inspiration** — Optional sourcing from Project Gutenberg for thematic inspiration

> **Note:** All generated content is original AI-generated material. When public-domain sources are used, they serve only as loose thematic inspiration — no text is copied.

## Quick Start

### Prerequisites

- Python 3.11+
- ffmpeg installed and on PATH
- Google Gemini API key

### Installation

```bash
git clone https://github.com/your-username/youtube-sleep-stories.git
cd youtube-sleep-stories
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### Run the Full Pipeline

```bash
python -m app.main run-pipeline --topic "A moonlit journey through a quiet forest"
```

### Run Individual Steps

```bash
# Generate story text only
python -m app.main generate-story --topic "Starlit meadow" --duration 30

# Generate TTS audio from a story file
python -m app.main generate-audio outputs/metadata/RUNID_story.txt

# Generate background images
python -m app.main generate-images --topic "Ocean waves" --num-images 8

# Assemble video from audio + images
python -m app.main build-video outputs/audio/RUNID_master.wav outputs/images/

# Upload to YouTube
python -m app.main upload-youtube outputs/video/RUNID_sleep_story.mp4 --metadata-file outputs/metadata/RUNID_metadata.json
```

### Web UI

```bash
python -m app.webui
# Open http://localhost:5000
```

## Configuration

All configuration is via environment variables or a `.env` file. See [`.env.example`](.env.example) for all available options.

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(required)* | Google Gemini API key |
| `GEMINI_TEXT_MODEL` | `gemini-2.0-flash` | Model for text generation |
| `GEMINI_TTS_MODEL` | `gemini-2.5-flash-preview-tts` | Model for TTS |
| `GEMINI_IMAGE_MODEL` | `gemini-2.0-flash-preview-image-generation` | Model for image generation |
| `DEFAULT_DURATION_MINUTES` | `60` | Target narration duration |
| `DEFAULT_STYLE` | `calm dreamy sleep story` | Narrative style |
| `DEFAULT_ORIENTATION` | `landscape` | Video orientation (`landscape` or `portrait`) |
| `ENABLE_SOURCE_COLLECTION` | `false` | Fetch public-domain inspiration |
| `ENABLE_IMAGE_GENERATION` | `true` | Generate AI images (fallback gradients if false/failed) |
| `ENABLE_YOUTUBE_UPLOAD` | `false` | Auto-upload to YouTube |
| `TTS_MAX_CHARS_PER_CHUNK` | `8000` | Max characters per TTS request |

## GitHub Actions

The included workflow (`.github/workflows/video_factory.yml`) supports:

- **Manual trigger** (`workflow_dispatch`) with configurable inputs
- **Scheduled runs** (default: every Sunday at 03:00 UTC)
- **Artifact uploads** for video, audio, metadata, and logs
- **Concurrency control** to prevent overlapping runs

### Required Secrets

Add these to your repository secrets:

- `GEMINI_API_KEY` — your Google Gemini API key
- `YOUTUBE_CLIENT_SECRETS_FILE` — *(optional)* YouTube OAuth client secrets JSON
- `YOUTUBE_TOKEN_FILE` — *(optional)* YouTube OAuth token

## Project Structure

```
├── app/
│   ├── __init__.py          # Package init
│   ├── config.py            # Configuration from env vars
│   ├── prompts.py           # All prompt templates
│   ├── main.py              # Pipeline orchestrator & CLI
│   ├── story_generator.py   # Story text generation
│   ├── source_collector.py  # Optional public-domain sources
│   ├── tts_generator.py     # Text-to-speech audio
│   ├── image_generator.py   # Background image generation
│   ├── video_assembler.py   # ffmpeg video assembly
│   ├── youtube_uploader.py  # YouTube Data API upload
│   ├── utils.py             # Shared utilities
│   └── webui.py             # Flask web interface
├── outputs/
│   ├── audio/               # Generated WAV files
│   ├── images/              # Generated background images
│   ├── video/               # Final MP4 videos
│   ├── logs/                # Pipeline logs
│   └── metadata/            # Story text & YouTube metadata
├── tests/                   # pytest test suite
├── .github/workflows/       # GitHub Actions
├── .env.example             # Environment variable template
├── requirements.txt         # Python dependencies
└── README.md
```

## Testing

```bash
pytest tests/ -v
```

## YouTube Upload Setup

1. Create a project in [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the YouTube Data API v3
3. Create OAuth 2.0 credentials (Desktop application)
4. Download the client secrets JSON
5. Set `YOUTUBE_CLIENT_SECRETS_FILE` to the path of the JSON file
6. On first run, you'll be prompted to authenticate in a browser
7. The token is saved for future runs

## License

MIT
