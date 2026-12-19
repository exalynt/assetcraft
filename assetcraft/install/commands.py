"""What `assetcraft install`, `update`, `remove`, `check`, `agents` and `version` do."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .copies import apply, take_away, twice_note
from .pixelfx import get_pixelfx
from .report import Report, fail
from .skills import kit, read_folder, read_lock, write_lock
from .targets import TARGETS, ordered, target, targets_for
from .version import REPOSITORY, commit, git, upgrade_command, version


def finish(report, targets):
    report.say(f"\nassetcraft {version()} is installed in " + " and ".join(target(t).where for t in targets) + ". New sessions load the skills.")
    if not shutil.which("assetcraft"):
        report.note("The assetcraft command isn't on your PATH, so the skills can't run it. With uv: uv tool update-shell")
    if not shutil.which("node"):
        report.note("The effects need Node.js 24 or newer, which isn't installed.")


def install(args):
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


def update(args):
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


def remove(args):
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


def check(args):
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


def agents(args):
    lock = read_lock() or {"targets": {}}
    rows = [{"target": t.name, "skills": str(t.skills()), "installed": t.name in lock["targets"],
             "agents": [{"name": a.name, "label": a.label, **({"note": a.note} if a.note else {})} for a in t.agents]} for t in TARGETS]
    if args.json:
        return print(json.dumps(rows, indent=2))
    for row in rows:
        print(f"{row['target']} -> {row['skills']}" + (" (installed)" if row["installed"] else ""))
        for a in row["agents"]:
            print(f"  {a['name']:<9} {a['label']}" + (f". {a['note']}" if a.get("note") else ""))


def show_version(args):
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
