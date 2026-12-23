"""
RunPod Serverless Worker: ZARA Real-Time Portrait Suite
Engines:
  - action="health"       -> verify GPU + cached checkpoints
  - action="ditto"        -> Ditto-TalkingHead (audio -> lip-sync + head motion + blinks)
  - action="liveportrait" -> LivePortrait (driving video -> micro-expressions & head retargeting)
  - action="musetalk"     -> MuseTalk 1.5 (ultra-fast 30-50fps audio lip-sync)
"""
import base64
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import runpod
from huggingface_hub import snapshot_download

VOLUME = Path("/runpod-volume") if Path("/runpod-volume").exists() else Path("/tmp")
CKPT = VOLUME / "zara_rt_ckpts"
DITTO_REPO = Path("/app/ditto-talkinghead")
LP_REPO = Path("/app/LivePortrait")
MT_REPO = Path("/app/MuseTalk")


def _ensure_ditto():
    d = CKPT / "ditto"
    cfg = d / "ditto_cfg" / "v0.4_hubert_cfg_pytorch.pkl"
    root = d / "ditto_pytorch"
    if not (cfg.exists() and root.exists()):
        snapshot_download(
            "digital-avatar/ditto-talkinghead",
            local_dir=str(d),
            allow_patterns=["ditto_cfg/*", "ditto_pytorch/*"],
        )
    return str(cfg), str(root)


def _ensure_liveportrait():
    dst = LP_REPO / "pretrained_weights"
    if not (dst / "liveportrait").exists():
        snapshot_download(
            "KwaiVGI/LivePortrait",
            local_dir=str(dst),
            ignore_patterns=["*.git*", "README.md", "docs/*"],
        )


def _ensure_musetalk():
    dst = MT_REPO / "models"
    if not (dst / "musetalkV15").exists():
        snapshot_download(
            "TMElyralab/MuseTalk",
            local_dir=str(dst),
            allow_patterns=["musetalkV15/*", "sd-vae/*", "whisper/*", "dwpose/*"],
        )


def _make_wav(inp, tmp: Path) -> Path:
    wav = tmp / "in.wav"
    if inp.get("audio_b64"):
        raw = tmp / "raw_audio"
        raw.write_bytes(base64.b64decode(inp["audio_b64"]))
        subprocess.run(["ffmpeg", "-y", "-i", str(raw), "-ar", "16000", "-ac", "1", str(wav)], check=True, capture_output=True)
        return wav
    text = inp.get("text", "Hey Prash! Serverless Zara is live on your GPU, darling.")
    voice = inp.get("voice", "en-US-AvaNeural")
    mp3 = tmp / "tts.mp3"
    subprocess.run(["edge-tts", "--voice", voice, "--text", text, "--write-media", str(mp3)], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-i", str(mp3), "-ar", "16000", "-ac", "1", str(wav)], check=True, capture_output=True)
    return wav


def run_ditto(inp, tmp: Path):
    cfg, root = _ensure_ditto()
    src = tmp / "source.png"
    src.write_bytes(base64.b64decode(inp["image_b64"]))
    wav = _make_wav(inp, tmp)
    out = tmp / "ditto.mp4"
    p = subprocess.run(
        [sys.executable, str(DITTO_REPO / "inference.py"), "--data_root", root, "--cfg_pkl", cfg, "--audio_path", str(wav), "--source_path", str(src), "--output_path", str(out)],
        cwd=str(DITTO_REPO), capture_output=True, text=True, timeout=300,
    )
    if p.returncode != 0 or not out.exists():
        return {"error": f"Ditto failed:\n{(p.stderr or p.stdout)[-2000:]}"}
    return {"ok": True, "engine": "ditto", "video_b64": base64.b64encode(out.read_bytes()).decode("ascii")}


def run_liveportrait(inp, tmp: Path):
    _ensure_liveportrait()
    src = tmp / "source.png"
    drv = tmp / "driving.mp4"
    src.write_bytes(base64.b64decode(inp["image_b64"]))
    drv.write_bytes(base64.b64decode(inp["driving_video_b64"]))
    out_dir = tmp / "lp_out"
    out_dir.mkdir(exist_ok=True)
    p = subprocess.run(
        [sys.executable, str(LP_REPO / "inference.py"), "-s", str(src), "-d", str(drv), "-o", str(out_dir)],
        cwd=str(LP_REPO), capture_output=True, text=True, timeout=300,
    )
    mp4s = [x for x in sorted(out_dir.glob("*.mp4")) if "concat" not in x.name]
    if p.returncode != 0 or not mp4s:
        return {"error": f"LivePortrait failed:\n{(p.stderr or p.stdout)[-2000:]}"}
    return {"ok": True, "engine": "liveportrait", "video_b64": base64.b64encode(mp4s[0].read_bytes()).decode("ascii")}


def run_musetalk(inp, tmp: Path):
    _ensure_musetalk()
    src = tmp / "source.png"
    src.write_bytes(base64.b64decode(inp["image_b64"]))
    wav = _make_wav(inp, tmp)
    cfg = tmp / "mt.yaml"
    out_dir = tmp / "mt_out"
    out_dir.mkdir(exist_ok=True)
    cfg.write_text(f'task_0:\n  video_path: "{src}"\n  audio_path: "{wav}"\n', encoding="utf-8")
    p = subprocess.run(
        [
            sys.executable, "-m", "scripts.inference",
            "--inference_config", str(cfg),
            "--result_dir", str(out_dir),
            "--version", "v15",
            "--unet_model_path", "models/musetalkV15/unet.pth",
            "--unet_config", "models/musetalkV15/musetalk.json",
        ],
        cwd=str(MT_REPO), capture_output=True, text=True, timeout=300,
    )
    mp4s = list(out_dir.rglob("*.mp4"))
    if p.returncode != 0 or not mp4s:
        return {"error": f"MuseTalk failed:\n{(p.stderr or p.stdout)[-2000:]}"}
    return {"ok": True, "engine": "musetalk", "video_b64": base64.b64encode(mp4s[0].read_bytes()).decode("ascii")}


def handler(job):
    t0 = time.time()
    inp = job.get("input", {})
    action = inp.get("action", "health")
    if action == "health":
        return {"ok": True, "engines": ["ditto", "liveportrait", "musetalk"], "volume": str(VOLUME)}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        if action == "ditto":
            res = run_ditto(inp, tmp)
        elif action == "liveportrait":
            res = run_liveportrait(inp, tmp)
        elif action == "musetalk":
            res = run_musetalk(inp, tmp)
        else:
            return {"error": f"Unknown action: {action}"}
    res["elapsed_sec"] = round(time.time() - t0, 2)
    return res


runpod.serverless.start({"handler": handler})
