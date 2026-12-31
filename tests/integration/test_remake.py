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
    """A robot drawn from words, picked from two, cropped, and published. Its place is only right if each change is cropped the same."""
    home = tmp_path_factory.mktemp("remake")
    game = Game(home / "game", home / "home", command, COMFYUI_URL=f"http://{painter.address}")
    game.run('image "a robot with a gray hand" --name robot/idea -W 512 -H 512 -n 2')
    game.run("pixelate .assetcraft/drafts/robot/idea-s1.png .assetcraft/drafts/robot/idea-s2.png -o .assetcraft/drafts/robot/robot.png "
             "--size 128 --tall 80 --transparent auto --crop 20,20,480,460 --each")
    game.large = (game.draft_folder("robot") / "idea-s2.png").read_bytes()
    game.run("publish .assetcraft/drafts/robot/robot-s2.png")
    game.commit()
    return game


@pytest.fixture
def elsewhere(published, painter, tmp_path):
    """Another computer, with none of the drafts and no large picture."""
    painter.off = 0
    game = published.elsewhere(tmp_path)
    assert not game.drafts() and game.files("sources") == ["robot/sources.jsonl"]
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
    def test_it_comes_back_to_the_byte(self, published, elsewhere):
        elsewhere.run("remake robot/robot")
        assert (elsewhere.draft_folder("robot") / "idea-s2.png").read_bytes() == published.large
        assert elsewhere.states() == {"robot/robot": "published"}, "it's no draft of its own"

    def test_a_second_time_it_is_there(self, remade, painter):
        asked = len(painter.asked)
        remade.run("remake robot/robot")
        assert len(painter.asked) == asked and remade.draft_folder("robot").joinpath("idea-s2-2.png").exists() is False

    def test_it_says_when_another_computer_draws_it_differently(self, elsewhere, painter):
        painter.off = 2
        assert "not to the byte" in elsewhere.run("remake robot/robot")

    def test_another_draft_of_that_name_is_left_alone(self, elsewhere):
        elsewhere.run('image "a blue hand" --name robot/idea -W 512 -H 512 --seed 2')
        before = (elsewhere.draft_folder("robot") / "idea-s2.png").read_bytes()
        assert "idea-s2-2.png" in elsewhere.run("remake robot/robot")
        assert (elsewhere.draft_folder("robot") / "idea-s2.png").read_bytes() == before

class TestAChange:
    # docqet:verifies capability:change-published-asset capability:redraw-part-of-picture rule:partial-change-keeps-the-rest
    def test_only_what_changed_is_different(self, remade):
        remade.run(EDIT + BOX)
        remade.run(LIKE)
        where = changed(remade)
        assert where[HAND].any() and not outside(where), "what's outside is the published one's, to the pixel"

    def test_a_color_it_did_not_have_is_taken_in(self, remade):
        remade.run(EDIT + BOX)
        file = remade.root / ".assetcraft/drafts/robot/robot.png"
        remade.run(LIKE)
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

    # docqet:verifies rule:partial-change-keeps-the-rest
    def test_again_and_again_without_a_loss(self, published, painter, tmp_path):
        """Three changes to one place, each on another computer, and the rest is still what was first published."""
        game, first = published.elsewhere(tmp_path / "0"), pixels(published.root / SPRITE)
        for n, color in enumerate(("blue", "red", "blue"), 1):
            large = re.search(r"\.assetcraft/drafts/robot/[\w-]+\.png", game.run("remake robot/robot"))[0]
            game.run(f'image "make the hand {color}" --name robot/edit{n} --ref {large}{BOX}')
            game.run(LIKE.replace("robot-edit", f"edit{n}"))
            last = (game.draft_folder("robot") / f"edit{n}-s1.png").read_bytes()
            game.run("publish .assetcraft/drafts/robot/robot.png")
            where = changed(game, SPRITE, first)
            assert where[HAND].any() and not outside(where)
            assert not game.drafts()
            game.commit()
            game = game.elsewhere(tmp_path / str(n))
        kinds = [s["kind"] for s in game.record("robot/robot", "picture")["recipe"]]
        assert kinds == ["pixelate", "image", "image", "image", "image"], "every step is still known"
        large = re.search(r"\.assetcraft/drafts/robot/[\w-]+\.png", game.run("remake robot/robot"))[0]
        assert (game.root / large).read_bytes() == last, "a change of a change of a change is drawn again too"


def test_one_from_before_its_place_was_kept_is_put_there_all_the_same(published, painter, tmp_path):
    game = published.elsewhere(tmp_path)
    record = game.record("robot/robot", "picture")
    for step in record["recipe"]:
        for key in ("cell", "at", "threshold"):
            step.pop(key, None)
    game.write(".assetcraft/sources/robot/sources.jsonl", json.dumps(record) + "\n")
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
        game.run(f"touchup {line} --done")

    # docqet:verifies capability:touch-up-picture
    def test_a_draft_gets_a_version_beside_it(self, remade):
        remade.run(EDIT + BOX)
        remade.run(LIKE)
        file = ".assetcraft/drafts/robot/robot.png"
        remade.run(f"touchup {file}")
        self.paint(remade, file, ((60, 60), (255, 0, 0, 255)))
        assert int(changed(remade, ".assetcraft/drafts/robot/robot-touched.png", pixels(remade.root / file)).sum()) == 1
        assert len(json.loads(remade.run("show robot/robot --json"))[0]["drafts"]) == 2, "the one it's from is still there to choose"

    # docqet:verifies rule:partial-change-keeps-the-rest
    def test_a_published_one_stays_changed_through_the_next_change(self, elsewhere, tmp_path):
        """What was fixed by hand isn't in the large picture, so it would be lost with the next thing that's drawn."""
        elsewhere.run("touchup robot/robot")
        self.paint(elsewhere, "robot/robot", ((60, 60), (255, 0, 0, 255)))
        assert int(changed(elsewhere, ".assetcraft/drafts/robot/robot-s2-touched.png").sum()) == 1
        elsewhere.run("publish .assetcraft/drafts/robot/robot-s2-touched.png")
        assert not elsewhere.drafts() and elsewhere.states() == {"robot/robot": "published"}
        elsewhere.commit()
        game = elsewhere.elsewhere(tmp_path / "next")
        game.run("remake robot/robot")
        game.run(EDIT + BOX)
        game.run(LIKE)
        assert not outside(changed(game)) and pixels(game.root / ".assetcraft/drafts/robot/robot.png")[60, 60].tolist() == [255, 0, 0, 255]

    def test_changes_that_were_not_taken_back_are_not_written_over(self, elsewhere):
        elsewhere.run("touchup robot/robot")
        page = next((elsewhere.kept_here("touchups") / "robot").glob("*/touchup.png"))
        Image.new("RGBA", (128, 128), "red").save(page)
        painted = page.read_bytes()
        elsewhere.refuses("touchup robot/robot")
        assert page.read_bytes() == painted
        elsewhere.run("touchup robot/robot --over")
        assert page.read_bytes() != painted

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

    def since(self, game):
        return json.loads(game.run("show robot/walk --json"))[0].get("since")

    def test_a_look_that_changed_since_is_told(self, walks):
        assert not self.since(walks)
        walks.replace(".assetcraft/objects/robot.md", "gray hand", "blue hand")
        assert self.since(walks)

    def test_so_is_a_newer_sprite(self, walks):
        picture = Image.open(walks.root / SPRITE)
        picture.putpixel((64, 64), (0, 0, 0, 255))
        picture.save(walks.root / SPRITE)
        assert self.since(walks)
