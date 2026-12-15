# Deploy Kinora Studio Pro v0.3

This release packages the complete v0.2 Python AI-production application plus a checked local launcher and a source-only Git publishing helper. The local backend is single-user and loopback-only by design. Do not expose it directly to the internet or tunnel Ollama/ComfyUI publicly.

## Start here (Windows)

Install Python 3.10+ and FFmpeg from the official sites. If using winget, run `winget install -e --id Gyan.FFmpeg` and reopen PowerShell. Extract the ZIP to a normal folder. Double-click `start-windows.bat`. It starts the server and opens the production workspace. On Unix, run `sh start-unix.sh`. No pip packages or paid keys are required for the basic editor.

- Production / AI director: http://127.0.0.1:8765/pro
- Timeline: http://127.0.0.1:8765/
- Dependency check: `python launch.py --check`
- Choose another port: `python launch.py --port 8766`
- Offline sample: `python studio.py render examples/princess.json` (geometric demo, not neural animation)
- The full AI model instructions remain in README.md. Real model inference requires installing Ollama/ComfyUI, weights and suitable hardware. The app does not download paid services or assume a cloud GPU.

## Publish all source files to GitHub

The public repository is https://github.com/Samadritaacharya/Kinora . Its separate browser-only editor is under `docs/`. To add the full local backend under `studio/`, install Git and configure the Git credential manager with your GitHub account. Set your Git author name and preferably your GitHub noreply email before committing. Then run `python publish.py` to see the file allowlist, and `python publish.py --push` to clone the existing repository, add the approved source files, commit and push. Or double-click `publish-windows.bat` and confirm. The script refuses conflicting existing files and uses ordinary non-forced push. It never uploads personal assets, runtime projects, model weights, credentials, or outputs. If the full backend is already published, it reports that rather than overwriting it.

## Browser-only companion

https://github.com/Samadritaacharya/Kinora/blob/main/docs/index.html is a separate still-image motion editor with captions, optional audio and browser-supported video export. It does not have the neural backend. The repository has a Pages deployment workflow; the owner must enable Pages in repository Settings > Pages, choose GitHub Actions, then run the workflow in Actions. The intended URL is https://samadritaacharya.github.io/Kinora/ (not verified live). GitHub Pages serves static assets only. Do not use free Pages as a commercial SaaS host. Use the local program for commercial production and check every model/asset license.

## Validation and costs

See TESTING.md. A free public repository and local app do not provide a free unlimited GPU service. This release has no credit purchase or paid API code. Hardware, electricity, disk and model storage remain real requirements. Do not buy hardware before testing the existing machine. Actual neural model quality, licensing and Windows/macOS behavior remain to be verified on your device.
