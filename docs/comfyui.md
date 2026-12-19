# ComfyUI

The models run in [ComfyUI](https://www.comfy.org/download), and `assetcraft` asks it
for things over its API. It only works while ComfyUI is running. `assetcraft` looks
for it in the first of these that's there:

1. `COMFYUI_URL`, for one run or one shell.
2. The address that `assetcraft connect` saved.
3. This computer, at <http://127.0.0.1:8188>, ComfyUI's own default.

The paths below are those of ComfyUI Desktop on Windows, where it was set up, on an
RTX 5080 with 16 GB, which Wan needs nearly all of. From WSL, ComfyUI on the same
computer's Windows is at the default address with
[mirrored networking](https://learn.microsoft.com/windows/wsl/networking#mirrored-mode-networking).

## On another computer

The models and the voice nodes go on the computer with ComfyUI. `assetcraft` and
pixelfx, which needs no GPU, stay on yours.

1. Start ComfyUI with `--listen 0.0.0.0 --port 8188`, so that other computers can
   reach it. In ComfyUI Desktop, that's **Startup arguments** on the build's page.
2. Let port 8188 through that computer's firewall, for your own network only.
3. On yours, say where it is. It's saved once ComfyUI answers there:

```bash
assetcraft connect 192.168.1.50:8188
assetcraft connect          # where it's looked for, and whether it answers
assetcraft connect --here   # back to this computer
```

ComfyUI has no password, so anyone who reaches that port can use it. Never open it
to the internet. Over Tailscale or another VPN, `--listen` can have only that
address, with `127.0.0.1` for the computer itself: `--listen 127.0.0.1,100.64.0.5`.
With SSH, it needn't listen to others at all, and there's nothing to say here:
`ssh -N -L 8188:127.0.0.1:8188 you@gpu-computer`.

## Models

Put each in the models folder, under the name given here, since `assetcraft`
asks for it by that name. The folder is
`%LOCALAPPDATA%\Comfy-Desktop\ComfyUI-Shared\models`.

| File | Get it from | License |
| --- | --- | --- |
| **Pictures** | | |
| `diffusion_models/flux-2-klein-4b-fp8.safetensors` | [black-forest-labs/FLUX.2-klein-4b-fp8](https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8/resolve/main/flux-2-klein-4b-fp8.safetensors) | Apache 2.0 |
| `text_encoders/qwen_3_4b.safetensors` | [Comfy-Org/flux2-klein](https://huggingface.co/Comfy-Org/flux2-klein/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors) | Apache 2.0 |
| `vae/flux2-vae.safetensors` | [Comfy-Org/flux2-dev](https://huggingface.co/Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors) | Apache 2.0 |
| `loras/limbic-pixel-art.safetensors` | [Limbicnation/pixel-art-lora](https://huggingface.co/Limbicnation/pixel-art-lora/resolve/main/pytorch_lora_weights.safetensors), renamed | Apache 2.0 |
| `background_removal/birefnet.safetensors` | [Comfy-Org/BiRefNet](https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors) | MIT |
| **Animations** | | |
| `diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` | [Comfy-Org/Wan_2.2_ComfyUI_Repackaged](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors) | Apache 2.0 |
| `diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors` | [the same](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors) | Apache 2.0 |
| `loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors` | [the same](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors) | Apache 2.0 |
| `loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors` | [the same](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors) | Apache 2.0 |
| `text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` | [the same](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors) | Not confirmed for this repackaged file |
| `vae/wan_2.1_vae.safetensors` | [the same](https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan_2.1_vae.safetensors) | Not confirmed for this repackaged file |
| `loras/wan2.2_pixel_animate.safetensors` | [styly-agents/Wan2-2-pixel-animate](https://huggingface.co/styly-agents/Wan2-2-pixel-animate/resolve/main/wan2.2_animate_adapter_model.safetensors), renamed | Apache 2.0 |
| **Sound effects** | | |
| `checkpoints/stable_audio_3_small_sfx.safetensors` | [Comfy-Org/stable-audio-3](https://huggingface.co/Comfy-Org/stable-audio-3/resolve/main/checkpoints/stable_audio_3_small_sfx.safetensors) | Stability Community License: under USD 1M revenue, and check whether to register |
| `text_encoders/t5gemma_b_b_ul2.safetensors` | [the same](https://huggingface.co/Comfy-Org/stable-audio-3/resolve/main/text_encoders/t5gemma_b_b_ul2.safetensors) | The same |
| **Music** | | |
| `checkpoints/ace_step_1.5_turbo_aio.safetensors` | [Comfy-Org/ace_step_1.5_ComfyUI_files](https://huggingface.co/Comfy-Org/ace_step_1.5_ComfyUI_files/resolve/main/checkpoints/ace_step_1.5_turbo_aio.safetensors) | MIT code, Apache 2.0 weights |

`assetcraft status` lists any it can't find for pictures, animations, sound
effects and music, and says if the voice nodes below are missing.

Before adding a model, check that its license allows commercial use. YuE2 music,
for one, doesn't.

## Voices

Voices use a community node pack,
[flybirdxx/ComfyUI-Qwen-TTS](https://github.com/flybirdxx/ComfyUI-Qwen-TTS),
at commit 6f6faee. It's code that runs on ComfyUI's computer, so read what changed before
moving to a newer one.

1. Clone it into `custom_nodes`, in
   `%LOCALAPPDATA%\Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI`.
2. Add `librosa soundfile accelerate tiktoken sox onnxruntime` to ComfyUI's own
   Python.
3. Put these three, each a folder, in `models\qwen-tts` beside `custom_nodes`.
   All are Apache 2.0:
   [Qwen3-TTS-12Hz-1.7B-VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign),
   [Qwen3-TTS-12Hz-1.7B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) and
   [Qwen3-TTS-Tokenizer-12Hz](https://huggingface.co/Qwen/Qwen3-TTS-Tokenizer-12Hz).
4. Restart ComfyUI.

## Day to day

- **Progress:** the Logs panel in ComfyUI's window, Ctrl+`.
- **Memory:** models stay loaded until something else needs the room.
  `assetcraft unload` frees the GPU now, for a game or another program.
- **Disk:** everything `assetcraft` sends ComfyUI, and gets back, is in ComfyUI's `temp`
  folder, which it empties when it starts and stops. `assetcraft clean --comfyui` lists
  assetcraft's, and with `--yes` takes them and their jobs off ComfyUI's lists. Versions
  before this one left files in `input` and `output/assetcraft`, to delete there by hand.
- **Updates:** ComfyUI Desktop updates itself. Make one of each kind of asset
  afterwards to check that nothing broke. The voice pack is the likeliest to,
  since it depends on the `transformers` version.
- **Restart** from its menu, or, at its own address:
  `curl -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8188/v2/manager/reboot`
