# ComfyUI and its models

assetcraft runs its models in [ComfyUI](https://www.comfy.org/download), through ComfyUI's API, so ComfyUI has to be running. assetcraft
uses the first of these addresses that's set:

1. `COMFYUI_URL`, for one command or one shell
2. The address saved with `assetcraft connect`
3. <http://127.0.0.1:8188>, ComfyUI's default on this computer

The setup described here was tested with ComfyUI Desktop on Windows, on an RTX 5080 with 16 GB. The paths below are for that setup. Wan,
the animation model, uses nearly all of that memory.

**From WSL**, turn on [mirrored networking](https://learn.microsoft.com/windows/wsl/networking#mirrored-mode-networking) to reach ComfyUI
on Windows at the default address.

## On another computer

Install ComfyUI, the models and the voice nodes on the computer with the GPU. Install assetcraft on yours.

1. Start ComfyUI with `--listen 0.0.0.0 --port 8188`, so that other computers can reach it. In ComfyUI Desktop, that's **Startup
   arguments** on the build's page.
2. Allow port 8188 through that computer's firewall, for your own network only.
3. On your computer, save the address. This only works if ComfyUI answers:

```bash
assetcraft connect 192.168.1.50:8188
assetcraft connect          # show the current address, and whether ComfyUI answers
assetcraft connect --here   # go back to this computer
```

**Never open this port to the internet.** ComfyUI has no password, so anyone who can reach it can use it. There are two safer options:

- **Tailscale or another VPN:** listen only on the VPN address and on the computer itself, such as `--listen 127.0.0.1,100.64.0.5`.
- **SSH:** run `ssh -N -L 8188:127.0.0.1:8188 you@gpu-computer`. ComfyUI doesn't need `--listen`, and you don't need `assetcraft connect`.

## Models

Put each file in ComfyUI's models folder, under exactly the name given here. The folder is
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

`assetcraft status` lists missing models for pictures, animations, sound effects and music, and tells you if the voice nodes are missing.

Before you add a model of your own, check that its license allows commercial use. YuE2, a music model, doesn't.

## Voices

Voices use a community node pack, [flybirdxx/ComfyUI-Qwen-TTS](https://github.com/flybirdxx/ComfyUI-Qwen-TTS), at commit 6f6faee. It runs
code on ComfyUI's computer, so read the changes before you update it.

1. Clone it into the `custom_nodes` folder in `%LOCALAPPDATA%\Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI`.
2. Install `librosa soundfile accelerate tiktoken sox onnxruntime` in ComfyUI's own Python.
3. Download these three folders into `models\qwen-tts`, beside `custom_nodes`. All are Apache 2.0:
   - [Qwen3-TTS-12Hz-1.7B-VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign)
   - [Qwen3-TTS-12Hz-1.7B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base)
   - [Qwen3-TTS-Tokenizer-12Hz](https://huggingface.co/Qwen/Qwen3-TTS-Tokenizer-12Hz)
4. Restart ComfyUI.

## Day to day

- **See progress** in the Logs panel of ComfyUI's window, with Ctrl+`.
- **Make one kind at a time.** ComfyUI does one job at a time, and loads another model whenever a job needs one that the last didn't.
  Each command sends all it makes at once, so those run together even while something else sends jobs, but one command after
  another of a different kind, or two agents at once, still switch between models.
- **Free the GPU** with `assetcraft unload`. Otherwise, models stay loaded until something else needs the memory.
- **Free disk space** with `assetcraft clean --comfyui`, which lists assetcraft's files in ComfyUI. Add `--yes` to remove them and their
  jobs. ComfyUI also empties its `temp` folder, where they're stored, whenever it starts or stops. Older versions of assetcraft left files
  in `input` and `output/assetcraft`, which you can delete by hand.
- **After an update**, make one asset of each kind to check that everything still works. ComfyUI Desktop updates itself. The voice nodes
  are the most likely to break, since they depend on the version of `transformers`.
- **Restart ComfyUI** from its menu, or with this command, using its own address:
  `curl -X POST -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8188/v2/manager/reboot`
