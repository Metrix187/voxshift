"""Pitch / formant stage that follows an AI voice."""
import numpy as np
import pytest

from voxshift.ai import seedvc
from voxshift.ai.seedvc import ToneShift

SR = 48000


def voice(f0=150.0, seconds=1.5):
    """Harmonic tone with a formant-like spectral peak, roughly a sung vowel."""
    t = np.arange(int(SR * seconds)) / SR
    return 0.1 * sum(np.exp(-((k * f0 - 700) / 500) ** 2) * np.sin(2 * np.pi * k * f0 * t) for k in range(1, 30))


def run(tone, x, block=512):
    return np.concatenate([tone.process(x[i:i + block]) for i in range(0, len(x) - block + 1, block)])


def pitch_of(x):
    ac = np.correlate(x[-8192:], x[-8192:], "full")[8191:]
    lo, hi = SR // 500, SR // 60
    return SR / (lo + int(np.argmax(ac[lo:hi])))


def test_untouched_voice_is_bypassed_bit_for_bit():
    tone, x = ToneShift(SR), voice()
    assert tone.latency == 0
    assert np.array_equal(run(tone, x), x[: len(x) // 512 * 512])


@pytest.mark.parametrize("semitones", [-5, 4, 7])
def test_pitch_moves_by_the_asked_interval(semitones):
    tone = ToneShift(SR, pitch=semitones)
    y = run(tone, voice(150.0))
    assert pitch_of(y) == pytest.approx(150.0 * 2 ** (semitones / 12), rel=0.03)


def test_formant_shift_keeps_the_pitch():
    y = run(ToneShift(SR, formant=4), voice(150.0))
    assert pitch_of(y) == pytest.approx(150.0, rel=0.02)


def test_formant_shift_moves_the_spectral_peak():
    def peak(x):
        spec = np.abs(np.fft.rfft(x[-16384:] * np.hanning(16384)))
        return np.fft.rfftfreq(16384, 1 / SR)[int(np.argmax(spec))]
    x = voice(100.0)
    up, down = run(ToneShift(SR, formant=6), x), run(ToneShift(SR, formant=-6), x)
    assert peak(up) > peak(x) > peak(down)


@pytest.mark.parametrize("pitch,formant", [(7, 0), (-7, 0), (0, 5), (5, -3)])
def test_loudness_is_kept(pitch, formant):
    x = voice()
    y = run(ToneShift(SR, pitch, formant), x)
    half = len(y) // 2  # after the level tracker has settled
    assert 20 * np.log10(np.std(y[half:]) / np.std(x[half:len(y)])) == pytest.approx(0, abs=1.5)


def test_live_changes_keep_the_running_shifter():
    tone = ToneShift(SR, pitch=2)
    node = tone._node
    tone.set(5, -1)
    assert tone._node is node and node.params["semitones"] == 5 and node.params["formant_semitones"] == -1
    assert tone.latency > 0
    tone.set(0, 0)
    assert tone._node is None and tone.latency == 0


def test_values_are_clamped_and_none_means_zero():
    tone = ToneShift(SR, pitch=99, formant=None)
    assert (tone.pitch, tone.formant) == (seedvc.TONE_RANGE, 0.0)


def test_ai_processor_applies_and_reports_the_tone(monkeypatch):
    from voxshift.ai import onnx_backend

    class Streamer:
        block_frame, latency, prompt = 4800, 960, None

        def __init__(self, model, sr, cfg):
            pass

        def process_block(self, block):
            return block  # "conversion" = identity, so only the tone stage changes the audio

    monkeypatch.setattr(onnx_backend.OnnxSeedVCModel, "get", classmethod(lambda cls, *a: object()))
    monkeypatch.setattr(onnx_backend, "NumpyStreamer", Streamer)
    spec = {"engine": "seedvc", "backend": "onnx", "model": "m", "pitch_semitones": 4}
    proc = seedvc.SeedVCProcessor(spec, SR)
    plain = seedvc.SeedVCProcessor({**spec, "pitch_semitones": 0}, SR)
    assert proc.latency == plain.latency + proc.tone.latency > plain.latency
    x = voice(150.0, 2.0)
    y = np.concatenate([proc.process(x[i:i + 4800]) for i in range(0, len(x), 4800)])
    assert pitch_of(y) == pytest.approx(150.0 * 2 ** (4 / 12), rel=0.03)
    proc.set_tone(0, 0)
    assert proc.latency == plain.latency


def test_speech_after_a_pause_does_not_start_too_loud():
    x = np.concatenate([voice(seconds=1.0), np.zeros(2 * SR), voice(seconds=1.0)])
    tone = ToneShift(SR, pitch=5)
    y = run(tone, x)
    onset = 3 * SR + tone.latency
    assert np.abs(y[onset: onset + SR // 4]).max() < 1.1 * np.abs(x).max()
