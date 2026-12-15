# Implementation map and backlog

## Architecture

Local browser (timeline and Production Lab) → Python stdlib HTTP server → director and workflow router → local Ollama / local ComfyUI → reviewable media assets and receipts → approved timeline JSON → FFmpeg renderer → MP4 / SRT / thumbnail / QC → optional FFmpeg mastering.

| File | Role |
| --- | --- |
| studio.py | Existing timeline validation, assets, media cache, FFmpeg renderer, HTTP server, source audio/grade integration |
| pro.py | Local element registry, prompt compiler, model profile registry, API graph preflight and job orchestration, director, batch, handoff |
| web/pro.html | New production lab UI, draft persistence, generation preview, manual approval and job history |
| web/index.html | Original timeline editor, new grade and source-audio controls |
| models.json | Five starter profiles, three underlying model families |
| workflows/*.json | Native starter ComfyUI API graphs |
| postprocess.py | Conventional offline mastering CLI |
| kinora-voice.mjs | Optional original-Kinora voice bridge |
| tests/ | Unit and mock service tests |

## Next priorities (not implemented)

1. Validate real Wan 2.2 I2V on the creator's machine; pin tested model/node versions and measure render time, VRAM and output quality. Do not spend money before a benchmark.
2. Add reference-conditioned image editing, character sheet generation, identity LoRA training/conditioning and human likeness evaluation. Test same-character multi-angle sequences before promising consistency.
3. Support native video/audio conditioning and dedicated local motion transfer, lipsync and video-to-video workflows. Add source/destination frame and precise duration validation per model.
4. Add frame-level visual QA with a local vision model, anomaly detection and bounded retry decisions (human review remains mandatory). True neural super-resolution and temporal interpolation are separate model adapters; conventional mastering is already available.
5. Add a non-linear timeline with clip trim, transitions, layered sound and imported voice recording, scene-level cancellation/resume, asset versioning and stronger job isolation. Integrate the original Remotion documentary engine into a unified project launcher rather than duplicate its source.
6. Add creator publishing variants, manual metrics CSV import, A/B experiments, source citations for documentaries, model/license provenance for every export. Do not automate mass production or posting; review platform rules and creative rights.

Acceptance criteria: one reviewed five-shot film from actual local model inference; recognizable approved identity, smooth movement, correct audio and captions, reproducible seeds and receipts, technically valid vertical and wide exports, no calls to paid providers. Quality should be judged by a human, not inferred from resolution metadata.
