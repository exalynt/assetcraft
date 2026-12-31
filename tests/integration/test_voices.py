"""An object speaks in one saved voice, and the project keeps it, so that its next line sounds like its last."""
import json
import re
import shutil

import pytest
from stand_ins import Speaker

WIZARD = """---
assetcraft: object
id: wizard
name: The wizard
description: He keeps the shop.  # and the cat
sound: Dry and slow.
{more}---
"""
KEPT = ["wizard-voice.json", "wizard-voice.mp3"]


@pytest.fixture
def speaker():
    with Speaker() as server:
        yield server


@pytest.fixture
def shop(game, speaker):
    """A wizard with a voice that's saved, and nothing published."""
    game.env["COMFYUI_URL"] = f"http://{speaker.address}"
    game.write(".assetcraft/objects/wizard.md", WIZARD.format(more=""))
    game.run('voice "Welcome, traveller." --voice "an old man" --name wizard/audition')
    game.said = game.run('voice-profile create "Wizard voice" --from .assetcraft/drafts/wizard/audition-s1.mp3')
    return game


def speak(game, line="hello", more=""):
    return game.run(f'voice "Hello." --name wizard/{line} {more}')


def names(game, voice):
    game.write(".assetcraft/objects/wizard.md", WIZARD.format(more=f"voice: {voice}\n"))


# docqet:verifies capability:give-character-voice
def test_saving_one_says_how_to_have_the_object_speak_in_it(shop):
    shop.run(re.search("assetcraft (change object:wizard .+)", shop.said)[1])
    assert "voice: Wizard voice\n" in shop.read(".assetcraft/objects/wizard.md")


# docqet:verifies capability:speak-line rule:character-keeps-its-voice
def test_a_line_is_in_the_voice_that_its_object_has(shop, speaker):
    shop.refuses('voice "Hello." --name wizard/hello')
    names(shop, "Wizard voice")
    speak(shop)
    assert speaker.asked[-1]["tts"]["inputs"]["ref_text"] == "Welcome, traveller."


def test_a_run_sends_all_its_lines_at_once_and_loads_the_voice_model_once(shop, speaker):
    loads, sent, waited = speaker.loads, len(speaker.asked), len(speaker.waited)
    shop.run('voice "One." "Two." --profile wizard-voice -n 2 --name wizard/lines')
    assert speaker.loads == loads + 1
    assert min(speaker.waited[waited:]) == sent + 4


def test_publishing_a_line_keeps_its_voice_and_says_whose_it_is(shop):
    speak(shop, more="--profile wizard-voice")
    assert not shop.files("voices")
    shop.run("publish wizard/hello")
    assert shop.files("voices") == KEPT
    assert set(json.loads(shop.read(".assetcraft/voices/wizard-voice.json"))) == {"name", "transcript", "audio_file", "description", "consented", "created"}
    doc = shop.read(".assetcraft/objects/wizard.md")
    assert "sound: Dry and slow.\nvoice: Wizard voice\nassets:" in doc and "shop.  # and the cat" in doc


# docqet:verifies rule:character-keeps-its-voice
def test_another_computer_makes_the_next_line_in_the_same_voice(shop, speaker, tmp_path):
    speak(shop, more="--profile wizard-voice")
    shop.run("publish wizard/hello")
    shop.commit()
    there = shop.elsewhere(tmp_path / "there")
    there.env["COMFYUI_URL"] = shop.env["COMFYUI_URL"]
    speak(there, "bye")
    assert speaker.asked[-1]["ref"] == speaker.asked[-2]["ref"], "the same clip was sent"
    there.run("validate")


def test_a_published_voice_outlives_the_one_on_this_computer(shop):
    speak(shop, more="--profile wizard-voice")
    shop.run("publish wizard/hello")
    shop.run("voice-profile delete wizard-voice")
    assert shop.files("voices") == KEPT and not list((shop.data / "voices").iterdir())
    shop.run('voice "Hm." --voice "a young man" --name wizard/other')
    shop.refuses('voice-profile create "Wizard voice" --from .assetcraft/drafts/wizard/other-s1.mp3')
    speak(shop, "bye")


def test_one_that_was_replaced_since_is_not_kept_for_an_old_line(shop):
    speak(shop, more="--profile wizard-voice")
    shop.run("voice-profile delete wizard-voice")
    shop.run('voice "Hm." --voice "a young man" --name wizard/other')
    shop.run('voice-profile create "Wizard voice" --from .assetcraft/drafts/wizard/other-s1.mp3')
    shop.run("publish wizard/hello")
    assert not shop.files("voices")


# docqet:verifies rule:real-voice-only-with-agreement
def test_a_real_persons_voice_is_only_shared_when_that_is_asked_for(shop):
    shutil.copy(shop.draft_folder("wizard") / "audition-s1.mp3", shop.root / "me.mp3")
    shop.run('voice-profile create "Me" --from me.mp3 --transcript "Welcome." --consented')
    speak(shop, more="--profile me")
    shop.run("publish wizard/hello")
    assert not shop.files("voices")
    shop.run("voice-profile keep me")
    assert shop.files("voices") == ["me.json", "me.mp3"]


# docqet:verifies rule:real-voice-only-with-agreement
def test_a_voice_saved_from_a_line_in_a_real_persons_is_theirs_too(shop):
    shutil.copy(shop.draft_folder("wizard") / "audition-s1.mp3", shop.root / "me.mp3")
    shop.run('voice-profile create "Me" --from me.mp3 --transcript "Welcome." --consented')
    speak(shop, more="--profile me")
    shop.run("cut .assetcraft/drafts/wizard/hello-s1.mp3 --to 1200")
    shop.run("level .assetcraft/drafts/wizard/hello-s1-cut.mp3 --to -30")
    shop.run('voice-profile create "Again" --from .assetcraft/drafts/wizard/hello-s1-cut-level.mp3 --transcript "Hello."')
    speak(shop, "bye", "--profile again")
    shop.run("publish wizard/bye")
    assert not shop.files("voices")
    shop.run("level .assetcraft/published/wizard/bye.mp3 --to -30")  # nothing beside it says whose voice it's in
    shop.refuses('voice-profile create "Third" --from .assetcraft/drafts/wizard/bye-level.mp3 --transcript "Hello."')


def test_two_names_in_another_script_are_two_voices(shop, speaker):
    shop.run('voice "Hm." --voice "a young man" --name wizard/other')
    shop.run('voice-profile create "ボス" --from .assetcraft/drafts/wizard/audition-s1.mp3')
    shop.refuses('voice "Hello." --name wizard/hello --profile 敵')
    shop.run('voice-profile create "敵" --from .assetcraft/drafts/wizard/other-s1.mp3')
    speak(shop, more="--profile 敵")
    assert speaker.asked[-1]["tts"]["inputs"]["ref_text"] == "Hm."
    shop.run("voice-profile delete ボス")
    speak(shop, "bye", "--profile 敵")


def test_validate_says_what_an_older_project_lacks(shop):
    speak(shop, more="--profile wizard-voice")
    shop.run("publish wizard/hello")
    shutil.rmtree(shop.root / ".assetcraft" / "voices")
    shop.replace(".assetcraft/objects/wizard.md", "^voice: .*\n", "")
    assert "assetcraft voice-profile keep wizard-voice" in shop.run("validate")
    shop.run("voice-profile keep wizard-voice")
    assert shop.files("voices") == KEPT


def test_one_that_nothing_speaks_in_can_go(shop):
    shop.run("voice-profile keep wizard-voice")
    shop.run("voice-profile delete wizard-voice")
    assert not shop.files("voices")


@pytest.fixture
def drone(shop):
    """A voice that every line in it goes through a robot's filters, with one of two beeps before it, and one line in it published."""
    for beep in ("beep", "chirp"):
        shop.run(f'sfx "a short {beep}" --name wizard/{beep}')
        shop.run(f"publish wizard/{beep}")
    shop.run("voice-profile create Drone --from .assetcraft/drafts/wizard/audition-s1.mp3 --filter 'ring hz=55' --filter 'comb ms=9 feedback=0.6' "
             "--filter 'layer wizard/beep,wizard/chirp place=before'")
    speak(shop, more="--profile drone")
    shop.run("publish wizard/hello")
    return shop


# docqet:verifies capability:give-character-voice
def test_a_line_through_its_voices_filters_is_made_again_the_same_on_another_computer(drone, tmp_path):
    published = drone.root / next(iter(drone.record("wizard/hello", "voice")["finished"]))
    drone.commit()
    there = drone.elsewhere(tmp_path / "there")
    there.env["COMFYUI_URL"] = drone.env["COMFYUI_URL"]
    speak(there, "hello", "--profile drone")
    speak(there, "plain", "--profile drone --filter none")
    assert (there.draft_folder("wizard") / "hello-s1.mp3").read_bytes() == published.read_bytes()
    assert (there.draft_folder("wizard") / "plain-s1.mp3").read_bytes() != published.read_bytes()


def test_a_voice_given_other_filters_says_how_to_make_its_published_lines_again(drone):
    published = drone.root / next(iter(drone.record("wizard/hello", "voice")["finished"]))
    said = drone.run("voice-profile change drone --filter 'ring hz=35 mix=0.55'")
    assert json.loads(drone.read(".assetcraft/voices/drone.json"))["filters"] == [{"ring": {"hz": 35, "mix": 0.55}}]
    command = re.search(r"assetcraft (voice .+)", said)[1]
    assert command in drone.run("show wizard")
    drone.run(command)
    speak(drone, "new", "--profile drone")
    again = (drone.draft_folder("wizard") / "hello-s1.mp3").read_bytes()
    assert again == (drone.draft_folder("wizard") / "new-s1.mp3").read_bytes() and again != published.read_bytes()


# docqet:verifies capability:cut-sound rule:sound-edits-make-another-version
def test_a_part_of_a_line_is_another_version_of_it_and_is_published_with_how_it_was_made(drone):
    speak(drone, more="--profile drone")
    line = drone.draft_folder("wizard") / "hello-s1.mp3"
    whole, command = line.read_bytes(), "cut .assetcraft/drafts/wizard/hello-s1.mp3 --from 500 --to 740 --fade 10,10"
    made, second = (drone.run(command).split()[0] for _ in range(2))
    assert made.endswith("hello-s1-cut.mp3") and second != made and line.read_bytes() == whole
    drone.refuses(f"{command} -o {made}")
    drone.run(f"publish {made}")
    record = drone.record("wizard/hello", "voice")
    part, spoken = record["recipe"]
    assert part["cut"] == [500, 740] and part["fade"] == [10, 10] and part["from"] == ["hello-s1.mp3"] and "hello-s1.mp3" in record["files"]
    assert all(part[key] == spoken[key] for key in ("what", "kind", "text", "profile", "seed", "filters"))
    said = drone.run("voice-profile change drone --filter 'ring hz=35 mix=0.55'")
    assert "and then" in re.search(r"assetcraft voice .+", said)[0]

    shorter = drone.run(f"cut {next(iter(record['finished']))} --to 100").split()[0]
    assert (drone.root / shorter).parent == drone.draft_folder("wizard")
    drone.run(f"publish {shorter}")
    again = drone.record("wizard/hello", "voice")["recipe"][0]
    assert again["cut"] == [0, 100] and all(again[key] == spoken[key] for key in ("what", "kind", "text", "profile", "seed", "filters"))
    assert "and then" in re.search(r"assetcraft voice .+", drone.run("show wizard"))[0]


def test_a_voice_is_saved_from_a_part_of_a_line_only_with_the_words_in_it(shop):
    shop.run("cut .assetcraft/drafts/wizard/audition-s1.mp3 --to 1200")
    command = "voice-profile create Short --from .assetcraft/drafts/wizard/audition-s1-cut.mp3"
    shop.refuses(command)
    shop.run(f"{command} --transcript Welcome")


def test_a_voice_is_never_saved_from_a_copy_of_a_line_that_went_through_filters(drone):
    speak(drone, more="--profile drone")
    drone.run("level .assetcraft/drafts/wizard/hello-s1.mp3 --to -30")
    drone.refuses('voice-profile create Bad --from .assetcraft/drafts/wizard/hello-s1-level.mp3 --transcript "Hello."')


def test_a_line_whose_layer_was_published_again_says_how_to_make_it_again(drone):
    drone.run('sfx "a longer beep" --name wizard/beep')
    drone.run("publish wizard/beep")
    drone.run(re.search(r"To make it again: assetcraft (voice .+)", drone.run("show wizard"))[1])
    drone.run("publish wizard/hello")
    assert "assetcraft voice" not in drone.run("show wizard")


def test_a_sound_that_a_voice_layers_is_only_deleted_once_nothing_does(drone):
    drone.run('sfx "a hum" --name wizard/hum')
    drone.run("publish wizard/hum")
    drone.run("delete wizard/hum --yes")
    drone.refuses("delete wizard/chirp --yes")
    assert (drone.root / ".assetcraft/published/wizard/chirp.mp3").is_file() and not (drone.root / ".assetcraft/published/wizard/hum.mp3").exists()


def test_a_voice_layers_what_it_did_once_its_object_is_renamed(drone):
    drone.run("rename object:wizard object:mage")
    layer = json.loads(drone.read(".assetcraft/voices/drone.json"))["filters"][-1]["layer"]
    assert layer["sound"] == ["mage/beep", "mage/chirp"]
    drone.run('voice "Hello." --name mage/hello --profile drone')
