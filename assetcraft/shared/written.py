"""Files that a command writes where the user said, or beside theirs: never over one that can't be had back.

HOME has the sha1 of what was last written at each place, so that a command that's run again replaces its own file, and not one that was changed since.
"""
import hashlib
import subprocess
import sys

from .files import HOME, digest


def git_has(path):
    """Whether git has this file as it is now."""
    git = ["git", "-C", str(path.parent)]
    return (subprocess.run([*git, "ls-files", "--error-unmatch", "--", path.name], capture_output=True).returncode == 0
            and not subprocess.run([*git, "status", "--porcelain", "--", path.name], capture_output=True, text=True, check=True).stdout)


def note_of(path):
    return HOME / "written" / hashlib.sha1(str(path.resolve()).encode()).hexdigest()


# docqet:implements rule:hand-changes-not-lost
def refuse_taken(paths, replace=False):
    """Stop before anything is made, when one of these is a file that would be lost."""
    for path in paths if not replace else ():
        if path.exists() and not ((note := note_of(path)).is_file() and note.read_text() == digest(path)) and not git_has(path):
            sys.exit(f"{path} is there already, and git doesn't have it as it is now, so it would be lost. "
                     "Give this another place, or run it with --replace if the user would rather lose it.")


def remember(paths):
    """These were written just now, or put back from what git has."""
    for path in paths:
        if path.is_file():
            note = note_of(path)
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text(digest(path))
