# Test report · Kinora Studio Pro v0.3

v0.2 baseline tests below were rerun in a clean release directory. New publisher allowlist and conflict-preservation tests passed (19/19 total). Local launcher started a real server; both UI routes and health/asset endpoints returned HTTP 200. A fresh six-scene 12-second 540×960 H.264/AAC demo render passed technical QC. The deployment helper must still be used with the owner’s authenticated GitHub connection.


Environment: Linux, Python 3.13, system FFmpeg/ffprobe, Node available. No accessible NVIDIA GPU, Ollama or ComfyUI. No model weights downloaded or paid services used.

## Verified

- 17 automated unit tests passed (7 inherited renderer/validation tests, 10 new lab tests). Includes permissions/rights prompt gate, one-pass graph substitution, mock model preflight, mock generation cache, mock three-role directing chain, mocked batch success/failure/skip behavior, project approval and interrupted job state. Mock inference is not real AI inference.
- Python source compiled and both web page scripts passed `node --check`.
- Real localhost HTTP smoke: lab page, unauthorized POST rejected, assets and model registry, element creation, camera prompt compilation, approved handoff, timeline loading, render polling and QC.
- Real FFmpeg exports: 2-second graded vertical draft; 1-second 540×960 API render; 1-second 1080×1920 H.264 vertical full-quality render. All technical QC passed.
- Real source-audio mixing test retained 440Hz test tone (decoded output RMS ~2116 in 16-bit samples); actual 30fps postprocess verified via ffprobe. The audio and grade are technical tests, not artistic judgments.
- Model templates: native Wan 2.2 graph constructed using inspected official template and node interface; local preflight unavailable without server. No claim of graph execution or weight compatibility.

## Not verified

- Real Ollama inference, SDXL/Wan/LTX GPU inference, end-to-end batch with real models, model-specific licenses for all optional derivatives, exact likeness or scene quality.
- Full browser interaction: Chromium returned ERR_BLOCKED_BY_ADMINISTRATOR for localhost navigation. HTTP and JavaScript syntax checked instead. No attempt to bypass browser policy.
- Windows/macOS startup, AMD/Apple/Intel GPU support, actual Kokoro voice inference, 4K or optical-flow mastering performance/quality. Conventional scaling only; no neural upscale.
- No actual social upload, user earnings, or live hosted GPU deployment. GitHub browser companion and Pages workflow were committed separately; the Python backend remains in this package.
