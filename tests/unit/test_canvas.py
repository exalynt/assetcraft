"""Which port a project's canvas gets, what's on its boards, when it stops by itself, when it starts again, and what it keeps of each file between starts."""
import json
import os
from pathlib import Path

import numpy as np
import pytest

from assetcraft.canvas import boards, link, shown
from assetcraft.canvas.server import BOARD, SETTLED, UNSEEN, Code, Seen, ports_for
from assetcraft.sound.samples import write

PORT = link.PORTS[0]


@pytest.fixture
def projects(tmp_path, monkeypatch):
    monkeypatch.setattr(link, "HOME", tmp_path / "home")
    return tmp_path / "pond", tmp_path / "street"


# docqet:verifies rule:board-links-keep-working
def test_a_project_keeps_its_port_and_another_takes_that_only_when_there_is_no_other(projects):
    pond, street = projects
    link.remember(pond, PORT)
    assert ports_for(pond)[0] == PORT
    assert ports_for(street)[0] == PORT + 1 and ports_for(street)[-1] == PORT


def test_one_that_was_asked_for_is_kept_too(projects):
    link.remember(projects[0], 6100)
    assert ports_for(projects[0])[:2] == [6100, PORT]


def test_what_was_on_the_canvas_before_there_were_boards_is_the_first_one(tmp_path):
    path = tmp_path / "pond.json"
    path.write_text(json.dumps({"layout": {"pos": {"object:toad": [0, 0]}}, "view": {"zoom": 2}}))
    assert boards.read(path)["boards"] == [{"id": "main", "name": "Main", "layout": {"pos": {"object:toad": [0, 0]}}, "view": {"zoom": 2}}]


def test_what_is_shown_on_a_board_waits_there_until_the_page_has_put_it_on():
    saved = boards.read(Path("nowhere"))
    assert boards.show(saved, "Toad options", ["toad/croak"]) == boards.show(saved, "toad  OPTIONS", ["toad/croak", "toad/hop"]) == "toad-options"
    board = boards.board_of(saved, "toad-options")
    assert (board["name"], board["wants"], board["fresh"]) == ("Toad options", ["toad/croak", "toad/hop"], True)
    assert boards.saved_by_page(saved, {"id": "toad-options", "took": ["toad/croak"], "seen": True, "layout": {"pos": {}}})
    assert (board["wants"], board["fresh"], board["layout"], board["shown"]) == (["toad/hop"], False, {"pos": {}}, ["toad/croak", "toad/hop"])


def test_a_board_that_was_closed_comes_back_only_when_the_page_starts_it():
    saved = boards.read(Path("nowhere"))
    boards.show(saved, "Toad", [])
    boards.close(saved, "toad")
    assert not boards.saved_by_page(saved, {"id": "toad", "layout": {}}) and [b["id"] for b in saved["boards"]] == ["main"]
    assert boards.saved_by_page(saved, {"id": "toad", "name": "Toad", "start": True}) and [b["id"] for b in saved["boards"]] == ["main", "toad"]


def test_what_is_made_goes_on_a_board_that_was_closed_and_brought_back():
    saved = boards.read(Path("nowhere"))
    boards.show(saved, "Toad", ["toad/croak"])
    was = dict(boards.board_of(saved, "toad"))
    boards.close(saved, "toad")
    boards.saved_by_page(saved, {**was, "start": True})
    back = boards.with_it(saved, "toad/croak")
    assert (back["shown"], back["wants"], back["at"]) == (was["shown"], was["wants"], was["at"])


def test_names_that_differ_only_in_letters_an_address_cannot_have_are_different_boards():
    ids = [boards.id_of(name) for name in ("ボス", "敵", "Boss", "Pokémon", "Poke\u0301mon")]
    assert ids == ["30dc-30b9", "6575", "boss", "pok-e9-mon", "pok-e9-mon"]  # as boards.test.ts has them
    assert all(BOARD.fullmatch(id) for id in ids)


def test_main_is_always_there_first_and_called_main(tmp_path):
    path = tmp_path / "pond.json"
    path.write_text(json.dumps({"boards": [{"id": "toad", "name": "Toad"}, {"id": "main", "name": "Mine"}]}))
    kept = boards.Boards(path)
    kept.change(lambda saved: (boards.close(saved, "main"), boards.order(saved, ["toad", "main"])))
    assert [(b["id"], b["name"]) for b in kept.all()["boards"]] == [("main", "Main"), ("toad", "Toad")]


def test_what_is_made_goes_to_the_board_it_was_last_shown_on():
    saved = boards.read(Path("nowhere"))
    boards.show(saved, "Idle", ["troll/idle@idle-s2"])
    boards.show(saved, "Troll", ["troll"])
    boards.show(saved, "Pond", ["scene:pond"])
    assert [boards.with_it(saved, spot)["name"] for spot in ("troll/idle", "troll/roar", "scene:pond")] == ["Troll", "Troll", "Pond"]
    assert boards.with_it(saved, "toad/croak") is None
    boards.show(saved, "Both", ["troll/idle", "scene:pond"])
    boards.show(saved, "Idle", ["troll/idle"])
    assert boards.with_it(saved, "troll/idle", "scene:pond")["name"] == "Both" and boards.with_it(saved, "troll/idle", "toad/croak") is None


def test_boards_go_in_the_order_the_page_has_them_and_one_it_does_not_know_yet_stays_last():
    saved = boards.read(Path("nowhere"))
    for name in ("Toad", "Newt", "Pond"):
        boards.show(saved, name, [])
    boards.order(saved, ["pond", "main", "toad"])
    assert [b["id"] for b in saved["boards"]] == ["pond", "main", "toad", "newt"]


# docqet:verifies rule:board-links-keep-working
def test_a_board_that_the_user_renamed_is_found_by_its_new_name():
    saved = boards.read(Path("nowhere"))
    boards.saved_by_page(saved, {"id": "board-2", "name": "Troll", "start": True})
    assert boards.show(saved, "troll", ["troll/idle"]) == "board-2" and len(saved["boards"]) == 2


# docqet:verifies rule:agent-leaves-own-boards-alone
def test_the_users_own_board_is_only_used_when_it_is_named():
    saved = boards.read(Path("nowhere"))
    boards.saved_by_page(saved, {"id": "troll", "name": "Troll", "start": True})
    assert [boards.show(saved, "troll", ["troll"], named=False) for _ in range(2)] == ["troll-2", "troll-2"]
    assert "shown" not in boards.board_of(saved, "troll") and boards.show(saved, "troll", ["troll"]) == "troll"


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


def test_it_starts_again_once_assetcraft_has_changed_and_stays_the_same_for_a_moment(tmp_path):
    code, now = tmp_path / "assetcraft", [0.0]
    (code / "canvas").mkdir(parents=True)
    (code / "canvas" / "game.py").write_text("A = 1\n")
    seen = Code(code, clock=lambda: now[0])
    (code / "canvas" / "app.js").write_text("built")  # only its Python is run by the server
    now[0] += SETTLED
    assert not seen.changed()
    (code / "canvas" / "game.py").write_text("A = 2\n")
    os.utime(code / "canvas" / "game.py", ns=(1, 1))
    assert not seen.changed()
    now[0] += SETTLED - 1
    (code / "canvas" / "label.py").write_text("")  # it's still being changed
    assert not seen.changed()
    now[0] += SETTLED
    assert seen.changed()


def test_a_sound_is_decoded_again_at_the_next_start_only_once_it_was_made_again(tmp_path, monkeypatch):
    monkeypatch.setattr(shown, "HOME", tmp_path / "home")
    monkeypatch.setattr(shown, "KNOWN", {})
    (tmp_path / ".assetcraft" / "drafts").mkdir(parents=True)
    croak, hop = tmp_path / "croak.mp3", tmp_path / "hop.mp3"
    for path in (croak, hop):
        write(path, np.zeros((24000, 1)), 24000)
    assert [shown.shown(p)["sound"]["seconds"] for p in (croak, hop)] == [1, 1]
    shown.keep(tmp_path, ["croak.mp3", "hop.mp3"])
    shown.KNOWN.clear()  # as it is when the canvas starts again
    write(hop, np.zeros((48000, 1)), 24000)
    shown.recall(tmp_path)
    decoded = []
    monkeypatch.setattr(shown, "sound_of", lambda p: decoded.append(p.name) or (2, []))
    assert [shown.shown(p)["sound"]["seconds"] for p in (croak, hop)] == [1, 2]
    assert decoded == ["hop.mp3"]
