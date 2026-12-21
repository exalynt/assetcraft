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


def test_a_collection_and_an_object_can_have_the_same_id(tmp_path):
    write(tmp_path, "a.md", doc("collection", "swamp"))
    write(tmp_path, "b.md", doc("object", "swamp"))
    found = docs.read(tmp_path)
    assert set(found.all) == {"collection:swamp", "object:swamp"} and not found.wrong


def test_there_is_one_project_and_it_has_no_id(tmp_path):
    write(tmp_path, "a.md", "---\nassetcraft: project\nname: Bog\n---\n")
    write(tmp_path, "b.md", "---\nassetcraft: project\nname: Sky\n---\n")
    found = docs.read(tmp_path)
    assert (found.project.ref, found.project.name) == ("project", "Bog")
    assert ".assetcraft/a.md is the project already" in found.wrong[0][1]


@pytest.mark.parametrize("text, says", [
    (doc("creature", "toad"), "isn't one of project, collection, object"),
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
    ("notes.md", "# Notes\n"), ("other.md", "---\ntitle: Something else\n---\n"), *((f"{own}/toad/plan.md", doc("object", "toad")) for own in docs.NOT_DOCS),
])
def test_other_markdown_is_left_alone(tmp_path, name, text):
    write(tmp_path, name, text)
    found = docs.read(tmp_path)
    assert not found.all and not found.wrong


def test_what_an_object_has_to_fit_goes_from_the_widest_to_the_nearest(tmp_path):
    write(tmp_path, "project.md", "---\nassetcraft: project\nname: Bog\n---\n")
    write(tmp_path, "swamp.md", doc("collection", "swamp"))
    write(tmp_path, "enemies.md", doc("collection", "enemies"))
    write(tmp_path, "toad.md", doc("object", "toad", "collections: [collection:swamp, collection:enemies]\n"))
    found = docs.read(tmp_path)
    assert [d.ref for d in found.over(found.object("toad"))] == ["project", "collection:swamp", "collection:enemies", "object:toad"]
    assert [d.ref for d in found.over(None)] == ["project"], "one with no doc has to fit the project too"


# ---------------------------------------------------------------- an asset's entry

def test_windows_line_endings_stay(tmp_path):
    path = write(tmp_path, "toad.md", TOAD.format("look: fat\n").replace("\n", "\r\n"))
    docs.edited(path, lambda text, node: text.replace("fat", "thin"))
    assert path.read_bytes() == TOAD.format("look: thin\n").replace("\n", "\r\n").encode()


@pytest.mark.parametrize("before, after", [
    ("", "assets:\n  - id: croak\n    type: sfx\n"),
    ("assets:\n", "assets:\n  - id: croak\n    type: sfx\n"),
    ("assets: []\nlook: fat\n", "assets:\n  - id: croak\n    type: sfx\nlook: fat\n"),
    ("assets:\n  - id: idle\n    type: animation\nlook: fat\n",
     "assets:\n  - id: idle\n    type: animation\n  - id: croak\n    type: sfx\nlook: fat\n"),
    ("assets: [{id: idle, type: animation}]\n", "assets: [{id: idle, type: animation}, {id: croak, type: sfx}]\n"),
], ids=["none", "nothing in it", "empty", "block", "brackets"])
def test_an_asset_that_its_doc_does_not_have_is_added(tmp_path, before, after):
    path = write(tmp_path, "toad.md", TOAD.format(before))
    docs.add_entry(docs.read(tmp_path).object("toad"), "croak", "sfx")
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


# ---------------------------------------------------------------- changing one setting

FLOW = "pieces:\n  - {shows: a, at: [1, 2], after: 3}  # ours\n"
BLOCK = "pieces:\n  - shows: a\n    # where\n    at:\n      - 1\n      - 2\n    after: 3  # soon\n  - shows: b\n"


@pytest.mark.parametrize("text, key, new, after", [
    (FLOW, "at", "[5, 6]", FLOW.replace("[1, 2]", "[5, 6]")), (FLOW, "at", None, FLOW.replace(", at: [1, 2]", "")),
    (FLOW, "after", None, FLOW.replace(", after: 3", "")), (FLOW, "volume", "0.5", FLOW.replace("a, at", "a, volume: 0.5, at")),
    (BLOCK, "at", "[5, 6]", BLOCK.replace("at:\n      - 1\n      - 2", "at: [5, 6]")), (BLOCK, "after", "4", BLOCK.replace("3", "4")),
    (BLOCK, "after", None, BLOCK.replace("    after: 3  # soon\n", "")), (BLOCK, "volume", "0.5", BLOCK.replace("a\n", "a\n    volume: 0.5\n", 1)),
    (BLOCK, "volume", None, BLOCK),
])
def test_one_setting_is_changed_the_way_it_is_written(text, key, new, after):
    node = docs.value_of(docs.yaml.compose(text), "pieces")[1].value[0]
    assert docs.with_field(text, node, key, new) == after


LISTED = "assets:\n  - id: a\n    type: sfx\n  # the best one\n  - {id: b, type: sfx}\n  - id: c\n    description: >-\n      Long.\nname: x\n"


@pytest.mark.parametrize("id, after", [
    ("a", LISTED.replace("  - id: a\n    type: sfx\n  # the best one\n", "  ").replace("    - {id", "  - {id")),
    ("b", LISTED.replace("  - {id: b, type: sfx}\n", "")), ("c", LISTED.replace("  - id: c\n    description: >-\n      Long.\n", "")),
])
def test_an_entry_is_taken_out_and_the_rest_stays(tmp_path, id, after):
    path = write(tmp_path, "toad.md", TOAD.format(LISTED))
    assert docs.drop_entry(docs.read(tmp_path).object("toad"), id)
    left = [e["id"] for e in docs.read(tmp_path).object("toad").assets]
    assert left == [i for i in "abc" if i != id] and "name: x" in path.read_text() and path.read_text().endswith("He never jumps.\n")
    if id != "a":
        assert path.read_text() == TOAD.format(after)


def test_the_last_entry_takes_the_list_with_it(tmp_path):
    path = write(tmp_path, "toad.md", TOAD.format("assets:\n  - {id: a, type: sfx}\nname: x\n"))
    docs.drop_entry(docs.read(tmp_path).object("toad"), "a")
    assert path.read_text() == TOAD.format("name: x\n")
