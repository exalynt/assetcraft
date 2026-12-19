"""Sends `assetcraft animate|effect|parts ...` to its own module, and everything else to assets.py."""
import sys


def main():
    group = sys.argv[1] if len(sys.argv) > 1 else ""
    if group == "animate":
        from . import animate as module
    elif group == "effect":
        from . import effect as module
    elif group == "parts":
        from . import parts as module
    else:
        from . import assets
        return assets.main()
    del sys.argv[1]
    sys.argv[0] = f"assetcraft {group}"
    return module.main()
