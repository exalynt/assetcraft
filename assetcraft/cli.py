"""Sends `assetcraft animate|effect|parts|overlay|scene|backdrop|ui|loop|level|accept|reopen|clean ...` to its own module, installing to install.py,
and the rest to assets.py."""
import os
import sys

from . import install

# Help that isn't shown in a terminal, as when an agent reads it, is as wide as the help's tables are written. A terminal keeps its own width.
if not sys.stdout.isatty():
    os.environ.setdefault("TERMINAL_WIDTH", "160")


def main():
    group = sys.argv[1] if len(sys.argv) > 1 else ""
    if group in ("install", "update", "remove", "check", "agents", "version"):
        return install.main()
    # The skills are copies, so say when they're from another assetcraft than the one they run.
    if group not in ("", "-h", "--help", "status") and (run := install.stale()):
        print(f"assetcraft: the skills installed are from another version of assetcraft. Run: {run}", file=sys.stderr)
    if group == "animate":
        from . import animate as module
    elif group == "effect":
        from . import effect as module
    elif group == "parts":
        from . import parts as module
    elif group == "overlay":
        from . import overlay as module
    elif group == "scene":
        from . import scene as module
    elif group == "backdrop":
        from . import backdrop as module
    elif group == "ui":
        from . import ui as module
    elif group == "loop":
        from . import loop as module
    elif group == "level":
        from . import level as module
    elif group in ("accept", "reopen"):
        from . import accept as module
    elif group == "clean":
        from . import clean as module
    else:
        from . import assets
        return assets.main()
    del sys.argv[1]
    sys.argv[0] = f"assetcraft {group}"
    return module.main()
