"""From drafts to accepted, and back to a draft, with nothing but what git has."""
import io
import re

import numpy as np
import pytest
from games import ROBOT, blocks, slides
from PIL import Image

from assetcraft.shared.files import KINDS

SIX = {"robot/robot", "robot/slide", "robot/drops", "robot/hat", "robot/burn", "robot/slide-sound"}


@pytest.fixture(scope="module")
def drafts(new_game):
    """A sprite drawn from a large picture, an animation with two takes, an overlay, an effect, a sequence and two versions of a sound."""
    game = new_game("drafts")
    idea = np.zeros((300, 300, 4), "uint8")
    idea[40:260, 60:240] = np.dstack([np.random.default_rng(1).integers(0, 255, (220, 180, 3)), np.full((220, 180), 255)])
    blob = io.BytesIO()
    Image.fromarray(idea).save(blob, "png")
    game.made("robot", "idea-s1.png", blob.getvalue(), kind="image", what="idea", prompt="a robot", seed=1, refs=[])
    for seed in (1, 2):
        game.made("robot", f"slide-s{seed}.mp3", b"sound %d" % seed, kind="sfx", what="slide", text="whoosh", seed=seed)
        game.take("robot/slide", slides(ROBOT, 6, right=seed), sprite=game.assets("robot") / "robot.png", number=seed, plan=[[i, 3] for i in range(5)])
    blocks(((200, 30, 30), (0, 0, 8, 6)), size=(8, 6)).save(game.root / "hat.png")
    game.run("pixelate .assetcraft/assets/robot/idea-s1.png -o .assetcraft/assets/robot/robot.png --size 64 --transparent auto")
    game.run("animate retime robot/slide --take 2")
    game.run("overlay robot/hat --attach hat.png --at 28,26")
    game.run("effect preview spawn/dissolve-burn --on robot/slide@0 --name robot/burn --fps 12")
    game.write(".assetcraft/assets/robot/drops.yaml",
               "{name: robot/drops, things: [{animation: robot/slide}, {sprite: robot.png, throw: {to: 60, high: 10}, lands: impacts/blunt-hit}]}\n")
    game.run("sequence .assetcraft/assets/robot/drops.yaml")
    return game


@pytest.fixture(scope="module")
def accepted(drafts, tmp_path_factory):
    """All six accepted and committed."""
    game = drafts.copy(tmp_path_factory.mktemp("accepted"))
    game.run("accept .assetcraft/assets/robot/robot.png --to art/robot.webp")
    game.run("accept robot/slide --kind animation --to art/slide.webp")
    game.run("accept robot/drops --to art/drops.webp")
    game.run("accept robot/hat --to art/hat.webp")
    game.run("accept .assetcraft/assets/robot/burn.webp --to art/burn.webp")
    game.run("accept .assetcraft/assets/robot/slide-s2.mp3 --as slide-sound --to art/slide.mp3")
    game.run("clean robot/slide --yes")  # the other sound
    game.commit()
    return game


@pytest.fixture
def elsewhere(accepted, tmp_path):
    return accepted.elsewhere(tmp_path)


def test_two_kinds_with_one_name_have_to_be_told_apart(drafts, tmp_path):
    game = drafts.copy(tmp_path)
    assert "Say which with --kind" in game.refuses("accept robot/slide --to art/slide.webp")
    assert "There are 2 versions" in game.refuses("accept robot/slide --kind sfx --to art/slide.mp3")


def test_what_another_draft_is_made_from_stays_until_that_is_done(drafts, tmp_path):
    game = drafts.copy(tmp_path)
    sprite, idea = game.assets("robot") / "robot.png", game.assets("robot") / "idea-s1.png"
    assert re.search("still here.*robot/robot.png", game.run("accept .assetcraft/assets/robot/robot.png --to art/robot.webp"))
    assert sprite.exists() and game.states()["robot/robot"] == "accepted"
    assert not idea.exists() and (game.data / "originals/game/robot/robot/idea-s1.png").exists(), "too large for git, so it's kept here"
    game.run("accept robot/slide --kind animation --to art/slide.webp")
    assert sprite.exists() and not (game.data / "takes/game/robot/slide").exists()
    game.run("accept robot/drops --to art/drops.webp")
    assert not sprite.exists(), "the sequence was the last that needed it"


def test_accepted_only_what_they_are_made_from_is_left(accepted):
    assert accepted.states() == dict.fromkeys(SIX, "accepted")
    assert not accepted.drafts() and {p.name for p in accepted.assets("robot").iterdir()} <= set(KINDS)
    kept = [p for p in (accepted.root / ".assetcraft").rglob("*") if p.is_file()]
    assert sum(p.stat().st_size for p in kept) < 200_000
    assert not [p for p in kept if str(accepted.home.parent).encode() in p.read_bytes()], "no path of this computer"


def test_looking_at_one_changes_nothing(elsewhere):
    assert "a robot" in elsewhere.run("show robot/robot")
    elsewhere.run("list")
    assert not elsewhere.changes()


def test_worked_on_it_is_a_draft_again_and_nothing_else_is(elsewhere):
    elsewhere.run("animate retime robot/slide --speed 1")
    assert elsewhere.states() == dict.fromkeys(SIX, "accepted") | {"robot/slide": "draft"}
    assert re.search("^  slide +animation +draft +art/slide.webp, being worked on", elsewhere.run("list --status draft"), re.M)
    assert re.search("id: slide\n.*\n +status: draft", elsewhere.read(".assetcraft/objects/robot.md"))
    assert "no overlays to make again" in elsewhere.run("overlay robot")


def test_thrown_away_it_is_the_accepted_one_again(elsewhere):
    elsewhere.run("animate retime robot/slide --speed 1")
    elsewhere.run("clean robot/slide --yes")
    assert not elsewhere.changes()


def test_accepted_as_it_is_it_is_the_same_one(elsewhere):
    elsewhere.run("animate retime robot/slide --speed 1")
    elsewhere.run("accept robot/slide")
    elsewhere.run("sequence robot/drops")
    assert (elsewhere.assets("robot") / "drops/robot.png").exists() and not elsewhere.changes(".assetcraft/assets")
    elsewhere.run("accept robot/drops")
    elsewhere.run("overlay robot/hat --at 28,26")
    elsewhere.run("accept robot/hat")
    assert not elsewhere.changes()


def test_a_changed_animation_needs_its_overlays_again(elsewhere):
    assert "its overlays are for the animation as it was" in elsewhere.run("animate retime robot/slide --drop 2")
    elsewhere.run("accept robot/slide")
    elsewhere.run("overlay robot")
    elsewhere.run("accept robot/hat")
    assert sorted(line[3:] for line in elsewhere.changes("art")) == ["art/hat.webp", "art/slide.webp"]
