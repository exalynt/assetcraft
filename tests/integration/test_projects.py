"""Which project a command is for, and what each keeps to itself on this computer."""
import shutil

import pytest
from games import ROBOT, Game, slides


@pytest.fixture
def two(game):
    """A repository with two games in it, each in a folder of its own, and one of them not in git yet."""
    for name in ("swamp", "space"):
        (game.root / "games" / name / "src").mkdir(parents=True)
        within(game, f"games/{name}").run("init --here")
        game.git("add", "-A") if name == "swamp" else None
    return game


def within(game, folder):
    return Game(game.root / folder, game.home, game.command, **game.more)


def test_outside_of_its_projects_a_repository_says_where_they_are(two):
    (two.root / "docs").mkdir()
    for place in (two, within(two, "games"), within(two, "docs")):
        for line in ("list", "init", "clean"):
            said = place.refuses(line)
            assert "games/space" in said and "games/swamp" in said and "init --here" in said
    assert not (two.root / ".assetcraft").exists() and not (two.root / "docs" / ".assetcraft").exists()


def test_inside_a_project_it_is_that_one(two):
    assert "Swamp has no objects yet" in within(two, "games/swamp/src").run("list")


def test_another_project_is_started_where_it_is_asked_for(two):
    (two.root / "games" / "desert").mkdir()
    assert "its project file: .assetcraft/project.md" in within(two, "games/desert").run("init --here")
    assert "name: Desert" in two.read("games/desert/.assetcraft/project.md")


def test_a_repository_with_no_project_is_one(game):
    (game.root / "src").mkdir()
    within(game, "src").run("init")
    assert (game.root / ".assetcraft" / "project.md").is_file() and not (game.root / "src" / ".assetcraft").exists()


@pytest.fixture
def sliding(game):
    game.take("robot/slide", slides(ROBOT, 4, right=2))
    game.run("animate retime robot/slide --speed 1")
    game.commit()
    return game


def test_two_copies_of_a_repository_keep_their_clips_apart(sliding, tmp_path):
    other = Game(sliding.elsewhere(tmp_path / "other").root, sliding.home, sliding.command)
    assert sliding.states() == {"robot/slide": "draft"} and other.states() == {}
    other.take("robot/slide", slides(ROBOT, 6, right=1))
    other.run("clean robot --yes")
    assert other.states() == {} and sliding.states() == {"robot/slide": "draft"}


def test_a_folder_that_is_moved_and_renamed_keeps_its_clips(sliding, tmp_path):
    moved = Game(shutil.move(sliding.root, tmp_path / "renamed"), sliding.home, sliding.command)
    assert moved.states() == {"robot/slide": "draft"}


def test_drafts_from_when_only_the_name_of_the_folder_counted_keep_their_clips(sliding):
    sliding.made("robot", "boing.mp3", b"boing", kind="sfx", what="boing")
    shutil.move(sliding.kept_here("takes"), sliding.data / "takes" / "game")
    (sliding.root / ".assetcraft" / "drafts" / ".name-here").unlink()
    assert sliding.states() == {"robot/slide": "draft", "robot/boing": "draft"}
    sliding.run("clean robot/boing --yes")
    assert sliding.states() == {"robot/slide": "draft"}, "also once nothing else says that they're from before"
