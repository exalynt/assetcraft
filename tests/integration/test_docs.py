"""The commands that read a game's docs, and what's written in them as its assets are made."""
import json
import re

import pytest

PROJECT = ".assetcraft/project.md"
SWAMP = """---
assetcraft: collection
id: swamp
name: The swamp
description: Murky greens.
colors: ['#203010', '#80a040']
---
"""
TOAD = """---
assetcraft: object
id: toad
name: Bog toad  # he's fat
description: A fat toad that blocks the path.
collections: [collection:swamp]
look: a fat green toad with gold eyes
assets:
  - id: idle
    type: animation
  # the one everybody hears
  - {id: croak, type: sfx, with: 'object:toad#idle'}
---
He never jumps. See object:toad#croak.
"""


@pytest.fixture
def bog(game):
    """The project, and two docs in no particular place."""
    game.run('init "Bog and Ember"')
    game.replace(PROJECT, "^description:$", "description: A sleepy bog that is up to something.")
    game.replace(PROJECT, "^# never:", "never:")
    game.write(".assetcraft/any/where/1.md", SWAMP)
    game.write(".assetcraft/toad.md", TOAD)
    return game


def croaks(game):
    for seed in (1, 2):
        game.made("toad", f"croak-s{seed}.mp3", b"croak %d" % seed, kind="sfx", what="croak", text="a croak", seed=seed)


def test_a_new_project_still_needs_a_description(game):
    game.run('init "Bog and Ember"')
    assert "project.md: it needs a `description`" in game.refuses("validate")


def test_a_project_is_started_once(bog):
    before = bog.read(PROJECT)
    assert "its project file: .assetcraft/project.md" in bog.run("init Another")
    assert bog.read(PROJECT) == before


def test_docs_can_be_anywhere(bog):
    assert "3 docs, nothing wrong" in bog.run("validate")


def test_other_markdown_is_only_noted(bog):
    bog.write(".assetcraft/notes.md", "# Notes\n")
    assert "note: .assetcraft/notes.md: isn't one of the docs" in bog.run("validate")


@pytest.mark.parametrize("says", ["A sleepy bog", "never:.*blood.*\\(project\\)", "palette '#203010,#80a040'", "gold eyes",
                                  "croak +sfx +not published", "He never jumps"])
def test_show_has_everything_an_object_has_to_fit(bog, says):
    assert re.search(says, bog.run("show toad"))


def test_show_has_what_is_written_under_all_that_an_object_belongs_to(bog):
    bog.write(PROJECT, bog.read(PROJECT) + "A pixel is 3 on the screen.\n")
    bog.write(".assetcraft/any/where/1.md", SWAMP + "Frogs are 64 wide.\n")
    said = bog.run("show toad")
    assert said.index("A pixel is 3") < said.index("Frogs are 64") < said.index("He never jumps")
    assert [d["notes"] for d in json.loads(bog.run("show toad --json"))["over"]] == ["A pixel is 3 on the screen.", "Frogs are 64 wide."]


@pytest.mark.parametrize("old, new, says", [
    ("collection:swamp", "collection:castle", "collection:castle, which there's no doc for"),
    ("^collections:.*", "groups: [group:swamp]", "`groups` isn't a field"),
    ("type: animation", "type: cartoon", "#idle needs a `type`"),
    ("#idle'", "#hop'", "no entry for"),
    ("^look:", "looks:", "`looks` isn't a field"),
    ("^name:.*", "name: [", "isn't YAML"),
    ("id: croak", "id: idle", "#idle is in it twice"),
])
def test_validate_finds_what_is_wrong(bog, old, new, says):
    bog.replace(".assetcraft/toad.md", old, new)
    assert says in bog.refuses("validate")


def test_validate_finds_an_id_used_twice(bog):
    bog.write(".assetcraft/copy.md", TOAD)
    assert "is .assetcraft/copy.md already" in bog.refuses("validate")


def test_whether_it_is_published_is_told_by_the_files_and_never_written_in_the_doc(bog):
    assert bog.states() == {"toad/idle": "not published", "toad/croak": "not published"}
    croaks(bog)
    assert re.search("croak +sfx +draft +2 versions", bog.run("list --collection swamp --type sfx"))
    bog.run("publish .assetcraft/drafts/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    assert bog.read("art/toad/croak.mp3") == "croak 2"
    assert bog.states() == {"toad/idle": "not published", "toad/croak": "published"}
    assert bog.read(".assetcraft/toad.md") == TOAD


def test_one_that_is_published_stays_so_while_newer_versions_are_tried(bog):
    croaks(bog)
    bog.run("publish .assetcraft/drafts/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    assert "croak" not in bog.run("list --status draft")
    croaks(bog)
    assert bog.states()["toad/croak"] == "published"
    for status in ("draft", "published"):
        assert re.search("croak +sfx +published +art/toad/croak.mp3, with 2 newer drafts to choose from", bog.run(f"list --status {status}"))
    assert "croak" not in bog.run('list --status "not published"')


def test_an_id_is_renamed_everywhere(bog):
    croaks(bog)
    bog.run("publish .assetcraft/drafts/toad/croak-s2.mp3 --to art/toad/croak.mp3")
    bog.run("rename object:toad object:bog-toad")
    bog.run("rename collection:swamp collection:the-swamp")
    bog.run("validate")
    text = bog.read(".assetcraft/bog-toad.md")
    assert "See object:bog-toad#croak" in text and "with: 'object:bog-toad#idle'" in text and "[collection:the-swamp]" in text
    source = json.loads(bog.read(".assetcraft/sources/bog-toad/sfx/croak/source.json"))
    assert list(source["finished"]) == [".assetcraft/published/bog-toad/croak.mp3"]
    assert list(source["exported"]) == ["art/toad/croak.mp3"], "the game's own path is the game's to change"
    assert "a croak" in bog.run("show bog-toad/croak")


def test_what_is_not_there_cannot_be_renamed(bog):
    bog.refuses("rename object:frog object:toad")


def test_the_project_has_everything_in_it(bog):
    said = bog.run("show project")
    assert "Bog and Ember" in said and "object:toad" in said


@pytest.mark.parametrize("export, says", [
    ("art/{object}", "`export` needs {asset} in it"), ("art/{asset}", "`export` needs {object} in it"),
    ("art/{kind}/{object}-{asset}", "`export` has {kind}"),
])
def test_an_export_has_to_give_each_asset_its_own_place(bog, export, says):
    bog.replace(PROJECT, "^never:", f"export: {export}\nnever:")
    assert says in bog.refuses("validate")
