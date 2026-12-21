"""One version goes in the game, and drafts are thrown away. What's made with effects is in e2e/."""
import pytest
from games import ROBOT, slides


@pytest.fixture
def growls(game):
    for seed in (1, 2):
        game.made("troll", f"growl-s{seed}.mp3", b"growl %d" % seed, kind="sfx", what="growl", text="a growl", seed=seed)
    return game


def test_publishing_one_deletes_the_others(growls):
    growls.run("publish .assetcraft/drafts/troll/growl-s2.mp3 --to art/growl.mp3")
    assert growls.read("art/growl.mp3") == growls.read(".assetcraft/published/troll/growl.mp3") == "growl 2"
    assert not growls.drafts() and growls.states() == {"troll/growl": "published"}


def test_an_object_without_a_doc_gets_one(growls):
    growls.run("publish .assetcraft/drafts/troll/growl-s2.mp3 --to art/growl.mp3")
    assert "id: growl\n    type: sfx\n" in growls.read(".assetcraft/objects/troll.md")


def test_under_another_name_the_others_stay(growls):
    growls.run("publish .assetcraft/drafts/troll/growl-s2.mp3 --as growl-low --to art/growl.mp3")
    assert growls.drafts() == ["troll/growl-s1.mp3", "troll/prompts.jsonl"], "the other is still there to choose from"
    assert growls.states() == {"troll/growl": "draft", "troll/growl-low": "published"}


def test_git_leaves_the_drafts_out_and_keeps_what_a_published_one_is_made_from(growls):
    ROBOT.save(growls.root / "robot.png")
    growls.run("ui button robot.png --name troll/button --whole")
    assert growls.changes(".assetcraft") == ["?? .assetcraft/.gitignore"]
    growls.run("publish .assetcraft/drafts/troll/growl-s2.mp3 --to art/growl.mp3")
    assert growls.files("published") == ["troll/growl.mp3"] and growls.files("sources") == ["troll/sfx/growl/source.json"]
    assert len([line for line in growls.changes(".assetcraft") if "/published/" in line or "/sources/" in line]) == 2


@pytest.mark.parametrize("line, says", [
    ("publish troll/growl --to art/growl.mp3", "There are 2 versions"),
    ("publish troll/roar --to art/roar.mp3", "There's no troll/roar"),
    ("publish .assetcraft/drafts/troll/growl-s1.mp3 --to ../growl.mp3", "isn't a place in the project's repository"),
    ("publish .assetcraft/drafts/troll/growl-s1.mp3 --to art/growl.webp", "has to be a .mp3 file"),
])
def test_what_is_not_clear_is_refused_and_nothing_goes(growls, line, says):
    assert says in growls.refuses(line)
    assert len(growls.drafts()) == 3 and not (growls.root / "art").exists() and not growls.files("published")


def test_a_file_that_git_does_not_have_is_never_written_over(growls):
    growls.write("art/mine.mp3", "mine")
    growls.refuses("publish .assetcraft/drafts/troll/growl-s1.mp3 --to art/mine.mp3")
    assert growls.read("art/mine.mp3") == "mine" and not growls.files("published")


def test_clean_only_says_what_would_go_until_yes(growls):
    assert "Nothing was deleted" in growls.run("clean troll/growl")
    assert len(growls.drafts()) == 3
    assert "never published, so gone for good: sfx growl" in growls.run("clean troll/growl --yes")
    assert not growls.drafts()


def test_clean_of_one_object_leaves_everything_else(game):
    game.made("shop", "theme.mp3", b"theme", kind="music", what="theme")
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    ROBOT.save(game.root / "robot.png")
    game.write("art/stays.txt", "art")
    game.draft_folder("robot").mkdir()
    # Links that the user put among the drafts go, and never what they're to.
    (game.draft_folder("robot") / "linked.png").symlink_to(game.root / "robot.png")
    (game.draft_folder("robot") / "linked").symlink_to(game.root / "art")
    game.run("clean robot --yes")
    assert not game.draft_folder("robot").exists() and not (game.data / "takes" / "game" / "robot").exists()
    assert game.drafts() == ["shop/prompts.jsonl", "shop/theme.mp3"]
    assert (game.root / "robot.png").stat().st_size and game.read("art/stays.txt") == "art"


def test_one_version_is_thrown_away_and_the_others_stay(growls):
    file = ".assetcraft/drafts/troll/growl-s1.mp3"
    assert "still to choose from: troll/growl-s2.mp3" in growls.run(f"clean {file}") and len(growls.drafts()) == 3
    growls.run(f"clean {file} --yes")
    assert growls.drafts() == ["troll/growl-s2.mp3", "troll/prompts.jsonl"]
    growls.run("clean .assetcraft/drafts/troll/growl-s2.mp3 --yes")
    assert not growls.drafts()
    growls.write("art/mine.mp3", "mine")
    growls.refuses("clean art/mine.mp3 --yes")
    assert growls.read("art/mine.mp3") == "mine"


TROLL = """---
assetcraft: object
id: troll
name: Troll
description: It growls.
assets:
  - {id: club, type: animation}
  - {id: thud, type: sfx, with: object:troll#club}
  - {id: growl, type: sfx}
states:
  - id: clubbing
    pieces:
      - {shows: object:troll#club}
      - {shows: object:troll#thud}
---
"""


@pytest.fixture
def troll(growls):
    """It has two growls to choose from, and one of everything else. A sketch isn't in its doc."""
    growls.write(".assetcraft/objects/troll.md", TROLL)
    growls.made("troll", "thud.mp3", b"thud", kind="sfx", what="thud")
    ROBOT.save(growls.root / "sketch.png")
    growls.made("troll", "sketch.png", (growls.root / "sketch.png").read_bytes(), kind="image", what="sketch")
    growls.take("troll/club", slides(ROBOT, 4, right=2))
    growls.run("animate retime troll/club --speed 1")
    return growls


def test_all_that_is_ready_is_published_and_the_rest_is_left(troll):
    said = troll.run("publish troll --ready")
    assert "still to choose from: troll/growl, 2 versions" in said and "so left as they are: troll/sketch" in said
    assert troll.states() == {"troll/club": "published", "troll/thud": "published", "troll/growl": "draft", "troll/sketch": "draft"}
    assert "nothing to publish without choosing first" in troll.run("publish troll --ready")


def test_what_its_states_use_of_another_object_is_published_with_it(troll):
    troll.write(".assetcraft/objects/hits.md", "---\nassetcraft: object\nid: hits\nname: Hits\ndescription: For all\nassets:\n"
                                               "  - {id: clang, type: sfx}\n  - {id: splash, type: sfx}\n---\n")
    for name in ("clang", "splash"):
        troll.made("hits", f"{name}.mp3", name.encode(), kind="sfx", what=name)
    troll.replace(".assetcraft/objects/troll.md", "object:troll#thud}\n---", "object:troll#thud}\n      - {shows: object:hits#clang}\n---")
    troll.run("publish troll --ready")
    assert (troll.states()["hits/clang"], troll.states()["hits/splash"]) == ("published", "draft")


def test_only_what_a_state_has_is_published_with_it(troll):
    troll.run("publish object:troll#clubbing --ready")
    assert troll.files("published") == ["troll/club.webp", "troll/thud.mp3"]
    assert "There's no state troll/growl" in troll.refuses("publish troll/growl --ready")


def test_all_that_is_in_a_scene_is_published_with_it(troll):
    troll.write(".assetcraft/objects/hits.md", "---\nassetcraft: object\nid: hits\nname: Hits\ndescription: For all\nassets:\n"
                                               "  - {id: clang, type: sfx}\n  - {id: splash, type: sfx}\n---\n")
    for name in ("clang", "splash"):
        troll.made("hits", f"{name}.mp3", name.encode(), kind="sfx", what=name)
    troll.write(".assetcraft/scenes/fight.md", "---\nassetcraft: scene\nid: fight\nname: Fight\ndescription: It clubs.\nsize: [200, 100]\n"
                                               "objects: [{shows: object:troll, at: [90, 90]}]\n"
                                               "script:\n  - troll: {play: clubbing}\n    add:\n"
                                               "      - {shows: object:hits#clang}\n      - {shows: object:troll#growl}\n---\n")
    assert "still to choose from: troll/growl, 2 versions" in troll.run("publish scene:fight --ready")
    assert troll.files("published") == ["hits/clang.mp3", "troll/club.webp", "troll/thud.mp3"]
    assert "There's no scene:duel" in troll.refuses("publish scene:duel --ready")


def test_the_sounds_of_a_scene_without_a_script_are_published_too(troll):
    troll.write(".assetcraft/scenes/still.md", "---\nassetcraft: scene\nid: still\nname: Still\ndescription: It stands.\nsize: [200, 100]\n"
                                               "objects: [{shows: object:troll#clubbing, at: [90, 90]}]\n---\n")
    troll.run("publish scene:still --ready")
    assert troll.files("published") == ["troll/club.webp", "troll/thud.mp3"]


@pytest.mark.parametrize("what", ["troll", "troll/clubbing", "scene:still"])
def test_a_spot_that_something_follows_is_published_with_it(troll, what):
    troll.run("overlay troll/hand --point 33,49")
    troll.made("troll", "spark.png", (troll.root / "sketch.png").read_bytes(), kind="image", what="spark")
    troll.replace(".assetcraft/objects/troll.md", "object:troll#thud}\n---", "object:troll#thud}\n      - {shows: object:troll#spark, follows: hand}\n---")
    troll.write(".assetcraft/scenes/still.md", "---\nassetcraft: scene\nid: still\nname: Still\ndescription: It stands.\nsize: [200, 100]\n"
                                               "objects: [{shows: object:troll#clubbing, at: [90, 90]}]\n---\n")
    troll.run(f"publish {what} --ready")
    assert troll.files("published") == ["troll/club.webp", "troll/hand.json", "troll/spark.png", "troll/thud.mp3"]


def test_what_is_added_to_a_scene_can_follow_a_spot(troll):
    troll.run("overlay troll/hand --point 33,49")
    troll.write(".assetcraft/scenes/fight.md", "---\nassetcraft: scene\nid: fight\nname: Fight\ndescription: It clubs.\nsize: [200, 100]\n"
                                               "objects: [{shows: object:troll#club, at: [90, 90]}]\n"
                                               "script:\n  - troll: {play: club}\n    add: {shows: object:troll#sketch, follows: troll.hand, ms: 100}\n---\n")
    troll.run("publish scene:fight --ready")
    assert troll.files("published") == ["troll/club.webp", "troll/hand.json", "troll/sketch.png"]


def test_an_asset_is_deleted_with_all_there_is_of_it(troll):
    troll.replace(".assetcraft/objects/troll.md", "      - {shows: object:troll#thud}\n", "")
    troll.run("publish troll/thud --to art/thud.mp3")
    assert "GIT DOESN'T HAVE" in troll.run("delete troll/thud") and troll.files("published") == ["troll/thud.mp3"]
    troll.commit()
    said = troll.run("delete troll/thud")
    assert "GIT DOESN'T HAVE" not in said and "Nothing was deleted" in said and troll.files("published") == ["troll/thud.mp3"]
    troll.run("delete troll/thud --yes")
    assert not troll.files("published") and not troll.files("sources") and not (troll.root / "art/thud.mp3").exists()
    assert "thud" not in troll.states() and "id: thud" not in troll.read(".assetcraft/objects/troll.md")
    assert "nothing wrong" in troll.run("validate")


def test_one_that_is_used_is_not_deleted_and_neither_is_a_copy_that_was_changed(troll):
    assert "troll/club is used by object:troll#clubbing" in troll.refuses("delete troll/club --yes")
    troll.write(".assetcraft/objects/troll.md", TROLL.split("states:")[0] + "---\n")
    troll.run("publish troll/club --to art/club.webp")
    troll.write("art/club.webp", "mine")
    assert "that's for you to delete" in troll.run("delete troll/club --yes")
    assert troll.read("art/club.webp") == "mine" and "troll/club" not in troll.states()
    assert "{id: thud, type: sfx}" in troll.read(".assetcraft/objects/troll.md"), "it doesn't go with what's gone anymore"
