"""Going on with a published picture where it was left, on a computer that has only what git has."""
import json
import re

import numpy as np
import pytest
from games import Game, pixels
from PIL import Image
from stand_ins import Painter

SPRITE = ".assetcraft/published/robot/robot.png"
EDIT = 'image "make the hand blue" --name robot/robot-edit --ref .assetcraft/drafts/robot/idea-s2.png'
BOX = " --keep-box 380,210,110,100"
LIKE = "pixelate .assetcraft/drafts/robot/robot-edit-s1.png -o .assetcraft/drafts/robot/robot.png --like robot/robot"
HAND = np.s_[66:87, 82:104]  # where the hand is in the sprite


@pytest.fixture(scope="module")
def painter():
    with Painter() as server:
        yield server


@pytest.fixture(scope="module")
def published(painter, tmp_path_factory, command):
    """A robot drawn from words, picked from two, and published."""
    home = tmp_path_factory.mktemp("remake")
    game = Game(home / "game", home / "home", command, COMFYUI_URL=f"http://{painter.address}")
    game.run('image "a robot with a gray hand" --name robot/idea -W 512 -H 512 -n 2')
    game.run("pixelate .assetcraft/drafts/robot/idea-s1.png .assetcraft/drafts/robot/idea-s2.png -o .assetcraft/drafts/robot/robot.png "
             "--size 128 --tall 80 --transparent auto --each")
    game.run("publish .assetcraft/drafts/robot/robot-s2.png")
    game.commit()
    return game


@pytest.fixture
def elsewhere(published, painter, tmp_path):
    """Another computer, with none of the drafts and no large picture."""
    painter.off = 0
    game = published.elsewhere(tmp_path)
    assert not game.drafts() and "idea-s2.png" not in game.files("sources")
    return game


@pytest.fixture
def remade(elsewhere):
    elsewhere.run("remake robot/robot")
    return elsewhere


def changed(game, file=".assetcraft/drafts/robot/robot.png", since=None):
    """Where it's different from the published one."""
    return (pixels(game.root / file) != (pixels(game.root / SPRITE) if since is None else since)).any(-1)


def outside(where):
    where = where.copy()
    where[HAND] = False
    return int(where.sum())


def test_versions_to_choose_from_are_one_asset(published):
    """They were robot-s1 and robot-s2, and publishing one as robot cleared the other away."""
    assert published.states() == {"robot/robot": "published"} and not published.drafts()


class TestTheLargePicture:
    def test_it_comes_back_to_the_byte(self, elsewhere):
        said = elsewhere.run("remake robot/robot")
        assert "the same as it was, to the byte" in said and "--keep-box" in said and "--like robot/robot" in said
        assert elsewhere.states() == {"robot/robot": "published"}, "it's no draft of its own"

    def test_a_second_time_it_is_there(self, remade, painter):
        asked = len(painter.asked)
        assert "it was here" in remade.run("remake robot/robot")
        assert len(painter.asked) == asked and remade.draft_folder("robot").joinpath("idea-s2-2.png").exists() is False

    def test_it_says_when_another_computer_draws_it_differently(self, elsewhere, painter):
        painter.off = 2
        said = elsewhere.run("remake robot/robot")
        assert "not to the byte" in said and re.search(r"\d+ of \d+ pixels are", said)

    def test_another_draft_of_that_name_is_left_alone(self, elsewhere):
        elsewhere.run('image "a blue hand" --name robot/idea -W 512 -H 512 --seed 2')
        before = (elsewhere.draft_folder("robot") / "idea-s2.png").read_bytes()
        assert "idea-s2-2.png" in elsewhere.run("remake robot/robot")
        assert (elsewhere.draft_folder("robot") / "idea-s2.png").read_bytes() == before

    def test_what_is_not_published_is_refused(self, elsewhere):
        assert "isn't published" in elsewhere.refuses("remake robot/hat")


class TestAChange:
    def test_only_what_changed_is_different(self, remade):
        remade.run(EDIT + BOX)
        said = remade.run(LIKE)
        where = changed(remade)
        assert where[HAND].any() and not outside(where), "what's outside is the published one's, to the pixel"
        assert "pixels are different from robot/robot, all from" in said

    def test_a_color_it_did_not_have_is_taken_in(self, remade):
        remade.run(EDIT + BOX)
        file = remade.root / ".assetcraft/drafts/robot/robot.png"
        assert "colors that robot/robot doesn't: #2846e6" in remade.run(LIKE)
        assert pixels(file)[76, 92].tolist() == [0x28, 0x46, 0xE6, 255]

    @pytest.mark.parametrize("more, color", [("--same-colors", None), ("--new-colors '#0000ff'", [0, 0, 255, 255])])
    def test_which_colors_can_be_said(self, remade, more, color):
        remade.run(EDIT + BOX)
        remade.run(f"{LIKE} {more}")
        got = pixels(remade.root / ".assetcraft/drafts/robot/robot.png")[76, 92].tolist()
        assert got == color if color else got in pixels(remade.root / SPRITE).reshape(-1, 4).tolist()

    def test_without_a_box_it_still_stands_in_its_place(self, remade):
        remade.run(EDIT)
        remade.run(LIKE)
        assert (changed(remade) & (pixels(remade.root / SPRITE)[..., 3] == 0)).sum() < 5, "its outline is where it was"

    @pytest.mark.parametrize("each", ["", " --each"])
    def test_several_versions_each_get_a_file(self, remade, each):
        remade.run(EDIT + BOX + " -n 2")
        remade.run("pixelate .assetcraft/drafts/robot/robot-edit-s1.png .assetcraft/drafts/robot/robot-edit-s2.png -o .assetcraft/drafts/robot/robot.png "
                   f"--like robot/robot{each}")
        assert {"robot/robot-s1.png", "robot/robot-s2.png"} <= set(remade.drafts())

    def test_a_picture_of_another_size_is_refused(self, remade):
        remade.run(EDIT + " -W 256 -H 256")
        assert "-W 512 -H 512" in remade.refuses(LIKE)

    @pytest.mark.parametrize("more", ["--size 64", "-w 320", "--palette '#ffffff'"])
    def test_it_has_its_settings_already(self, remade, more):
        assert "--like has" in remade.refuses(f"{LIKE} {more}")

    def test_again_and_again_without_a_loss(self, published, painter, tmp_path):
        """Three changes to one place, each on another computer, and the rest is still what was first published."""
        game, first = published.elsewhere(tmp_path / "0"), pixels(published.root / SPRITE)
        for n, color in enumerate(("blue", "red", "blue"), 1):
            large = re.search(r"\.assetcraft/drafts/robot/[\w-]+\.png", game.run("remake robot/robot"))[0]
            game.run(f'image "make the hand {color}" --name robot/edit{n} --ref {large}{BOX}')
            game.run(LIKE.replace("robot-edit", f"edit{n}"))
            game.run("publish .assetcraft/drafts/robot/robot.png")
            where = changed(game, SPRITE, first)
            assert where[HAND].any() and not outside(where)
            assert not game.drafts()
            game.commit()
            game = game.elsewhere(tmp_path / str(n))
        kinds = [s["kind"] for s in json.loads((game.sources("robot") / "picture/robot/source.json").read_text())["recipe"]]
        assert kinds == ["pixelate", "image", "image", "image", "image"], "every step is still known"
        assert "to the byte" in game.run("remake robot/robot"), "a change of a change of a change is drawn again too"


def test_one_from_before_its_place_was_kept_is_put_there_all_the_same(published, painter, tmp_path):
    game = published.elsewhere(tmp_path)
    path = game.sources("robot") / "picture/robot/source.json"
    record = json.loads(path.read_text())
    for step in record["recipe"]:
        for key in ("cell", "at", "threshold"):
            step.pop(key, None)
    path.write_text(json.dumps(record))
    game.run("remake robot/robot")
    game.run(EDIT + BOX)
    game.run(LIKE)
    assert not outside(changed(game))


class TestTouchUp:
    def paint(self, game, line, *dots):
        page = next((game.kept_here("touchups") / "robot").glob("*/touchup.png"))
        picture = Image.open(page).convert("RGBA")
        for at, color in dots:
            picture.putpixel(at, color)
        picture.save(page)
        return game.run(f"touchup {line} --done")

    def test_a_draft_gets_a_version_beside_it(self, remade):
        remade.run(EDIT + BOX)
        remade.run(LIKE)
        file = ".assetcraft/drafts/robot/robot.png"
        assert "Aseprite isn't here" in remade.run(f"touchup {file}")
        assert "1 pixels touched up" in self.paint(remade, file, ((60, 60), (255, 0, 0, 255)))
        assert int(changed(remade, ".assetcraft/drafts/robot/robot-touched.png", pixels(remade.root / file)).sum()) == 1
        assert len(json.loads(remade.run("show robot/robot --json"))[0]["drafts"]) == 2, "the one it's from is still there to choose"

    def test_a_published_one_stays_changed_through_the_next_change(self, elsewhere, tmp_path):
        """What was fixed by hand isn't in the large picture, so it would be lost with the next thing that's drawn."""
        elsewhere.run("touchup robot/robot")
        self.paint(elsewhere, "robot/robot", ((60, 60), (255, 0, 0, 255)))
        assert int(changed(elsewhere, ".assetcraft/drafts/robot/robot-s2-touched.png").sum()) == 1
        elsewhere.run("publish .assetcraft/drafts/robot/robot-s2-touched.png")
        assert not elsewhere.drafts() and elsewhere.states() == {"robot/robot": "published"}
        elsewhere.commit()
        game = elsewhere.elsewhere(tmp_path / "next")
        said = game.run("remake robot/robot")
        assert "to the byte" in said and "1 pixels of robot/robot were touched up" in said
        game.run(EDIT + BOX)
        game.run(LIKE)
        assert not outside(changed(game)) and pixels(game.root / ".assetcraft/drafts/robot/robot.png")[60, 60].tolist() == [255, 0, 0, 255]

    def test_changes_that_were_not_taken_back_are_not_written_over(self, elsewhere):
        elsewhere.run("touchup robot/robot")
        page = next((elsewhere.kept_here("touchups") / "robot").glob("*/touchup.png"))
        Image.new("RGBA", (128, 128), "red").save(page)
        assert "--over starts over" in elsewhere.refuses("touchup robot/robot")
        elsewhere.run("touchup robot/robot --over")
        assert "Nothing in it is different" in elsewhere.refuses("touchup robot/robot --done")

    def test_a_large_picture_is_not_for_touching_up(self, remade):
        assert "isn't finished pixel art" in remade.refuses("touchup .assetcraft/drafts/robot/idea-s2.png")


class TestAnAnimationMadeBefore:
    @pytest.fixture
    def walks(self, elsewhere):
        """Made from the published sprite, when the robot was said to have a gray hand."""
        elsewhere.replace(".assetcraft/objects/robot.md", "^description:.*", "description: One.\nlook: A robot with a gray hand.")
        take = elsewhere.take("robot/walk", [pixels(elsewhere.root / SPRITE).astype("uint8")] * 3, sprite=SPRITE)
        settings = json.loads((take / "settings.json").read_text())
        asked = {"does": "It walks", "facing": "right", "kind": "loop", "size": 128, "frames": 25, "seed": 1, "strong": False, "pieces": False, "drawings": 8}
        (take / "settings.json").write_text(json.dumps(settings | asked | {"character": "A robot with a gray hand"}))
        elsewhere.run("animate retime robot/walk --drop 1")
        return elsewhere

    def test_nothing_is_said_while_nothing_changed(self, walks):
        assert "note:" not in walks.run("show robot/walk") and "since" not in json.loads(walks.run("show robot/walk --json"))[0]

    def test_a_look_that_changed_is_named(self, walks):
        walks.replace(".assetcraft/objects/robot.md", "gray hand", "blue hand")
        assert "look has changed since robot/walk was made" in walks.run("show robot/walk")

    def test_so_is_a_newer_sprite(self, walks):
        picture = Image.open(walks.root / SPRITE)
        picture.putpixel((64, 64), (0, 0, 0, 255))
        picture.save(walks.root / SPRITE)
        assert f"animate again robot/walk --sprite {SPRITE}" in walks.run("show robot/walk")

    def test_again_says_it_before_the_clip_is_made(self, walks):
        walks.replace(".assetcraft/objects/robot.md", "gray hand", "blue hand")
        assert "look has changed since robot/walk was made" in walks.refuses("animate again robot/walk")  # there's no ComfyUI here

    def test_again_says_nothing_of_the_sprite_when_one_is_given(self, walks):
        picture = Image.open(walks.root / SPRITE)
        picture.putpixel((64, 64), (0, 0, 0, 255))
        picture.save(walks.root / "newer.png")
        said = walks.refuses("animate again robot/walk --sprite newer.png")
        assert "ComfyUI" in said and "was made from another picture" not in said
