# Kinora Studio
Local-first, zero-paid-API creative video production.

## Kinora Web
A lightweight browser-only storyboard and motion-video editor is in `docs/index.html`. Open the file locally in Chromium/Firefox or serve it with `python -m http.server 8000 --directory docs`. It can turn your own still images into a captioned film with camera motion and optional audio. Export uses the browser's MediaRecorder codec support. No assets are sent to a server. It is not a neural video generator.

## Kinora Studio Pro
The full Python/FFmpeg/Ollama/ComfyUI studio is distributed as the separate Kinora Studio Pro v0.2/v0.3 source archive from this development session. The source archive is not yet committed here. Install Python 3.10+ and FFmpeg; extract the archive and run `python studio.py doctor` then `python studio.py serve`. Open http://127.0.0.1:8765/pro. Local AI requires separately installed models and a compatible computer.

## Hosting
GitHub Pages can serve the static browser editor using Settings > Pages > Deploy from a branch > main > /docs. The full local backend is deliberately not exposed to the internet; GitHub Pages cannot host a GPU model server or Python rendering worker.

Do not upload personal reference media, outputs, credentials, or model weights. No paid API credits required; hardware, storage and electricity are not free. Verify model and asset licenses before commercial use.
