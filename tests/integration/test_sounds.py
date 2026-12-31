"""Variations of a sound effect, which start from the sound itself."""
import json

import pytest
from stand_ins import Speaker


@pytest.fixture
def speaker():
    with Speaker() as server:
        yield server


@pytest.fixture
def step(game, speaker):
    """A robot's footstep, published."""
    game.env["COMFYUI_URL"] = f"http://{speaker.address}"
    game.run('sfx "a heavy iron foot comes down" --name robot/step -d 2')
    game.run("publish robot/step")
    return game


# docqet:verifies capability:vary-sound-effect
def test_a_variation_starts_from_the_sound_and_has_its_words(step, speaker):
    step.run("sfx --like robot/step --name robot/step-2 -n 2")
    first, second = speaker.asked[-2:]
    assert first["pos"]["inputs"]["text"] == "a heavy iron foot comes down" and first["latent"]["class_type"] == "VAEEncodeAudio"
    assert first["sound"] == second["sound"] and first["sample"]["inputs"]["noise_seed"] != second["sample"]["inputs"]["noise_seed"]


# docqet:verifies capability:make-sound-effect
def test_without_it_nothing_is_asked_differently(step, speaker):
    assert speaker.asked[0]["latent"] == {"class_type": "EmptyLatentAudio", "inputs": {"seconds": 2.0, "batch_size": 1}}
    assert speaker.asked[0]["sample"]["class_type"] == "KSampler" and len(speaker.asked[0]) == 8


def test_a_published_variation_can_be_made_again_from_what_git_has(step, speaker, tmp_path):
    step.run("sfx --like robot/step --name robot/step-2")
    step.run("publish robot/step-2")
    record = step.record("robot/step-2", "sfx")
    assert record["recipe"][0]["from"] == ["step.mp3"] and "step.mp3" in record["files"]
    assert str(step.root) not in json.dumps(record)
    step.commit()
    there = step.elsewhere(tmp_path / "there")
    there.env["COMFYUI_URL"] = step.env["COMFYUI_URL"]
    there.run(f"sfx --like {there.source('robot/step-2', 'sfx', 'step.mp3')} 'a heavy iron foot comes down' --name robot/step-2")
    assert speaker.asked[-1] == speaker.asked[-2]


def test_one_of_a_draft(step, speaker):
    step.run('sfx "a hiss" --name robot/hiss')
    step.run("sfx --like robot/hiss --name robot/hiss-2")
    assert speaker.asked[-1]["pos"]["inputs"]["text"] == "a hiss"


# docqet:verifies capability:filter-sound
def test_a_sound_put_through_filters_is_another_version_of_it(game, speaker):
    game.env["COMFYUI_URL"] = f"http://{speaker.address}"
    game.run('sfx "a hiss" --name robot/hiss')
    made = game.run("filter .assetcraft/drafts/robot/hiss-s1.mp3 --filter reverse --filter 'reverb room=0.8'").split()[0]
    game.run("publish robot/hiss@B")
    recipe = game.record("robot/hiss", "sfx")["recipe"]
    assert made.endswith("hiss-s1-filtered.mp3") and [list(f) for s in recipe for f in s.get("filters", [])] == [["reverse"], ["reverb"]]
    assert recipe[1]["text"] == "a hiss"


# docqet:verifies rule:sound-edits-make-another-version
def test_every_other_version_of_a_published_sound_is_a_draft_of_it(step):
    sound = ".assetcraft/published/robot/step.mp3"
    for line in (f"filter {sound} --filter reverse", f"level {sound} --to -30", f"encode {sound} --format opus"):
        step.run(line)
    assert [p.name for p in (step.root / sound).parent.iterdir()] == ["step.mp3"]
    [asset] = json.loads(step.run("show robot/step --json"))
    assert (asset["type"], len(list(step.draft_folder("robot").glob("step*")))) == ("sfx", 3)


# docqet:verifies rule:sound-edits-make-another-version
def test_changing_a_sound_never_writes_over_a_file(step):
    (step.root / "mine.mp3").write_bytes((step.root / ".assetcraft/published/robot/step.mp3").read_bytes())
    step.run("encode mine.mp3 --format flac")
    was = (step.root / "mine.mp3").read_bytes()
    step.refuses("encode mine.mp3")
    step.refuses("encode mine.flac -o mine.mp3")
    step.run("encode mine.flac")
    step.refuses("loop mine.flac -o mine.mp3")
    assert (step.root / "mine.mp3").read_bytes() == was and (step.root / "mine-2.mp3").is_file()
