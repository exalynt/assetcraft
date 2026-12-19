#!/usr/bin/env bash
# Puts assetcraft on this machine: the command, the skills and pixelfx. Both the command and the skills are links to this
# folder, so `git pull` updates them. Run it again at any time. `./install.sh --remove` takes the links away.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
skills=${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills
bin=$HOME/.local/bin
pixelfx=${PIXELFX_DIR:-$HOME/pixelfx}
pixelfx_commit=5294518ce7c72e48b6100a744596e0acf57f2826

# Makes $2 a link to $1, but never replaces something that isn't a link.
link() {
  if [[ -e $2 && ! -L $2 ]]; then
    echo "$2 is already there and isn't a link. Move it away, then run this again." >&2
    exit 1
  fi
  ln -sfn "$1" "$2"
}

# Removes $2 only if it's a link to $1.
unlink_ours() {
  if [[ -L $2 && $(readlink "$2") == "$1" ]]; then rm "$2"; fi
}

if [[ ${1:-} == --remove ]]; then
  for skill in "$here"/skills/*/; do
    skill=${skill%/}
    unlink_ours "$skill" "$skills/${skill##*/}"
  done
  unlink_ours "$here/bin/assetcraft" "$bin/assetcraft"
  echo "Removed the command and the skills. What you made, the saved voices and pixelfx are still there."
  exit
fi

python3 -c 'import numpy, PIL, scipy, yaml' 2>/dev/null || {
  echo "Python needs numpy, pillow, scipy and pyyaml. On Debian or Ubuntu:" >&2
  echo "  sudo apt install python3-numpy python3-pil python3-scipy python3-yaml" >&2
  exit 1
}

mkdir -p "$skills" "$bin"
for skill in "$here"/skills/*/; do
  skill=${skill%/}
  link "$skill" "$skills/${skill##*/}"
done
link "$here/bin/assetcraft" "$bin/assetcraft"

# A fixed commit, since it's other people's code that runs here and goes into games.
if [[ ! -e $pixelfx ]]; then
  git clone --quiet https://github.com/patch-gg/pixelfx "$pixelfx"
  git -C "$pixelfx" checkout --quiet "$pixelfx_commit"
  git -C "$pixelfx" apply "$here/patches/pixelfx-transparent-glow.patch"
fi

echo "Installed. The skills load in new Claude Code sessions."
command -v assetcraft >/dev/null || echo "Add $bin to your PATH, so the skills find the command."
command -v node >/dev/null || echo "pixel-effects needs Node.js 24 or newer, which isn't installed."
echo "For pictures, animations and sounds, set up ComfyUI next: docs/comfyui.md. Then check it with: assetcraft status"
