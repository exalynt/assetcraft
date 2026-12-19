"""Gets pixelfx: a fixed copy of it, with a patch."""
import os
import shutil
import subprocess
from pathlib import Path

from .version import git

PIXELFX = Path(os.environ.get("PIXELFX_DIR") or Path.home() / "pixelfx")
# A fixed commit, since it's other people's code that runs here and goes into games.
PIXELFX_COMMIT = "5294518ce7c72e48b6100a744596e0acf57f2826"
PIXELFX_PATCH = Path(__file__).resolve().with_name("pixelfx-transparent-glow.patch")


def get_pixelfx(report):
    if PIXELFX.exists():
        if git(PIXELFX, "rev-parse", "HEAD") == PIXELFX_COMMIT and git(PIXELFX, "apply", "--reverse", "--check", str(PIXELFX_PATCH)) is not None:
            return report.file("ok", PIXELFX)
        report.file("kept", PIXELFX)
        return report.note(f"{PIXELFX} isn't the copy of pixelfx that assetcraft uses, {PIXELFX_COMMIT[:7]} with a patch. "
                           "To get that one, move it away and run: assetcraft install")
    PIXELFX.parent.mkdir(parents=True, exist_ok=True)
    new = PIXELFX.with_name(f".{PIXELFX.name}.new")
    shutil.rmtree(new, ignore_errors=True)
    out = subprocess.DEVNULL if report.as_json else None
    for args in (["clone", "--quiet", "https://github.com/patch-gg/pixelfx", str(new)],
                 ["-C", str(new), "checkout", "--quiet", PIXELFX_COMMIT],
                 ["-C", str(new), "apply", str(PIXELFX_PATCH)]):
        if subprocess.run(["git", *args], stdout=out).returncode:
            shutil.rmtree(new, ignore_errors=True)
            report.file("failed", PIXELFX)
            return report.note("Couldn't get pixelfx, which only the effects need. The rest is installed. Run it again to try again.")
    # Moved into place once it's whole, so that stopping halfway doesn't leave one that looks finished.
    new.rename(PIXELFX)
    report.file("added", PIXELFX)
