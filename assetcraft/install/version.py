"""Which assetcraft this is, where it was installed from, and how to upgrade it."""
import json
import shutil
import subprocess
import sys
import tomllib
from importlib import metadata
from pathlib import Path
from urllib.parse import unquote, urlparse

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parent  # the clone, when it runs from one
REPOSITORY = "https://github.com/exalynt/assetcraft"


def installed_from():
    """Where pip or uv installed this from: a git commit, or a folder."""
    try:
        text = metadata.distribution("assetcraft").read_text("direct_url.json")
    except metadata.PackageNotFoundError:
        return {}
    return json.loads(text) if text else {}


def source_folder():
    """The clone this runs from, when it's installed to be changed, or run from one."""
    info = installed_from()
    if info.get("dir_info", {}).get("editable"):
        return Path(unquote(urlparse(info["url"]).path))
    return None if info else ROOT


def git(folder, *args):
    """What git printed, or None if it failed."""
    try:
        r = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return None if r.returncode else r.stdout.strip()


def commit():
    info = installed_from()
    if "vcs_info" in info:
        return info["vcs_info"].get("commit_id")
    folder = source_folder()
    return git(folder, "rev-parse", "HEAD") if folder and (folder / ".git").exists() else None


def version():
    try:
        number = metadata.version("assetcraft")
    except metadata.PackageNotFoundError:
        number = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    folder = source_folder()
    if folder and (folder / ".git").exists():
        at = git(folder, "describe", "--always", "--exclude=*", "--dirty=.dirty")
    else:
        at = (commit() or "")[:7]
    return f"{number}+{at}" if at else number


def upgrade_command():
    """How to upgrade this assetcraft, or why it can't upgrade itself."""
    folder = source_folder()
    if folder:
        return None, f"This assetcraft runs from {folder}, to change it. To update it, pull there."
    here = Path(sys.prefix).resolve()
    for tool, where, command in (("uv", ["uv", "tool", "dir"], ["uv", "tool", "upgrade", "assetcraft"]),
                                 # Reinstalled, since upgrade keeps a clone of the same version.
                                 ("pipx", ["pipx", "environment", "--value", "PIPX_LOCAL_VENVS"], ["pipx", "reinstall", "assetcraft"])):
        if shutil.which(tool):
            r = subprocess.run(where, capture_output=True, text=True)
            if not r.returncode and here.parent == Path(r.stdout.strip()).resolve():
                return command, None
    return None, "assetcraft can't tell how it was installed, so it can't upgrade itself. Upgrade it the way you installed it."
