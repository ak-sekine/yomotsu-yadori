"""Optional offline preparation of the approved DMG heartbeat data.

Requires numpy and scipy; normal game builds only use the checked-in JSON.
Run: python3 tools/prepare_heartbeat_phase.py /tmp/heartbeat-phase.json
"""
import base64
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/heartbeat-recording.json"
APPROVED_ROM_SHA256 = "07640ccbb27ecf616010961dd8686998fd35f337e5716c2d7e031173b3b9f66e"


def main():
    source = json.loads(SOURCE.read_text())
    rate = source["rate"]
    clips = []
    for i, encoded in enumerate(source["pcm"]):
        x = np.frombuffer(base64.b64decode(encoded), "<i2") / 32768
        y = signal.sosfiltfilt(
            signal.butter(3, [28, 165], fs=rate, btype="bandpass", output="sos"), x
        )
        n = min(60, len(y) // 2)
        y[:n] *= np.linspace(0, 1, n)
        y[-n:] *= np.linspace(1, 0, n)
        clips.append(y * (1 if i == 0 else .85))
    peak = max(np.max(abs(x)) for x in clips)
    groups = []
    for x in clips:
        z = np.where((x[:-1] < 0) & (x[1:] >= 0))[0] + 1
        bounds = [0] + [int(k) for k in z if 36 < k < len(x)-36] + [len(x)-1]
        fixed = [bounds[0]]
        for b in bounds[1:]:
            if b-fixed[-1] < 50 and b != bounds[-1]:
                continue
            if b-fixed[-1] > 360:
                fixed.append((b+fixed[-1])//2)
            fixed.append(b)
        if len(fixed) > 2 and fixed[-1]-fixed[-2] < 50:
            fixed.pop(-2)
        strikes = []
        for a, b in zip(fixed, fixed[1:]):
            duration = (b-a)/rate
            w = np.interp(np.linspace(a, b, 32, endpoint=False), np.arange(len(x)), x)
            target = 8+7*w/peak
            target[:2] = target[-2:] = 8
            q = np.rint(target).astype(int).clip(0, 15)
            fr = np.fft.rfftfreq(256, duration/32)
            mask = fr >= 320

            def cost(v):
                spectrum = np.fft.rfft(v-8, 256)
                hf = np.sum(np.abs(spectrum[mask])**2*np.sinc(fr[mask]*duration/32)**2)/256
                return np.sum((v-target)**2)+8*hf

            for _ in range(8):
                changed = False
                for pos in range(2, 30):
                    old = q[pos]
                    best, bv = old, cost(q)
                    for candidate in (old-1, old+1):
                        if not 0 <= candidate <= 15 or abs(candidate-target[pos]) > 1.5:
                            continue
                        q[pos] = candidate
                        v = cost(q)
                        if v < bv-1e-8:
                            bv, best = v, candidate
                    q[pos] = best
                    changed |= best != old
                if not changed:
                    break
            frequency = max(0, min(2047, 2048-round(duration*4194304/64)))
            period = 2*(2048-frequency)
            strikes.append(dict(
                frequency=frequency,
                gate_wait_iterations=max(1, round((period+32-64)/28)),
                body_wait_iterations=max(1, round((period*30-120)/28)),
                wave=[int((u << 4) | v) for u, v in zip(q[::2], q[1::2])],
            ))
        groups.append(strikes)
    result = dict(
        source=SOURCE.name,
        source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        approved_test_rom_sha256=APPROVED_ROM_SHA256,
        method="28–165 Hz bandpass, original zero-crossing periods, 4-bit quantization optimized above 320 Hz with fixed midpoint endpoints",
        strikes=groups,
    )
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
