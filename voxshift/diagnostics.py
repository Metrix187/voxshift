"""Audio routing checks and a plain-text report for bug reports.

"Other apps can't hear me" is almost always routing: the voice goes somewhere
other than the virtual microphone, or Windows made the virtual cable its
default device. ``find_issues`` names those cases; ``report`` adds the device
list and a loopback test so a problem can be diagnosed from one paste.
"""
from __future__ import annotations

import platform
from dataclasses import dataclass

from .audio.cable import Cable, find_cables, is_cable_capture, is_cable_playback


@dataclass
class Issue:
    # no-cable | output-not-virtual | default-output-is-cable | default-mic-is-cable | muted | voice-off
    code: str
    text: str


def find_issues(output: str | None, default_in: str | None, default_out: str | None,
                cables: list[Cable], settings=None) -> list[Issue]:
    """What stops other apps from hearing VoxShift, most important first.

    ``output`` is the device the voice is sent to (None when no device could be
    chosen); the defaults are Windows' default recording / playback devices."""
    issues = []
    if not cables:
        issues.append(Issue("no-cable", "No virtual microphone is installed, so Discord, OBS and games "
                                        "can't hear VoxShift."))
    elif output and not is_cable_playback(output):
        issues.append(Issue("output-not-virtual", f"Your voice is going to “{output}”, so Discord, OBS and "
                                                  "games can't hear it."))
    if default_out and is_cable_playback(default_out):
        issues.append(Issue("default-output-is-cable",
                            f"Windows plays all of your PC's sound into the virtual microphone (“{default_out}” "
                            "is the default output). Make your speakers or headphones the default."))
    if default_in and is_cable_capture(default_in):
        issues.append(Issue("default-mic-is-cable",
                            f"Windows' default microphone is the virtual microphone (“{default_in}”); VoxShift "
                            "uses a real microphone instead unless you pick one in Settings."))
    if settings is not None and settings.mic_muted:
        issues.append(Issue("muted", "“Mute mic” is on in VoxShift, so other apps hear silence."))
    if settings is not None and not settings.voice_enabled:
        issues.append(Issue("voice-off", "“Voice changer” is switched off, so other apps hear your normal voice."))
    return issues


def _mic_level_db(device: int, hostapi: str, seconds: float = 0.5) -> float:
    import time

    import numpy as np
    import sounddevice as sd
    ext = sd.WasapiSettings(auto_convert=True) if hostapi == "Windows WASAPI" else None
    chunks = []
    with sd.InputStream(device=device, samplerate=48000, channels=1, dtype="float32", extra_settings=ext,
                        callback=lambda d, f, t, s: chunks.append(d[:, 0].copy())):
        time.sleep(seconds)
    x = np.concatenate(chunks) if chunks else np.zeros(1)
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9))


def report(settings=None, hostapi: str | None = None, test: bool = True) -> str:
    """Everything needed to see where the voice goes. Device names only: nothing personal."""
    import sys

    from . import __version__
    from .audio.cable import self_test
    from .audio.engine import default_device_name, default_hostapi, list_devices, resolve_device
    from .settings import Settings
    s = settings or Settings.load()
    api = hostapi or default_hostapi()
    from .paths import PACKAGED
    kind = "Store app" if PACKAGED else "installed app" if getattr(sys, "frozen", False) else "source"
    lines = [f"VoxShift {__version__} ({kind}), "
             f"{platform.system()} {platform.release()} {platform.version()}",
             f"host API: {api}"]
    default_in, default_out = default_device_name("input", api), default_device_name("output", api)
    lines += [f"Windows default microphone: {default_in}", f"Windows default output: {default_out}"]
    names = {k: [d["name"] for d in list_devices(k, api)] for k in ("input", "output")}
    cables = find_cables(api)

    def chosen(saved: str, kind: str) -> tuple[str | None, str]:
        """(device VoxShift uses, note) for a saved setting, as the app resolves it."""
        note = ""
        spec = saved
        if saved and saved != "virtual" and not any(saved.lower() in n.lower() for n in names[kind]):
            note, spec = " (saved device not connected)", ""
        if kind == "output" and not spec:
            spec = "virtual"
        try:
            idx = resolve_device(spec, kind, api)
        except Exception as e:  # no cable, no device at all
            return None, f"{note} -> none: {str(e).splitlines()[0]}"
        return (next((d["name"] for d in list_devices(kind, api) if d["index"] == idx), None), note)

    mic, mic_note = chosen(s.input_device, "input")
    out, out_note = chosen(s.output_device, "output")
    lines += ["", "settings:",
              f"  microphone: {s.input_device or '(system default)'}{mic_note}",
              f"  voice output: {s.output_device or 'virtual'}{out_note}",
              f"  hear-myself device: {s.monitor_device or '(system default)'}",
              f"  voice: {s.voice}, voice changer {'on' if s.voice_enabled else 'OFF'}, "
              f"hear myself {'on' if s.hear_myself else 'off'}, mic {'MUTED' if s.mic_muted else 'not muted'}",
              "", f"VoxShift records from: {mic}", f"VoxShift sends the voice to: {out}", "",
              "virtual microphones:" if cables else "virtual microphones: none found"]
    for c in cables:
        verdict = ""
        if test:
            try:
                ok, ratio = self_test(c, api)
                verdict = f"  [{'working' if ok else 'NOT passing audio'}, {ratio:.0f} dB]"
            except Exception as e:
                verdict = f"  [test failed: {e}]"
        lines.append(f"  {c.label}: VoxShift -> “{c.playback}” -> apps pick the microphone “{c.capture}”{verdict}")
    issues = find_issues(out, default_in, default_out, cables, s)
    if test and mic:
        try:
            level = _mic_level_db(resolve_device(mic, "input", api), api)
            lines.append(f"microphone level right now: {level:.0f} dB")
            if level < -80:
                issues.append(Issue("mic-silent", f"The microphone “{mic}” is silent: check its mute switch, "
                                                  "its level in Windows, and that it is the right one."))
        except Exception as e:
            lines.append(f"microphone could not be opened: {e}")
            issues.append(Issue("mic-error", f"The microphone “{mic}” could not be opened: is microphone "
                                             "access for desktop apps allowed in Windows privacy settings?"))
    lines += ["", "problems found:" if issues else "problems found: none"] + [f"  * {i.text}" for i in issues]
    for kind in ("input", "output"):
        lines += ["", f"{kind} devices:"] + [f"  {n}" for n in names[kind]]
    # plain quotes: the report is pasted into consoles and bug trackers
    return "\n".join(lines).replace("“", '"').replace("”", '"')
