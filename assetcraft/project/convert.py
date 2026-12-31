"""Changes how what a project's assets are made from is laid out, from a folder for each asset, as it was before 0.4.0, to what kept.py has.

It's all made beside the old one first, and checked, record by record and file by file. Only then does it go in its place.
"""
import json
import shutil
import subprocess
import sys

from ..shared.files import digest, files_told, game_here, in_words, sources_in
from ..shared.kept import FILES, FOLDERS, LOCAL, file_in, key_of, line_for, lines_of, old_records, put_files, save


def files_under(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file())


def as_now(record, folder):
    """The same record as it's written now: what went where is by the place it's in, and each small file has its sha1."""
    said = dict(record)
    if "exported" in said:
        said["exported"] = {LOCAL: said["exported"]}
    if record["kind"] not in FOLDERS and (files := files_under(folder)):
        said["files"] = {**{name: dict(f) for name, f in record.get("files", {}).items()}}
        for path in files:
            said["files"].setdefault(path.name, {})["sha1"] = digest(path)
    return said


def not_in_git(root, folder):
    """What git doesn't have as it is now, in this folder."""
    git = ["git", "-C", str(root)]
    has = set(subprocess.run([*git, "ls-tree", "-r", "-z", "--name-only", "HEAD", "--", folder], capture_output=True, text=True).stdout.split("\0"))
    changed = subprocess.run([*git, "diff", "HEAD", "--name-only", "--relative", "-z", "--", folder], capture_output=True, text=True).stdout.split("\0")
    return sorted({p.relative_to(root).as_posix() for p in files_under(root / folder)} - has | {name for name in changed if name})


def convert(a):
    root = game_here() or sys.exit("Run this in the project's repository.")
    old, new, was = sources_in(root), root / ".assetcraft" / "sources-new", root / ".assetcraft" / "sources-old"
    if was.is_dir():  # it was stopped right when it put the new one in its place
        if old.is_dir():
            shutil.rmtree(was)
        else:
            was.rename(old)
    shutil.rmtree(new, ignore_errors=True)
    those = [p.parent for p in sorted(old_records(root))]
    if not those:
        return print("There's nothing to convert: it's laid out as this assetcraft has it.")
    if missing := not_in_git(root, old.relative_to(root).as_posix()):
        sys.exit(f"Git doesn't have {files_told(missing)} as it is now. Commit that first, so that there's a way back. Nothing was changed.")
    if deep := [p for folder in those if folder.parent.name not in FOLDERS for p in files_under(folder) if p.parent != folder]:
        sys.exit(f"{files_told([p.relative_to(root).as_posix() for p in deep])} isn't assetcraft's. Move it out of there. Nothing was changed.")
    before = files_under(old)
    try:
        said = lay_out(old, new, those)
        check(old, new, said)
        after = files_under(new)
        print(f"{len(those)} published assets: {len(before)} files, {in_words(sum(p.stat().st_size for p in before))}, become "
              f"{len(after)}, {in_words(sum(p.stat().st_size for p in after))}. Each record and each file was checked, and is the same")
        if not a.yes:
            return print("\nNothing was changed. With --yes, it is. Everybody who works on the project needs this assetcraft from then on: "
                         "an older one would find nothing published.")
        old.rename(was)
        new.rename(old)
        shutil.rmtree(was)
    finally:
        shutil.rmtree(new, ignore_errors=True)
    print("converted. Commit .assetcraft/, and have everybody who works on the project update assetcraft when they pull it")


def lay_out(old, new, those):
    """Make the new one. Returns each record as it should be, by its old folder."""
    said, theirs, lines = {}, set(), {}
    for folder in those:
        record = json.loads((folder / "source.json").read_text(encoding="utf-8"))
        if (record["kind"], record["name"]) != (folder.parent.name, f"{folder.parents[1].name}/{folder.name}"):
            sys.exit(f"{folder}/source.json is of {record['kind']} {record['name']}, which isn't where it is. Nothing was changed.")
        theirs.update(files_under(folder))
        # The record itself isn't one of the files.
        files = shutil.copytree(folder, new.with_name("sources-one"), ignore=lambda at, names, top=str(folder): ["source.json"] if at == top else [],
                                dirs_exist_ok=False)
        try:
            said[folder] = as_now(record, files)
            put_files(place := new / folder.parents[1].name, said[folder], files)
            lines.setdefault(place, {})[key_of(record)] = line_for(said[folder])
        finally:
            shutil.rmtree(files)
    for place, each in lines.items():
        save(place, each)
    for path in files_under(old):  # whatever else is there stays as it is
        if path not in theirs:
            (to := new / path.relative_to(old)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, to)
    return said


def check(old, new, said):
    """Whether everything is there, read as it will be from now on."""
    lines, wanted = {}, set()
    for folder, record in said.items():
        place = new / folder.parents[1].name
        if place not in lines:
            lines[place] = lines_of(place)
        _, line = lines[place].get(key_of(record), (None, "null"))
        if json.loads(line) != record:
            sys.exit(f"The record of {record['kind']} {record['name']} didn't come out the same. Nothing was changed.")
        wanted.add((place, key_of(record)))
        for path in files_under(folder):
            name = path.relative_to(folder).as_posix()
            if name != "source.json" and (not (now := file_in(place, record, name)).is_file() or digest(now) != digest(path)):
                sys.exit(f"{path} didn't come out the same. Nothing was changed.")
    if extra := {(place, key) for place, found in lines.items() for key in found} - wanted:
        sys.exit(f"There's {extra.pop()[1]}, which wasn't there. Nothing was changed.")
    if loose := [p for p in new.glob(f"*/{FILES}/*") if digest(p) != p.stem]:
        sys.exit(f"{loose[0]} isn't what its name says. Nothing was changed.")
