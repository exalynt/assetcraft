"""Where the user's ComfyUI is, its API (see docs/comfyui.md), and the models it has to have."""
import hashlib
import http.client
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from .files import HOME

HERE = "http://127.0.0.1:8188"  # this computer, at ComfyUI's own port: where it is unless the user says otherwise
SETTINGS = HOME / "settings.json"


def as_url(text):
    """The address as the user gives it, such as gpu-computer or 192.168.1.50:8188, as a URL."""
    bare, text = "://" not in text, text.strip()
    wrong = ValueError(f"{text} isn't an address, such as http://192.168.1.50:8188")
    try:
        url = urllib.parse.urlsplit(f"http://{text}" if bare else text)
        port = ":8188" if bare and url.port is None else ""
    except ValueError:  # its port isn't a number, for one
        raise wrong from None
    if url.scheme not in ("http", "https") or not url.hostname or url.query or url.fragment:
        raise wrong
    return f"{url.scheme}://{url.netloc}{port}{url.path.rstrip('/')}"


def settings():
    try:
        found = json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


def address():
    """Where ComfyUI is, and what says so."""
    for url, who in ((os.environ.get("COMFYUI_URL"), "COMFYUI_URL"), (settings().get("comfyui"), "assetcraft connect")):
        if url:
            try:
                return as_url(url), who
            except ValueError:
                return url, who  # `call` says what's wrong with it
    return HERE, None


BASE, SAID_BY = address()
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


class Busy(SystemExit):
    """ComfyUI is there, but took too long to answer. It ends the command like `sys.exit`, unless something goes on waiting."""


def too_slow(error, base):
    """Whether a request failed only because ComfyUI is slow. One that couldn't even connect in time says nothing's there, as when it's off."""
    if isinstance(error, TimeoutError):  # it was connected, and waiting for the answer
        return True
    if not isinstance(getattr(error, "reason", None), TimeoutError):
        return False
    url = urllib.parse.urlsplit(base)  # connecting took too long, or sending did, which look the same from here
    try:
        socket.create_connection((url.hostname, url.port or (443 if url.scheme == "https" else 80)), timeout=5).close()
    except OSError:
        return False
    return True


def call(path, body=None, timeout=60, raw=None, content_type=None, method=None, base=BASE):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    try:
        req = urllib.request.Request(base + path, data=data, method=method or ("POST" if data is not None else "GET"))
        if data is not None:
            req.add_header("Content-Type", content_type or "application/json")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:2000].decode(errors="replace")
        sys.exit(f"ComfyUI answered {e.code} on {path}: {detail}")
    except (OSError, ValueError, http.client.HTTPException) as e:
        where = "this computer" if base == HERE else f"from {SAID_BY}" if base == BASE and SAID_BY else "the address given"
        if too_slow(e, base):
            raise Busy(f"ComfyUI is there, at {base}, {where}, but didn't answer within {timeout}s. "
                       "It's probably busy with another job, so wait and run the same command again") from None
        other = "change COMFYUI_URL" if SAID_BY == "COMFYUI_URL" else "say where with: assetcraft connect <address>"
        sys.exit(f"ComfyUI isn't reachable at {base}, {where} ({e}). Start it and wait for it to load. If it's somewhere else, {other}")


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
    return next(run_all([graph], timeout))


def run_all(graphs, timeout=1800):
    """Queue every workflow at once, and yield the files of each in turn as it's done.

    ComfyUI runs what it's sent in turn, so they run one after the other, with what they load kept loaded, even while something
    else sends it jobs. What isn't done when this stops, by an error or by being stopped, is taken off its queue."""
    pids = []
    try:
        for graph in graphs:
            pids.append(queue(graph))
        for i, pid in enumerate(pids):
            files, pids[i] = result(pid, timeout), None
            yield files
    finally:
        if left := [pid for pid in pids if pid]:
            try:
                call("/queue", {"delete": left})
            except (Exception, SystemExit):  # it goes on with them, as it would have with one
                pass


def queue(graph):
    res = json.loads(call("/prompt", {"prompt": graph, "client_id": JOB + str(uuid.uuid4())}))
    if res.get("node_errors"):
        sys.exit(f"ComfyUI refused the workflow: {json.dumps(res['node_errors'])[:2000]}")
    return res["prompt_id"]


def result(pid, timeout):
    """Its files once it's done. The time it may take counts from when this starts to wait, once the one before it is done."""
    start = time.time()
    while True:
        try:
            hist = json.loads(call(f"/history/{pid}")).get(pid)
        except Busy:  # the job is queued all the same
            hist = None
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


def version(base=BASE):
    try:
        return json.loads(call("/system_stats", timeout=10, base=base))["system"]["comfyui_version"]
    except (ValueError, KeyError, TypeError):
        sys.exit(f"Something answers at {base}, but it isn't ComfyUI.")


def connect(a):
    """Remember where ComfyUI is, once it has answered there, or say where it's looked for."""
    if a.address or a.here:
        url = HERE if a.here else a.address
        # This computer is what it goes by without being told, so that's never saved, and it needn't be running yet.
        found = None if a.here else version(url)
        kept = {k: v for k, v in settings().items() if k != "comfyui"} | ({} if url == HERE else {"comfyui": url})
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS.write_text(json.dumps(kept, indent=2) + "\n")
        print(f"ComfyUI {found} answers at {url}, and that's where it's looked for from now on" if found else f"ComfyUI is looked for at {url}, this computer")
        if SAID_BY == "COMFYUI_URL":
            print(f"note: COMFYUI_URL is set to {BASE}, and goes before this. Unset it to use {url}")
        return
    print(f"ComfyUI is looked for at {BASE}, " + (f"from {SAID_BY}" if SAID_BY else "this computer"), flush=True)
    print(f"ComfyUI {version()} answers there")


def unload():
    call("/free", {"unload_models": True, "free_memory": True})
    print("asked ComfyUI to unload its models and free memory (the voice model unloads itself after each run)")
