# Kinora Studio Pro · local production lab (v0.3 deployment package)

An original, private-use-oriented extension of Kinora Atelier. It combines an agentic film planner, a reusable reference library, ComfyUI image/video jobs, shot approval, the Atelier timeline, and offline mastering. No commercial API key, credit wallet, paid provider, or cloud renderer is required. Compute, electricity, disk and model downloads still have a cost. No GPU or model weights are bundled. This is not a validated substitute for Higgsfield's proprietary inference or quality.

## Quick start

Use `python launch.py` or the updated Windows/Unix launchers for dependency checking and automatic browser launch. See [DEPLOYMENT.md](DEPLOYMENT.md).

1. Install Python 3.10+ and FFmpeg with `ffprobe`, `libx264`, and `libass`. Windows: install via https://ffmpeg.org/download.html or `winget install -e --id Gyan.FFmpeg` and reopen PowerShell. macOS: Homebrew `brew install ffmpeg`. Linux: `sudo apt install ffmpeg espeak-ng` (distribution-specific).
2. In this directory run `python studio.py doctor` and `python studio.py serve` (Windows `py`, macOS/Linux `python3`, if required). Windows launcher `start-windows.bat` or Unix `sh start-unix.sh` is provided.
3. Open http://127.0.0.1:8765/pro for the production lab and http://127.0.0.1:8765/ for the timeline. Keep the terminal open. Ctrl+C stops the server. No pip dependencies are required for the core.
4. Without models, try the included geometric demo generated locally at startup. Import your own images/clips and render a timeline. `python studio.py render examples/princess.json` renders the neutral demo (the filename is retained for compatibility).

## AI setup: install only what your machine can run

- **Ollama:** https://ollama.com/download . `ollama pull qwen2.5:3b`, then start Ollama locally. The director makes three independent structured chat calls to an installed model, not to a hosted API. A larger local model may improve writing if RAM permits. Cloud descriptors and model names containing `cloud` are rejected. There is no web research, fact-checking, visual QA or autonomous publishing agent.
- **ComfyUI:** install locally from https://docs.comfy.org/installation . Use port 8188 on loopback. Install model weights from their official publishers and the native graphs in the table below. Run the corresponding template manually once in ComfyUI, then check Kinora's model registry. A green preflight checks node names/checkpoint options, not real GPU inference. No API nodes or paid cloud mode are needed. Do not expose either server publicly.
- **Hardware:** `python studio.py doctor` reports basic dependencies and NVIDIA GPU name/VRAM when `nvidia-smi` is available. If absent, it does not mean you have no GPU (AMD, Intel, Apple are possible). Use FFmpeg mode for CPU-only, test shorter low-resolution diffusion shots first, and check upstream support for your OS/GPU. Official ComfyUI docs describe Wan 2.2 5B with native offloading on an 8 GB GPU; real speed/memory depend on settings and RAM. Its documented weight files total about 17 GB before runtime, caches, video outputs, or other models. Do not buy hardware until you have checked your existing device.

## Built-in model profiles

| Profile | Native mode | Graph | Required files (relative to ComfyUI/models) |
|---|---|---|---|
| `sdxl-still` | Text to image | `sdxl.json` | `checkpoints/sd_xl_base_1.0.safetensors` |
| `wan22-t2v` | Text to video | `wan22-t2v.json` | `diffusion_models/wan2.2_ti2v_5B_fp16.safetensors`, `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `vae/wan2.2_vae.safetensors` |
| `wan22-i2v` | Start-frame video | `wan22-i2v.json` | Same as above |
| `wan-legacy` | Text to video | `wan.json` | `diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors`, `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `vae/wan_2.1_vae.safetensors` |
| `ltx-legacy` | Start-frame video | `ltx.json` | `checkpoints/ltx-video-2b-v0.9.5.safetensors`, `text_encoders/t5xxl_fp16.safetensors` |

The five profiles cover three model families; the two Wan 2.2 profiles share weights. All are starter API graphs, not inference-tested here. SDXL and Wan 2.2 have draft/high native dimension presets (Wan high portrait 704×1280, landscape 1280×704; vertical final delivery is 1080×1920 after conventional scaling). Legacy graphs use fixed vertical dimensions. The video profiles are capped at five requested seconds per generation; use several shots for a film. Frame counts may round to the nearest supported count. Download from the official sources, verify exact names, check upstream node version compatibility, and adjust as needed:

- SDXL: https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0
- Wan 2.2: https://github.com/Wan-Video/Wan2.2 ; native ComfyUI guide https://docs.comfy.org/tutorials/video/wan/wan2_2 ; https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged
- Wan 2.1: https://github.com/Wan-Video/Wan2.1 ; https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged
- LTX: https://github.com/Lightricks/LTX-Video ; https://github.com/Lightricks/LTX-2 ; https://github.com/Lightricks/ComfyUI-LTXVideo

Official Wan 2.2 models use Apache 2.0; SDXL and LTX checkpoints have their own terms. Check the exact release and any LoRA/adapter license before monetizing; this app does not certify third-party rights.

## First film workflow

1. Import an image you own. Save a character element with stable physical traits, clothing, style and consent/rights. Add a location and props as desired. These records and images are local. Selecting an element compiles its description into each prompt; reference-conditioned workflows additionally get selected images. It does NOT train an identity model or guarantee a consistent face.
2. Run AI Director with a topic and 2–12 shots. Screenwriter → cinematographer → continuity critic. The critic reviews text only. Read and edit the storyboard before generating. You can manually add shots without Ollama.
3. Use Cinema Console to compile framing, movement, lens, aperture, light and grade. These are instructions to the model, not a physical camera simulation. For CPU stills, dolly/pan are mapped to actual 2D movement; orbit, crane, tracking etc. do not create 3D geometry. Five actual color grades are applied during render.
4. Generate a hero frame with SDXL or import your already-approved character artwork. A text-only graph will reject image inputs; use a reference-capable graph for reference-conditioned images. To use only a specific hero frame, uncheck Include element reference images, then select that hero in Extra references. Use Wan 2.2 start-frame video or another compatible I2V graph. Generate one test clip first; set the seed to a new value for a different take. Native graph duration and quality vary with the hardware and model.
5. For a reviewed multi-shot draft, select a video or image model and optionally a shared start frame, tick prompt/rights review, then run batch generation. It skips already-approved shots; failures are reported per shot, completed results are stored independently, and assets remain unapproved. Job history persists locally and results can be reopened. Do not edit the draft while a batch is running; returned snapshots can replace the local draft. If restarted, inspect the ComfyUI queue before resubmitting. There is no job cancellation UI yet.
6. Inspect each generated image/clip; use Edit on storyboard shots, select its approved asset, tick manual approval and Add approved shot. A prompt draft alone cannot become a final timeline. Use a new project ID and Save approved timeline. The browser draft is saved locally, but final projects and job history live on disk.
7. Open the timeline editor, select the saved project, adjust timing, narration, camera, grade and source-audio retention. Render in draft first; choose full for 1080×1920 or 1920×1080. The output folder includes MP4, thumbnail, SRT, project JSON, publishing notes and technical QC. Output formats vertical/wide/square are separately rendered, not automatically reframed by AI.
8. For optional conventional mastering, run:

```sh
python postprocess.py output/my-film-01/film.mp4 output/my-film-01/master.mp4 --scale 1080 --fps 30 --grade film
```

`--scale 2160` uses conventional Lanczos scaling, not AI super-resolution. `--fps 60 --interpolate` enables FFmpeg CPU motion-compensated interpolation, which can be slow and create artifacts. Without `--interpolate`, frame-rate conversion repeats/drops frames. Review the mastered file before release. Existing output files are not overwritten. Core timeline FPS is 24; source clip audio may be retained and mixed with narration/music. No lip-sync model is included.

## Adding models without paid credits

1. Use a trusted local ComfyUI workflow (e.g. Wan, LTX 2.5 or a local reference-guided image editor). Test it manually with local weights. Export **API format**, not the editor graph.
2. Save `workflows/<workflow-id>.json`. Replace applicable node inputs with `{{PROMPT}}`, `{{NEGATIVE}}`, `{{SEED}}`, `{{WIDTH}}`, `{{HEIGHT}}`, `{{SECONDS}}`, `{{FRAMES}}` (16fps), `{{FRAMES24}}` (24fps), `{{IMAGE}}` or ordered `{{IMAGE1}}` to `{{IMAGE8}}`. Whole-token numeric fields become JSON numbers. Use only placeholders the graph actually consumes. Multiple-image graphs must support the supplied number. The connector currently accepts reference images, not audio/video conditioning uploads, so motion transfer, video-to-video, lip sync, and VSR need additional input adapters or manual ComfyUI processing followed by importing the result.
3. Copy and edit `examples/models.local.example.json` to `library/models.local.json`. Set a unique ID, `kind` image or video, workflow name, output node ID, `local_only: true`, actual license, max duration and optional `fixed_format`/`high_resolution`. A profile with `high_resolution: true` must support the presets. Verify its output node saves PNG/JPG/WebP or MP4/WebM/MOV/GIF. Restart is not required for registry reload; refresh the model list.
4. Model nodes, literal checkpoint options and declared API/cloud nodes are checked. Arbitrary custom nodes and local models are **trusted executable code**; this is not a security sandbox. Review third-party code and do not install untrusted nodes. Strict offline inference requires downloading weights first and blocking internet access for model runtimes. Only the app's known loopback URLs are used; no paid API integration is implemented.

## Original documentary engine

Keep your earlier `kinora-studio.zip` installation as a sibling project. It is not replaced or redistributed in this package. The optional Kokoro bridge uses its `engine/tts.js` and `engine/audio.js`. Install that project with Node.js 22, `npm install`, `node studio.js setup`; then set `KINORA_HOME` to its absolute folder before launching this app. Windows PowerShell: `$env:KINORA_HOME='C:\path\to\kinora-studio'`. macOS/Linux: `export KINORA_HOME=/path/to/kinora-studio`. Choose Kokoro voice or use local system speech. The voice bridge is inherited and not live-tested here; captions are approximate scene timings. Original Remotion documentary production remains independent; review Remotion's license for your use.

## Storage, recovery and privacy

- `assets/`: imported/generation outputs; `library/`: elements, director plans, job state, generation receipts, private registry; `projects/`: timeline JSON; `cache/`: scene renders; `output/`: final films; `workflows/`: source graphs. All private media/data folders are excluded by `.gitignore`.
- Generation cache keys use graph, profile, prompt, references, seed and dimensions. They do not hash installed checkpoint weights or runtime versions. Delete relevant `library/generation-*.json` receipts and `cache/` when models are changed under the same filename. Keep private backups outside Git. Source assets and model metadata may contain personal data.
- The backend binds to loopback, uses a session token for POST, rejects non-loopback hosts and disables external redirects in its local clients. It is a single-user local app, not hardened for network deployment or multiuser access. UI GET endpoints are unauthenticated on loopback. Local users/processes may access local data; consider disk encryption.
- No analytics collection, API credits or social account credentials. Technical QC is not artistic QC or monetization approval. AI outputs may need platform disclosures; use licensed audio/visuals and original storytelling.

## Put this project in your GitHub repository

The user has approved a public source repository at https://github.com/Samadritaacharya/Kinora . A separate browser-only motion editor and Pages workflow have been committed there. The complete local AI backend is in this source package. Run `python publish.py` to preview its source-only allowlist and `python publish.py --push` to publish the backend to `studio/` with your authenticated GitHub account. The script preserves existing browser files and refuses conflicts. See DEPLOYMENT.md for local launch, GitHub Pages and publishing steps. No personal media or model weights belong in source control.

## Tests and limitations

`python -m unittest discover -s tests -v`. Read TESTING.md for what passed and what is not verified. The three-role directing chain, model connector and batch workflow have mocked responses; real local AI models were unavailable in this environment. No claim of Higgsfield-equivalent quality, full creative automation, voice cloning, 3D camera control, native lip sync, local GPU inference, or revenue guarantee is made.

## Reference architecture and upstream links

Independent implementation building on user-provided Atelier code. Open Generative AI was inspected for its architecture; no code was copied from that repository. Its MIT code license does not make MuAPI inference free. Sources:
- https://github.com/Anil-matcha/Open-Generative-AI/blob/main/README.md
- https://github.com/Anil-matcha/Open-Generative-AI/blob/main/LICENSE
- https://muapi.ai/docs/pricing
- https://higgsfield.ai/creator-hub/help-center/tools/how-do-i-use-cinema-studio
- https://github.com/Comfy-Org/workflow_templates/blob/main/templates/video_wan2_2_5B_ti2v.json (native workflow topology and filenames, API graphs assembled from the documented interfaces)
- https://github.com/Comfy-Org/ComfyUI/blob/master/comfy_extras/nodes_wan.py
- https://github.com/Comfy-Org/ComfyUI/blob/master/comfy_extras/nodes_video.py
- https://ollama.com/blog/structured-outputs
- https://support.google.com/youtube/answer/1311392
