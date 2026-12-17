"""Routing checks: why other apps can't hear VoxShift."""
import pytest

from voxshift.audio import engine
from voxshift.audio.cable import Cable
from voxshift.diagnostics import find_issues
from voxshift.settings import Settings

CABLE_IN, CABLE_OUT = "CABLE Input (VB-Audio Virtual Cable)", "CABLE Output (VB-Audio Virtual Cable)"
MIC, SPEAKERS = "Microphone (USB Audio Device)", "Speakers (Realtek(R) Audio)"
CABLES = [Cable("VB-CABLE", CABLE_IN, CABLE_OUT)]


def codes(*a, **k):
    return [i.code for i in find_issues(*a, **k)]


def test_a_working_setup_has_no_issues():
    assert codes(CABLE_IN, MIC, SPEAKERS, CABLES, Settings()) == []
    assert codes("CABLE In 16ch (VB-Audio Virtual Cable)", MIC, SPEAKERS, CABLES) == []


def test_voice_sent_to_the_speakers_is_flagged():
    issues = find_issues(SPEAKERS, MIC, SPEAKERS, CABLES)
    assert [i.code for i in issues] == ["output-not-virtual"]
    assert SPEAKERS in issues[0].text


def test_missing_cable_is_flagged_once():
    assert codes(SPEAKERS, MIC, SPEAKERS, []) == ["no-cable"]
    assert codes(None, MIC, SPEAKERS, []) == ["no-cable"]


def test_cable_as_a_windows_default_device_is_flagged():
    assert codes(CABLE_IN, CABLE_OUT, CABLE_IN, CABLES) == ["default-output-is-cable", "default-mic-is-cable"]


def test_mute_and_voice_switch_are_reported():
    assert codes(CABLE_IN, MIC, SPEAKERS, CABLES, Settings(mic_muted=True, voice_enabled=False)) == ["muted", "voice-off"]


@pytest.fixture
def devices(monkeypatch):
    """Fake PortAudio: [0] the cable's capture end, [1] a real microphone, [2] cable playback, [3] speakers."""
    devs = [{"name": CABLE_OUT, "hostapi": 0, "max_input_channels": 2, "max_output_channels": 0},
            {"name": MIC, "hostapi": 0, "max_input_channels": 1, "max_output_channels": 0},
            {"name": CABLE_IN, "hostapi": 0, "max_input_channels": 0, "max_output_channels": 2},
            {"name": SPEAKERS, "hostapi": 0, "max_input_channels": 0, "max_output_channels": 2}]
    devs = [{**d, "index": i} for i, d in enumerate(devs)]
    api = {"name": "Windows WASAPI", "default_input_device": 0, "default_output_device": 3}
    monkeypatch.setattr(engine.sd, "query_devices", lambda i=None: devs if i is None else devs[i])
    monkeypatch.setattr(engine.sd, "query_hostapis", lambda i=None: [api] if i is None else api)
    return api


def test_default_microphone_is_never_the_cable(devices):
    # Windows made the virtual cable its default recording device: recording from it would
    # loop VoxShift's own output back in and other apps would hear silence
    assert engine.resolve_device(None, "input", "Windows WASAPI") == 1
    assert engine.resolve_device("", "input", "Windows WASAPI") == 1
    assert engine.default_device_name("input", "Windows WASAPI") == CABLE_OUT


def test_a_real_default_microphone_is_kept(devices):
    devices["default_input_device"] = 1
    assert engine.resolve_device(None, "input", "Windows WASAPI") == 1


def test_an_explicitly_chosen_cable_is_respected(devices):
    assert engine.resolve_device(CABLE_OUT, "input", "Windows WASAPI") == 0


def test_only_a_cable_to_record_from(devices, monkeypatch):
    devs = engine.sd.query_devices()
    monkeypatch.setattr(engine.sd, "query_devices", lambda i=None: (devs[:1] + devs[2:]) if i is None else devs[i])
    assert engine.resolve_device(None, "input", "Windows WASAPI") == 0  # nothing better: keep the default


def test_default_output_is_untouched(devices):
    assert engine.resolve_device(None, "output", "Windows WASAPI") == 3
