"""The example's build, which people copy into their own."""
import json
import shutil
import subprocess
from pathlib import Path

EXAMPLE = Path(__file__).parents[2] / "examples/robot-fight"


def test_every_sound_is_the_same_out_of_its_pack(tmp_path):
    shutil.copy(EXAMPLE / "build.mjs", tmp_path)
    shutil.copytree(EXAMPLE / "web", tmp_path / "web")
    subprocess.run(["node", "build.mjs"], cwd=tmp_path, check=True)
    before, after = (json.loads((tmp_path / place / "assets.json").read_text()) for place in ("web", "build"))
    assert before["states"] == after["states"] and before["assets"].keys() == after["assets"].keys()
    packed = 0
    for name, was in before["assets"].items():
        now = after["assets"][name]
        if "pack" in now:
            packed += 1
            sound = (tmp_path / "build" / now["pack"]).read_bytes()[now["at"]:now["at"] + now["bytes"]]
            assert sound == (tmp_path / "web" / was["file"]).read_bytes()
        else:
            assert now == was and ("file" not in now or (tmp_path / "build" / now["file"]).is_file())
    assert packed


def test_only_the_packs_are_made_for_another_build_as_the_groups_have_them(tmp_path):
    manifest, out = tmp_path / "art/assets.json", tmp_path / "out"
    manifest.parent.mkdir()
    groups = {"toad/croak": {"group": "first"}, "toad/gulp": {"group": "first"}, "toad/splash": {"group": "later"}, "toad/burp": {"group": False},
              "imp/hiss": {}}
    assets = {name: {"type": "voice", "file": f"{name.replace('/', '-')}.mp3", **group} for name, group in groups.items()}
    for its in assets.values():
        (manifest.parent / its["file"]).write_text(its["file"])
    manifest.write_text(json.dumps({"assetcraft": "manifest", "assets": assets, "states": {}}))
    out.mkdir()
    (out / "mine.txt").write_text("mine")
    for _ in range(2):
        subprocess.run(["node", EXAMPLE / "build.mjs", "art/assets.json", "out", "--packs-only"], cwd=tmp_path, check=True)
    after = json.loads((out / "assets.json").read_text())["assets"]
    assert after["toad/burp"] == assets["toad/burp"] and all("pack" in its for name, its in after.items() if name != "toad/burp")
    for name, its in after.items():
        if "pack" in its:
            assert (out / its["pack"]).read_text()[its["at"]:its["at"] + its["bytes"]] == assets[name]["file"] and its.get("group") == assets[name].get("group")
    assert after["toad/croak"]["pack"] == after["toad/gulp"]["pack"] and len({its.get("pack") for its in after.values()}) == 4
    assert len(list(out.rglob("*"))) == 6 and (out / "mine.txt").read_text() == "mine", "its three packs in their folder, the manifest, and what was there"
