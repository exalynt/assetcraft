"""Puts assetcraft on this machine, updates it and takes it away.

The command and the skills are links to this folder, so what's in it is what runs. pixelfx is a fixed copy of its own.
This uses nothing outside Python itself, so that it can say what else is missing.
"""
import argparse
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
COMMAND = Path.home() / ".local" / "bin" / "assetcraft"
SKILLS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "skills"
PIXELFX = Path(os.environ.get("PIXELFX_DIR") or Path.home() / "pixelfx")
# A fixed commit, since it's other people's code that runs here and goes into games.
PIXELFX_COMMIT = "5294518ce7c72e48b6100a744596e0acf57f2826"
PIXELFX_PATCH = HERE / "patches" / "pixelfx-transparent-glow.patch"


def git(folder, *args):
    """What git printed, or None if it failed."""
    r = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    return None if r.returncode else r.stdout.strip()


def version():
    number = tomllib.loads((HERE / "pyproject.toml").read_text())["project"]["version"]
    commit = git(HERE, "describe", "--always", "--exclude=*", "--dirty=.dirty") if (HERE / ".git").exists() else None
    return f"{number}+{commit}" if commit else number


def say(status, what):
    print(f"{status:<8} {what}")


def our_links():
    """The links that go to this folder, including to skills it no longer has."""
    places = [COMMAND, *(sorted(SKILLS.iterdir()) if SKILLS.is_dir() else [])]
    return [p for p in places if p.is_symlink() and Path(os.readlink(p)).parent in (HERE / "bin", HERE / "skills")]


def link(place, target):
    old = os.readlink(place) if place.is_symlink() else None
    if old == str(target):
        return say("ok", place)
    place.parent.mkdir(parents=True, exist_ok=True)
    if old:
        place.unlink()
    place.symlink_to(target)
    say("updated" if old else "added", f"{place} (it went to {old})" if old else place)


def get_pixelfx():
    if PIXELFX.exists():
        if git(PIXELFX, "rev-parse", "HEAD") == PIXELFX_COMMIT and git(PIXELFX, "apply", "--reverse", "--check", str(PIXELFX_PATCH)) is not None:
            return say("ok", PIXELFX)
        say("kept", PIXELFX)
        print(f"  It isn't the copy of pixelfx that assetcraft uses, {PIXELFX_COMMIT[:7]} with a patch. To get that one, move this away and "
              "run: assetcraft install")
        return
    PIXELFX.parent.mkdir(parents=True, exist_ok=True)
    # Moved into place once it's whole, so that stopping halfway doesn't leave one that looks finished.
    with tempfile.TemporaryDirectory(dir=PIXELFX.parent, prefix=".pixelfx-") as tmp:
        new = Path(tmp) / "pixelfx"
        for args in (["clone", "--quiet", "https://github.com/patch-gg/pixelfx", str(new)],
                     ["-C", str(new), "checkout", "--quiet", PIXELFX_COMMIT],
                     ["-C", str(new), "apply", str(PIXELFX_PATCH)]):
            if subprocess.run(["git", *args]).returncode:
                sys.exit("Couldn't get pixelfx, which only the effects need. The rest is installed. Run it again to try again.")
        new.rename(PIXELFX)
    say("added", PIXELFX)


def cmd_install(args):
    missing = []
    for module in ("numpy", "PIL", "scipy", "yaml"):
        try:
            importlib.import_module(module)
        except ImportError:
            missing.append(module)
    if missing:
        sys.exit("Python needs numpy, pillow, scipy and pyyaml. On Debian or Ubuntu:\n"
                 "  sudo apt install python3-numpy python3-pil python3-scipy python3-yaml")

    links = {COMMAND: HERE / "bin" / "assetcraft"}
    links |= {SKILLS / s.parent.name: s.parent for s in sorted(HERE.glob("skills/*/SKILL.md"))}
    taken = [str(p) for p in links if p.exists() and not p.is_symlink()]
    if taken:
        sys.exit("These are already there and aren't links. Move them away, then run this again:\n  " + "\n  ".join(taken))
    first = not COMMAND.is_symlink()
    for place, target in links.items():
        link(place, target)
    for place in our_links():
        if place not in links:
            place.unlink()
            say("removed", place)
    get_pixelfx()

    print(f"\nassetcraft {version()} is installed. New Claude Code sessions load the skills.")
    if str(COMMAND.parent) not in os.environ.get("PATH", "").split(os.pathsep):
        print(f"Add {COMMAND.parent} to your PATH, so the skills find the command.")
    if not shutil.which("node"):
        print("The effects need Node.js 24 or newer, which isn't installed.")
    if first:
        print("For pictures, animations and sounds, set up ComfyUI next: docs/comfyui.md. Then check it with: assetcraft status")


def cmd_update(args):
    if not (HERE / ".git").exists():
        sys.exit(f"{HERE} isn't a git clone, so there's nothing to pull.")
    old = version()
    if subprocess.run(["git", "-C", str(HERE), "pull", "--ff-only", "--quiet"]).returncode:
        sys.exit(f"Couldn't update {HERE}. Git says why above.")
    new = version()
    print(f"{HERE}: {old} is the latest\n" if new == old else f"{HERE}: {old} -> {new}\n", flush=True)
    # In a new process, since this one still has the old code.
    sys.exit(subprocess.run([sys.executable, str(HERE / "bin" / "assetcraft"), "install"]).returncode)


def cmd_remove(args):
    links = our_links()
    for place in links:
        place.unlink()
        say("removed", place)
    if not links:
        sys.exit(f"Nothing here is installed from {HERE}.")
    print(f"\nWhat you made, the saved voices and {PIXELFX} are still there. To install it again: {HERE / 'bin' / 'assetcraft'} install")


def cmd_version(args):
    print(version())


def main():
    p = argparse.ArgumentParser(prog="assetcraft", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, what in COMMANDS:
        sub.add_parser(name, help=what, description=what[0].upper() + what[1:] + ".").set_defaults(fn=fn)
    args = p.parse_args()
    args.fn(args)


COMMANDS = (
    ("install", cmd_install, "link the command and the skills to this folder, and get pixelfx; run it again at any time"),
    ("update", cmd_update, "pull the latest assetcraft into its folder, then install that"),
    ("remove", cmd_remove, "take the command and the skills off this machine, and keep everything that was made"),
    ("version", cmd_version, "print the version, with the commit it's at"),
)
