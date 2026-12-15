# Kinora Studio
**Local-first creative video production with zero required paid API credits.**

## Studio editions

- **[Kinora Studio Pro v0.3](studio/README.md)** — complete local Python/FFmpeg production application: storyboard editor, local three-role AI director, character/prop library, camera prompt controls, ComfyUI model workflows, asset review, timeline, narration, captions, video export and quality checks. [Deployment guide](studio/DEPLOYMENT.md) · [Architecture](studio/ARCHITECTURE.md) · [Tests and limitations](studio/TESTING.md).
- **[Kinora Web](docs/index.html)** — independent static browser-only motion editor for importing stills, camera animation, captions, optional audio and MP4/WebM export (depending on browser codecs). It is not a neural video generator.

## Install locally (recommended for personal production)

Install [Python 3.10+](https://www.python.org/downloads/), [FFmpeg](https://ffmpeg.org/download.html) and Git. In PowerShell or a terminal:

```sh
git clone https://github.com/Samadritaacharya/Kinora.git
cd Kinora/studio
python launch.py --check
python launch.py
```

On Windows you can double-click `start-windows.bat`. On macOS/Linux use `sh start-unix.sh`. Keep the terminal open while you use the app.

- Production lab: http://127.0.0.1:8765/pro
- Timeline editor: http://127.0.0.1:8765/
- Offline sample: `python studio.py render examples/princess.json`

The offline motion renderer needs no GPU or API key. Real local AI uses [Ollama](https://ollama.com/download) and [ComfyUI](https://docs.comfy.org/installation), with separately installed models and compatible hardware. Read the model setup and licensing notes in [studio/README.md](studio/README.md). Local services must remain on loopback. Do not publicly expose the single-user Python server.

## Browser demo deployment

The repository includes an automated GitHub Pages workflow. The owner must enable Pages in [Settings > Pages](https://github.com/Samadritaacharya/Kinora/settings/pages), choose **GitHub Actions**, then run the **Kinora Web Pages** workflow in [Actions](https://github.com/Samadritaacharya/Kinora/actions). The intended URL is https://samadritaacharya.github.io/Kinora/ (not verified live). Alternatively, open `docs/index.html` locally or run `python -m http.server 8000 --directory docs`.

Pages serves only the browser motion editor, not the Python/GPU backend. Use the local application for your commercial content-production workflow; Pages is a project demo, not a commercial SaaS host.

## Validation and privacy

19 local unit tests passed; the neutral 12-second H.264/AAC demo render and local HTTP launch passed. The first Pages workflow passed static JavaScript syntax validation but failed at Pages configuration because Pages was not enabled. Real GPU model inference, Windows/macOS compatibility and full browser rendering are not yet verified.

Personal photos, generated media, runtime projects, model weights, caches and credentials must remain outside source control. The local AI and rendering application requires no paid inference service, but hardware, electricity and storage still matter. Review each model and asset license before commercial publication. This is not a validated equivalent to proprietary Higgsfield inference.

The older Remotion documentary engine can be installed separately as described in the studio handbook. It is not included in this repository.
