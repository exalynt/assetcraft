"""Where the keys of a bucket come from, and what `login` saves."""
import getpass
import sys
from types import SimpleNamespace

import pytest

from assetcraft.game import login
from assetcraft.shared import keys
from assetcraft.shared.bucket import Bucket, Failed
from assetcraft.shared.destinations import Destination

CDN = Destination("cdn", "bog/{object}/{asset}", bucket="art", endpoint="https://s3.example.com")
ID, SECRET, TOKEN = keys.names_of("cdn")


@pytest.fixture(autouse=True)
def nothing_yet(tmp_path, monkeypatch):
    for name in (ID, SECRET, TOKEN):
        monkeypatch.delenv(name, raising=False)
    for module in (keys, login):
        monkeypatch.setattr(module, "SAVED", tmp_path / "home/keys.json")


def test_saved_keys_are_for_that_bucket_wherever_it_is_used():
    assert keys.keys_of(CDN) is None
    keys.save(CDN, keys.Keys("me", "secret"))
    same, other = (Destination("art", CDN.path, bucket=name, endpoint=CDN.endpoint + "/") for name in ("art", "music"))
    assert keys.keys_of(CDN) == keys.keys_of(same) == keys.Keys("me", "secret") and keys.keys_of(other) is None
    assert keys.save(CDN, None) and keys.keys_of(CDN) is None


@pytest.mark.skipif(sys.platform == "win32", reason="Windows keeps a user's own folder to that user")
# docqet:verifies rule:storage-keys-never-in-the-project
def test_only_this_user_can_read_what_is_saved():
    keys.save(CDN, keys.Keys("me", "secret"))
    assert keys.SAVED.stat().st_mode & 0o777 == 0o600 and [p.name for p in keys.SAVED.parent.iterdir()] == ["keys.json"]


def test_the_environment_goes_first(monkeypatch):
    keys.save(CDN, keys.Keys("me", "secret"))
    monkeypatch.setenv(ID, "ci")
    with pytest.raises(keys.NoKeys):
        keys.keys_of(CDN)
    monkeypatch.setenv(SECRET, "its secret")
    monkeypatch.setenv(TOKEN, "a token")
    assert keys.keys_of(CDN) == keys.Keys("ci", "its secret", "a token")


# docqet:verifies rule:storage-keys-never-in-the-project
def test_a_secret_is_never_shown_with_its_keys():
    assert "hidden" not in repr(keys.Keys("me", "hidden", "hidden too"))


@pytest.fixture
def typed(monkeypatch):
    """Someone who types these keys in a terminal, for a bucket that does this with them."""
    def those(takes, terminal=True):
        answers = iter(["me", "secret"])
        monkeypatch.setattr(login, "the_bucket", lambda where: CDN)
        monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: terminal))
        monkeypatch.setattr(getpass, "getpass", lambda _: next(answers))
        monkeypatch.setattr(Bucket, "takes_keys", takes)
        login.login(SimpleNamespace(where="cdn"))
    return those


@pytest.mark.parametrize("says", [True, False], ids=["it takes them", "it doesn't say"])
def test_logging_in_saves_them_and_shows_no_secret(typed, capsys, says):
    typed(lambda _: says)
    assert keys.keys_of(CDN) == keys.Keys("me", "secret") and "secret" not in capsys.readouterr().out


def refuse(_):
    raise Failed("no")


@pytest.mark.parametrize("takes, terminal", [(refuse, True), (lambda _: True, False)], ids=["the bucket refuses them", "no terminal"])
def test_nothing_is_saved_otherwise(typed, takes, terminal):
    with pytest.raises(SystemExit):
        typed(takes, terminal)
    assert not keys.SAVED.exists()
