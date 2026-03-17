"""Simple Flask web UI for the sleep story generator."""

import json
import logging
import threading
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request

from app.config import get_config
from app.main import run_pipeline

logger = logging.getLogger("sleep_story")

app = Flask(__name__)

# In-memory state for the latest pipeline run
_pipeline_status: dict[str, str] = {"state": "idle", "message": "Ready"}
_pipeline_lock = threading.Lock()

_HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sleep Story Generator</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            color: #e0e0e0;
            min-height: 100vh;
            padding: 2rem;
        }
        .container { max-width: 720px; margin: 0 auto; }
        h1 {
            text-align: center;
            font-size: 2rem;
            margin-bottom: 0.5rem;
            color: #a8c0ff;
        }
        .subtitle {
            text-align: center;
            color: #7a8ba8;
            margin-bottom: 2rem;
        }
        .card {
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }
        label {
            display: block;
            margin-bottom: 0.3rem;
            font-weight: 600;
            color: #b0c4de;
        }
        input, select {
            width: 100%;
            padding: 0.6rem;
            border: 1px solid rgba(255,255,255,0.15);
            border-radius: 6px;
            background: rgba(0,0,0,0.3);
            color: #e0e0e0;
            font-size: 1rem;
            margin-bottom: 1rem;
        }
        input:focus, select:focus {
            outline: none;
            border-color: #a8c0ff;
        }
        .checkbox-row {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }
        .checkbox-row input { width: auto; margin: 0; }
        button {
            width: 100%;
            padding: 0.8rem;
            border: none;
            border-radius: 8px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
        }
        .btn-primary {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
        }
        .btn-primary:hover { background: linear-gradient(135deg, #5a6fd6, #6a4298); }
        .btn-primary:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .status-box {
            padding: 1rem;
            border-radius: 8px;
            font-family: 'Courier New', monospace;
            font-size: 0.9rem;
            min-height: 60px;
            white-space: pre-wrap;
        }
        .status-idle { background: rgba(0,0,0,0.3); color: #7a8ba8; }
        .status-running { background: rgba(102,126,234,0.15); color: #a8c0ff; }
        .status-done { background: rgba(72,187,120,0.15); color: #68d391; }
        .status-error { background: rgba(245,101,101,0.15); color: #fc8181; }
        .outputs-list { list-style: none; }
        .outputs-list li {
            padding: 0.5rem;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            font-size: 0.9rem;
        }
        .outputs-list li:last-child { border-bottom: none; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Sleep Story Generator</h1>
        <p class="subtitle">Generate calming bedtime stories as YouTube videos</p>

        <div class="card">
            <label for="topic">Topic (leave blank for auto-generate)</label>
            <input type="text" id="topic" placeholder="e.g. A moonlit journey through a quiet forest">

            <label for="duration">Duration (minutes)</label>
            <input type="number" id="duration" value="60" min="5" max="180">

            <label for="style">Style</label>
            <input type="text" id="style" value="calm dreamy sleep story">

            <label for="orientation">Orientation</label>
            <select id="orientation">
                <option value="landscape">Landscape (1920x1080)</option>
                <option value="portrait">Portrait (1080x1920)</option>
            </select>

            <div class="checkbox-row">
                <input type="checkbox" id="enable_images" checked>
                <label for="enable_images" style="margin:0">Enable image generation</label>
            </div>

            <div class="checkbox-row">
                <input type="checkbox" id="enable_youtube">
                <label for="enable_youtube" style="margin:0">Upload to YouTube</label>
            </div>

            <button class="btn-primary" id="runBtn" onclick="runPipeline()">
                Generate Sleep Story
            </button>
        </div>

        <div class="card">
            <label>Status</label>
            <div id="statusBox" class="status-box status-idle">Ready — configure options and click Generate.</div>
        </div>

        <div class="card">
            <label>Latest Outputs</label>
            <ul class="outputs-list" id="outputsList">
                <li>No outputs yet.</li>
            </ul>
        </div>
    </div>

    <script>
        let pollInterval = null;

        async function runPipeline() {
            const btn = document.getElementById('runBtn');
            btn.disabled = true;

            const payload = {
                topic: document.getElementById('topic').value,
                duration: parseInt(document.getElementById('duration').value) || 60,
                style: document.getElementById('style').value,
                orientation: document.getElementById('orientation').value,
                enable_images: document.getElementById('enable_images').checked,
                enable_youtube: document.getElementById('enable_youtube').checked,
            };

            updateStatus('running', 'Starting pipeline...');

            try {
                const resp = await fetch('/api/run', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload),
                });
                const data = await resp.json();
                if (data.error) {
                    updateStatus('error', data.error);
                    btn.disabled = false;
                    return;
                }
                // Start polling for status
                pollInterval = setInterval(pollStatus, 3000);
            } catch (e) {
                updateStatus('error', 'Failed to start pipeline: ' + e.message);
                btn.disabled = false;
            }
        }

        async function pollStatus() {
            try {
                const resp = await fetch('/api/status');
                const data = await resp.json();
                const state = data.state || 'idle';
                const message = data.message || '';

                updateStatus(state, message);

                if (state === 'done' || state === 'error') {
                    clearInterval(pollInterval);
                    document.getElementById('runBtn').disabled = false;
                    loadOutputs();
                }
            } catch (e) {
                // ignore polling errors
            }
        }

        function updateStatus(state, message) {
            const box = document.getElementById('statusBox');
            box.className = 'status-box status-' + state;
            box.textContent = message;
        }

        async function loadOutputs() {
            try {
                const resp = await fetch('/api/outputs');
                const data = await resp.json();
                const list = document.getElementById('outputsList');
                if (data.outputs && data.outputs.length > 0) {
                    list.innerHTML = data.outputs.map(o =>
                        '<li>' + o + '</li>'
                    ).join('');
                }
            } catch(e) { /* ignore */ }
        }

        // Load outputs on page load
        loadOutputs();
    </script>
</body>
</html>
"""


@app.route("/")
def index() -> str:
    """Serve the main web UI page."""
    return render_template_string(_HTML_TEMPLATE)


@app.route("/api/run", methods=["POST"])
def api_run() -> tuple:
    """Start the pipeline in a background thread."""
    global _pipeline_status

    with _pipeline_lock:
        if _pipeline_status["state"] == "running":
            return jsonify({"error": "Pipeline is already running."}), 409

    data = request.get_json() or {}

    _pipeline_status = {"state": "running", "message": "Pipeline started..."}

    thread = threading.Thread(
        target=_run_in_background,
        kwargs={
            "topic": data.get("topic", ""),
            "duration_minutes": data.get("duration", None),
            "style": data.get("style", ""),
            "orientation": data.get("orientation", ""),
            "enable_images": data.get("enable_images", None),
            "enable_youtube": data.get("enable_youtube", None),
        },
        daemon=True,
    )
    thread.start()

    return jsonify({"status": "started"})


@app.route("/api/status")
def api_status() -> tuple:
    """Return the current pipeline status."""
    return jsonify(_pipeline_status)


@app.route("/api/outputs")
def api_outputs() -> tuple:
    """List the latest output files."""
    config = get_config()
    outputs: list[str] = []

    video_dir = config.output_path / "video"
    if video_dir.exists():
        for f in sorted(video_dir.glob("*.mp4"), reverse=True)[:5]:
            outputs.append(f"video/{f.name}")

    audio_dir = config.output_path / "audio"
    if audio_dir.exists():
        for f in sorted(audio_dir.glob("*_master.wav"), reverse=True)[:5]:
            outputs.append(f"audio/{f.name}")

    meta_dir = config.output_path / "metadata"
    if meta_dir.exists():
        for f in sorted(meta_dir.glob("*.json"), reverse=True)[:5]:
            outputs.append(f"metadata/{f.name}")

    return jsonify({"outputs": outputs})


def _run_in_background(**kwargs: object) -> None:
    """Execute the pipeline and update status."""
    global _pipeline_status
    try:
        _pipeline_status = {"state": "running", "message": "Generating story..."}
        results = run_pipeline(**kwargs)  # type: ignore[arg-type]
        _pipeline_status = {
            "state": "done",
            "message": (
                f"Pipeline complete!\\n"
                f"Topic: {results.get('topic', 'N/A')}\\n"
                f"Video: {results.get('video_file', 'N/A')}\\n"
                f"Title: {results.get('title', 'N/A')}"
            ),
        }
    except Exception as exc:
        logger.error("Pipeline failed", exc_info=True)
        _pipeline_status = {
            "state": "error",
            "message": f"Pipeline failed: {exc}",
        }


def run_webui(host: str = "0.0.0.0", port: int = 5000, debug: bool = False) -> None:
    """Start the Flask web UI server.

    Args:
        host: Host to bind to.
        port: Port to listen on.
        debug: Enable Flask debug mode.
    """
    print(f"Starting Sleep Story Generator Web UI on http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run_webui(debug=True)
