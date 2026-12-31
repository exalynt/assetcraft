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
