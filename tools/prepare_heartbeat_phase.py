"""Prepare the DMG wave records directly from the original heart recording.

Requires NumPy and SciPy; the normal build uses the checked-in JSON only.
Run: python3 tools/prepare_heartbeat_phase.py /tmp/heartbeat-phase.json
The source PCM is the same as the first reference MP3 (the second beat
is multiplied by 0.85). Do not artificially equalize the individual lobes.
"""
import base64
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/heartbeat-recording.json"


def prepare():
    source = json.loads(SOURCE.read_text())
    rate = source["rate"]
    clips = [
        np.frombuffer(base64.b64decode(value), "<i2").astype(float) / 32768
        * (1 if i == 0 else .85)
        for i, value in enumerate(source["pcm"])
    ]
    peak = max(np.max(abs(clip)) for clip in clips)
    groups = []
    for i, clip in enumerate(clips):
        zero = (np.where((clip[:-1] < 0) & (clip[1:] >= 0))[0]+1).tolist()
        zero = [j for j in zero if j > 30 and j < len(clip)-30]
        # The second beat's quiet lead-in is split to retain the cache layout.
        bounds = [0] + ([round(zero[0]*.5)] if i == 1 else []) + zero + [len(clip)]
        assert len(bounds) == (7 if i == 0 else 9)
        strikes = []
        for a, b in zip(bounds, bounds[1:]):
            duration = (b-a)/rate
            positions = a + (np.arange(32)+.5)/32*(b-a)
            # The DMG DAC is inverted. Preserve the original polarity in
            # the native output, as well as the relative amplitude of
            # every lobe of the beat. Ends remain safe neutral samples.
            target = 8 - 7*np.interp(positions, np.arange(len(clip)), clip)/peak
            target[:2] = target[-2:] = 8
            q = np.rint(target).astype(int).clip(0, 15)
            fr = np.fft.rfftfreq(256, duration/32)
            mask = fr >= 320

            def cost(v):
                spectrum = np.fft.rfft(v-8, 256)
                hf = np.sum(abs(spectrum[mask])**2*np.sinc(fr[mask]*duration/32)**2)/256
                return np.sum((v-target)**2) + 20*hf

            for _ in range(5):
                for pos in range(2,30):
                    old = q[pos]
                    best, best_cost = old, cost(q)
                    for candidate in (old-1, old+1):
                        if 0 <= candidate <= 15 and abs(candidate-target[pos]) < 1.2:
                            q[pos] = candidate
                            value = cost(q)
                            if value < best_cost:
                                best, best_cost = candidate, value
                    q[pos] = best
            frequency = max(0,min(2047,2048-round(duration*65536)))
            period = 2*(2048-frequency)
            strikes.append(dict(
                frequency=frequency,
                gate_wait_iterations=max(1,round((period+32-64)/28)),
                body_wait_iterations=max(1,round((period*30-120)/28)),
                wave=[int(v) for v in (q[::2]<<4)|q[1::2]],
            ))
        groups.append(strikes)
    return dict(
        source=SOURCE.name,
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        method="Direct original recording, original inter-cycle timing and amplitude ratios, DAC polarity compensation, 4-bit waveform fitting with 320 Hz high-frequency penalty",
        strikes=groups,
    )


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(prepare(),indent=2,ensure_ascii=False)+"\n")
