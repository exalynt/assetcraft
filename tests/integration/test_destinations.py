"""What's published goes to several places, one of them a bucket: MiniStack's, which `docker compose up -d --wait ministack` starts. See "Tests" in
CLAUDE.md."""
import json
import os
import urllib.request
import uuid

import pytest
import yaml

S3 = os.environ.get("ASSETCRAFT_TEST_S3")
AT = S3 or "http://127.0.0.1:4577"
KEYS = {"ASSETCRAFT_CDN_ACCESS_KEY_ID": "test", "ASSETCRAFT_CDN_SECRET_ACCESS_KEY": "test"}
TOAD = "---\nassetcraft: object\nid: toad\nname: Toad\ndescription: It hops.\n---\n"


@pytest.fixture(scope="session")
def bucket():
    """The address of the tests' bucket. Where it's said to be, as in CI, it has to be."""
    try:
        urllib.request.urlopen(f"{AT}/_ministack/ready", timeout=5).close()
    except OSError:
        if S3:
            raise
        pytest.skip("there's no bucket here: docker compose up -d --wait ministack")
    return f"{AT}/assetcraft"


@pytest.fixture
def bog(game, bucket):
    """A project whose files go to its own folder, to another one and to a bucket, in a folder there that no other test has."""
    game.place = f"bog-{uuid.uuid4().hex}"
    game.cdn = {"id": "cdn", "bucket": "assetcraft", "endpoint": AT, "url": bucket, "path": f"{game.place}/{{object}}/{{asset}}", "manifest": "src/cdn.json"}
    game.env |= KEYS
    goes_to(game, {"id": "site", "path": "site/{object}-{asset}"}, game.cdn)
    game.write(".assetcraft/objects/toad.md", TOAD)
    return game


def goes_to(game, *destinations):
    said = {"assetcraft": "project", "name": "Bog", "description": "It is.", "export": "art/{object}/{asset}", "manifest": "src/art.json",
            "destinations": list(destinations)}
    game.write(".assetcraft/project.md", f"---\n{yaml.safe_dump(said, sort_keys=False)}---\n")


def croaks(game, text, name="croak"):
    game.made("toad", f"{name}-s1.mp3", text.encode(), kind="sfx", what=name, text=text, seed=1)
    game.run(f"publish toad/{name}")


def said(game, name="croak", manifest="src/cdn.json"):
    return json.loads(game.read(manifest))["assets"][f"toad/{name}"]


def loaded(address):
    with urllib.request.urlopen(address, timeout=30) as r:
        return r.read().decode()


# docqet:verifies capability:host-published-assets rule:hosted-files-never-change scope:capability:host-published-assets
def test_what_is_published_goes_everywhere_and_an_older_version_stays_in_the_bucket(bog):
    croaks(bog, "low")
    assert bog.read("art/toad/croak.mp3") == bog.read("site/toad-croak.mp3") == "low"
    assert said(bog, manifest="src/art.json")["file"] == "../art/toad/croak.mp3"
    first = said(bog)["file"]
    assert first.startswith(f"{bog.cdn['url']}/{bog.place}/toad/croak-") and loaded(first) == "low"
    croaks(bog, "high")
    assert loaded(said(bog)["file"]) == "high" and loaded(first) == "low" and bog.read("site/toad-croak.mp3") == "high"
    bog.run("validate")


# docqet:verifies rule:one-place-holds-up-no-other
def test_a_bucket_that_cannot_be_had_holds_nothing_else_up_and_export_goes_on(bog):
    without = dict.fromkeys(KEYS, "")
    bog.made("toad", "croak-s1.mp3", b"low", kind="sfx", what="croak", text="low", seed=1)
    bog.run("publish toad/croak", env=without)
    assert bog.states() == {"toad/croak": "published"} and bog.read("site/toad-croak.mp3") == "low"
    bog.refuses("export", env=without)
    assert not (bog.root / "src/cdn.json").exists() and said(bog, manifest="src/art.json")
    bog.run("export")
    assert loaded(said(bog)["file"]) == "low"


# docqet:verifies capability:restore-published-files
def test_what_git_leaves_out_is_had_back_on_another_computer(bog, tmp_path):
    goes_to(bog, bog.cdn)
    croaks(bog, "low")
    before = len(json.loads(bog.run("validate --json")))
    bog.write(".gitignore", "/art/\n/.assetcraft/published/\n")
    assert len(json.loads(bog.run("validate --json"))) == before + 1, "it says that there's only one other copy"
    bog.run("pull --check")
    bog.commit()
    here = bog.root
    bog.git("clone", "-q", ".", str(tmp_path / "clone"))
    bog.root = tmp_path / "clone"
    assert not bog.files("published")
    manifest = bog.read("src/cdn.json")
    bog.run("pull", env=dict.fromkeys(KEYS, ""))  # by its address, as a player's browser gets it
    assert bog.read(".assetcraft/published/toad/croak.mp3") == "low"
    bog.run("export")
    assert bog.read("art/toad/croak.mp3") == "low" and bog.read("src/cdn.json") == manifest and not bog.changes()
    assert (here / "art/toad/croak.mp3").is_file()


def test_a_file_that_the_bucket_has_lost_is_found_and_sent_again(bog):
    croaks(bog, "low")
    key = f"{bog.place}/toad/{said(bog)['file'].rpartition('/')[2]}"
    urllib.request.urlopen(urllib.request.Request(f"{AT}/assetcraft/{key}", method="DELETE"), timeout=30).close()
    bog.refuses("pull --check")
    bog.run("export --again")
    bog.run("pull --check")
    assert loaded(said(bog)["file"]) == "low"


# docqet:verifies capability:restore-published-files rule:hosted-files-never-change scope:capability:host-published-assets
def test_one_that_is_damaged_there_is_found_and_only_sent_again_once_it_is_gone(bog):
    croaks(bog, "low")
    at = f"{AT}/assetcraft/{bog.place}/toad/{said(bog)['file'].rpartition('/')[2]}"

    def ask(method, data=None):
        urllib.request.urlopen(urllib.request.Request(at, data=data, method=method), timeout=30).close()
    ask("PUT", b"LOW")  # as long as it was
    bog.refuses("pull --check")
    bog.refuses("export --again")
    assert loaded(at) == "LOW", "nothing there is ever written over"
    ask("DELETE")
    bog.run("export --again")
    bog.run("pull --check")
    assert loaded(at) == "low"


# docqet:verifies capability:pack-small-sounds
def test_small_sounds_are_in_packs_once_they_are_exported(bog):
    def heard(name):
        its = said(bog, name)
        return loaded(its["pack"])[its["at"]:its["at"] + its["bytes"]] if "pack" in its else None
    goes_to(bog, bog.cdn | {"packs": True})
    for name in ("croak", "gulp", "splash"):
        croaks(bog, f"a {name}", name)
    assert heard("gulp") is None and loaded(said(bog, "gulp")["file"]) == "a gulp", "until then, each is by itself"
    bog.run("export")
    assert [heard(name) for name in ("croak", "gulp", "splash")] == ["a croak", "a gulp", "a splash"]
    assert len({said(bog, name)["pack"] for name in ("croak", "gulp", "splash")}) == 1
    croaks(bog, "a loud gulp", "gulp")
    assert heard("gulp") is None and heard("splash") == "a splash"
    bog.run("export")
    assert heard("gulp") == "a loud gulp" and heard("splash") == "a splash"
    before = bog.read("src/cdn.json")
    bog.run("export")
    assert bog.read("src/cdn.json") == before


# docqet:verifies capability:pack-small-sounds
def test_a_sound_leaves_its_pack_when_its_doc_has_it_in_another_or_in_none(bog):
    def packs():
        """Which sounds are in each pack, and whether all that's in it is theirs."""
        found = {}
        for name in names:
            if "pack" in (its := said(bog, name)):
                assert loaded(its["pack"])[its["at"]:its["at"] + its["bytes"]] == f"a {name}"
                found.setdefault(its["pack"], []).append(name)
        assert all(len(loaded(pack)) == sum(len(f"a {name}") for name in those) for pack, those in found.items()), "nothing that left is still in it"
        return sorted(found.values())
    names = ["burp", "croak", "gulp", "splash"]
    goes_to(bog, bog.cdn | {"packs": True})
    for name in names:
        croaks(bog, f"a {name}", name)
    bog.run("export")
    assert packs() == [names]
    bog.run("change object:toad '{packs: [{id: first, sounds: [croak, gulp, burp]}]}'")
    assert packs() == [], "until it's exported, each is by itself"
    bog.run("export")
    assert packs() == [["burp", "croak", "gulp"]] and said(bog, "croak")["group"] == "first" and said(bog, "splash")["group"] is False
    bog.run("change object:toad '{packs: [{id: first, sounds: [croak, gulp]}, {id: later, sounds: [spl*]}]}'")
    bog.run("export")
    assert packs() == [["croak", "gulp"], ["splash"]]
    before = bog.read("src/cdn.json")
    bog.run("export")
    assert bog.read("src/cdn.json") == before
    bog.run("change object:toad '{packs: false}'")
    bog.run("export")
    assert packs() == [] and loaded(said(bog)["file"]) == "a croak"
    bog.run("change object:toad '{packs: null}'")
    bog.run("export")
    assert packs() == [names] and "group" not in said(bog)
