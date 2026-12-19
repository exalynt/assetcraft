"""Says what installing did, as text or as JSON."""
import json
import sys

from .version import version


class Report:
    def __init__(self, as_json):
        self.as_json, self.files, self.notes = as_json, [], []

    def file(self, status, path, why=""):
        self.files.append({"status": status, "path": str(path), **({"why": why} if why else {})})
        if not self.as_json:
            print(f"{status:<8} {path}" + (f" ({why})" if why else ""))

    def note(self, text):
        self.notes.append(text)

    def say(self, text):
        if not self.as_json:
            print(text)

    def done(self, **more):
        if self.as_json:
            print(json.dumps({"version": version(), "files": self.files, "notes": self.notes, **more}, indent=2))
        elif self.notes:
            print("\n" + "\n".join(self.notes))


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(2)
