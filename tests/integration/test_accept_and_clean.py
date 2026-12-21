"""One version goes in the game, and drafts are thrown away. What's made with effects is in e2e/."""
import pytest
from games import ROBOT, slides


@pytest.fixture
def growls(game):
    for seed in (1, 2):
        game.made("troll", f"growl-s{seed}.mp3", b"growl %d" % seed, kind="sfx", what="growl", text="a growl", seed=seed)
    return game


def test_accepting_one_deletes_the_others(growls):
    growls.run("accept .assetcraft/assets/troll/growl-s2.mp3 --to art/growl.mp3")
    assert growls.read("art/growl.mp3") == "growl 2"
    assert not growls.drafts() and growls.states() == {"troll/growl": "accepted"}


def test_an_object_without_a_doc_gets_one(growls):
    growls.run("accept .assetcraft/assets/troll/growl-s2.mp3 --to art/growl.mp3")
    assert "id: growl\n    type: sfx\n    status: accepted" in growls.read(".assetcraft/objects/troll.md")


def test_under_another_name_the_others_stay(growls):
    growls.run("accept .assetcraft/assets/troll/growl-s2.mp3 --as growl-low --to art/growl.mp3")
    assert growls.drafts() == ["troll/growl-s1.mp3", "troll/prompts.jsonl"], "the other is still there to choose from"
    assert growls.states() == {"troll/growl": "draft", "troll/growl-low": "accepted"}


def test_git_leaves_the_drafts_out_and_keeps_what_an_accepted_one_is_made_from(growls):
    ROBOT.save(growls.root / "robot.png")
    growls.run("ui button robot.png --name troll/button --whole")
    assert growls.changes(".assetcraft/assets") == []
    growls.run("accept .assetcraft/assets/troll/growl-s2.mp3 --to art/growl.mp3")
    assert growls.changes(".assetcraft/assets") == ["?? .assetcraft/assets/troll/sfx/growl/source.json"]


@pytest.mark.parametrize("line, says", [
    ("accept troll/growl --to art/growl.mp3", "There are 2 versions"),
    ("accept troll/roar --to art/roar.mp3", "There's no troll/roar"),
    ("accept .assetcraft/assets/troll/growl-s1.mp3", "Say where the project loads it from"),
    ("accept .assetcraft/assets/troll/growl-s1.mp3 --to ../growl.mp3", "isn't a place in the project"),
    ("accept .assetcraft/assets/troll/growl-s1.mp3 --to art/growl.webp", "has to be a .mp3 file"),
])
def test_what_is_not_clear_is_refused_and_nothing_goes(growls, line, says):
    assert says in growls.refuses(line)
    assert len(growls.drafts()) == 3 and not (growls.root / "art").exists()


def test_a_file_that_git_does_not_have_is_never_written_over(growls):
    growls.write("art/mine.mp3", "mine")
    growls.refuses("accept .assetcraft/assets/troll/growl-s1.mp3 --to art/mine.mp3")
    assert growls.read("art/mine.mp3") == "mine"


def test_clean_only_says_what_would_go_until_yes(growls):
    assert "Nothing was deleted" in growls.run("clean troll/growl")
    assert len(growls.drafts()) == 3
    assert "never accepted, so gone for good: sfx growl" in growls.run("clean troll/growl --yes")
    assert not growls.drafts()


def test_clean_of_one_object_leaves_everything_else(game):
    game.made("shop", "theme.mp3", b"theme", kind="music", what="theme")
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    ROBOT.save(game.root / "robot.png")
    game.write("art/stays.txt", "art")
    game.assets("robot").mkdir()
    # Links that the user put among the drafts go, and never what they're to.
    (game.assets("robot") / "linked.png").symlink_to(game.root / "robot.png")
    (game.assets("robot") / "linked").symlink_to(game.root / "art")
    game.run("clean robot --yes")
    assert not game.assets("robot").exists() and not (game.data / "takes" / "game" / "robot").exists()
    assert game.drafts() == ["shop/prompts.jsonl", "shop/theme.mp3"]
    assert (game.root / "robot.png").stat().st_size and game.read("art/stays.txt") == "art"
