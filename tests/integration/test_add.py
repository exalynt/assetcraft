"""A picture or a sheet that was made somewhere else, from its command to what code gets of it."""
import json

import pytest
from games import blocks, pixels
from PIL import Image

BOOM = "add boom.webp --name effects/boom --type effect --frame 40x30 --ms 67 --origin 20,25"


@pytest.fixture
def shed(game):
    """With a sheet of 5 frames, 3 in a row, so there's one place left, and a still picture."""
    sheet = Image.new("RGBA", (120, 60))
    for n in range(5):
        sheet.paste((250, 120 + 20 * n, 30, 255), (n % 3 * 40 + 10, n // 3 * 30 + 5, n % 3 * 40 + 30, n // 3 * 30 + 25))
    sheet.save(game.root / "boom.webp", lossless=True, exact=True)
    blocks(((143, 155, 176), (8, 12, 56, 60))).save(game.root / "sign.png")
    return game


def test_a_still_picture_is_a_draft_like_any_other(shed):
    shed.run("add sign.png --name shop/sign")
    assert shed.drafts() == ["shop/prompts.jsonl", "shop/sign.png"]
    assert shed.states() == {"shop/sign": "draft"}
    shed.run("publish shop/sign --to art/sign.png")
    assert (shed.root / "art/sign.png").read_bytes() == (shed.root / "sign.png").read_bytes()


def test_code_gets_how_a_sheet_is_cut_and_timed(shed):
    assert "5 frames of 40x30" in shed.run(BOOM)
    shed.run("publish effects/boom --to art/boom.webp")
    assert (shed.root / "art/boom.webp").read_bytes() == (shed.root / "boom.webp").read_bytes(), "it's exactly as it was"
    asset = json.loads(shed.run("show effects/boom --json --published"))[0]
    assert asset["type"] == "effect"
    sheet = asset["files"][0]["sheet"]
    assert (sheet["width"], sheet["height"], sheet["columns"], sheet["loop"], sheet["origin"]) == (40, 30, 3, False, [20, 25])
    assert sheet["frames"] == [[n, 67] for n in range(5)]


def test_its_doc_and_the_projects_have_the_type_it_was_given(shed):
    shed.run("init Shed")
    shed.run(BOOM)
    shed.run("add boom.webp --name cat/walk --frame 40x30 --ms 90,90,90,90,300 --loop")
    shed.run("publish effects/boom")
    shed.run("publish cat/walk")
    assert "type: effect" in shed.read(".assetcraft/objects/effects.md")
    assert "type: animation" in shed.read(".assetcraft/objects/cat.md")
    assert shed.states() == {"effects/boom": "published", "cat/walk": "published"}, "and it's the same asset as the one in its doc"


def test_another_file_is_another_version_and_the_same_one_isnt(shed):
    shed.run(BOOM)
    shed.run(BOOM.replace("--ms 67", "--ms 50"))
    assert len(shed.drafts()) == 2, "adding it again only changes how it's played"
    blocks(((9, 9, 9), (0, 0, 40, 30)), size=(80, 30)).save(shed.root / "other.webp", lossless=True)
    shed.run("add other.webp --name effects/boom --type effect --frame 40x30 --ms 67")
    assert shed.drafts() == ["effects/boom-2-sheet.webp", "effects/boom-sheet.webp", "effects/prompts.jsonl"]
    assert "2 versions" in shed.refuses("publish effects/boom")


def test_what_git_has_can_be_worked_on_and_published_again(shed, tmp_path):
    shed.run(BOOM)
    shed.run("publish effects/boom --to art/boom.webp")
    shed.commit()
    there = shed.elsewhere(tmp_path / "elsewhere")
    there.run(BOOM.replace("boom.webp", ".assetcraft/published/effects/boom.webp").replace("--ms 67", "--ms 50"))
    there.run("publish effects/boom")
    assert not there.changes("art", ".assetcraft/published")
    assert json.loads(there.run("show effects/boom --json --published"))[0]["files"][0]["sheet"]["frames"][0] == [0, 50]


def test_a_scene_puts_its_origin_where_it_happens(shed):
    shed.run(BOOM)
    shed.write(".assetcraft/scenes/yard.md", "---\nassetcraft: scene\nid: yard\nname: Yard\ndescription: A boom.\nsize: [100, 100]\n"
                                             "objects:\n  - {shows: 'object:effects#boom', at: [50, 60]}\n---\n")
    page = shed.moment("yard")
    orange = (page[..., :3] == (250, 120, 30)).all(-1)
    assert orange[40:60, 40:60].all() and orange.sum() == 400, "20,25 of its frame is at 50,60"


@pytest.mark.parametrize("line, says", [
    ("add boom.webp --name effects/boom --frame 41x30 --ms 67", "can't be cut into frames of 41x30"),
    ("add boom.webp --name effects/boom --frame 40x30 --frames 7 --ms 67", "has room for 6 frames"),
    ("add boom.webp --name effects/boom --frame 40x30", "how long each frame is shown"),
    ("add boom.webp --name effects/boom --frame 40x30 --ms 67,67", "2 times, and there are 5 frames"),
    ("add boom.webp --name effects/boom --type effect --frame 40x30 --ms 67 --origin 40,5", "outside 40x30"),
    ("add boom.webp --name effects/boom --frame 40x30 --ms 67 --origin 4,5", "only for --type effect"),
    ("add boom.webp --name effects/boom --ms 67", "say how big one frame"),
    ("add boom.webp --name effects/boom --type sound", "isn't one of sprite"),
    ("add boom.gif --name effects/boom", "isn't a .png or a .webp"),
    ("add nothing.png --name effects/boom", "isn't a picture"),
    ("add moving.webp --name effects/boom", "moves by itself"),
])
def test_what_it_cant_take_in_it_refuses(shed, line, says):
    frames = [Image.new("RGBA", (16, 16), c) for c in ("red", "blue")]
    frames[0].save(shed.root / "moving.webp", save_all=True, append_images=frames[1:], duration=50, lossless=True)
    assert says in " ".join(shed.refuses(line).replace("│", " ").split())
    assert not shed.drafts()


def test_it_never_takes_the_place_of_an_animation_made_here(shed):
    shed.take("cat/walk", [blocks(((143, 155, 176), (8, 12 + n, 56, 60))) for n in range(3)])
    assert "Give this one another name" in shed.refuses("add boom.webp --name cat/walk --frame 40x30 --ms 90")
    assert pixels(shed.root / "boom.webp").shape == (60, 120, 4)
