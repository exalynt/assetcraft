"""The API of the local ComfyUI (see docs/comfyui.md), and the models it has to have."""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

BASE = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")
JOB = "assetcraft-"  # starts the client id of each job, so `clean` knows which of ComfyUI's are ours
FLUX_MODEL = "flux-2-klein-4b-fp8.safetensors"
FLUX_TEXT = "qwen_3_4b.safetensors"
FLUX_VAE = "flux2-vae.safetensors"
LORA = "limbic-pixel-art.safetensors"
CUTOUT_MODEL = "birefnet.safetensors"
SFX_MODEL = "stable_audio_3_small_sfx.safetensors"
SFX_TEXT = "t5gemma_b_b_ul2.safetensors"
MUSIC_MODEL = "ace_step_1.5_turbo_aio.safetensors"
WAN_MODEL = "wan2.2_i2v_{}_noise_14B_fp8_scaled.safetensors"  # high, then low
WAN_FAST = "wan2.2_i2v_lightx2v_4steps_lora_v1_{}_noise.safetensors"
WAN_PIXEL = "wan2.2_pixel_animate.safetensors"
WAN_TEXT = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
WAN_VAE = "wan_2.1_vae.safetensors"
VOICE_NODE = "FB_Qwen3TTSVoiceDesign"
CLONE_NODE = "FB_Qwen3TTSVoiceClone"


def call(path, body=None, timeout=60, raw=None, content_type=None, method=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, data=data, method=method or ("POST" if data is not None else "GET"))
    if data is not None:
        req.add_header("Content-Type", content_type or "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:2000].decode(errors="replace")
        sys.exit(f"ComfyUI answered {e.code} on {path}: {detail}")
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        sys.exit(f"ComfyUI isn't reachable at {BASE} ({e}). Open ComfyUI Desktop on Windows and wait for it to load.")


def upload(path, name):
    """Put a local file in ComfyUI's temp folder, which it empties when it starts, under name; returns the name to load it by."""
    boundary = "----assets" + os.urandom(8).hex()
    blob = Path(path).read_bytes()
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n".encode() + blob + b"\r\n",
        f'--{boundary}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'.encode(),
        f'--{boundary}\r\nContent-Disposition: form-data; name="type"\r\n\r\ntemp\r\n'.encode(),
        f"--{boundary}--\r\n".encode(),
    ]
    res = json.loads(call("/upload/image", raw=b"".join(parts),
                          content_type=f"multipart/form-data; boundary={boundary}"))
    return f"{res['name']} [temp]"


def upload_hashed(path, prefix):
    """Upload under a name made from the file's content, so the same file isn't sent twice."""
    digest = hashlib.sha1(Path(path).read_bytes()).hexdigest()[:12]
    return upload(path, f"{prefix}-{digest}{Path(path).suffix.lower()}")


def run(graph, timeout=1800):
    """Queue a workflow (API format), wait for it, and return the bytes of every file it output."""
    res = json.loads(call("/prompt", {"prompt": graph, "client_id": JOB + str(uuid.uuid4())}))
    if res.get("node_errors"):
        sys.exit(f"ComfyUI refused the workflow: {json.dumps(res['node_errors'])[:2000]}")
    pid = res["prompt_id"]
    start = time.time()
    while True:
        hist = json.loads(call(f"/history/{pid}")).get(pid)
        if hist and hist.get("status", {}).get("completed") or hist and hist.get("status", {}).get(
                "status_str") == "error":
            break
        if time.time() - start > timeout:
            sys.exit(f"ComfyUI took over {timeout}s on prompt {pid}; it may still be running (see its window).")
        time.sleep(0.5)
    status = hist.get("status", {})
    if status.get("status_str") == "error":
        for kind, msg in status.get("messages", []):
            if kind == "execution_error":
                sys.exit(f"ComfyUI failed in {msg.get('node_type')}: {msg.get('exception_message', '').strip()}")
        sys.exit(f"ComfyUI failed: {json.dumps(status)[:1500]}")
    files = []
    for out in hist.get("outputs", {}).values():
        for f in out.get("images", []) + out.get("audio", []):
            q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""),
                                        "type": f.get("type", "output")})
            files.append((f["filename"], call(f"/view?{q}", timeout=300)))
    if not files:
        sys.exit("ComfyUI finished but returned no file.")
    return files


def unload():
    call("/free", {"unload_models": True, "free_memory": True})
    print("asked ComfyUI to unload its models and free memory (the voice model unloads itself after each run)")
