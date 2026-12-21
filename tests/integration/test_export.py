"""What's published is copied to where the project loads it."""
import json

import pytest

GROWL, SOURCE = "public/troll/growl.mp3", ".assetcraft/sources/troll/sfx/growl/source.json"
SAID = "---\nassetcraft: {}\nname: It\ndescription: It is.\n{}---\n"


def says(game, export, name="project.md", what="project", more=""):
    game.write(f".assetcraft/{name}", SAID.format(what, f"{more}export: {export}\n" if export else more))


def growls(game, *seeds):
    for seed in seeds:
        game.made("troll", f"growl-s{seed}.mp3", b"growl %d" % seed, kind="sfx", what="growl", text="a growl", seed=seed)


@pytest.fixture
def troll(game):
    """A growl that's published, and nothing that says where the project loads it from."""
    says(game, None)
    says(game, None, "objects/troll.md", "object", "id: troll\n")
    growls(game, 1)
    game.said = game.run("publish troll/growl")
    return game


def test_with_no_place_it_is_published_and_the_project_has_no_copy(troll):
    assert "the project has no copy" in troll.said and troll.states() == {"troll/growl": "published"}
    assert troll.files("published") == ["troll/growl.mp3"]
    assert "Nothing says where to" in troll.refuses("export")
    assert troll.run("validate").count("note") == 0


@pytest.fixture
def unwritten(game):
    """A growl that's published, with only the doc that publishing starts, in a project whose monsters have a place of their own."""
    says(game, "public/{object}/{asset}")
    says(game, "monsters/{object}-{asset}", "monsters.md", "collection", "id: monsters\n")
    growls(game, 1)
    game.said = game.run("publish troll/growl")
    return game


def test_until_its_doc_is_written_nothing_can_say_which_place_is_its_own(unwritten):
    assert "not in the project yet" in unwritten.said and "collection:monsters" in unwritten.said
    assert unwritten.states() == {"troll/growl": "published"} and "collection:monsters" in unwritten.refuses("export")
    growls(unwritten, 2)
    assert "not in the project yet" in unwritten.run("publish troll/growl")
    assert not (unwritten.root / "public").exists() and not (unwritten.root / "monsters").exists()


@pytest.mark.parametrize("more, place", [("collections: [collection:monsters]\n", "monsters/troll-growl.mp3"), ("", GROWL)], ids=["in one", "in none"])
def test_once_its_doc_is_written_it_goes_there(unwritten, more, place):
    unwritten.replace(".assetcraft/objects/troll.md", "^description:\n", f"description: A troll.\n{more}")
    unwritten.run("export")
    assert unwritten.read(place) == "growl 1"


def test_a_place_for_one_asset_needs_no_doc(unwritten):
    unwritten.run("export troll/growl --to here.mp3")
    assert unwritten.read("here.mp3") == "growl 1"


def test_what_is_published_goes_where_the_project_says(troll):
    says(troll, "public/{object}/{asset}")
    assert f"{GROWL} (not there yet)" in troll.run("list")
    troll.run("export")
    assert troll.read(GROWL) == "growl 1"
    growls(troll, 2)
    troll.run("publish troll/growl")
    assert troll.read(GROWL) == "growl 2", "publishing does it by itself from then on"


@pytest.mark.parametrize("docs, place", [
    ([("swamp", "collection", "a/{object}/{asset}", "id: swamp\n")], "a/troll/growl.mp3"),
    ([("swamp", "collection", "a/{object}/{asset}", "id: swamp\n"),
      ("enemies", "collection", "b/{object}/{asset}", "id: enemies\n")], "b/troll/growl.mp3"),
], ids=["its collection's", "the last collection's"])
def test_the_nearest_doc_says_where(troll, docs, place):
    says(troll, "public/{object}/{asset}")
    inside = ", ".join(f"collection:{name}" for name, *_ in docs)
    for name, what, export, more in docs:
        says(troll, export, f"{name}.md", what, more)
    troll.write(".assetcraft/objects/troll.md", SAID.format("object", f"id: troll\ncollections: [{inside}]\n"))
    troll.run("export collection:swamp")
    assert troll.read(place) == "growl 1" and not (troll.root / GROWL).exists()


def test_an_object_can_say_where_its_own_go(troll):
    says(troll, "public/{object}/{asset}")
    says(troll, "boss/{asset}", "objects/troll.md", "object", "id: troll\n")
    troll.run("export troll")
    assert troll.read("boss/growl.mp3") == "growl 1"


def test_a_place_of_its_own_is_remembered(troll):
    says(troll, "public/{object}/{asset}")
    troll.run("export troll/growl --to sounds/roar.mp3")
    growls(troll, 2)
    troll.run("publish troll/growl")
    assert troll.read("sounds/roar.mp3") == "growl 2" and not (troll.root / GROWL).exists()
    troll.run("export troll/growl --to public/troll/growl.mp3")
    assert "to" not in json.loads(troll.read(SOURCE)), "that's where it goes anyway"


def test_not_exported_the_project_keeps_the_one_it_has(troll):
    says(troll, "public/{object}/{asset}")
    troll.run("export")
    growls(troll, 2)
    assert "the project doesn't have this one" in troll.run("publish troll/growl --no-export")
    assert troll.read(GROWL) == "growl 1" and f"{GROWL} (not this version yet)" in troll.run("list")
    assert "not yet copied" in troll.run("validate")
    troll.run("export")
    assert troll.read(GROWL) == "growl 2"


def test_a_copy_that_was_changed_is_only_replaced_when_told_to(troll):
    says(troll, "public/{object}/{asset}")
    troll.run("export")
    troll.write(GROWL, "mine")
    assert "replacing it would lose it" in troll.refuses("export troll/growl") and troll.read(GROWL) == "mine"
    troll.run("export troll/growl --replace")
    assert troll.read(GROWL) == "growl 1"
    growls(troll, 2)
    troll.run("publish troll/growl")
    troll.made("troll", "thud.mp3", b"thud", kind="sfx", what="thud", text="a thud")
    troll.run("publish troll/thud")
    assert "--replace is for one asset" in troll.refuses("export --replace")


def test_what_it_says_to_do_about_a_changed_copy_puts_the_new_version_there(troll):
    says(troll, "public/{object}/{asset}")
    troll.run("export")
    troll.write(GROWL, "mine")
    growls(troll, 2)
    said = troll.refuses("publish troll/growl")
    assert "--no-export" in said and "assetcraft export troll/growl --replace" in said
    troll.run("publish troll/growl --no-export")
    assert troll.read(GROWL) == "mine"
    troll.run("export troll/growl --replace")
    assert troll.read(GROWL) == "growl 2"


def test_when_the_place_changes_the_old_copy_goes_only_with_yes(troll):
    says(troll, "public/{object}/{asset}")
    troll.run("export")
    says(troll, "art/{object}-{asset}")
    assert f"still at {GROWL} too" in troll.run("export")
    assert troll.read(GROWL) == troll.read("art/troll-growl.mp3")
    assert f"still at {GROWL} too" in troll.run("validate")
    assert f"deleted: {GROWL}" in troll.run("export --yes")
    assert not (troll.root / GROWL).exists() and troll.read("art/troll-growl.mp3") == "growl 1"
    assert "still at" not in troll.run("validate")


def test_a_copy_that_was_changed_there_is_never_lost(troll):
    says(troll, "public/{object}/{asset}")
    troll.run("export")
    troll.write(GROWL, "mine")
    assert "would lose it" in troll.refuses("export")
    growls(troll, 2)
    assert "Nothing was published" in troll.refuses("publish troll/growl")
    assert troll.drafts() and troll.read(".assetcraft/published/troll/growl.mp3") == "growl 1"
    says(troll, "art/{object}-{asset}")
    troll.run("export --yes")
    assert troll.read(GROWL) == "mine"


def test_two_assets_never_go_to_one_place(troll):
    troll.made("troll", "roar.mp3", b"roar", kind="sfx", what="roar")
    troll.run("export troll/growl --to a.mp3")
    assert "is sfx troll/growl's place already" in troll.refuses("publish troll/roar --to a.mp3")


def test_a_project_in_a_folder_of_its_own_can_export_beside_it(game):
    (game.root / "games" / "bog" / ".assetcraft").mkdir(parents=True)
    inner = type(game)(game.root / "games" / "bog", game.home, game.command)
    says(inner, "../../public/bog/{object}/{asset}")
    growls(inner, 1)
    inner.run("publish troll/growl")
    assert game.read("public/bog/troll/growl.mp3") == "growl 1"
    says(inner, "../../../{object}/{asset}")
    assert "isn't a place in the project's repository" in inner.refuses("export")


def test_a_picture_keeps_the_kind_of_file_it_was_published_as(troll):
    from games import ROBOT, pixels
    for seed in (1, 2):
        ROBOT.save(troll.root / "robot.png")
        troll.made("troll", "troll.png", (troll.root / "robot.png").read_bytes(), kind="image", what="troll", seed=seed)
        troll.run("publish troll/troll" + (" --to art/troll.webp" if seed == 1 else ""))
        assert troll.files("published") == ["troll/growl.mp3", "troll/troll.webp"]
    assert (pixels(troll.root / "art/troll.webp") == pixels(troll.root / "robot.png")).all()
