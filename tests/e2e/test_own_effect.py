"""An effect of the game's own: written, put on an animation and in a sequence, published, and changed again later."""
import shutil

import pytest
from games import blocks, same, slides

CODE = ".assetcraft/drafts/slime/burst.js"


class TestWritingOne:
    def test_it_is_started_once_and_listed(self, game):
        game.run("effect new slime/burst")
        game.refuses("effect new slime/burst")
        assert "own: slime/burst.js" in game.run("effect list burst")

    def test_one_that_is_wrong_says_where_and_leaves_nothing(self, game):
        game.run("effect new slime/burst")
        game.write(CODE, game.read(CODE) + "nothing here works;\n")
        assert f"{CODE}:" in game.refuses("effect preview slime/burst.js --name slime/burst")
        assert game.drafts() == ["slime/burst.js"]

    def test_it_cannot_see_the_users_variables_or_files(self, game):
        game.run("effect new slime/spy")
        code = ".assetcraft/drafts/slime/spy.js"
        game.write(code, 'import { readFileSync } from "node:fs"; let seen = Object.keys(process.env).length;\n'
                         'try { readFileSync("/etc/hostname"); seen = "a file"; } catch {}\nthrow new Error("it saw " + seen);\n' + game.read(code))
        assert "it saw 0" in game.refuses("effect preview slime/spy.js --name slime/spy")


@pytest.fixture(scope="module")
def made(new_game):
    """The effect, on an animation and in a sequence, and changed after they were made. `picked` is what the first looked like."""
    game = new_game("slime")
    slime = blocks(((90, 200, 80), (20, 40, 44, 60)))
    slime.save(game.root / "slime.png")
    game.take("slime/hop", slides(slime, 6, up=1), sprite="slime.png")
    game.run("effect new slime/burst")
    game.run("effect preview slime/burst.js --name slime/burst --fps 12")
    game.run("animate fx slime/hop slime/burst.js --at 2 --pos 32,60")
    game.write(".assetcraft/drafts/slime/drops.yaml",
               "{name: slime/drops, things: [{sprite: ../../../slime.png, until: 12, throw: {to: 40, high: 8}, lands: slime/burst.js}]}\n")
    game.run("sequence .assetcraft/drafts/slime/drops.yaml")
    game.run("effect sheet slime/burst.js -o picked.webp --fps 12")
    shutil.copy(game.draft_folder("slime") / "hop.webp", game.root / "hop.webp")
    game.replace(CODE, r"burst\(14", "burst(40")
    return game


@pytest.fixture(scope="module")
def published(made, tmp_path_factory):
    """All three published, the changed code thrown away, and committed."""
    game = made.copy(tmp_path_factory.mktemp("published"))
    game.run("sequence .assetcraft/drafts/slime/drops.yaml")
    game.run("publish slime/hop --to art/hop.webp")
    game.run("publish slime/drops --to art/drops.webp")
    game.run("publish .assetcraft/drafts/slime/burst.webp --to art/burst.webp")
    game.run("clean slime --yes")
    game.commit()
    return game


def test_a_scene_from_before_the_code_changed_is_refused(made, tmp_path):
    assert "It has changed since its sheet was made" in made.copy(tmp_path).refuses("publish slime/drops --to art/drops.webp")


def test_the_one_that_was_picked_is_published_and_not_the_changed_one(made, tmp_path):
    game = made.copy(tmp_path)
    game.run("publish .assetcraft/drafts/slime/burst.webp --to art/burst.webp")
    assert same(game.root / "art/burst.webp", game.root / "picked.webp")
    # The changed code is the start of another, so it's still there.
    assert game.states()["slime/burst"] == "published" and (game.root / CODE).exists()
    game.run("effect sheet slime/burst.js -o changed.webp --fps 12")
    assert not same(game.root / "changed.webp", game.root / "picked.webp")


def test_an_animation_keeps_the_code_it_was_made_with(made, tmp_path):
    game = made.copy(tmp_path)
    assert "note: slime/burst.js has changed" in game.run("animate retime slime/hop --speed 1")
    assert same(game.draft_folder("slime") / "hop.webp", game.root / "hop.webp")


def test_nothing_of_this_computer_is_kept(published):
    files = [p for p in published.sources("slime").rglob("*") if p.is_file()]
    assert files and not published.drafts()
    assert not [p for p in files if str(published.home.parent).encode() in p.read_bytes()]
    assert not (published.data / "takes" / "game" / "slime").exists()


def test_with_the_changed_code_thrown_away_the_published_one_is_used(published, tmp_path):
    game = published.copy(tmp_path)
    assert "own: slime/burst.js" in game.run("effect list burst")
    game.run("effect sheet slime/burst.js -o again.webp --fps 12")
    assert same(game.root / "again.webp", game.root / "picked.webp")


def test_each_is_the_same_again_from_what_git_has(published, tmp_path):
    game = published.elsewhere(tmp_path)
    game.run("animate retime slime/hop --speed 1")
    assert same(game.draft_folder("slime") / "hop.webp", game.root / "hop.webp")
    game.run("publish slime/hop")
    game.run("sequence slime/drops")
    game.run("publish slime/drops")
    assert "as it was published" in game.run("effect new slime/burst")
    game.run("effect preview slime/burst.js --name slime/burst --fps 12")
    game.run("publish slime/burst")
    assert not (game.root / CODE).exists()
    assert not game.changes("art", ".assetcraft")


def test_under_another_name_it_is_all_still_the_same(published, tmp_path):
    game = published.copy(tmp_path)
    # A draft of each.
    for line in ("animate retime slime/hop --speed 1", "sequence slime/drops", "effect new slime/burst",
                 "effect preview slime/burst.js --name slime/burst --fps 12"):
        game.run(line)
    game.run("rename object:slime object:blob")
    home = game.root / ".assetcraft"
    assert not [p for p in home.rglob("*") if p.suffix in (".json", ".jsonl", ".yaml") and "slime/" in p.read_text()]
    game.run("animate retime blob/hop --speed 1")
    assert same(game.draft_folder("blob") / "hop.webp", game.root / "hop.webp")
    game.run("publish blob/hop")
    game.run("sequence blob/drops")
    game.run("publish blob/drops")
    game.run("publish blob/burst")
    assert not game.changes("art") and not game.drafts() and not game.sources("slime").exists()
    assert game.files("published") == ["blob/burst.webp", "blob/drops.webp", "blob/hop.webp"]
    assert "own: blob/burst.js" in game.run("effect list burst")
