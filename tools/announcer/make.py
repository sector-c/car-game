"""Makes the announcer's lines and the sound effects of the time rally mode.

    pip install kokoro-onnx soundfile numpy
    python3 make.py kokoro-v1.0.fp16.onnx voices-v1.0.bin ../../godot/addons/time_rally/sounds

Kokoro is a free speech model (Apache 2.0). Both files are on github.com/thewh1teagle/kokoro-onnx/releases.
ffmpeg turns the result into OGG. The effects are made of plain tones and noise, so nothing comes from another game.
"""
import pathlib
import subprocess
import sys

import numpy as np

VOICE, PACE, RATE = "am_puck", 1.12, 24000
LINES = dict(
    ready="Ready!", go="Go!", time_extended="Time extended!", overtake="Overtake!", jump="Jump!", good_jump="Good jump!",
    nice_jump="Nice jump!", speed_bonus="Speed bonus!", amazing_speed="Amazing speed!", speed_trap="Speed trap!",
    nice_drift="Nice drift!", fast_car="Caution! Fast car approaching!", check_behind="Check behind!",
    give_way="Give way!", give_way_bonus="Give way bonus!", wrong_way="Wrong way!", are_you_okay="Are you okay?",
    finish="Finish!", game_over="Game over.",
)


def tone(hz, seconds, shape="sine", fade=5.0):
    t = np.arange(int(RATE * seconds)) / RATE
    phase = 2 * np.pi * np.cumsum(np.broadcast_to(np.asarray(hz, float) if np.ndim(hz) == 0 else np.interp(t / seconds, np.linspace(0, 1, len(hz)), hz), t.shape)) / RATE
    wave = np.sin(phase) + (0.35 * np.sin(2 * phase) + 0.15 * np.sin(3 * phase) if shape == "bell" else 0)
    if shape == "reed":
        wave = np.tanh(3 * np.sin(phase))
    return wave * np.exp(-fade * t / seconds) * np.minimum(t / 0.004, 1)


def row(*parts, step=0.07):
    out = np.zeros(int(RATE * step) * (len(parts) - 1) + max(len(p) for p in parts))
    for i, p in enumerate(parts):
        at = int(RATE * step) * i
        out[at:at + len(p)] += p
    return out


def effects():
    noise = np.random.default_rng(1).normal(size=int(RATE * 0.25))
    horn = tone(415, 0.28, "reed", 0.6) + tone(523, 0.28, "reed", 0.6)
    return dict(
        bonus=row(tone(988, 0.25, "bell"), tone(1319, 0.3, "bell")),
        checkpoint=row(tone(659, 0.4, "bell"), tone(880, 0.4, "bell"), tone(1319, 0.6, "bell"), step=0.09),
        combo_lost=tone([330, 110], 0.5, "reed", 3) * 0.7 + np.pad(noise * 0.15 * np.exp(-np.linspace(0, 8, len(noise))), (0, int(RATE * 0.5) - len(noise))),
        tick=tone(1047, 0.12, "bell", 6),
        time_up=row(tone(392, 0.5, "reed", 2), tone(330, 0.5, "reed", 2), tone(247, 1.0, "reed", 3), step=0.28) * 0.7,
        horn=row(horn, horn, step=0.36) * 0.6,
    )


def save(folder, name, wave, loud):
    # The same loudness for every clip, measured where it is not silent.
    level = np.sqrt(np.mean(wave[np.abs(wave) > 0.05 * np.abs(wave).max()] ** 2))
    wave = np.tanh(wave * loud / level)
    pcm = (wave * 32000).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "5", str(folder / f"{name}.ogg")], input=pcm, check=True)


def main(model, voices, folder):
    from kokoro_onnx import Kokoro

    folder = pathlib.Path(folder)
    speech = Kokoro(model, voices)
    for name, text in LINES.items():
        wave, rate = speech.create(text, voice=VOICE, speed=PACE, lang="en-us")
        assert rate == RATE
        loud = np.flatnonzero(np.abs(wave) > 0.02)
        save(folder, name, wave[max(loud[0] - 240, 0):loud[-1] + 1200], 0.25)
    for name, wave in effects().items():
        save(folder, "fx_" + name, wave, 0.16)


if __name__ == "__main__":
    main(*sys.argv[1:])
