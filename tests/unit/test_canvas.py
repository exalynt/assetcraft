"""Which port a project's canvas gets."""
import pytest

from assetcraft.canvas import link
from assetcraft.canvas.server import ports_for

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
