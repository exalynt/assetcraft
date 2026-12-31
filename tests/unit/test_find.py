"""How much of a long list is printed, and what is found by words."""
import pytest

from assetcraft.project.assets import Asset
from assetcraft.project.find import LEAST, MOST, ROOM, WIDE, Finder, few, room_for


def published(n, object="troll"):
    return [Asset(object, f"line-{i}", "voice", "voice", published={"recipe": [{"text": f"Line {i}, all mine"}]}) for i in range(n)]


@pytest.mark.parametrize("sizes, most", [
    pytest.param([ROOM], None, id="all of it when there's room"),
    pytest.param([ROOM + 1], MOST, id="one large object"),
    pytest.param([4] * 1000, LEAST, id="some of each, however many there are"),
])
def test_a_list_has_room_for(sizes, most):
    lists = [published(n) for n in sizes]
    assert room_for(lists) == most and room_for(lists, everything=True) is None


# docqet:verifies rule:short-list-says-so
def test_what_is_still_to_be_done_is_printed_first():
    assets = published(9)
    assets[7].published = None
    assert [x.id for x in few(assets, 3)] == ["line-0", "line-1", "line-7"] and few(assets, None) == assets


@pytest.fixture
def finder(tmp_path):
    return lambda words: Finder(tmp_path, words)


def test_every_word_has_to_be_there_in_any_order_and_a_whole_phrase_comes_first(finder):
    assets = published(3)
    assets[0].published["recipe"][0]["text"] = "Mine, all of it, on line 2"
    assert [x.id for x, _ in finder("LINE 2").found(assets)] == ["line-0", "line-2"]
    assert [x.id for x, _ in finder("2, all").found(assets)] == ["line-2"]
    assert not finder("line gold").found(assets) and len(finder("line gold").found(assets, "The gold troll")) == 3


def test_a_song_is_found_by_its_lyrics(finder):
    song = Asset("bog", "theme", "music", "music", published={"recipe": [{"prompt": "a slow waltz", "lyrics": "Down where the lanterns drown"}]})
    assert [x.id for x, _ in finder("lanterns drown").found([*published(2), song])] == ["theme"]


def test_a_long_text_is_cut_to_what_was_found(finder):
    assets = published(1)
    assets[0].published["recipe"][0]["text"] = "a " * 500 + "needle" + " b" * 500
    [(_, part)] = finder("needle").found(assets)
    assert "needle" in part and len(part) <= WIDE + 6
