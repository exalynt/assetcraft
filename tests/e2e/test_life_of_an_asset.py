"""From drafts to published, and on to newer ones, with nothing but what git has."""
import io

import numpy as np
import pytest
from games import ROBOT, blocks, slides
from PIL import Image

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
        game.take("robot/slide", slides(ROBOT, 6, right=seed), sprite=game.draft_folder("robot") / "robot.png", number=seed, plan=[[i, 3] for i in range(5)])
    blocks(((200, 30, 30), (0, 0, 8, 6)), size=(8, 6)).save(game.root / "hat.png")
    game.run("pixelate .assetcraft/drafts/robot/idea-s1.png -o .assetcraft/drafts/robot/robot.png --size 64 --transparent auto")
    game.run("animate retime robot/slide --take 2")
    game.run("overlay robot/hat --attach hat.png --at 28,26")
    game.run("effect preview spawn/dissolve-burn --on robot/slide@0 --name robot/burn --fps 12")
    game.write(".assetcraft/drafts/robot/drops.yaml",
               "{name: robot/drops, things: [{animation: robot/slide}, {sprite: robot.png, throw: {to: 60, high: 10}, lands: impacts/blunt-hit}]}\n")
    game.run("sequence .assetcraft/drafts/robot/drops.yaml")
    return game


@pytest.fixture(scope="module")
def published(drafts, tmp_path_factory):
    """All six published and committed."""
    game = drafts.copy(tmp_path_factory.mktemp("published"))
    game.run("publish .assetcraft/drafts/robot/robot.png --to art/robot.webp")
    game.run("publish robot/slide --kind animation --to art/slide.webp")
    game.run("publish robot/drops --to art/drops.webp")
    game.run("publish robot/hat --to art/hat.webp")
    game.run("publish .assetcraft/drafts/robot/burn.webp --to art/burn.webp")
    game.run("publish .assetcraft/drafts/robot/slide-s2.mp3 --as slide-sound --to art/slide.mp3")
    game.run("clean robot/slide --yes")  # the other sound
    game.commit()
    return game


@pytest.fixture
def elsewhere(published, tmp_path):
    return published.elsewhere(tmp_path)


def test_what_another_draft_is_made_from_stays_until_that_is_done(drafts, tmp_path):
    game = drafts.copy(tmp_path)
    sprite, idea = game.draft_folder("robot") / "robot.png", game.draft_folder("robot") / "idea-s1.png"
    game.run("publish .assetcraft/drafts/robot/robot.png --to art/robot.webp")
    assert sprite.exists() and game.states()["robot/robot"] == "published"
    assert not idea.exists() and (game.kept_here("originals") / "robot/robot/idea-s1.png").exists(), "too large for git, so it's kept here"
    game.run("publish robot/slide --kind animation --to art/slide.webp")
    assert sprite.exists() and not (game.kept_here("takes") / "robot/slide").exists()
    game.run("publish robot/drops --to art/drops.webp")
    assert not sprite.exists(), "the sequence was the last that needed it"


def test_published_only_what_they_are_made_from_is_left(published):
    assert published.states() == dict.fromkeys(SIX, "published")
    assert not published.drafts()
    assert published.files("published") == [f"robot/{n}" for n in ("burn.webp", "drops.webp", "robot.webp", "slide-hat.webp", "slide-sound.mp3", "slide.webp")]
    kept = [p for p in (published.root / ".assetcraft").rglob("*") if p.is_file()]
    assert sum(p.stat().st_size for p in kept if "sources" in p.parts) < 200_000
    assert not [p for p in kept if str(published.home.parent).encode() in p.read_bytes()], "no path of this computer"


# docqet:verifies rule:drafts-change-nothing-published
def test_worked_on_it_has_a_newer_draft_and_nothing_else_does(elsewhere):
    elsewhere.run("animate retime robot/slide --speed 1")
    assert elsewhere.states() == dict.fromkeys(SIX, "published")
    said = elsewhere.run("list --status draft")
    assert "slide" in said and "burn" not in said
    assert not elsewhere.changes(), "a draft is only on this computer"
    elsewhere.run("clean robot/slide --yes")
    assert not elsewhere.changes() and "slide" not in elsewhere.run("list --status draft")


# docqet:verifies rule:published-asset-can-be-remade
def test_published_as_it_is_it_is_the_same_one(elsewhere):
    elsewhere.run("animate retime robot/slide --speed 1")
    elsewhere.run("publish robot/slide")
    elsewhere.run("sequence robot/drops")
    assert (elsewhere.draft_folder("robot") / "drops/robot.png").exists() and not elsewhere.changes()
    elsewhere.run("publish robot/drops")
    elsewhere.run("overlay robot/hat --at 28,26")
    elsewhere.run("publish robot/hat")
    assert not elsewhere.changes()


def test_a_changed_animation_needs_its_overlays_again(elsewhere):
    elsewhere.run("animate retime robot/slide --drop 2")
    elsewhere.run("publish robot/slide")
    elsewhere.run("overlay robot")
    elsewhere.run("publish robot/hat")
    assert sorted(line[3:] for line in elsewhere.changes("art")) == ["art/hat.webp", "art/slide.webp"]
