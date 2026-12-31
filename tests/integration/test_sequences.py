"""A sequence's things that turn by any angle, move along a path or with the wind, and glow on a sheet of their own."""
import json

from games import blocks, pixels

BREAKS = """name: crate/breaks
ms: 100
ground: 60
drift: [-40, 0]
things:
  - {sprite: crate.png, until: 4, drift: [0, 0], path: [[0, 0, 0], [3, 0, -6]]}
  - {sprite: lid.png, at: 2, throw: {to: 20, high: 12, turn: 25}}
  - {sprite: spark.png, at: 2, until: 5, pos: [32, 30], glow: true}
"""


def made(game):
    folder = game.draft_folder("crate")
    folder.mkdir(parents=True)
    blocks(((120, 80, 40), (20, 40, 44, 60)), ((60, 40, 20), (22, 42, 42, 58))).save(folder / "crate.png")
    blocks(((200, 160, 60), (20, 36, 44, 40)), ((90, 60, 20), (20, 39, 44, 40))).save(folder / "lid.png")
    blocks(((255, 230, 120), (31, 29, 34, 32))).save(folder / "spark.png")
    game.write(".assetcraft/drafts/crate/breaks.yaml", BREAKS)
    game.write(".assetcraft/project.md", "---\nassetcraft: project\nname: Yard\nexport: art/{object}/{asset}\nmanifest: assets.json\n---\n")
    return game


# docqet:verifies capability:put-on-one-timeline
def test_it_turns_drifts_and_glows_on_a_sheet_of_its_own(game):
    made(game)
    said = game.run("sequence .assetcraft/drafts/crate/breaks.yaml")
    assert "lid.png lands" in said
    entries = {e["what"]: e for e in map(json.loads, game.read(".assetcraft/drafts/crate/prompts.jsonl").splitlines()) if "what" in e}
    main, glow = entries["breaks"], entries["breaks-glow"]
    assert glow["over"] == "breaks" and glow["sheet"] == main["sheet"], "frame for frame"
    side = main["sheet"]["w"]
    sheet, lit = (pixels(game.draft_folder("crate") / f"{n}-sheet.webp") for n in ("breaks", "breaks-glow"))
    colors = {tuple(c[:3]) for c in sheet.reshape(-1, 4) if c[3]}
    assert colors <= {(120, 80, 40), (60, 40, 20), (200, 160, 60), (90, 60, 20)}, "nothing mixed as the lid turns, and the spark isn't there"
    assert {tuple(c[:3]) for c in lit.reshape(-1, 4) if c[3]} == {(255, 230, 120)}
    lid = [(sheet[:side, n * side:(n + 1) * side, :3] == (200, 160, 60)).all(-1) for n in range(min(6, sheet.shape[1] // side))]
    tilted = [m for m in lid[3:] if m.any() and len(set(m.nonzero()[0])) > 4]
    assert tilted, "a lid that's 24 wide and 4 high stands at an angle in the air"
    game.run("publish crate/breaks")
    game.run("publish crate/breaks-glow")
    assert json.loads(game.read("assets.json"))["assets"]["crate/breaks-glow"]["over"] == "crate/breaks"
    own = json.loads(game.run("show crate/breaks --json --published"))[0]["files"][0]["own"]
    assert own == main["sheet"]["own"] and own[2:] == [64, 64], "where the crate's own frame is in the larger one"


def test_a_path_and_a_throw_are_one_too_many(game):
    made(game)
    game.replace(".assetcraft/drafts/crate/breaks.yaml", "throw: {to: 20, high: 12, turn: 25}", "throw: {to: 20, high: 12, turn: 25}, path: [[0, 0, 0]]")
    game.refuses("sequence .assetcraft/drafts/crate/breaks.yaml")
    game.replace(".assetcraft/drafts/crate/breaks.yaml", ", path: \\[\\[0, 0, 0\\]\\]", "")
    game.replace(".assetcraft/drafts/crate/breaks.yaml", "turn: 25", "turn: 25, spin: 2")
    game.refuses("sequence .assetcraft/drafts/crate/breaks.yaml")
    assert not (game.draft_folder("crate") / "breaks-sheet.webp").exists()


# docqet:verifies rule:hand-changes-not-lost
def test_it_never_takes_the_place_of_something_else(game):
    made(game)
    kept = game.write("art/breaks.webp", "mine")
    game.refuses("sequence .assetcraft/drafts/crate/breaks.yaml -o art")
    game.made("crate", "breaks.webp", b"an effect", kind="effect", what="breaks")
    game.refuses("sequence .assetcraft/drafts/crate/breaks.yaml")
    assert kept.read_text() == "mine" and (game.draft_folder("crate") / "breaks.webp").read_bytes() == b"an effect"
