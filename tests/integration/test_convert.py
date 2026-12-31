"""A project whose assets were published by an assetcraft from before 0.4.0, with a folder for each."""
import json

import pytest

from assetcraft.shared.files import digest

SOURCES = ".assetcraft/sources/troll"


@pytest.fixture
def old(game):
    game.run("init Trolls")
    for what in ("roar", "growl"):
        finished = game.write(f".assetcraft/published/troll/{what}.mp3", what)
        clip = game.write(f"{SOURCES}/sfx/{what}/clip.mp3", "the clip")
        game.write(f"art/{what}.mp3", what)
        game.write(f"{SOURCES}/sfx/{what}/source.json", json.dumps({
            "name": f"troll/{what}", "kind": "sfx", "finished": {f".assetcraft/published/troll/{what}.mp3": digest(finished)}, "file": f"{what}-s1.mp3",
            "recipe": [{"kind": "sfx", "what": what, "file": f"{what}-s1.mp3", "text": f"a {what}", "from": ["clip.mp3"]}],
            "files": {"clip.mp3": {"sha1": digest(clip)}}, "to": f"art/{what}.mp3", "exported": {f"art/{what}.mp3": digest(finished)}}))
    return game


def test_it_is_only_done_when_asked_and_once_git_has_the_old_one(old):
    old.refuses("list")
    old.refuses("convert --yes")
    old.commit()
    old.refuses("list")
    old.run("convert")
    assert not old.changes() and len(old.files("sources")) == 4
    old.run("convert --yes")
    assert len(old.files("sources")) == 2 and "troll/sources.jsonl" in old.files("sources")
    assert not old.changes("art", ".assetcraft/published")
    assert old.states() == {"troll/growl": "published", "troll/roar": "published"}
    assert old.read(old.source("troll/roar", "sfx", "clip.mp3")) == "the clip"


def test_what_is_exported_is_still_known_as_assetcrafts_own(old):
    old.commit()
    old.run("convert --yes")
    old.made("troll", "roar-s2.mp3", b"louder", kind="sfx", what="roar", text="a roar")
    old.run("publish troll/roar")
    assert old.read("art/roar.mp3") == "louder"
