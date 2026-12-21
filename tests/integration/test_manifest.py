"""The file that a project's code reads to load what's published."""
import json

import pytest
from games import blocks, slides

from assetcraft.canvas.undo import Undo
from assetcraft.shared.files import repo

RED, PLACE = (200, 40, 40), "src/art/assets.json"
PROJECT = "---\nassetcraft: project\nname: It\ndescription: It is.\nexport: src/art/{object}/{asset}\nmanifest: src/art/assets.json\n---\n"
TOAD = """---
assetcraft: object
id: toad
name: Toad
description: It hops.
assets:
  - {id: hop, type: animation, cues: {land: 2}}
  - {id: croak, type: sfx}
---
"""


def croaks(game, seed, text="croak"):
    game.made("toad", f"croak-s{seed}.mp3", f"{text} {seed}".encode(), kind="sfx", what="croak", text=text, seed=seed)


def said(game):
    out = json.loads(game.read(PLACE))
    assert out["assetcraft"] == "manifest"
    return out["assets"]


@pytest.fixture
def pond(game):
    """An animation, a sound and a crate that breaks, all published."""
    game.write(".assetcraft/project.md", PROJECT)
    game.write(".assetcraft/objects/toad.md", TOAD)
    game.write(".assetcraft/objects/crate.md", TOAD.replace("toad", "crate").split("assets:")[0] + "---\n")
    game.take("toad/hop", slides(blocks((RED, (20, 20, 44, 60))), 4, right=2), plan=[[0, 3], [1, 2], [2, 4], [3, 1]])
    game.run("animate retime toad/hop --speed 1")
    game.run("publish toad/hop")
    croaks(game, 1)
    game.run("publish toad/croak")
    blocks((RED, (8, 12, 56, 60))).save(game.root / "crate.png")
    game.run("damage crate.png --name crate/damaged")
    game.said = game.run("publish crate/damaged")
    return game


@pytest.fixture
def inside(monkeypatch):
    """Go into a game's folder in this process, as the canvas does. It looks which one it's in only once, so that has to be forgotten too."""
    def go(game):
        monkeypatch.chdir(game.root)
        repo.cache_clear()
    yield go
    repo.cache_clear()


def test_it_has_what_code_needs_of_each_and_nothing_wrong_with_it(pond):
    assets = said(pond)
    assert "the manifest: src/art/assets.json" in pond.said
    assert list(assets) == ["crate/damaged", "toad/croak", "toad/hop"]
    assert assets["toad/croak"] == {"type": "sfx", "file": "toad/croak.mp3"}, "by its path from the manifest's folder"
    shown = json.loads(pond.run("show toad/hop --json --published"))[0]["files"][0]
    assert {k: assets["toad/hop"][k] for k in ("sheet", "cues")} == {k: shown[k] for k in ("sheet", "cues")}
    assert assets["toad/hop"]["sheet"]["width"] == 64 and "land" in assets["toad/hop"]["cues"]
    assert len(assets["crate/damaged"]["damage"]["stages"]) == 9
    assert "note" not in pond.run("validate")


def test_another_computer_says_the_same_and_drafts_change_nothing(pond, tmp_path):
    pond.commit()
    pond.run("animate retime toad/hop --speed 2")
    pond.run("export")
    assert not pond.changes("src")
    there = pond.elsewhere(tmp_path / "elsewhere")
    there.run("export")
    assert not there.changes("src") and "manifest" not in there.run("validate")


def test_it_goes_along_when_an_asset_is_renamed_retimed_or_deleted(pond):
    before = said(pond)["toad/hop"]["cues"]["land"]
    pond.run("change object:toad '{assets: [{id: hop, type: animation, cues: {land: 3}}, {id: croak, type: sfx}]}'")
    assert said(pond)["toad/hop"]["cues"]["land"] != before
    pond.run("delete toad/croak")
    assert "toad/croak" in said(pond), "nothing goes without --yes"
    pond.run("delete toad/croak --yes")
    assert "toad/croak" not in said(pond)
    pond.run("rename object:toad object:frog")
    pond.run("export --yes")
    assert said(pond)["frog/hop"]["file"] == "frog/hop.webp" and "toad/hop" not in said(pond)


def test_it_says_what_the_project_has_and_not_what_is_newer(pond):
    before = said(pond)["crate/damaged"]
    pond.run("damage crate.png --name crate/damaged --seed 2")
    pond.run("publish crate/damaged --no-export")
    assert said(pond)["crate/damaged"] == before
    pond.run("export")
    assert said(pond)["crate/damaged"] != before


def test_validate_says_when_it_is_out_of_date(pond):
    pond.replace(".assetcraft/objects/toad.md", "land: 2", "land: 1")
    assert "the manifest isn't what's published anymore" in pond.run("validate")
    pond.run("export")
    assert "manifest" not in pond.run("validate")


def test_a_formatter_can_lay_it_out_another_way(pond):
    before = said(pond)["toad/hop"]["cues"]
    (pond.root / PLACE).write_text(json.dumps(json.loads(pond.read(PLACE)), indent=2))
    assert "manifest" not in pond.run("validate")
    croaks(pond, 2)
    pond.replace(".assetcraft/objects/toad.md", "land: 2", "land: 1")
    pond.run("publish toad/croak")
    assert said(pond)["toad/hop"]["cues"] != before


def test_an_overlay_has_a_file_for_each_animation_and_a_spot_only_its_points(pond):
    pond.run("overlay toad/belly --point 32,40")
    pond.run("publish toad/belly")
    for n in (1, 2):
        blocks(((40, 40, 200), (28, 30 + n, 34, 40))).save(pond.root / f"mud{n}.png")
    pond.run("overlay toad/mud --paint mud1.png mud2.png")
    pond.run("publish toad/mud")
    assets = said(pond)
    assert assets["toad/belly"] == {"type": "animation", "points": "toad/belly.json"}
    mud = assets["toad/mud"]["on"]["hop"]
    assert mud["file"] == "toad/hop-mud.webp" and mud["sheet"]["frames"] == assets["toad/hop"]["sheet"]["frames"]
    assert mud["versions"][0] == 0 and len(mud["versions"]) == 2


@pytest.mark.parametrize("place, says", [("src/art", "has to be a .json file"), (".assetcraft/it.json", "isn't a place"),
                                         ("package.json", "isn't assetcraft's")])
def test_a_place_it_cant_have_is_refused_and_what_is_there_stays(pond, place, says):
    pond.write("package.json", "{}")
    pond.replace(".assetcraft/project.md", "^manifest: .*", f"manifest: {place}")
    assert says in pond.refuses("validate")
    croaks(pond, 2)
    assert "the manifest isn't written" in pond.run("publish toad/croak")
    assert pond.read("package.json") == "{}"


def test_without_one_there_is_none(game):
    game.write(".assetcraft/project.md", PROJECT.replace("manifest: src/art/assets.json\n", ""))
    croaks(game, 1)
    assert "manifest" not in game.run("publish toad/croak")
    assert not (game.root / PLACE).exists()


def test_a_cue_that_is_undone_on_the_canvas_is_as_it_was_there_too(pond, inside):
    inside(pond)
    undo, before = Undo(pond.root), said(pond)
    did = undo.of(lambda: {"ok": bool(pond.run("change object:toad#hop '{cues: {land: 1}}'"))})
    assert said(pond) != before
    assert undo.back(did["undo"])["ok"] and said(pond) == before


STATES = """assets:
  - {id: hop, type: animation, cues: {land: 2}}
  - {id: croak, type: sfx}
states:
  - id: hopping
    pieces:
      - {shows: object:toad#hop}
      - {shows: object:toad#croak, after: hop.land, volume: 0.5}
      - {shows: object:crate#puff, at: [30, 50], after: hop.land - 40, behind: true}
---
"""


@pytest.fixture
def stated(pond):
    """The same, with a state whose last piece is another object's, and isn't published yet."""
    blocks((RED, (0, 0, 10, 10)), size=(30, 10)).save(pond.root / "puff.png")
    pond.run("add puff.png --name crate/puff --type effect --frame 10x10 --frames 3 --ms 50")
    pond.write(".assetcraft/objects/toad.md", TOAD.split("assets:")[0] + STATES)
    return pond


def states(game):
    return json.loads(game.read(PLACE))["states"]


def test_a_state_is_in_it_once_all_its_pieces_are(stated):
    assert "toad/hopping isn't in the manifest: crate/puff isn't published" in stated.run("export")
    assert states(stated) == {}
    assert "toad/hopping isn't in the manifest" in stated.run("validate")
    stated.run("publish crate/puff")
    hop = said(stated)["toad/hop"]
    at = hop["cues"]["land"]
    ends = sum(ms for _, ms in hop["sheet"]["frames"])
    assert states(stated) == {"toad/hopping": {"loop": hop["sheet"]["loop"], "ms": ends, "pieces": [
        {"asset": "toad/hop"},
        {"asset": "toad/croak", "volume": 0.5, "starts": at["ms"], "on_frame": at["frame"], "lasts": states(stated)["toad/hopping"]["pieces"][1]["lasts"]},
        {"asset": "crate/puff", "behind": True, "place": [30, 50], "starts": at["ms"] - 40, "on_frame": at["frame"] - 1, "lasts": 150}]}}
    assert "isn't in the manifest" not in stated.run("validate")


def test_it_says_of_a_state_what_show_does(stated):
    stated.run("publish crate/puff")
    shown = json.loads(stated.run("show toad/hopping --json --published"))
    state = states(stated)["toad/hopping"]
    assert state["loop"] == shown["loop"]
    for mine, its in zip(state["pieces"], shown["pieces"], strict=True):
        assert "object:" + mine["asset"].replace("/", "#") == its["shows"]
        assert {k: v for k, v in mine.items() if k != "asset"} == {k: its[k] for k in mine if k != "asset"}


def test_each_way_to_change_a_state_is_seen_in_it(stated):
    stated.run("publish crate/puff")

    def piece(n):
        return states(stated)["toad/hopping"]["pieces"][n]
    stated.run("scene tune toad/hopping croak.volume=0.8 puff.at=20,40")
    assert piece(1)["volume"] == 0.8 and piece(2)["place"] == [20, 40]
    before = piece(1)["starts"]
    stated.run("scene tune toad/hopping hop.cues.land=3")
    assert piece(1)["starts"] > before
    stated.run("new object:toad#sitting '{pieces: [{shows: object:toad#hop}]}'")
    assert states(stated)["toad/sitting"]["pieces"] == [{"asset": "toad/hop"}]
    stated.run("change object:toad#sitting '{pieces: [{shows: object:toad#hop}, {shows: object:toad#croak}]}'")
    assert len(states(stated)["toad/sitting"]["pieces"]) == 2
    stated.run("rename object:toad#sitting object:toad#waiting")
    assert set(states(stated)) == {"toad/hopping", "toad/waiting"}
    stated.run("delete toad/waiting --yes")
    assert set(states(stated)) == {"toad/hopping"}
    stated.replace(".assetcraft/objects/toad.md", "volume: 0.8", "volume: 0.3")
    assert "the manifest isn't what's published anymore" in stated.run("validate")


def test_a_state_goes_by_the_frames_that_the_project_has(stated):
    stated.run("publish crate/puff")
    before = stated.read(PLACE)
    stated.run("animate retime toad/hop --drop 1")
    stated.run("publish toad/hop --no-export")
    assert stated.read(PLACE) == before, "the project has the hop from before, and the state goes with that one"
    said = stated.run("validate")
    assert "toad/hopping is as it was before in the manifest: the project doesn't have toad/hop as published" in said
    # Now one of its other pieces is new in the project, so what's said of them together isn't so anymore.
    stated.run("add puff.png --name crate/puff --type effect --frame 10x10 --frames 3 --ms 90")
    assert "toad/hopping isn't in the manifest" in stated.run("publish crate/puff")
    assert states(stated) == {}
    stated.run("export")
    state = states(stated)["toad/hopping"]
    assert state["ms"] == sum(ms for _, ms in json.loads(stated.read(PLACE))["assets"]["toad/hop"]["sheet"]["frames"])
    assert state["pieces"][2]["lasts"] == 270


def test_a_new_piece_that_isnt_published_leaves_the_state_as_the_project_has_it(stated):
    stated.run("publish crate/puff")
    before = states(stated)
    croaks(stated, 2)
    stated.made("toad", "splat-s1.mp3", b"splat", kind="sfx", what="splat", text="splat", seed=1)
    stated.run("change object:toad#hopping '{pieces: [{shows: object:toad#hop}, {shows: object:toad#splat}]}'")
    assert states(stated) == before
    assert "toad/hopping is as it was before in the manifest: toad/splat isn't published" in stated.run("validate")


def test_what_follows_a_spot_names_it_and_a_loop_says_what_comes_in_each_round(stated):
    stated.take("toad/sway", slides(blocks((RED, (20, 20, 44, 60))), 4, right=1))
    settings = stated.kept_here("takes") / "toad" / "sway" / "1" / "settings.json"
    settings.write_text(json.dumps(json.loads(settings.read_text()) | {"kind": "loop"}))
    stated.run("animate retime toad/sway --speed 1")
    stated.run("publish toad/sway")
    stated.run("overlay toad/belly --point 32,40")
    stated.run("publish toad/belly")
    stated.run("publish crate/puff")
    stated.run("new object:toad#swaying '{pieces: [{shows: object:toad#sway}, {shows: object:crate#puff, follows: belly, offset: [4, -2], after: 0}, "
               "{shows: object:toad#croak}]}'")
    state = states(stated)["toad/swaying"]
    assert state["loop"] and state["pieces"][1]["each_round"] and "each_round" not in state["pieces"][2]
    assert state["pieces"][1]["follows"] == "toad/belly" and state["pieces"][1]["offset"] == [4, -2] and "place" not in state["pieces"][1]
    assert said(stated)["toad/belly"]["points"] == "toad/belly.json"


def test_states_are_the_same_on_another_computer(stated, tmp_path):
    stated.run("publish crate/puff")
    stated.commit()
    there = stated.elsewhere(tmp_path / "elsewhere")
    stated.run("add puff.png --name crate/puff --type effect --frame 10x10 --frames 3 --ms 90")  # a draft, only here
    for one in (stated, there):
        one.run("export")
        assert not one.changes("src") and "manifest" not in one.run("validate")


def test_a_state_undone_on_the_canvas_is_as_it_was(stated, inside):
    stated.run("publish crate/puff")
    inside(stated)
    undo, before = Undo(stated.root), states(stated)
    did = undo.of(lambda: {"ok": bool(stated.run("scene tune toad/hopping croak.volume=1"))})
    assert states(stated) != before
    assert undo.back(did["undo"])["ok"] and states(stated) == before


def test_the_sound_balance_is_in_it_for_the_sound_and_for_each_state_that_plays_it(stated):
    stated.run("publish crate/puff")
    before = stated.read(PLACE)
    stated.run("balance toad/croak=0.6")
    assert said(stated)["toad/croak"] == {"type": "sfx", "file": "toad/croak.mp3", "volume": 0.6}
    assert states(stated)["toad/hopping"]["pieces"][1]["volume"] == 0.3, "what it plays at, with the state's own 0.5"
    assert json.loads(stated.run("show toad/hopping --json --published"))["pieces"][1]["volume"] == 0.3
    stated.run("balance toad/croak=1")
    assert stated.read(PLACE) == before


def test_a_state_that_stays_as_it_was_also_does_when_the_balance_changes(stated):
    stated.run("publish crate/puff")
    before = states(stated)
    stated.made("toad", "splat-s1.mp3", b"splat", kind="sfx", what="splat", text="splat", seed=1)
    stated.run("change object:toad#hopping '{pieces: [{shows: object:toad#hop}, {shows: object:toad#splat}]}'")
    stated.run("balance toad/croak=0.6")
    assert states(stated) == before and said(stated)["toad/croak"]["volume"] == 0.6


def test_what_sways_turns_and_shines_is_in_it(stated):
    stated.run("change object:toad#hop '{light: true, pivot: [32, 30]}'")
    stated.run("change object:toad#hopping '{pieces: [{shows: object:toad#hop, sways: {by: [0, 2], ms: 900}}, {shows: object:toad#croak, turn: 5}]}'")
    hop, (first, croak) = said(stated)["toad/hop"], states(stated)["toad/hopping"]["pieces"]
    assert (hop["light"], hop["pivot"]) == (True, [32, 30]) and first["sways"] == {"by": [0, 2], "ms": 900} and croak["turn"] == 5
    told = json.loads(stated.run("show object:toad#hopping --json --published"))["pieces"][0]
    assert (told["light"], told["pivot"], told["sways"]) == (True, [32, 30], first["sways"])
