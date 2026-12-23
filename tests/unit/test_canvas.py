"""Which port a project's canvas gets, what's in a link to it, and when it stops by itself."""
import pytest

from assetcraft.canvas import link
from assetcraft.canvas.server import UNSEEN, Seen, ports_for

PORT = link.PORTS[0]


@pytest.fixture
def projects(tmp_path, monkeypatch):
    monkeypatch.setattr(link, "HOME", tmp_path / "home")
    return tmp_path / "pond", tmp_path / "street"


def test_a_project_keeps_its_port_and_another_takes_that_only_when_there_is_no_other(projects):
    pond, street = projects
    link.remember(pond, PORT)
    assert ports_for(pond)[0] == PORT
    assert ports_for(street)[0] == PORT + 1 and ports_for(street)[-1] == PORT


def test_one_that_was_asked_for_is_kept_too(projects):
    link.remember(projects[0], 6100)
    assert ports_for(projects[0])[:2] == [6100, PORT]


def test_what_is_in_an_address_cannot_break_it():
    assert link.address(PORT, "toad/croak@my croak#2") == f"http://127.0.0.1:{PORT}/#toad/croak@my%20croak%232"
    assert link.address(PORT, "toad/croak", "scene:pond", "toad/croak@a,b") == f"http://127.0.0.1:{PORT}/#toad/croak,scene:pond,toad/croak@a%2Cb"


def test_one_started_by_itself_stops_only_once_nobody_has_had_it_open_for_an_hour():
    now = [0.0]
    seen = Seen(clock=lambda: now[0])
    now[0] = UNSEEN
    assert not seen.gone()
    seen.here(1)  # a page that's seen
    now[0] += UNSEEN * 2
    assert not seen.gone()
    seen.here(-1)  # and then hidden, saying it's still there
    now[0] += UNSEEN - 60
    seen.here()
    now[0] += UNSEEN
    assert not seen.gone()
    now[0] += 1
    assert seen.gone()
