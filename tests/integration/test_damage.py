"""Damage for a still sprite, from its command to what code gets of it."""
import json

import pytest
from games import blocks, pixels
from PIL import Image


@pytest.fixture
def yard(game):
    blocks(((143, 155, 176), (8, 12, 56, 60))).save(game.root / "crate.png")
    return game


def test_it_makes_a_sheet_to_choose_and_a_page_to_look_at(yard):
    yard.run("damage crate.png --name crate/damaged")
    assert yard.drafts() == ["crate/damaged-s1-sheet.webp", "crate/damaged-s1-stages.png", "crate/prompts.jsonl"]
    assert pixels(yard.draft_folder("crate") / "damaged-s1-sheet.webp").shape == (64, 9 * 64, 4)
    assert yard.states() == {"crate/damaged": "draft"}
    assert "only to look at" in yard.refuses("publish .assetcraft/drafts/crate/damaged-s1-stages.png")


def test_once_published_code_gets_its_stages_and_spots(yard):
    yard.run("damage crate.png --name crate/damaged --marks --seed 3")
    assert "published/crate/damaged.webp" in yard.run("publish crate/damaged"), "it stays the kind of file it was made as"
    yard.run("export crate/damaged --to art/crate.webp")
    asset = json.loads(yard.run("show crate/damaged --json --published"))[0]
    file = asset["files"][0]
    assert file["file"] == "art/crate.webp"
    assert (file["sheet"]["width"], file["sheet"]["height"], len(file["sheet"]["frames"])) == (64, 64, 9)
    assert file["damage"]["stages"][0] == 0 and len(file["damage"]["stages"]) == 9
    assert {"x", "y", "at"} == set(file["damage"]["spots"][0])
    assert not yard.drafts(), "the page to look at goes too"


def test_what_git_has_makes_the_same_sheet_again(yard, tmp_path):
    yard.run("damage crate.png --name crate/damaged --cracks '#ffffff,#2f7fd0' --seed 2")
    yard.run("publish crate/damaged --to art/crate.webp")
    yard.commit()
    there = yard.elsewhere(tmp_path / "elsewhere")
    (there.root / "crate.png").unlink()  # its sprite is kept with it
    there.run("damage .assetcraft/sources/crate/picture/damaged/crate.png --name crate/damaged --cracks '#ffffff,#2f7fd0' --seed 2")
    there.run("publish crate/damaged")
    assert not there.changes("art", ".assetcraft/published")


@pytest.mark.parametrize("line, says", [
    ("damage crate.png --name crate/damaged --glow red", "isn't two colors"),
    ("damage nothing.png --name crate/damaged", "isn't a picture"),
    ("damage small.png --name crate/damaged", "too small"),
    ("damage soft.png --name crate/damaged", "half clear"),
])
def test_what_it_cant_damage_it_refuses(yard, line, says):
    blocks(((143, 155, 176), (0, 0, 8, 8)), size=(16, 16)).save(yard.root / "small.png")
    Image.new("RGBA", (64, 64), "#8f9bb080").save(yard.root / "soft.png")
    assert says in " ".join(yard.refuses(line).replace("│", " ").split())
    assert not yard.drafts()
