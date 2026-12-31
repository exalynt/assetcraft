"""How what published assets are made from is kept: a line for each in its object's records, and each different file once."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from assetcraft.shared import kept
from assetcraft.shared.files import sources_in


def asset(what, kind="picture", **more):
    return {"name": f"troll/{what}", "kind": kind, "finished": {}, **more}


@pytest.fixture
def root(tmp_path):
    return tmp_path / "game"


@pytest.fixture
def keep(root, tmp_path):
    """Keeps an asset that's made from these files."""
    def keep(record, **files):
        new = tmp_path / "new" / record["name"].replace("/", "-")
        new.mkdir(parents=True, exist_ok=True)
        for p in new.iterdir():
            p.unlink()
        for name, text in files.items():
            (new / name.replace("_", ".")).write_text(text)
        kept.put(root, (record, new))
    return keep


def there(root):
    return sorted(p.relative_to(sources_in(root) / "troll").as_posix() for p in sources_in(root).rglob("*") if p.is_file())


def names(root):
    return [r["name"].split("/")[1] for r in kept.records(root, "troll")]


def test_a_file_that_several_are_made_from_is_kept_once_until_none_of_them_is(root, keep):
    keep(asset("smile"), face_png="a face", smile_py="smile")
    keep(asset("frown"), head_png="a face")
    assert len(there(root)) == 3
    smile, frown = kept.records(root)[::-1]
    face = kept.source_file(root, smile, "face.png")
    assert face.read_text() == "a face" and kept.source_file(root, frown, "head.png") == face
    assert [p.suffix for p in kept.own_files(root, smile)] == [".py"], "the other still needs the face"
    keep(asset("smile"))
    assert len(there(root)) == 2 and face.is_file()
    kept.remove(root, frown)
    assert there(root) == ["sources.jsonl"]
    kept.remove(root, smile)
    assert not (sources_in(root) / "troll").exists()


def test_one_with_a_folder_of_its_own_has_its_files_there_by_their_names(root, keep):
    keep(asset("walk", "animation"), settings_json="{}", old_png="old")
    keep(asset("walk", "sfx"), step_mp3="a step")
    keep(asset("walk", "animation"), settings_json="{}")
    assert [p for p in there(root) if "animation" in p] == ["animation/walk/settings.json"]
    assert [r["kind"] for r in kept.records(root)] == ["animation", "sfx"], "two can have one name"


def test_several_that_are_published_at_once_are_all_kept(root, keep):
    with ThreadPoolExecutor(8) as at_once:
        list(at_once.map(lambda n: keep(asset(f"a{n}"), face_png="a face", own_txt=str(n)), range(24)))
    assert len(names(root)) == 24 and len(there(root)) == 26


def test_one_that_was_published_again_while_it_was_sent_is_left_as_it_is(root, keep):
    keep(asset("croak") | {"finished": {"croak.mp3": "1"}})
    [sent] = kept.records(root)
    kept.went(root, "cdn", [(sent, {"exported": {"croak-1.mp3": "1"}})])
    [now] = kept.records(root)
    assert kept.copies(now, "cdn") == {"croak-1.mp3": "1"}
    keep(asset("croak") | {"finished": {"croak.mp3": "2"}})
    [new] = kept.records(root)
    kept.went(root, "cdn", [(sent, {"exported": {"croak-1.mp3": "1"}})])
    assert kept.records(root) == [new]


def test_a_file_that_a_rename_changed_is_found_again(root, keep):
    keep(asset("spin"), rig_yaml="image: troll/face")
    path = kept.source_file(root, kept.records(root)[0], "rig.yaml")
    path.write_text("image: ogre/face")
    kept.named_again(root, [path])
    [record] = kept.records(root)
    assert not path.exists() and kept.source_file(root, record, "rig.yaml").read_text() == "image: ogre/face"


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setattr(kept, "LIMIT", 400)


def test_records_that_get_too_large_are_split_and_each_stays_where_it_is(root, keep, small):
    for n in range(10, 40, 2):
        keep(asset(f"a{n}"))
    parts = kept.parts(sources_in(root) / "troll")
    assert len(parts) > 2 and all(p.stat().st_size <= kept.LIMIT for p in parts)
    assert names(root) == [f"a{n}" for n in range(10, 40, 2)]
    before = {p: p.read_text() for p in parts}
    kept.write_record(root, asset("a24", said="ü\u2028"))
    keep(asset("a25"))
    changed = {p for p, text in before.items() if p.read_text() != text}
    assert len(changed) == 1 and names(root) == sorted([f"a{n}" for n in range(10, 40, 2)] + ["a25"])
    assert kept.record_at(root, "troll", "picture", "a24")["said"] == "ü\u2028"


def test_splitting_that_was_stopped_halfway_loses_nothing(root, keep, small):
    keep(asset("a"))
    first = sources_in(root) / "troll" / kept.RECORDS
    first.with_name("sources-2.jsonl").write_text(first.read_text())
    assert names(root) == ["a"]
    keep(asset("a", said="again"))
    assert names(root) == ["a"] and kept.records(root)[0]["said"] == "again"


@pytest.mark.parametrize("more", [
    pytest.param("<<<<<<< HEAD\n", id="a conflict of git's"),
    pytest.param(kept.line_for(asset("a", said="other")) + "\n", id="one twice, and not the same"),
])
def test_records_that_git_could_not_merge_are_not_guessed_at(root, keep, more):
    keep(asset("a"))
    path = sources_in(root) / "troll" / kept.RECORDS
    was = path.read_text()
    path.write_text(was + more)
    with pytest.raises(SystemExit):
        kept.records(root)
    with pytest.raises(SystemExit):
        keep(asset("b"))
    assert path.read_text() == was + more
    path.write_text(was + kept.line_for(asset("b")) + "\n")
    assert names(root) == ["a", "b"], "the lines of both sides are right"
