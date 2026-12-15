"""Rebuild the Web sound asset from the CC0 recording. See docs/web-heartbeat.md."""

import base64
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.signal import butter, sosfiltfilt

RATE = 12000


def band(samples, bottom, top):
    return sosfiltfilt(butter(3, (bottom, top), fs=RATE, btype="bandpass", output="sos"), samples)


def main():
    decoded = subprocess.check_output([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-i", sys.argv[1],
        "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1",
    ])
    mono = np.frombuffer(decoded, dtype="<f4")
    chest = band(mono, 30, 115)
    body = band(mono, 92, 320)
    pcm = []
    # S1 and S2 from the same recorded heartbeat. Keep their original speed;
    # the game clock decides when each one plays.
    for lo, hi, gain in [(10.833, 10.946, .82), (11.165, 11.267, .65)]:
        start, end = round(lo * RATE), round(hi * RATE)
        low = chest[start:end]
        mid = body[start:end]
        # Gentle saturation adds low harmonics, while a distinct presence layer
        # makes the impact audible on speakers that roll off the lowest bass.
        soft = np.tanh(2.4 * low / np.max(np.abs(low)))
        sound = .48 * band(soft, 42, 320) + .52 * mid / np.max(np.abs(mid))
        fade = np.sin(np.linspace(0, np.pi / 2, round(RATE * .009))) ** 2
        sound[:len(fade)] *= fade
        sound[-len(fade):] *= fade[::-1]
        data = (sound * (32767 * gain / np.max(np.abs(sound)))).astype("<i2")
        pcm.append(base64.b64encode(data.tobytes()).decode("ascii"))

    out = "// James Heilman, MD, HROgg.ogg (CC0), edited. See docs/web-heartbeat.md.\n"
    out += "window.YOMOTSU_HEART_SAMPLES = " + json.dumps(dict(rate=RATE, pcm=pcm)) + ";\n"
    Path(sys.argv[2]).write_text(out, encoding="ascii")


if __name__ == "__main__":
    main()
