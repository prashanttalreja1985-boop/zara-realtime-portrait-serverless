# CHAT_HANDOVER.md — Zara & Nyx Companion + RunPod Serverless Real-Time Portrait Suite

**Handover Date:** 2026-12-23  
**Workspace Root:** `c:\Users\talre\OneDrive\Apps\Google-Project`  
**Primary Project:** `nyx-jarvis-companion/` (plus `humanoit/` sibling clone)

---

## 1. Overall Goal & Locked Architecture Decisions

Prashant is building a suite of interactive, photo-real AI desktop companions (**Zara** — Main Girl Architect; **Nyx** — Desktop Doctor / FjordWatch companion) and testing real-time GPU portrait/avatar engines:

- **Zara's Canonical Visual Identity (LOCKED):**
  - Close-up desk anchor: `nyx-jarvis-companion/data/portraits/zara_final/zara_final_desk_diamond.png`
  - Full-body anchor: `nyx-jarvis-companion/data/portraits/zara_final/zara_final_fullbody_diamond.png`
  - Taskbar sleep anchor: `nyx-jarvis-companion/data/portraits/zara_final/zara_taskbar_sleep_anchor.png`
  - Nyx full-body anchor: `nyx-jarvis-companion/data/portraits/nyx_fullbody_anchor.png`
- **Desktop Companion Architecture (LOCKED):**
  - Pre-baked **native VP9 Alpha (`.webm`, `yuva420p`) cutouts** generated offline via **Robust Video Matting (`rvm_mobilenetv3_fp32.onnx`)** — replaces runtime canvas segmentation (0% JS matting CPU, razor-sharp hair strands).
  - Frameless, transparent, per-pixel click-through Electron overlay (`thickFrame: false, title: ''`), unified `noServer: true` WebSocket router (`/ws/live` for `gemini-4-live` voice + `/ws/architect` for live chat tailing).
  - **2.5D WebGL shader approach was explicitly rejected and completely deleted.** Do not re-introduce 2.5D shader rigs.
- **Standing GPU / RunPod Rule (LOCKED):**
  - Whenever testing or running anything that requires a GPU, **ALWAYS deploy it as a RunPod Serverless Endpoint (`min_workers: 0`, `$0/hr` idle)** and provide a ready-to-test local Windows UI — never rent idle pods or ask Prashant to run `.sh` scripts on Windows.
  - No local Docker Desktop is installed; build & publish RunPod worker images via **GitHub Actions → GHCR** (`prashanttalreja1985-boop`).

---

## 2. Files Created / Edited & Current Status

### A. Living Desktop Cutout Sprites + Gemini 4 Live Voice (`nyx-jarvis-companion/`) — **COMPLETE & LIVE**
- **36 Baked VP9 Alpha Loops (`yuva420p`):**
  - `data/architect_loops_alpha/*.webm` (18/18 Zara loops including `hair_puff_cute`, `flying_kiss`, `taskbar_sleep_peaceful`, `fullbody_dance`, `fullbody_yoga`, `fullbody_squats`, `fullbody_cheer`, `serverless_minimax_twirl`).
  - `data/loops_alpha/*.webm` (18/18 Nyx loops including `fullbody_cat_yoga`, `fullbody_plank`, `fullbody_squats`).
- **Backend & Bridges:**
  - `server/index.js` — Express + unified `noServer: true` WS upgrade router (`/ws/live`, `/ws/architect`, `/api/fjordwatch/*`, `/api/realtime-suite/config`, `/api/realtime-suite/run`).
  - `server/architectWatcher.js` — live transcript watcher.
  - `server/fjordWatchBridge.js` — integrates Prashant's Codex desktop doctor (`FjordWatch.exe`) into Nyx (`scan_desktop_health`, `launch_fjordwatch`, `resolve_desktop_issue`).
  - `server/bakeAlphaCutouts.js` — offline ONNX RVM → FFmpeg VP9 alpha baker.
- **Desktop & Browser UI:**
  - `electron/main.js`, `electron/preload.cjs` (`--mode=nyx|zara|both`).
  - `public/spriteController.js`, `public/sprite.css`, `public/architect.html`, `public/architect.js`, `public/overlay.html`, `public/overlay.js`, `public/audioEngine.js`.
  - `Start-Zara-Overlay.bat`, `Start-Both-Girls.bat`.

### B. RunPod Serverless Real-Time Portrait Suite (`Ditto` + `LivePortrait` + `MuseTalk 1.5`) — **DEPLOYED & UPDATED, READY TO TEST**
- **Worker Repo (Git):** `nyx-jarvis-companion/runpod/realtime-serverless/` → pushed to `https://github.com/prashanttalreja1985-boop/zara-realtime-portrait-serverless` (`main` at commit `1d49c24`).
  - `Dockerfile` — includes `build-essential`, `cython`, `tyro`, `pykalman`, `colored`, `polygraphy`, `ffmpeg-python`, `moviepy`, `openmim`, and build-time import smoke tests (`Ditto StreamSDK import OK` & `LivePortrait import OK` both passed in GitHub Actions `#51275552132`).
  - `requirements.txt`, `handler.py` (`actions`: `health`, `ditto`, `liveportrait`, `musetalk`).
- **RunPod Serverless Endpoint:**
  - **Endpoint ID:** `w0m0q5icrk7i69` (`zara-realtime-portrait-suite`)
  - **Pinned Image Digest:** `ghcr.io/prashanttalreja1985-boop/zara-realtime-portrait-serverless@sha256:64b1ad89f27860deb04ac3a8d44622ccbc93e71ea20207b65fe7511ecb4508aa`
  - **Scaling:** `Min Workers: 0` (`$0.00/hr` idle), `Max Workers: 1`, `Container Disk: 30 GB`, `24 GB Pro / 32 GB Pro`.
  - **Local Config & UI:** `nyx-jarvis-companion/data/realtime_serverless.json`, `nyx-jarvis-companion/public/realtime-lab.html` (`http://localhost:4321/realtime-lab.html`).
- **GPU Billing Status:** Verified **0 running pods** and **all 9 Serverless endpoints at `Active Workers: 0` (`$0.00/hr` compute burn)**. Account balance `~$11.53`.

### C. Humanoit 3D Character Studio (`humanoit/`) — **INSTALLED, READY FOR FIRST-TIME SETUP**
- Cloned `azakhary/humanoit` into `Google-Project/humanoit/`, ran `npm ci` + `esbuild` install.
- Updated `humanoit/Start-Humanoit.bat` to prompt clearly for first-time MetaHuman EULA (`ENTER` → `I agree`) and wait for port `5848` before opening the browser. (Zero-setup web alternative: `https://humanoit.dev/`.)

---

## 3. Known Issues & Gotchas

1. **RunPod `:latest` Image Caching:** RunPod Serverless caches `:latest` on host nodes. Always pin updates to the exact GHCR `@sha256:...` digest when rolling out a rebuilt image (already done for `w0m0q5icrk7i69`).
2. **First Cold Run Model Download:** The first run of each engine (`ditto`, `liveportrait`, `musetalk`) downloads open-weight checkpoints (~3–5 GB) into `/tmp/zara_rt_ckpts` (takes ~45–90s first time). Attaching one of Prashant's existing `EU-RO-1` Network Volumes later will persist checkpoints across cold boots.
3. **MuseTalk MMLab Packages:** `Ditto` and `LivePortrait` imports are verified at Docker build time; `MuseTalk 1.5` may still need `mim install mmengine mmcv mmdet mmpose` if Prashant tests MuseTalk and hits an `mmcv`/`mmpose` import error.
4. **Environment Secrets (Not in Git):** `RUNPOD_API_KEY` lives in Windows User Environment Variables; `GEMINI_API_KEY` lives in local `.env` (never commit either).
5. **Existing `InfiniteTalk` Endpoint (`7fs5a7zpwsyy1h`):** Returns `"비디오를 찾을 수 없습니다."` on Blackwell image — left untouched at `Max: 0`.
6. **Workspace Git Structure:** `Google-Project/` and `nyx-jarvis-companion/` are **not** Git repositories; only `nyx-jarvis-companion/runpod/realtime-serverless/` and `humanoit/` are Git repos.

---

## 4. Exact Next Task to Continue From

1. **Test `Ditto-TalkingHead` on the newly rolled-out pinned image (`w0m0q5icrk7i69`):**
   - Start local server (`node nyx-jarvis-companion/server/index.js`) and open `http://localhost:4321/realtime-lab.html`.
   - Click **🤖 Run Ditto (Serverless)** and verify the generated Zara talking video plays cleanly.
2. **Test `LivePortrait` and `MuseTalk 1.5`** on the same `realtime-lab.html` page (and if MuseTalk needs `mmcv`/`mmpose`, add them to `runpod/realtime-serverless/Dockerfile`, push, and pin the new digest).
3. **Optional next step once verified:** Add a 1-click **"Bake to Zara Desktop Cutouts (`🎭`)"** button in `realtime-lab.html` that feeds generated Ditto/LivePortrait MP4s into `server/bakeAlphaCutouts.js`.
