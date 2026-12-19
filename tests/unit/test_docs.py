"""Reading the game's docs, and the few things that are written in them."""
import pytest

from assetcraft.shared import docs

TOAD = "---\nassetcraft: object\nid: toad\n{}---\nHe never jumps.\n"


def write(root, name, text):
    path = root / ".assetcraft" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode())
    return path


def doc(type, id, more=""):
    return f"---\nassetcraft: {type}\nid: {id}\nname: {id}\n{more}---\n"


# ---------------------------------------------------------------- reading

def test_a_doc_is_found_wherever_its_file_is(tmp_path):
    write(tmp_path, "any/where/1.md", doc("object", "toad"))
    assert docs.read(tmp_path).object("toad").ref == "object:toad"


def test_a_group_and_an_object_can_have_the_same_id(tmp_path):
    write(tmp_path, "a.md", doc("group", "swamp"))
    write(tmp_path, "b.md", doc("object", "swamp"))
    found = docs.read(tmp_path)
    assert set(found.all) == {"group:swamp", "object:swamp"} and not found.wrong


@pytest.mark.parametrize("text, says", [
    (doc("creature", "toad"), "isn't one of collection, group, object"),
    (doc("object", "Bog Toad"), "lowercase words joined by hyphens"),
    (doc("object", "2024"), "lowercase words joined by hyphens"),  # which YAML reads as a number
    ("---\nassetcraft: object\nid: [\n---\n", "isn't YAML"),
])
def test_one_that_cannot_be_read_is_told_and_the_rest_still_count(tmp_path, text, says):
    write(tmp_path, "good.md", doc("object", "frog"))
    write(tmp_path, "wrong.md", text)
    found = docs.read(tmp_path)
    assert list(found.all) == ["object:frog"]
    assert [path.name for path, _ in found.wrong] == ["wrong.md"] and says in found.wrong[0][1]


def test_two_docs_cannot_have_one_id(tmp_path):
    write(tmp_path, "a.md", doc("object", "toad"))
    write(tmp_path, "b.md", doc("object", "toad"))
    assert "object:toad is .assetcraft/a.md already" in docs.read(tmp_path).wrong[0][1]


@pytest.mark.parametrize("name, text", [
    ("notes.md", "# Notes\n"), ("other.md", "---\ntitle: Something else\n---\n"), ("assets/toad/plan.md", doc("object", "toad")),
])
def test_other_markdown_is_left_alone(tmp_path, name, text):
    write(tmp_path, name, text)
    found = docs.read(tmp_path)
    assert not found.all and not found.wrong


def test_what_an_object_has_to_fit_goes_from_the_widest_to_the_nearest(tmp_path):
    write(tmp_path, "game.md", doc("collection", "bog"))
    write(tmp_path, "swamp.md", doc("group", "swamp"))
    write(tmp_path, "toad.md", doc("object", "toad", "groups: [group:swamp]\n"))
    found = docs.read(tmp_path)
    assert [d.ref for d in found.over(found.object("toad"))] == ["collection:bog", "group:swamp", "object:toad"]


def test_with_two_collections_an_object_has_to_say_which(tmp_path):
    write(tmp_path, "bog.md", doc("collection", "bog"))
    write(tmp_path, "sky.md", doc("collection", "sky"))
    write(tmp_path, "toad.md", doc("object", "toad"))
    write(tmp_path, "bird.md", doc("object", "bird", "within: collection:sky\n"))
    found = docs.read(tmp_path)
    assert found.collection_of(found.object("toad")) is None
    assert found.collection_of(found.object("bird")).id == "sky"


# ---------------------------------------------------------------- an asset's status

@pytest.mark.parametrize("before, after", [
    ("assets:\n  - id: croak\n    type: sfx\n    with: object:toad#idle\n",
     "assets:\n  - id: croak\n    type: sfx\n    status: draft\n    with: object:toad#idle\n"),
    ("assets:\n  - id: croak\n    type: sfx  # everybody hears it\n    status: accepted\n",
     "assets:\n  - id: croak\n    type: sfx  # everybody hears it\n    status: draft\n"),
    ("assets:\n- id: croak\n  type: sfx\nlook: fat\n", "assets:\n- id: croak\n  type: sfx\n  status: draft\nlook: fat\n"),
    ("assets:\n  - {id: croak, type: sfx}\n", "assets:\n  - {id: croak, type: sfx, status: draft}\n"),
    ("assets: [{id: idle, type: animation}, {id: croak, type: sfx}]\n",
     "assets: [{id: idle, type: animation}, {id: croak, type: sfx, status: draft}]\n"),
], ids=["block", "replaced", "not indented", "braces", "brackets"])
def test_a_status_is_written_and_nothing_else_changes(tmp_path, before, after):
    path = write(tmp_path, "toad.md", TOAD.format(before))
    docs.set_status(docs.read(tmp_path).object("toad"), "croak", "sfx", "draft")
    assert path.read_text() == TOAD.format(after)


@pytest.mark.parametrize("with_it, without", [
    ("assets:\n  - id: croak\n    status: draft\n    type: sfx\n", "assets:\n  - id: croak\n    type: sfx\n"),
    ("assets:\n  - {id: croak, type: sfx, status: draft}\n", "assets:\n  - {id: croak, type: sfx}\n"),
], ids=["block", "braces"])
def test_a_status_is_taken_off(tmp_path, with_it, without):
    path = write(tmp_path, "toad.md", TOAD.format(with_it))
    docs.set_status(docs.read(tmp_path).object("toad"), "croak", "sfx", None)
    assert path.read_text() == TOAD.format(without)


def test_windows_line_endings_stay(tmp_path):
    path = write(tmp_path, "toad.md", TOAD.format("assets:\n  - id: croak\n    type: sfx\n    status: draft\n").replace("\n", "\r\n"))
    docs.set_status(docs.read(tmp_path).object("toad"), "croak", "sfx", "accepted")
    assert path.read_bytes() == TOAD.format("assets:\n  - id: croak\n    type: sfx\n    status: accepted\n").replace("\n", "\r\n").encode()


@pytest.mark.parametrize("before, after", [
    ("", "assets:\n  - id: croak\n    type: sfx\n    status: accepted\n"),
    ("assets:\n", "assets:\n  - id: croak\n    type: sfx\n    status: accepted\n"),
    ("assets: []\nlook: fat\n", "assets:\n  - id: croak\n    type: sfx\n    status: accepted\nlook: fat\n"),
    ("assets:\n  - id: idle\n    type: animation\nlook: fat\n",
     "assets:\n  - id: idle\n    type: animation\n  - id: croak\n    type: sfx\n    status: accepted\nlook: fat\n"),
    ("assets: [{id: idle, type: animation}]\n", "assets: [{id: idle, type: animation}, {id: croak, type: sfx, status: accepted}]\n"),
], ids=["none", "nothing in it", "empty", "block", "brackets"])
def test_an_asset_that_its_doc_does_not_have_is_added(tmp_path, before, after):
    path = write(tmp_path, "toad.md", TOAD.format(before))
    docs.add_entry(docs.read(tmp_path).object("toad"), "croak", "sfx", "accepted")
    assert path.read_text() == TOAD.format(after)


def test_a_change_that_would_do_harm_is_taken_back(tmp_path, capsys):
    path = write(tmp_path, "toad.md", TOAD.format("assets:\n  - id: croak\n    type: sfx\n"))
    before = path.read_text()
    docs.write(docs.read(tmp_path).object("toad"), lambda text, node: text + "look: [\n", lambda data: None)
    assert path.read_text() == before
    assert "couldn't be changed without harming it" in capsys.readouterr().err


def test_a_sound_is_not_taken_for_the_animation_of_that_name(tmp_path):
    write(tmp_path, "toad.md", TOAD.format("assets:\n  - {id: jump, type: animation}\n"))
    toad = docs.read(tmp_path).object("toad")
    assert docs.entry_of(toad, "jump", "animation") and not docs.entry_of(toad, "jump", "sfx")
