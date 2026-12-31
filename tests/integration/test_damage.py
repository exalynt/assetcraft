"""Damage for a still sprite, from its command to what code gets of it."""
import json

import pytest
from games import blocks, pixels


@pytest.fixture
def yard(game):
    blocks(((143, 155, 176), (8, 12, 56, 60))).save(game.root / "crate.png")
    return game


# docqet:verifies capability:break-picture-in-stages rule:changed-picture-is-another-version
def test_it_makes_a_sheet_to_choose_and_a_page_to_look_at(yard):
    yard.run("damage crate.png --name crate/damaged")
    assert yard.drafts() == ["crate/damaged-s1-sheet.webp", "crate/damaged-s1-stages.png", "crate/prompts.jsonl"]
    assert pixels(yard.draft_folder("crate") / "damaged-s1-sheet.webp").shape == (64, 9 * 64, 4)
    assert yard.states() == {"crate/damaged": "draft"}
    yard.refuses("publish .assetcraft/drafts/crate/damaged-s1-stages.png")
    first = (yard.draft_folder("crate") / "damaged-s1-sheet.webp").read_bytes()
    yard.run("damage crate.png --name crate/damaged --marks")
    assert (yard.draft_folder("crate") / "damaged-s1-sheet.webp").read_bytes() == first
    assert "crate/damaged-s1-2-sheet.webp" in yard.drafts(), "broken in another way, it's another version"


def test_once_published_code_gets_its_stages_and_spots(yard):
    yard.run("damage crate.png --name crate/damaged --marks --seed 3")
    yard.run("publish crate/damaged")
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
    there.run(f"damage {there.source('crate/damaged', 'picture', 'crate.png')} --name crate/damaged --cracks '#ffffff,#2f7fd0' --seed 2")
    there.run("publish crate/damaged")
    assert not there.changes("art", ".assetcraft/published") and "crate.png" in there.record("crate/damaged", "picture")["files"], "under its own name"
