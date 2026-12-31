"""The project's own code that draws, from running it to drawing it again from what git has."""
import json

import pytest
from games import pixels

RIG = '''from assetcraft import draw
import timing
body = draw.rows("""
.####.
#oooo#
#o##o#
.####.
""", {"#": "#14182a", "o": "#b8c2dc"})
frames = []
for turn in range(0, 360, 90):
    frame = draw.blank(16, 16)
    draw.put(frame, body, 5, 6, turn=turn)
    frames.append(frame)
draw.animation("spin", frames, ms=timing.MS, loop=True)
draw.sprite("body", draw.outline(body, "#000000", grow=True))
'''


@pytest.fixture
def workshop(game):
    """A robot whose code draws it, with a file beside it that it imports."""
    game.write(".assetcraft/drafts/robot/rig.py", RIG)
    game.write(".assetcraft/drafts/robot/timing.py", "MS = 80\n")
    return game


# docqet:verifies capability:draw-with-own-code
def test_what_it_draws_is_a_draft_cut_and_timed_with_its_code_kept(workshop):
    workshop.run("draw robot/rig.py")
    assert workshop.states() == {"robot/spin": "draft", "robot/body": "draft"}
    assert not (workshop.draft_folder("robot") / "__pycache__").exists()
    workshop.run("publish robot/spin --to art/spin.png")
    sheet = json.loads(workshop.run("show robot/spin --json --published"))[0]["files"][0]["sheet"]
    assert (sheet["width"], sheet["height"], sheet["columns"], sheet["loop"]) == (16, 16, 4, True)
    assert sheet["frames"] == [[n, 80] for n in range(4)]
    kept = workshop.record("robot/spin", "picture")["files"]
    assert sorted(name.split("-")[0] for name in kept if name.endswith(".py")) == ["rig", "timing"], "with what it imports"
    colors = {tuple(c) for c in pixels(workshop.root / "art/spin.png").reshape(-1, 4) if c[3]}
    assert colors == {(20, 24, 42, 255), (184, 194, 220, 255)}, "turning mixes no colors"


def test_what_git_has_draws_it_again_and_only_whats_new_is_a_draft(workshop, tmp_path):
    code = RIG + "open('ran.txt', 'w').close()\n"
    workshop.write(".assetcraft/drafts/robot/rig.py", code)
    workshop.run("draw robot/rig.py")
    workshop.run("publish robot/spin")
    workshop.run("publish robot/body")
    workshop.commit()
    there = workshop.elsewhere(tmp_path / "elsewhere")
    there.run("draw robot/spin")
    assert (there.draft_folder("robot") / "rig.py").read_text() == code
    assert not (there.draft_folder("robot") / "ran.txt").exists(), "someone else's code is only put there, to be read first"
    there.run("draw robot/rig.py")
    assert (there.draft_folder("robot") / "ran.txt").exists()
    assert there.states() == {"robot/spin": "published", "robot/body": "published"}, "it's drawn as it was"
    there.write(".assetcraft/drafts/robot/timing.py", "MS = 60\n")
    there.run("draw robot/rig.py")
    assert there.states() == {"robot/spin": "published", "robot/body": "published"}
    drafts = json.loads(there.run("show robot/spin --json"))[0]["drafts"]
    assert len(drafts) == 1 and not json.loads(there.run("show robot/body --json"))[0].get("drafts")
    there.run("publish robot/spin")
    assert json.loads(there.run("show robot/spin --json --published"))[0]["files"][0]["sheet"]["frames"][0] == [0, 60]


def test_its_code_is_never_written_over_when_its_put_back(workshop, tmp_path):
    workshop.run("draw robot/rig.py")
    workshop.run("publish robot/spin")
    workshop.commit()
    there = workshop.elsewhere(tmp_path / "elsewhere")
    there.write(".assetcraft/drafts/robot/rig.py", "# another\n")
    there.refuses("draw robot/spin")
    assert there.read(".assetcraft/drafts/robot/rig.py") == "# another\n"


def test_code_that_stops_writes_nothing(workshop):
    workshop.write(".assetcraft/drafts/robot/rig.py", RIG + "raise ValueError('not yet')\n")
    workshop.refuses("draw robot/rig.py")
    workshop.write(".assetcraft/drafts/robot/rig.py", RIG + "draw.layer('spin-hurt', frames[:3], ms=80, over='spin')\n")
    workshop.refuses("draw robot/rig.py")
    assert workshop.drafts() == ["robot/rig.py", "robot/timing.py"]


def test_a_layer_says_what_it_goes_over_for_code(workshop):
    workshop.write(".assetcraft/drafts/robot/rig.py", RIG + "draw.layer('spin-hurt', [draw.changed(f, draw.outline(f, '#ff0000')) for f in frames],"
                                                         " ms=80, over='spin')\n")
    workshop.write(".assetcraft/project.md", "---\nassetcraft: project\nname: Shop\nexport: art/{object}/{asset}\nmanifest: assets.json\n---\n")
    workshop.run("draw robot/rig.py")
    workshop.run("publish robot/spin")
    workshop.run("publish robot/spin-hurt")
    said = json.loads(workshop.read("assets.json"))["assets"]
    assert said["robot/spin-hurt"]["over"] == "robot/spin"


# docqet:verifies capability:recolor-picture
def test_a_recolor_is_a_step_its_made_again_from(game):
    game.write(".assetcraft/drafts/robot/rig.py", RIG)
    game.write(".assetcraft/drafts/robot/timing.py", "MS = 80\n")
    game.run("draw robot/rig.py")
    game.run('recolor .assetcraft/drafts/robot/body.png --name robot/blue --map "#b8c2dc=#5a9de0" --seat')
    blue = pixels(game.draft_folder("robot") / "blue.png")
    assert (blue[-1, ..., 3] > 0).any() and not (blue[..., :3] == (184, 194, 220)).all(-1).any()
    game.run("publish robot/blue")
    recipe = game.record("robot/blue", "picture")["recipe"]
    assert [s["kind"] for s in recipe] == ["recolor", "drawn"], "and what it was made from"
    game.run("publish robot/spin")
    game.run('recolor .assetcraft/published/robot/spin.png --name robot/spin-blue --map "#b8c2dc=#5a9de0"')
    game.run("publish robot/spin-blue")
    was, now = (game.record(f"robot/{name}", "picture")["recipe"][0] for name in ("spin", "spin-blue"))
    assert now["sheet"] == was["sheet"] and now["type"] == "animation"
    game.refuses('recolor .assetcraft/drafts/robot/rig.py --name robot/what --map "#000000=#ffffff"')


def test_what_its_drawn_from_isnt_what_it_draws(workshop):
    workshop.run("draw robot/rig.py")
    workshop.run("publish robot/body")
    workshop.write(".assetcraft/drafts/robot/wider.py",
                   'from assetcraft import draw\ndraw.sprite("body", draw.stretch(draw.picture("robot/body"), cols=(2, 4), by=2))\n')
    workshop.refuses("draw robot/wider.py")
    assert workshop.states() == {"robot/body": "published", "robot/spin": "draft"}, "and the code is never kept"


# docqet:verifies rule:asset-in-use-not-deleted
def test_what_code_reads_stays_and_is_read_by_its_new_name(workshop):
    workshop.run("draw robot/rig.py")
    workshop.run("publish robot/body")
    workshop.write(".assetcraft/drafts/toad/hat.py", 'from assetcraft import draw\ndraw.sprite("hat", draw.flip(draw.picture("robot/body")))\n')
    workshop.run("draw toad/hat.py")
    workshop.run("publish toad/hat")
    workshop.refuses("delete robot/body --yes")
    assert "robot/body.png" in workshop.files("published")
    workshop.run("rename object:robot object:droid")
    (workshop.draft_folder("toad") / "hat.py").unlink()
    workshop.run("draw toad/hat")
    workshop.run("draw toad/hat.py")
    assert workshop.states()["toad/hat"] == "published", "drawn from what git has, it's the same"


def test_it_reads_a_sheet_timed_as_its_published(workshop):
    workshop.write(".assetcraft/drafts/robot/once.py",
                   'from assetcraft import draw\nbody = draw.rows("##", {"#": "#14182a"})\ndraw.animation("blink", [body, body], ms=[50, 70])\n')
    workshop.run("draw robot/once.py")
    workshop.run("publish robot/blink")
    workshop.write(".assetcraft/drafts/robot/again.py", 'from assetcraft import draw\n'
                   'found = draw.frames("robot/blink")\ndraw.animation("wink", [f for f, _ in found], ms=[ms for _, ms in found])\n')
    workshop.run("draw robot/again.py")
    entry = [json.loads(line) for line in workshop.read(".assetcraft/drafts/robot/prompts.jsonl").splitlines()][-1]
    assert entry["sheet"]["ms"] == [50, 70], "without the rest that the canvas adds after it"
