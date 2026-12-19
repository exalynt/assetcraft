"""Puts assetcraft's skills where each agent reads them, keeps them current, and takes them away.

The command is a tool, installed with uv or pipx, and the skills are in it. This copies them into each agent's own folder
in your home directory, so that every project has them, and records what it copied in a lock. pixelfx is a fixed copy of
its own.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from urllib.parse import unquote, urlparse

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent  # the clone, when it runs from one
# In the package once it's built, and beside it in a clone. The package's own comes first, since anything can be beside an installed one.
SKILLS = next((p for p in (PACKAGE / "kit", ROOT / "kit") if p.is_dir()), PACKAGE / "kit")
REPOSITORY = "https://github.com/exalynt/assetcraft"
HOME = Path(os.environ.get("ASSETCRAFT_HOME", Path.home() / ".local" / "share" / "assetcraft"))
LOCK = HOME / "install.json"
PIXELFX = Path(os.environ.get("PIXELFX_DIR") or Path.home() / "pixelfx")
# A fixed commit, since it's other people's code that runs here and goes into games.
PIXELFX_COMMIT = "5294518ce7c72e48b6100a744596e0acf57f2826"
PIXELFX_PATCH = PACKAGE / "patches" / "pixelfx-transparent-glow.patch"


# ---------------------------------------------------------------- agents

@dataclass(frozen=True)
class Agent:
    name: str
    label: str
    note: str = ""
    twice: bool = False  # it reads ~/.claude/skills too


@dataclass(frozen=True)
class Target:
    """A folder in your home directory that agents read skills from."""
    name: str
    where: str  # how the docs write it
    agents: tuple
    signs: tuple  # folders in your home directory that say one of its agents is used here

    def skills(self):
        if self.name == "claude":
            return claude_home() / "skills"
        return Path.home() / Path(self.where.removeprefix("~/"))

    def found(self):
        return any((claude_home() if s == "$CLAUDE" else Path.home() / s).exists() for s in self.signs)


def claude_home():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


# Last checked against each agent's docs on 2026-12-19. A new agent that reads one of these folders is a row here; one
# that reads somewhere else is a new target.
TARGETS = (
    Target("agents", "~/.agents/skills", (
        Agent("codex", "Codex"),
        Agent("cursor", "Cursor", "It reads ~/.claude/skills too.", twice=True),
        Agent("gemini", "Gemini CLI", "It reads ~/.agents/skills as another name for ~/.gemini/skills."),
        Agent("copilot", "GitHub Copilot CLI", "It reads ~/.claude/skills too.", twice=True),
        Agent("agents", "Any agent that reads ~/.agents/skills"),
    ), (".agents", ".codex", ".cursor", ".gemini", ".copilot")),
    Target("claude", "~/.claude/skills", (Agent("claude", "Claude Code", "CLAUDE_CONFIG_DIR moves it."),), ("$CLAUDE",)),
    Target("windsurf", "~/.codeium/windsurf/skills", (Agent("windsurf", "Windsurf"),), (".codeium/windsurf",)),
)


def target(name):
    return next(t for t in TARGETS if t.name == name)


def targets_for(agents):
    names = set()
    for a in agents:
        t = next((t for t in TARGETS if any(x.name == a for x in t.agents)), None)
        if not t:
            fail(f"There's no agent called {a}. assetcraft knows " + ", ".join(x.name for t in TARGETS for x in t.agents) + " (see: assetcraft agents)")
        names.add(t.name)
    return names


def ordered(names):
    return [t.name for t in TARGETS if t.name in names]


# ---------------------------------------------------------------- the kit and the lock

def read_folder(folder):
    """Each file in a skill's folder, by its path in it, or None when there's no folder."""
    if folder.is_symlink() or not folder.is_dir():
        return None
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def kit():
    """The skills this assetcraft has, by name."""
    return {s.parent.name: read_folder(s.parent) for s in sorted(SKILLS.glob("*/SKILL.md"))}


def digest(skills):
    h = hashlib.sha256()
    for name, files in sorted(skills.items()):
        for path, data in files.items():
            h.update(f"{name}/{path}\0{len(data)}\0".encode())
            h.update(data)
    return h.hexdigest()


def read_lock():
    try:
        return json.loads(LOCK.read_text())
    except FileNotFoundError:
        return None
    except ValueError:
        fail(f"{LOCK} isn't what assetcraft wrote. Move it away, then run: assetcraft install")


def write_lock(lock):
    if not lock["targets"]:
        return LOCK.unlink(missing_ok=True)
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    new = LOCK.with_suffix(".new")
    new.write_text(json.dumps(lock, indent=2) + "\n")
    new.replace(LOCK)


def stale():
    """What to run, when the skills installed are from another assetcraft, or nothing."""
    try:
        lock = read_lock()
        return "assetcraft update --skills-only" if lock and lock.get("kit") != digest(kit()) else None
    except (OSError, SystemExit):
        return None


def summary():
    """One line about the skills, for `assetcraft status`."""
    lock = read_lock()
    if not lock:
        return "skills: not installed. Run: assetcraft install"
    where = ", ".join(lock["targets"])
    run = stale()
    return f"skills: for {where}, " + (f"from assetcraft {lock['version']}, not this one. Run: {run}" if run else f"current ({version()})")


# ---------------------------------------------------------------- version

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


# ---------------------------------------------------------------- writing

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


def old_link(place):
    """A link that an assetcraft from before made to a skill in its clone."""
    return place.is_symlink() and place.name.startswith("assetcraft-")


def write_skill(place, files, report):
    have = read_folder(place)
    if have == files:
        return report.file("ok", place)
    was_link = place.is_symlink()
    new, old = place.with_name(f".{place.name}.new"), place.with_name(f".{place.name}.old")
    for p in (new, old):
        shutil.rmtree(p, ignore_errors=True)
    for path, data in files.items():
        (new / path).parent.mkdir(parents=True, exist_ok=True)
        (new / path).write_bytes(data)
    # Moved into place once it's whole, so that stopping halfway doesn't leave a skill that looks finished.
    if was_link:
        place.unlink()
    elif have is not None:
        place.rename(old)
    new.rename(place)
    shutil.rmtree(old, ignore_errors=True)
    report.file("updated" if have is not None or was_link else "added", place, "it was a link to a clone" if was_link else "")


def take_away(place, report):
    if place.is_symlink():
        place.unlink()
    elif place.is_dir():
        shutil.rmtree(place)
    else:
        return
    report.file("removed", place)


def apply(names, lock, report):
    """Make the skills in these targets match this assetcraft, and take them out of the others the lock has."""
    skills = kit()
    lock = lock or {"targets": {}}
    had = lock["targets"]
    # Look before changing anything, so a folder that isn't ours stops it with nothing done.
    taken = []
    for t in map(target, names):
        before = had.get(t.name)
        ours = set(before["installed"]) if before and Path(before["skills"]) == t.skills() else set()
        taken += [str(t.skills() / s) for s in skills if (t.skills() / s).exists() and not old_link(t.skills() / s) and s not in ours]
    if taken:
        fail("These are already there, and assetcraft didn't put them there. Move them away, then run this again:\n  "
             + "\n  ".join(sorted(set(taken))))

    targets = {}
    for t in map(target, ordered(names)):
        folder = t.skills()
        before = had.get(t.name, {})
        for name in skills:
            write_skill(folder / name, skills[name], report)
        # What an earlier assetcraft installed and this one doesn't have, or what's in a folder the target has moved from.
        for name in before.get("installed", []):
            old = Path(before["skills"]) / name
            if name not in skills or old.parent != folder:
                take_away(old, report)
        for place in sorted(folder.glob("assetcraft-*")):
            if old_link(place) and place.name not in skills:
                take_away(place, report)
        targets[t.name] = {"skills": str(folder), "installed": sorted(skills)}
    for name, before in had.items():
        if name not in targets:
            for skill in before.get("installed", []):
                take_away(Path(before["skills"]) / skill, report)
    twice_note(targets, report)
    write_lock({"version": version(), "kit": digest(skills), "targets": targets})
    return targets


def twice_note(targets, report):
    twice = [a.label for t in map(target, targets) for a in t.agents if a.twice]
    if twice and "claude" in targets:
        report.note(f"{' and '.join(twice)} read ~/.claude/skills as well as ~/.agents/skills, so they can list each skill twice. "
                    "Cursor can turn that off in its settings.")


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


def finish(report, targets):
    report.say(f"\nassetcraft {version()} is installed in " + " and ".join(target(t).where for t in targets) + ". New sessions load the skills.")
    if not shutil.which("assetcraft"):
        report.note("The assetcraft command isn't on your PATH, so the skills can't run it. With uv: uv tool update-shell")
    if not shutil.which("node"):
        report.note("The effects need Node.js 24 or newer, which isn't installed.")


# ---------------------------------------------------------------- commands

def cmd_install(args):
    report = Report(args.json)
    lock = read_lock()
    if args.agent:
        names = set(lock["targets"] if lock else ()) | targets_for(args.agent)
    elif lock:
        names = set(lock["targets"])
    else:
        names = {t.name for t in TARGETS if t.found()} or {"agents"}
        report.say("For the agents used here (choose with --agent): " + ", ".join(ordered(names)))
    targets = apply(names, lock, report)
    get_pixelfx(report)
    finish(report, targets)
    if not lock:
        report.note("For pictures, animations and sounds, set up ComfyUI next: " + REPOSITORY + "/blob/main/docs/comfyui.md. "
                    "Then check it with: assetcraft status")
    report.done(targets=ordered(targets))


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


def cmd_update(args):
    if not args.skills_only:
        command, why = upgrade_command()
        if command:
            old = version()
            if subprocess.run(command, stdout=sys.stderr if args.json else None).returncode:
                fail("Couldn't upgrade assetcraft. It says why above.")
            # In a new process, since this one still has the old code.
            new = subprocess.run([sys.executable, "-m", "assetcraft", "version"], capture_output=True, text=True).stdout.strip()
            if not args.json:
                print(f"assetcraft {old} is the latest\n" if new == old else f"assetcraft {old} -> {new}\n", flush=True)
            sys.exit(subprocess.run([sys.executable, "-m", "assetcraft", "update", "--skills-only", *(["--json"] if args.json else [])]).returncode)
        print(why + "\n", file=sys.stderr)
    report = Report(args.json)
    lock = read_lock()
    if not lock:
        fail("assetcraft's skills aren't installed. Run: assetcraft install")
    targets = apply(set(lock["targets"]), lock, report)
    get_pixelfx(report)
    finish(report, targets)
    report.done(targets=ordered(targets))


def cmd_remove(args):
    report = Report(args.json)
    lock = read_lock()
    if not lock:
        fail("assetcraft's skills aren't installed for any agent.")
    gone = targets_for(args.agent) if args.agent else set(lock["targets"])
    for name in ordered(gone - set(lock["targets"])):
        report.note(f"The skills aren't installed in {target(name).where}.")
    names = set(lock["targets"]) - gone
    if names:
        targets = apply(names, lock, report)
    else:
        for before in lock["targets"].values():
            for skill in before["installed"]:
                take_away(Path(before["skills"]) / skill, report)
        write_lock({"targets": {}})
        targets = {}
        report.note("The command is still there, with what you made, the saved voices and pixelfx. To take the command away too: "
                    "uv tool uninstall assetcraft, or pipx uninstall assetcraft")
    report.done(targets=ordered(targets))


def cmd_check(args):
    report = Report(args.json)
    lock = read_lock()
    if not lock:
        report.say("assetcraft's skills aren't installed. Run: assetcraft install")
        report.done(current=False, targets=[])
        sys.exit(1)
    skills, current = kit(), True
    for t in lock["targets"].values():
        folder = Path(t["skills"])
        for skill, files in skills.items():
            have = read_folder(folder / skill)
            status = "ok" if have == files else "missing" if have is None else "differs"
            current &= status == "ok"
            report.file(status, folder / skill)
        for skill in set(t["installed"]) - set(skills):
            current = False
            report.file("leftover", folder / skill)
    twice_note(lock["targets"], report)
    if not current:
        report.note(f"They don't match assetcraft {version()}. Run: assetcraft update --skills-only")
    report.done(current=current, installed_by=lock["version"], targets=ordered(lock["targets"]))
    sys.exit(0 if current else 1)


def cmd_agents(args):
    lock = read_lock() or {"targets": {}}
    rows = [{"target": t.name, "skills": str(t.skills()), "installed": t.name in lock["targets"],
             "agents": [{"name": a.name, "label": a.label, **({"note": a.note} if a.note else {})} for a in t.agents]} for t in TARGETS]
    if args.json:
        return print(json.dumps(rows, indent=2))
    for row in rows:
        print(f"{row['target']} -> {row['skills']}" + (" (installed)" if row["installed"] else ""))
        for a in row["agents"]:
            print(f"  {a['name']:<9} {a['label']}" + (f". {a['note']}" if a.get("note") else ""))


def cmd_version(args):
    print(version())
    if not args.check:
        return
    mine = commit()
    out = git(Path.cwd(), "ls-remote", REPOSITORY, "refs/heads/main")
    if not mine or not out:
        print("Can't tell whether it's the latest: " + ("it wasn't installed from git." if not mine else f"couldn't reach {REPOSITORY}."))
        sys.exit(2)
    latest = out.split()[0]
    if latest == mine:
        print("It's the latest.")
        return
    print(f"main is at {latest[:7]}. To update: assetcraft update")
    sys.exit(1)


def main():
    p = argparse.ArgumentParser(prog="assetcraft", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def command(name, fn, what, agents=False, as_json=True):
        sp = sub.add_parser(name, help=what, description=what[0].upper() + what[1:] + ".")
        if agents:
            sp.add_argument("--agent", action="append", default=[], metavar="NAME", help="an agent you use, as `assetcraft agents` lists them; repeat for more")
        if as_json:
            sp.add_argument("--json", action="store_true", help="say what it did as JSON")
        sp.set_defaults(fn=fn)
        return sp

    command("install", cmd_install, "copy the skills to the agents used here, or to those named, and get pixelfx; run it again at any time", agents=True)
    sp = command("update", cmd_update, "upgrade assetcraft, then copy its skills again to every agent they're installed for")
    sp.add_argument("--skills-only", action="store_true", help="don't upgrade assetcraft: only make the skills match this one")
    command("remove", cmd_remove, "take the skills away from the agents named, or from all of them, and keep everything that was made", agents=True)
    command("check", cmd_check, "say whether the skills installed match this assetcraft, and exit 1 when they don't")
    command("agents", cmd_agents, "list the agents assetcraft knows, and where their skills go")
    sp = command("version", cmd_version, "print the version, with the commit it's at", as_json=False)
    sp.add_argument("--check", action="store_true", help="compare it with the latest on main: exit 1 when it's older, 2 when it can't tell")
    args = p.parse_args()
    args.fn(args)
