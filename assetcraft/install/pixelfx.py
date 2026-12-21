"""Gets pixelfx: a fixed copy of it, with a patch."""
import os
import shutil
import subprocess
from pathlib import Path

from ..shared.files import HOME
from .version import git

PIXELFX = Path(os.environ.get("PIXELFX_DIR") or HOME / "pixelfx")  # a copy of the user's own, or assetcraft's
BEFORE = Path.home() / "pixelfx"  # where an older assetcraft put it
# A fixed commit, since it's other people's code that runs here and goes into games.
PIXELFX_COMMIT = "5294518ce7c72e48b6100a744596e0acf57f2826"
PIXELFX_PATCH = Path(__file__).resolve().with_name("pixelfx-transparent-glow.patch")


def unchanged():
    """Whether the copy is just as assetcraft made it, with nothing of the user's in it."""
    made = PIXELFX / ".git" / "assetcraft.diff"
    return made.is_file() and git(PIXELFX, "diff", "HEAD") == made.read_text() and git(PIXELFX, "ls-files", "--others") == ""


def get_pixelfx(report):
    old = PIXELFX.exists()
    if old:
        if git(PIXELFX, "rev-parse", "HEAD") == PIXELFX_COMMIT and git(PIXELFX, "apply", "--reverse", "--check", str(PIXELFX_PATCH)) is not None:
            return report.file("ok", PIXELFX)
        if os.environ.get("PIXELFX_DIR"):
            report.file("kept", PIXELFX)
            return report.note(f"{PIXELFX}, which PIXELFX_DIR names, isn't the pixelfx that assetcraft was made with, {PIXELFX_COMMIT[:7]} with a patch. "
                               "It's used as it is, and effects may come out differently.")
        if not unchanged():
            report.file("kept", PIXELFX)
            return report.note(f"{PIXELFX} isn't the pixelfx that assetcraft uses, {PIXELFX_COMMIT[:7]} with a patch, and has changes of its own. "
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
    (new / ".git" / "assetcraft.diff").write_text(git(new, "diff", "HEAD") or "")
    # Moved into place once it's whole, so that stopping halfway doesn't leave one that looks finished.
    if old:
        shutil.rmtree(PIXELFX)
    new.rename(PIXELFX)
    report.file("updated" if old else "added", PIXELFX)
    if not old and not os.environ.get("PIXELFX_DIR") and (BEFORE / "tools" / "render.mjs").is_file():
        mine = (git(BEFORE, "ls-files", "--others", "--exclude-standard", "src/fx") or "").splitlines()
        report.note(f"assetcraft has its own pixelfx now, and no longer uses {BEFORE}, which was left as it is."
                    + (f" Effects were made in it: {', '.join(mine)}. Copy each to .assetcraft/drafts/<object>/<effect>.js in its project, or go on using "
                       f"that copy with PIXELFX_DIR={BEFORE}" if mine else " If nothing else of yours uses it, delete it."))
