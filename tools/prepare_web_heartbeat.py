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
    compare = "--compare" in sys.argv[3:]
    pcm = []
    # S1 and S2 from the same recorded heartbeat. Keep their original speed;
    # the game clock decides when each one plays.
    clips = [(2.113, 2.226, .98), (2.381, 2.489, .85)] if compare else [(10.833, 10.946, .82), (11.165, 11.267, .65)]
    for lo, hi, gain in clips:
        start, end = round(lo * RATE), round(hi * RATE)
        low = chest[start:end]
        mid = body[start:end]
        # Gentle saturation adds low harmonics, while a distinct presence layer
        # makes the impact audible on speakers that roll off the lowest bass.
        soft = np.tanh(2.4 * low / np.max(np.abs(low)))
        if compare:
            # Favor the recording's low body, but keep energy above 100 Hz
            # so it still reads as an impact on a small phone speaker.
            frame = band(soft, 59, 270)
            presence = band(mono[start:end], 100, 245)
            sound = .72 * frame / np.max(np.abs(frame)) + .28 * presence / np.max(np.abs(presence))
        else:
            sound = .48 * band(soft, 42, 320) + .52 * mid / np.max(np.abs(mid))
        fade = np.sin(np.linspace(0, np.pi / 2, round(RATE * .009))) ** 2
        sound[:len(fade)] *= fade
        sound[-len(fade):] *= fade[::-1]
        data = (sound * (32767 * gain / np.max(np.abs(sound)))).astype("<i2")
        pcm.append(base64.b64encode(data.tobytes()).decode("ascii"))

    out = "// James Heilman, MD, HROgg.ogg (CC0), edited. See docs/web-heartbeat.md.\n"
    key = "YOMOTSU_HEART_HEAVY" if compare else "YOMOTSU_HEART_SAMPLES"
    out += f"window.{key} = " + json.dumps(dict(rate=RATE, pcm=pcm)) + ";\n"
    Path(sys.argv[2]).write_text(out, encoding="ascii")


if __name__ == "__main__":
    main()
